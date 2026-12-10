#!/usr/bin/env python3
"""Tests for attestation: the bytes a signature covers, and the signature.

Both halves are implemented inside `tools/variorum.py` because the tool takes
no dependencies, so both are pinned to the documents they implement rather
than to the code that implements them:

- RFC 8785 Appendix B for number serialisation, and its §3.2.2/§3.2.3 sample
  for the whole-object form and the property order;
- RFC 8032 §7.1 for Ed25519: the secret key, the public key derived from it,
  the signature over the published message, and the verification of it.

A test that compared the implementation with itself would pass for a
canonicaliser that is wrong the same way in two places.

Run with:

    python3 -m unittest discover -s tests -v
"""

from __future__ import annotations

import argparse
import contextlib
import copy
import hashlib
import io
import json
import os
import stat
import struct
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import variorum  # noqa: E402

BASE_RECORD = {
    "variorum": "0.1",
    "id": "urn:variorum:sha256:" + "a" * 64,
    "artifact": {"digest": "sha256:" + "a" * 64, "size": 10, "mediaType": "text/plain", "name": "note.txt"},
    "scheme": {"name": "semver", "version": "1.4.2"},
    "created": "2026-11-22T12:00:00-06:00",
}

# RFC 8032 §7.1. TEST 1, TEST 2, TEST 3 and TEST SHA(abc), copied as text.
RFC8032_VECTORS = (
    (
        "TEST 1",
        "9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60",
        "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a",
        "",
        "e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e06522490155"
        "5fb8821590a33bacc61e39701cf9b46bd25bf5f0595bbe24655141438e7a100b",
    ),
    (
        "TEST 2",
        "4ccd089b28ff96da9db6c346ec114e0f5b8a319f35aba624da8cf6ed4fb8a6fb",
        "3d4017c3e843895a92b70aa74d1b7ebc9c982ccf2ec4968cc0cd55f12af4660c",
        "72",
        "92a009a9f0d4cab8720e820b5f642540a2b27b5416503f8fb3762223ebdb69da"
        "085ac1e43e15996e458f3613d0f11d8c387b2eaeb4302aeeb00d291612bb0c00",
    ),
    (
        "TEST 3",
        "c5aa8df43f9f837bedb7442f31dcb7b166d38535076f094b85ce3a2e0b4458f7",
        "fc51cd8e6218a1a38da47ed00230f0580816ed13ba3303ac5deb911548908025",
        "af82",
        "6291d657deec24024827e69c3abe01a30ce548a284743a445e3680d7db5ac3ac"
        "18ff9b538d16f290ae67f760984dc6594a7c15e9716ed28dc027beceea1ec40a",
    ),
    (
        "TEST SHA(abc)",
        "833fe62409237b9d62ec77587520911e9a759cec1d19755b7da901b96dca3d42",
        "ec172b93ad5e563bf4932c70e1245034c35467ef2efd4d64ebf819683467e2bf",
        "ddaf35a193617abacc417349ae20413112e6fa4e89a97ea20a9eeee64b55d39a"
        "2192992a274fc1a836ba3c23a3feebbd454d4423643ce80e2a9ac94fa54ca49f",
        "dc2a4459e7369633a52b1bf277839a00201009a3efbf3ecb69bea2186c26b589"
        "09351fc9ac90b3ecfdfbc7c66431e0303dca179c138ac17ad9bef1177331a704",
    ),
)

# RFC 8785 Appendix B, Table 1: the IEEE 754 double in hexadecimal, and the
# text ECMAScript writes for it.
RFC8785_NUMBERS = (
    ("0000000000000000", "0"),
    ("8000000000000000", "0"),
    ("0000000000000001", "5e-324"),
    ("8000000000000001", "-5e-324"),
    ("7fefffffffffffff", "1.7976931348623157e+308"),
    ("ffefffffffffffff", "-1.7976931348623157e+308"),
    ("4340000000000000", "9007199254740992"),
    ("c340000000000000", "-9007199254740992"),
    ("4430000000000000", "295147905179352830000"),
    ("44b52d02c7e14af5", "9.999999999999997e+22"),
    ("44b52d02c7e14af6", "1e+23"),
    ("44b52d02c7e14af7", "1.0000000000000001e+23"),
    ("444b1ae4d6e2ef4e", "999999999999999700000"),
    ("444b1ae4d6e2ef4f", "999999999999999900000"),
    ("444b1ae4d6e2ef50", "1e+21"),
    ("3eb0c6f7a0b5ed8c", "9.999999999999997e-7"),
    ("3eb0c6f7a0b5ed8d", "0.000001"),
    ("41b3de4355555553", "333333333.3333332"),
    ("41b3de4355555554", "333333333.33333325"),
    ("41b3de4355555555", "333333333.3333333"),
    ("41b3de4355555556", "333333333.3333334"),
    ("41b3de4355555557", "333333333.33333343"),
    ("becbf647612f3696", "-0.0000033333333333333333"),
    ("43143ff3c1cb0959", "1424953923781206.2"),
)

# RFC 8785 §3.2.2: the object as parsed. §3.2.3: the text a compliant
# serialiser writes for it. Both are raw strings so that the backslashes are
# the document's own, not Python's.
RFC8785_SAMPLE_INPUT = (
    r'''{"numbers":[333333333.33333329,1E30,4.50,2e-3,0.000000000000000000000000001],'''
    r'''"string":"\u20ac$\u000F\u000aA'\u0042\u0022\u005c\\\"\/","literals":[null,true,false]}'''
)
RFC8785_SAMPLE_CANONICAL = (
    r'''{"literals":[null,true,false],"numbers":[333333333.3333333,1e+30,4.5,0.002,1e-27],'''
    r'''"string":"€$\u000f\nA'B\"\\\\\"/"}'''
)


def record_with(**overrides: object) -> dict:
    """A fresh valid record with the given members replaced."""
    record = copy.deepcopy(BASE_RECORD)
    record.update(overrides)
    return record


def write_jwk(directory: Path, name: str, seed_hex: str, kid: str | None = None) -> Path:
    """Write a private Ed25519 JWK for a seed published in RFC 8032."""
    seed = bytes.fromhex(seed_hex)
    document = {
        "kty": "OKP",
        "crv": "Ed25519",
        "d": variorum._b64url_encode(seed),
        "x": variorum._b64url_encode(variorum.ed25519_public_key(seed)),
    }
    if kid is not None:
        document["kid"] = kid
    path = directory / name
    path.write_text(json.dumps(document), encoding="utf-8")
    return path


def public_of(directory: Path, name: str, seed_hex: str, kid: str | None = None) -> Path:
    """Write the public half of a test key."""
    document: dict = {
        "kty": "OKP",
        "crv": "Ed25519",
        "x": variorum._b64url_encode(variorum.ed25519_public_key(bytes.fromhex(seed_hex))),
    }
    if kid is not None:
        document["kid"] = kid
    path = directory / name
    path.write_text(json.dumps(document), encoding="utf-8")
    return path


def run(handler, **arguments) -> tuple[int, str, str]:
    """Call a command with captured streams."""
    output, errors = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
        status = handler(argparse.Namespace(**arguments))
    return status, output.getvalue(), errors.getvalue()


def write_with_number_token(path: Path, record: dict, token: str) -> None:
    """Write a record whose ``extensions.probe`` holds ``token`` as a JSON number.

    `json.dumps` prints a float it cannot represent as ``Infinity``, a token
    the parser refuses; a file that a parser reads as a non-finite number has
    to carry the number token itself (``1e400``), which only a textual write
    can produce.
    """
    record = copy.deepcopy(record)
    record["extensions"] = {"probe": "__number__"}
    text = json.dumps(record, indent=2).replace('"__number__"', token)
    path.write_text(text, encoding="utf-8")


class JcsNumberTests(unittest.TestCase):
    """RFC 8785 §3.2.2.3: the number serialisation, sample by sample."""

    def test_every_published_sample(self) -> None:
        for hexadecimal, expected in RFC8785_NUMBERS:
            value = struct.unpack(">d", bytes.fromhex(hexadecimal))[0]
            with self.subTest(hexadecimal=hexadecimal, expected=expected):
                self.assertEqual(expected, variorum._jcs_number(value))

    def test_an_integer_inside_the_safe_range_is_printed_exactly(self) -> None:
        self.assertEqual("0", variorum._jcs_number(0))
        self.assertEqual("9007199254740991", variorum._jcs_number(2**53 - 1))
        self.assertEqual("-9007199254740991", variorum._jcs_number(-(2**53 - 1)))

    def test_an_integer_outside_it_is_printed_as_the_double_jcs_defines(self) -> None:
        # RFC 8785 note (2): extended precision is not considered, so 2**68 is
        # the double it parses to. Rendering it exactly would sign bytes no
        # ECMAScript implementation would produce.
        self.assertEqual("295147905179352830000", variorum._jcs_number(2**68))

    def test_an_integer_beyond_the_double_range_is_refused(self) -> None:
        with self.assertRaises(ValueError):
            variorum._jcs_number(10**400)

    def test_non_finite_values_are_refused(self) -> None:
        for value in (float("nan"), float("inf"), float("-inf")):
            with self.subTest(value=value), self.assertRaises(ValueError):
                variorum._jcs_number(value)


class JcsSerialisationTests(unittest.TestCase):
    """RFC 8785 §3.2.2 and §3.2.3: the object form and the property order."""

    def test_the_published_sample_serialises_as_published(self) -> None:
        sample = json.loads(RFC8785_SAMPLE_INPUT)
        self.assertEqual(RFC8785_SAMPLE_CANONICAL, variorum.canonicalise(sample).decode("utf-8"))

    def test_properties_sort_as_utf16_code_units_not_code_points(self) -> None:
        # U+FFFF sorts before U+10000 in UTF-16 (0xFFFF < 0xD800 is false, so
        # the surrogate pair goes first) and after it by code point.
        record = {"\uffff": 1, "\U00010000": 2}
        self.assertEqual('{"\U00010000":2,"\uffff":1}', variorum._jcs(record))
        self.assertNotEqual(sorted(record), sorted(record, key=lambda name: name.encode("utf-16-be")))

    def test_control_characters_use_the_two_character_forms(self) -> None:
        record = {"s": "\u0008\u0009\u000a\u000c\u000d\u0000\u001f\"\\"}
        self.assertEqual('{"s":"\\b\\t\\n\\f\\r\\u0000\\u001f\\"\\\\"}', variorum._jcs(record))

    def test_non_string_member_names_are_refused(self) -> None:
        with self.assertRaises(ValueError):
            variorum._jcs({7: "seven"})

    def test_the_attestation_member_is_removed_not_emptied(self) -> None:
        signed = record_with(attestation={"algorithm": "ed25519", "signature": "AA"})
        self.assertEqual(variorum.canonicalise(BASE_RECORD), variorum.canonicalise(signed))

    def test_canonical_bytes_parse_back_to_the_record_without_attestation(self) -> None:
        record = record_with(
            lineage={"parents": [{"id": "urn:variorum:sha256:" + "b" * 64, "relation": "edit"}]},
            recipe={"kind": "generative", "prompt": "a still lake", "parameters": {"temperature": 0.7}},
        )
        canonical = variorum.canonicalise(record)
        self.assertEqual(record, json.loads(canonical))
        self.assertEqual(canonical, variorum.canonicalise(json.loads(canonical)))

    def test_the_shipped_jcs_vector_is_this_serialiser(self) -> None:
        document = json.loads((ROOT / "spec" / "vectors" / "attestation.json").read_text(encoding="utf-8"))
        vector = next(item for item in document["vectors"] if item.get("kind") == "jcs")
        self.assertEqual(vector["expect"]["jcs"], variorum.canonicalise(vector["record"]).decode("utf-8"))


class UnwritableNumberTests(unittest.TestCase):
    """A number JCS cannot write leaves no bytes for `ATT-6` to cover (ADR-0040)."""

    def test_a_non_finite_value_has_no_canonical_form(self) -> None:
        for value in (float("inf"), float("-inf"), float("nan")):
            with self.subTest(value=value):
                with self.assertRaises(ValueError) as caught:
                    variorum.canonicalise(record_with(extensions={"x": value}))
                self.assertIn("extensions.x", str(caught.exception))
                self.assertIn("IEEE 754", str(caught.exception))

    def test_an_integer_above_the_double_range_has_no_canonical_form(self) -> None:
        record = record_with(extensions={"x": int("9" * 400)})
        with self.assertRaises(ValueError) as caught:
            variorum.canonicalise(record)
        self.assertIn("extensions.x", str(caught.exception))

    def test_the_edges_of_the_double_range_are_written(self) -> None:
        # The control: overflow is refused, while the largest double, a
        # fraction and an integer that only loses precision are canonical.
        for value in (1.7976931348623157e308, -1.7976931348623157e308, 0.1, 2**53 + 1):
            with self.subTest(value=value):
                self.assertIn(b'"x":', variorum.canonicalise(record_with(extensions={"x": value})))

    def test_the_path_names_the_member_and_the_index(self) -> None:
        record = record_with(extensions={"x": [0, {"y": float("inf")}]})
        with self.assertRaises(ValueError) as caught:
            variorum.canonicalise(record)
        self.assertIn("extensions.x[1].y", str(caught.exception))

    def test_a_number_inside_the_attestation_is_not_the_signed_bytes(self) -> None:
        # ATT-6 removes the member before signing, so a number inside it
        # cannot make the canonical bytes disappear.
        signed = record_with(attestation={"algorithm": "ed25519", "signature": "AA", "keyid": "__number__"})
        signed["attestation"]["keyid"] = float("inf")
        self.assertEqual(variorum.canonicalise(BASE_RECORD), variorum.canonicalise(signed))

    def test_a_core_record_may_carry_one(self) -> None:
        # RFC 7493 §2.2 states the range as a recommendation, and CON-8 forbids
        # rejecting a record on a recommendation alone: the number is not the
        # defect, the attestation over bytes that do not exist is.
        record = record_with(extensions={"x": float("inf")})
        report = variorum.validate_record(record)
        self.assertTrue(report.ok, [str(issue) for issue in report.errors])

    def test_a_record_that_claims_attestation_cannot(self) -> None:
        record = record_with(extensions={"x": float("inf")})
        record["attestation"] = {"algorithm": "ed25519", "signature": "A" * 86}
        report = variorum.validate_record(record)
        self.assertEqual(["ATT-6"], [issue.rule for issue in report.errors])
        self.assertIn("extensions.x", str(report.errors[0]))


class Ed25519Tests(unittest.TestCase):
    """RFC 8032 §7.1: derivation, deterministic signing, verification."""

    def test_every_published_vector(self) -> None:
        for name, seed_hex, public_hex, message_hex, signature_hex in RFC8032_VECTORS:
            seed = bytes.fromhex(seed_hex)
            public = bytes.fromhex(public_hex)
            message = bytes.fromhex(message_hex)
            signature = bytes.fromhex(signature_hex)
            with self.subTest(vector=name):
                self.assertEqual(public, variorum.ed25519_public_key(seed))
                self.assertEqual(signature, variorum.ed25519_sign(seed, message))
                self.assertTrue(variorum.ed25519_verify(public, message, signature))

    def test_a_different_message_does_not_verify(self) -> None:
        _name, seed_hex, public_hex, message_hex, signature_hex = RFC8032_VECTORS[1]
        self.assertFalse(
            variorum.ed25519_verify(
                bytes.fromhex(public_hex), bytes.fromhex(message_hex) + b"x", bytes.fromhex(signature_hex)
            )
        )

    def test_a_changed_signature_byte_does_not_verify(self) -> None:
        _name, _seed_hex, public_hex, message_hex, signature_hex = RFC8032_VECTORS[0]
        signature = bytearray(bytes.fromhex(signature_hex))
        signature[7] ^= 0x01
        self.assertFalse(variorum.ed25519_verify(bytes.fromhex(public_hex), bytes.fromhex(message_hex), bytes(signature)))

    def test_s_at_or_above_the_group_order_is_refused(self) -> None:
        _name, _seed_hex, public_hex, message_hex, signature_hex = RFC8032_VECTORS[0]
        signature = bytearray(bytes.fromhex(signature_hex))
        signature[32:] = int.to_bytes(variorum.ED25519_ORDER, 32, "little")
        self.assertFalse(variorum.ed25519_verify(bytes.fromhex(public_hex), bytes.fromhex(message_hex), bytes(signature)))

    def test_a_non_canonical_public_key_is_refused(self) -> None:
        field = variorum.ED25519_FIELD
        self.assertFalse(variorum.ed25519_verify(int.to_bytes(field, 32, "little"), b"", b"\x00" * 64))

    def test_a_public_key_of_small_order_is_refused(self) -> None:
        # ATT-15. The identity and the order-two point are canonical encodings,
        # so they are refused for their order and not for their shape; the
        # signature (identity, 0) is one anybody can write without a key.
        identity = variorum.ED25519_IDENTITY
        order_two = int.to_bytes(variorum.ED25519_FIELD - 1, 32, "little")
        forged = identity + bytes(32)
        for label, public in (("identity", identity), ("order 2", order_two)):
            with self.subTest(key=label):
                self.assertIsNotNone(variorum._ed25519_decode(public))
                for message in (b"", b"hello", b'{"anything": true}'):
                    self.assertFalse(variorum.ed25519_verify(public, message, forged))

    def test_the_base_point_is_not_of_small_order(self) -> None:
        self.assertFalse(variorum._ed25519_has_small_order(variorum.ED25519_BASE))

    def test_wrong_lengths_are_refused(self) -> None:
        public = variorum.ed25519_public_key(b"\x01" * 32)
        signature = variorum.ed25519_sign(b"\x01" * 32, b"m")
        self.assertFalse(variorum.ed25519_verify(public[:31], b"m", signature))
        self.assertFalse(variorum.ed25519_verify(public, b"m", signature[:63]))

    def test_a_seed_of_the_wrong_length_is_refused(self) -> None:
        with self.assertRaises(ValueError):
            variorum.ed25519_public_key(b"\x00" * 31)


class KeygenTests(unittest.TestCase):
    """`keygen`: a JWK on disk, mode 0600, never printed, never overwritten."""

    def test_it_writes_a_matching_pair_with_private_permissions(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "signing.jwk"
            status, output, errors = run(
                variorum.command_keygen, output=str(path), kid="test/2026-11", public_out=None
            )
            self.assertEqual(0, status, errors)
            self.assertEqual("", errors)
            document = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual("OKP", document["kty"])
            self.assertEqual("Ed25519", document["crv"])
            self.assertEqual("test/2026-11", document["kid"])
            seed = variorum._b64url_decode(document["d"])
            self.assertEqual(variorum.ed25519_public_key(seed), variorum._b64url_decode(document["x"]))
            self.assertEqual(0o600, stat.S_IMODE(os.stat(path).st_mode))
            self.assertIn(document["x"], output)
            self.assertNotIn(document["d"], output)

    def test_two_runs_make_two_keys(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            first, second = Path(directory) / "a.jwk", Path(directory) / "b.jwk"
            run(variorum.command_keygen, output=str(first), kid=None, public_out=None)
            run(variorum.command_keygen, output=str(second), kid=None, public_out=None)
            self.assertNotEqual(
                json.loads(first.read_text(encoding="utf-8"))["d"],
                json.loads(second.read_text(encoding="utf-8"))["d"],
            )

    def test_an_existing_file_is_not_overwritten(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "signing.jwk"
            path.write_text("someone else's key\n", encoding="utf-8")
            status, _output, errors = run(variorum.command_keygen, output=str(path), kid=None, public_out=None)
            self.assertEqual(2, status)
            self.assertIn("refusing to overwrite", errors)
            self.assertEqual("someone else's key\n", path.read_text(encoding="utf-8"))

    def test_the_public_option_writes_the_half_a_verifier_needs(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            private = Path(directory) / "signing.jwk"
            public = Path(directory) / "signing.pub.jwk"
            status, output, errors = run(
                variorum.command_keygen,
                output=str(private),
                kid="test/2026-11",
                public_out=str(public),
            )
            self.assertEqual(0, status, errors)
            self.assertIn(str(public), output)
            document = json.loads(public.read_text(encoding="utf-8"))
            self.assertEqual({"kty", "crv", "x", "kid"}, set(document))
            self.assertEqual("test/2026-11", document["kid"])
            self.assertEqual(json.loads(private.read_text(encoding="utf-8"))["x"], document["x"])
            self.assertEqual(0o644, stat.S_IMODE(os.stat(public).st_mode))
            # A verifier loads it as a key, which is the only property that matters.
            self.assertEqual(
                document["x"],
                variorum._b64url_encode(variorum.load_verification_key(public).public),
            )

    def test_an_existing_public_file_is_not_overwritten_and_nothing_is_written(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            private = Path(directory) / "signing.jwk"
            public = Path(directory) / "signing.pub.jwk"
            public.write_text("someone else's public key\n", encoding="utf-8")
            status, _output, errors = run(
                variorum.command_keygen, output=str(private), kid=None, public_out=str(public)
            )
            self.assertEqual(2, status)
            self.assertIn("nothing was written", errors)
            self.assertEqual("someone else's public key\n", public.read_text(encoding="utf-8"))
            self.assertFalse(private.exists(), "a refused keygen must not leave a private key behind")


class KeyFileTests(unittest.TestCase):
    """The JWK checks: anything that is not one Ed25519 key is refused by name."""

    def test_a_key_that_is_not_okp_is_refused(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "rsa.jwk"
            path.write_text(json.dumps({"kty": "RSA", "n": "x", "e": "AQAB"}), encoding="utf-8")
            with self.assertRaises(ValueError) as raised:
                variorum.load_verification_key(path)
            self.assertIn("Ed25519 JWK", str(raised.exception))

    def test_a_member_of_the_wrong_length_is_refused(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "short.jwk"
            path.write_text(json.dumps({"kty": "OKP", "crv": "Ed25519", "x": "AAAA"}), encoding="utf-8")
            with self.assertRaises(ValueError) as raised:
                variorum.load_verification_key(path)
            self.assertIn("32 bytes", str(raised.exception))

    def test_a_private_key_that_does_not_match_its_public_member_is_refused(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = write_jwk(Path(directory), "mismatch.jwk", RFC8032_VECTORS[0][1])
            document = json.loads(path.read_text(encoding="utf-8"))
            document["x"] = variorum._b64url_encode(variorum.ed25519_public_key(b"\x02" * 32))
            path.write_text(json.dumps(document), encoding="utf-8")
            with self.assertRaises(ValueError) as raised:
                variorum.load_signing_key(path)
            self.assertIn("not the public key", str(raised.exception))

    def test_a_public_only_key_cannot_sign(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = public_of(Path(directory), "public.jwk", RFC8032_VECTORS[0][1])
            with self.assertRaises(ValueError) as raised:
                variorum.load_signing_key(path)
            self.assertIn("'d'", str(raised.exception))

    def test_the_kid_travels_with_the_key(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = write_jwk(Path(directory), "kid.jwk", RFC8032_VECTORS[0][1], kid="cazucito/2026-11")
            self.assertEqual("cazucito/2026-11", variorum.load_verification_key(path).keyid)
            self.assertEqual("cazucito/2026-11", variorum.load_signing_key(path).keyid)


class KeyMemberSentenceTests(unittest.TestCase):
    """A JWK member that is unusable is refused with one sentence naming the file.

    Measured at `d8db60e` (0.22.0) through the CLI: ten shapes across `verify`
    and `sign` — `x` or `d` missing, not text, not base64url, three bytes, and
    a valid `d` beside a malformed `x` — each printed a sentence with no path,
    and `verify` holding a good key and a broken one did not say which had
    failed. `_ed25519_member` now takes the path every caller already holds
    and prefixes each refusal with it (ADR-0042).
    """

    def setUp(self) -> None:
        self._directory = tempfile.TemporaryDirectory()
        self.directory = Path(self._directory.name)

    def tearDown(self) -> None:
        self._directory.cleanup()

    def write(self, name: str, document: dict) -> Path:
        path = self.directory / name
        path.write_text(json.dumps(document), encoding="utf-8")
        return path

    def test_every_public_member_refusal_names_the_file(self) -> None:
        shapes = {
            "missing": ({"kty": "OKP", "crv": "Ed25519"}, "'x' as a base64url string"),
            "not-text": ({"kty": "OKP", "crv": "Ed25519", "x": 42}, "'x' as a base64url string"),
            "not-base64url": ({"kty": "OKP", "crv": "Ed25519", "x": "***"}, "'x' is not base64url"),
            "three-bytes": ({"kty": "OKP", "crv": "Ed25519", "x": "AAAA"}, "32 bytes"),
        }
        for name, (document, fragment) in shapes.items():
            with self.subTest(shape=name):
                path = self.write(f"x-{name}.jwk", document)
                with self.assertRaises(ValueError) as raised:
                    variorum.load_verification_key(path)
                self.assertIn(str(path), str(raised.exception))
                self.assertIn(fragment, str(raised.exception))

    def test_every_private_member_refusal_names_the_file(self) -> None:
        shapes = {
            "missing": ({"kty": "OKP", "crv": "Ed25519"}, "'d' as a base64url string"),
            "not-text": ({"kty": "OKP", "crv": "Ed25519", "d": []}, "'d' as a base64url string"),
            "not-base64url": ({"kty": "OKP", "crv": "Ed25519", "d": "***"}, "'d' is not base64url"),
            "three-bytes": ({"kty": "OKP", "crv": "Ed25519", "d": "AAAA"}, "32 bytes"),
        }
        for name, (document, fragment) in shapes.items():
            with self.subTest(shape=name):
                path = self.write(f"d-{name}.jwk", document)
                with self.assertRaises(ValueError) as raised:
                    variorum.load_signing_key(path)
                self.assertIn(str(path), str(raised.exception))
                self.assertIn(fragment, str(raised.exception))

    def test_a_malformed_public_member_beside_a_private_one_names_the_file(self) -> None:
        # The third call site: `d` decodes, and the check that `x` agrees with
        # it reads a member that may itself be unusable.
        seed = bytes.fromhex(RFC8032_VECTORS[0][1])
        shapes = {"not-text": 42, "three-bytes": "AAAA"}
        for name, value in shapes.items():
            with self.subTest(shape=name):
                document = {
                    "kty": "OKP",
                    "crv": "Ed25519",
                    "d": variorum._b64url_encode(seed),
                    "x": value,
                }
                path = self.write(f"d-valid-x-{name}.jwk", document)
                with self.assertRaises(ValueError) as raised:
                    variorum.load_signing_key(path)
                self.assertIn(str(path), str(raised.exception))

    def signed_record(self) -> Path:
        signed = record_with(extensions={"variorum:conformance": ["core", "attestation"]})
        signed["attestation"] = {
            "algorithm": "ed25519",
            "signature": variorum._b64url_encode(
                variorum.ed25519_sign(
                    bytes.fromhex(RFC8032_VECTORS[0][1]), variorum.canonicalise(signed)
                )
            ),
        }
        path = self.directory / "signed.variorum.json"
        path.write_text(json.dumps(signed, indent=2), encoding="utf-8")
        return path

    def test_verify_names_the_key_that_failed_when_it_holds_several(self) -> None:
        record = self.signed_record()
        good = public_of(self.directory, "good.jwk", RFC8032_VECTORS[0][1])
        broken = self.write("broken.jwk", {"kty": "OKP", "crv": "Ed25519", "x": "AAAA"})
        status, _output, errors = run(
            variorum.command_verify,
            record=str(record),
            artifact=None,
            key=[str(good), str(broken)],
        )
        self.assertEqual(2, status, errors)
        self.assertIn(str(broken), errors)
        self.assertNotIn(str(good), errors)
        self.assertNotIn("Traceback", errors)

    def test_sign_names_the_file_and_writes_nothing(self) -> None:
        record = self.directory / "note.variorum.json"
        record.write_text(json.dumps(record_with(), indent=2), encoding="utf-8")
        before = record.read_bytes()
        broken = self.write("broken-d.jwk", {"kty": "OKP", "crv": "Ed25519", "d": "AAAA"})
        status, _output, errors = run(
            variorum.command_sign,
            record=str(record),
            key=str(broken),
            artifact=None,
            keyid=None,
            output=None,
        )
        self.assertEqual(2, status, errors)
        self.assertIn(str(broken), errors)
        self.assertEqual(before, record.read_bytes())


class SignCommandTests(unittest.TestCase):
    """`sign`: one entry appended, over the bytes the record already has."""

    def setUp(self) -> None:
        self._directory = tempfile.TemporaryDirectory()
        self.directory = Path(self._directory.name)
        self.key = write_jwk(self.directory, "signing.jwk", RFC8032_VECTORS[0][1])
        self.public = public_of(self.directory, "public.jwk", RFC8032_VECTORS[0][1])
        self.record_path = self.directory / "note.variorum.json"
        self.record_path.write_text(json.dumps(record_with(), indent=2), encoding="utf-8")

    def tearDown(self) -> None:
        self._directory.cleanup()

    def sign(self, **overrides) -> tuple[int, str, str]:
        arguments = {
            "record": str(self.record_path),
            "key": str(self.key),
            "artifact": None,
            "keyid": None,
            "output": None,
        }
        arguments.update(overrides)
        return run(variorum.command_sign, **arguments)

    def test_it_writes_one_attestation_that_verifies(self) -> None:
        status, output, errors = self.sign()
        self.assertEqual(0, status, errors)
        self.assertIn("signed with ed25519", output)
        record = json.loads(self.record_path.read_text(encoding="utf-8"))
        self.assertEqual("ed25519", record["attestation"]["algorithm"])
        self.assertEqual(len(record["attestation"]["signature"]), 86)
        self.assertEqual(
            variorum._b64url_encode(variorum.ed25519_public_key(bytes.fromhex(RFC8032_VECTORS[0][1]))),
            record["attestation"]["keyid"],
        )
        self.assertEqual([], variorum.validate_record(record).errors)
        status, output, errors = run(variorum.command_verify, record=str(self.record_path), artifact=None, key=[str(self.public)])
        self.assertEqual(0, status, errors)
        self.assertIn("1 attestation(s) verified", output)

    def test_the_signature_is_deterministic_and_over_the_jcs_bytes(self) -> None:
        self.sign()
        first = json.loads(self.record_path.read_text(encoding="utf-8"))["attestation"]["signature"]
        self.record_path.write_text(json.dumps(record_with(), indent=2), encoding="utf-8")
        self.sign()
        second = json.loads(self.record_path.read_text(encoding="utf-8"))["attestation"]["signature"]
        self.assertEqual(first, second)
        record = record_with()
        self.assertEqual(
            first,
            variorum._b64url_encode(
                variorum.ed25519_sign(bytes.fromhex(RFC8032_VECTORS[0][1]), variorum.canonicalise(record))
            ),
        )

    def test_a_second_signer_appends_to_the_array(self) -> None:
        self.sign(keyid="first")
        status, _output, errors = self.sign(
            key=str(write_jwk(self.directory, "second.jwk", RFC8032_VECTORS[1][1])), keyid="second"
        )
        self.assertEqual(0, status, errors)
        record = json.loads(self.record_path.read_text(encoding="utf-8"))
        self.assertEqual(["first", "second"], [entry["keyid"] for entry in record["attestation"]])
        keys = [str(self.public), str(public_of(self.directory, "second-public.jwk", RFC8032_VECTORS[1][1]))]
        status, output, errors = run(
            variorum.command_verify, record=str(self.record_path), artifact=None, key=keys
        )
        self.assertEqual(0, status, errors)
        self.assertIn("2 attestation(s) verified", output)

    def test_the_keyid_is_the_records_choice_not_the_keys(self) -> None:
        status, _output, _errors = self.sign(keyid="studio/2026-11")
        self.assertEqual(0, status)
        record = json.loads(self.record_path.read_text(encoding="utf-8"))
        self.assertEqual("studio/2026-11", record["attestation"]["keyid"])

    def test_the_output_option_leaves_the_input_alone(self) -> None:
        before = self.record_path.read_text(encoding="utf-8")
        target = self.directory / "signed.variorum.json"
        status, _output, errors = self.sign(output=str(target))
        self.assertEqual(0, status, errors)
        self.assertEqual(before, self.record_path.read_text(encoding="utf-8"))
        self.assertIn("attestation", json.loads(target.read_text(encoding="utf-8")))

    def test_a_record_that_does_not_conform_is_not_signed(self) -> None:
        broken = record_with()
        del broken["scheme"]
        self.record_path.write_text(json.dumps(broken, indent=2), encoding="utf-8")
        before = self.record_path.read_text(encoding="utf-8")
        status, _output, errors = self.sign()
        self.assertEqual(1, status)
        self.assertIn("refusing to sign", errors)
        self.assertEqual(before, self.record_path.read_text(encoding="utf-8"))

    def test_a_number_with_no_canonical_form_is_refused_with_the_member_named(self) -> None:
        # The record may be conformant — a core record with an overflowing
        # number is — but no signature can be computed over bytes that do not
        # exist, so the command refuses and writes nothing (ADR-0040).
        write_with_number_token(self.record_path, record_with(), "1e400")
        before = self.record_path.read_text(encoding="utf-8")
        status, _output, errors = self.sign()
        self.assertEqual(2, status)
        self.assertIn(str(self.record_path), errors)
        self.assertIn("extensions.probe", errors)
        self.assertNotIn("Traceback", errors)
        self.assertEqual(before, self.record_path.read_text(encoding="utf-8"))

    def test_the_artifact_option_checks_the_digest_before_signing(self) -> None:
        artifact = self.directory / "note.txt"
        artifact.write_text("hello\n", encoding="utf-8")
        status, _output, errors = self.sign(artifact=str(artifact))
        self.assertEqual(1, status)
        self.assertIn("[ID-3]", errors)

    def test_a_record_that_declares_the_class_can_be_signed(self) -> None:
        # CON-6 wants the member this command writes, so a record could not
        # declare the class and be signed in either order: declaring it first
        # failed validation, and declaring it after signing broke the
        # signature. The probe closes exactly that gap.
        declared = record_with(extensions={"variorum:conformance": ["core", "attestation"]})
        self.record_path.write_text(json.dumps(declared, indent=2), encoding="utf-8")
        self.assertFalse(variorum.validate_record(declared).ok)
        status, _output, errors = self.sign()
        self.assertEqual(0, status, errors)
        signed = json.loads(self.record_path.read_text(encoding="utf-8"))
        self.assertEqual([], variorum.validate_record(signed).errors)
        status, _output, errors = run(
            variorum.command_verify, record=str(self.record_path), artifact=None, key=[str(self.public)]
        )
        self.assertEqual(0, status, errors)

    def test_the_relaxation_covers_only_the_class_being_added(self) -> None:
        # Declaring 'lineage' with no lineage is not this command's to excuse.
        declared = record_with(extensions={"variorum:conformance": ["core", "lineage", "attestation"]})
        self.record_path.write_text(json.dumps(declared, indent=2), encoding="utf-8")
        before = self.record_path.read_text(encoding="utf-8")
        status, _output, errors = self.sign()
        self.assertEqual(1, status)
        self.assertIn("[CON-6]", errors)
        self.assertIn("refusing to sign", errors)
        self.assertEqual(before, self.record_path.read_text(encoding="utf-8"))

    def test_a_malformed_attestation_member_is_not_repaired_by_the_probe(self) -> None:
        malformed = record_with(attestation="signed by cazucito")
        self.record_path.write_text(json.dumps(malformed, indent=2), encoding="utf-8")
        status, _output, errors = self.sign()
        self.assertEqual(1, status)
        self.assertIn("[ATT-1]", errors)

    def test_a_record_that_is_not_a_json_object_is_refused_naming_core_1(self) -> None:
        # The command validates before it writes, and the placeholder probe
        # deep-copies the record and rewrites the member it is about to add.
        # Over a list or a string the edit raised — five shapes, five
        # tracebacks — where the file breaks `CORE-1` and `validate` says so
        # (ADR-0035). A refusal leaves the bytes untouched.
        for content in ("[]\n", '"hello"\n', "42\n", "null\n", "true\n"):
            with self.subTest(content=content):
                self.record_path.write_text(content, encoding="utf-8")
                before = self.record_path.read_bytes()
                status, _output, errors = self.sign()
                self.assertEqual(1, status, errors)
                self.assertIn("[CORE-1]", errors)
                self.assertIn("refusing to sign", errors)
                self.assertEqual(before, self.record_path.read_bytes())

    def test_a_key_that_cannot_sign_is_a_usage_error(self) -> None:
        status, _output, errors = self.sign(key=str(self.public))
        self.assertEqual(2, status)
        self.assertIn("'d'", errors)


class VerifyCommandTests(unittest.TestCase):
    """`verify`: 0 verified, 1 not verified, 2 nothing to verify."""

    def setUp(self) -> None:
        self._directory = tempfile.TemporaryDirectory()
        self.directory = Path(self._directory.name)
        self.key = write_jwk(self.directory, "signing.jwk", RFC8032_VECTORS[0][1])
        self.public = public_of(self.directory, "public.jwk", RFC8032_VECTORS[0][1])
        self.other_public = public_of(self.directory, "other.jwk", RFC8032_VECTORS[1][1])
        self.record_path = self.directory / "note.variorum.json"
        self.signed = record_with(extensions={"variorum:conformance": ["core", "attestation"]})
        self.signed["attestation"] = {
            "algorithm": "ed25519",
            "signature": variorum._b64url_encode(
                variorum.ed25519_sign(bytes.fromhex(RFC8032_VECTORS[0][1]), variorum.canonicalise(self.signed))
            ),
        }
        self.write(self.signed)

    def tearDown(self) -> None:
        self._directory.cleanup()

    def write(self, record: dict) -> None:
        self.record_path.write_text(json.dumps(record, indent=2), encoding="utf-8")

    def verify(self, **overrides) -> tuple[int, str, str]:
        arguments = {"record": str(self.record_path), "artifact": None, "key": [str(self.public)]}
        arguments.update(overrides)
        return run(variorum.command_verify, **arguments)

    def test_a_signed_record_verifies(self) -> None:
        status, output, errors = self.verify()
        self.assertEqual(0, status, errors)
        self.assertEqual("", errors)
        self.assertIn("verified over the JCS bytes", output)

    def test_the_record_is_not_verified_after_one_member_changes(self) -> None:
        signed = copy.deepcopy(self.signed)
        signed["created"] = "2026-11-22T12:00:01-06:00"
        self.write(signed)
        status, _output, errors = self.verify()
        self.assertEqual(1, status)
        self.assertIn("[ATT-8]", errors)

    def test_a_number_with_no_canonical_form_fails_without_a_traceback(self) -> None:
        # Before ADR-0040 the serialiser's ValueError escaped as a stack trace:
        # `validate` called the record conformant and `verify` could not report
        # a verdict over bytes that do not exist.
        write_with_number_token(self.record_path, self.signed, "1e400")
        status, output, errors = self.verify()
        self.assertEqual(1, status)
        self.assertIn("[ATT-6]", errors)
        self.assertIn("extensions.probe", errors)
        self.assertNotIn("verified over the JCS bytes", output)
        self.assertNotIn("Traceback", errors)

    def test_verify_attestation_answers_rather_than_raising(self) -> None:
        record = copy.deepcopy(self.signed)
        record["extensions"] = {"probe": float("inf")}
        report = variorum.verify_attestation(record, [])
        self.assertEqual(["ATT-6"], [issue.rule for issue in report.errors])

    def test_another_key_does_not_verify_it(self) -> None:
        status, _output, errors = self.verify(key=[str(self.other_public)])
        self.assertEqual(1, status)
        self.assertIn("does not verify", errors)

    def test_a_key_of_small_order_verifies_nothing(self) -> None:
        # The record an attacker would write: the identity point as the
        # commitment and a zero scalar, checked against a key that is the
        # identity. Before ATT-15 the command answered "verified", exit 0.
        identity = variorum.ED25519_IDENTITY
        record = copy.deepcopy(self.signed)
        record["attestation"] = {
            "algorithm": "ed25519",
            "signature": variorum._b64url_encode(identity + bytes(32)),
        }
        self.write(record)
        degenerate = self.directory / "identity.jwk"
        degenerate.write_text(
            json.dumps({"kty": "OKP", "crv": "Ed25519", "x": variorum._b64url_encode(identity)}),
            encoding="utf-8",
        )
        status, output, errors = self.verify(key=[str(degenerate)])
        self.assertEqual(1, status)
        self.assertNotIn("verified over the JCS bytes", output)
        self.assertIn("[ATT-8]", errors)

    def test_a_record_without_an_attestation_says_so_and_exits_two(self) -> None:
        self.write(record_with())
        status, _output, errors = self.verify()
        self.assertEqual(2, status)
        self.assertIn("no attestation to verify", errors)
        self.assertNotIn("[ATT-1]", errors)

    def test_verification_without_a_key_says_so_and_exits_two(self) -> None:
        status, _output, errors = self.verify(key=None)
        self.assertEqual(2, status)
        self.assertIn("--key", errors)

    def test_an_unreadable_key_exits_two(self) -> None:
        broken = self.directory / "broken.jwk"
        broken.write_text("{not json", encoding="utf-8")
        status, _output, errors = self.verify(key=[str(broken)])
        self.assertEqual(2, status)
        self.assertIn("not valid JSON", errors)

    def test_a_key_path_that_is_not_a_file_exits_two(self) -> None:
        status, _output, errors = self.verify(key=[str(self.directory / "absent.jwk")])
        self.assertEqual(2, status)
        self.assertIn("not a file", errors)

    def test_an_invalid_attestation_member_is_one_not_two(self) -> None:
        # `"attestation": null` is a claim ATT-1 rejects, not the absence that
        # means "nothing to verify": the two answers must not be confused.
        record = copy.deepcopy(self.signed)
        record["attestation"] = None
        self.write(record)
        status, _output, errors = self.verify()
        self.assertEqual(1, status)
        self.assertIn("[ATT-1]", errors)
        self.assertNotIn("no attestation to verify", errors)

    def test_an_algorithm_this_tool_does_not_perform_fails_rather_than_passes(self) -> None:
        record = copy.deepcopy(self.signed)
        record["attestation"]["algorithm"] = "ecdsa-p256-sha256"
        self.write(record)
        status, _output, errors = self.verify()
        self.assertEqual(1, status)
        self.assertIn("[ATT-8]", errors)
        self.assertIn("ecdsa-p256-sha256", errors)

    def test_a_signature_of_the_wrong_length_fails(self) -> None:
        record = copy.deepcopy(self.signed)
        record["attestation"]["signature"] = variorum._b64url_encode(b"\x00" * 32)
        self.write(record)
        status, _output, errors = self.verify()
        self.assertEqual(1, status)
        self.assertIn("64-byte Ed25519 signature", errors)

    def test_a_keyid_no_supplied_key_carries_fails(self) -> None:
        record = copy.deepcopy(self.signed)
        record["attestation"]["keyid"] = "someone-else"
        self.write(record)
        labelled = public_of(self.directory, "labelled.jwk", RFC8032_VECTORS[0][1], kid="another-kid")
        status, _output, errors = self.verify(key=[str(labelled)])
        self.assertEqual(1, status)
        self.assertIn("was not supplied", errors)

    def test_a_key_without_an_identifier_is_tried_for_a_named_signature(self) -> None:
        # A key the caller hands over bare is that caller's claim about which
        # key matters; an identifier on either side only filters among labelled
        # keys, which is what makes a keyring of several keys usable.
        record = copy.deepcopy(self.signed)
        record["attestation"]["keyid"] = "someone-else"
        self.write(record)
        status, _output, errors = self.verify()
        self.assertEqual(0, status, errors)

    def test_a_labelled_key_of_another_kid_is_skipped(self) -> None:
        record = copy.deepcopy(self.signed)
        record["attestation"]["keyid"] = "cazucito/2026-11"
        self.write(record)
        labelled = public_of(self.directory, "labelled.jwk", RFC8032_VECTORS[0][1], kid="another-kid")
        status, _output, errors = self.verify(key=[str(labelled)])
        self.assertEqual(1, status)
        self.assertIn("was not supplied", errors)
        status, _output, errors = self.verify(key=[str(labelled), str(self.public)])
        self.assertEqual(0, status, errors)

    def test_every_attestation_must_verify(self) -> None:
        record = copy.deepcopy(self.signed)
        record["attestation"] = [
            record["attestation"],
            {"algorithm": "ed25519", "signature": variorum._b64url_encode(b"\x00" * 64)},
        ]
        self.write(record)
        status, _output, errors = self.verify()
        self.assertEqual(1, status)
        self.assertIn("attestation[1]", errors)

    def test_the_artifact_option_recomputes_the_digest(self) -> None:
        artifact = self.directory / "note.txt"
        artifact.write_text("hello\n", encoding="utf-8")
        status, _output, errors = self.verify(artifact=str(artifact))
        self.assertEqual(1, status)
        self.assertIn("[ID-3]", errors)

    def test_a_record_that_does_not_conform_is_not_verified(self) -> None:
        record = copy.deepcopy(self.signed)
        del record["scheme"]
        self.write(record)
        status, _output, errors = self.verify()
        self.assertEqual(1, status)
        self.assertIn("[SCH-1]", errors)


if __name__ == "__main__":
    unittest.main()
