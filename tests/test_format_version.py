#!/usr/bin/env python3
"""CON-31: an implementation does not certify a format version it does not read.

Before ADR-0044 the tool repeated the version a record named and applied its
own: `validate` printed `OK — record conforms to Variorum 9.9` for a format
this repository has never defined, `sign` signed such a record, `verify`
certified the signature and `check-spdx` performed its comparison. Measured at
`e0117b9` through the CLI over records built from the shipped example
`examples/du-vortoj-mark/df678b70810c.variorum.json`, with `variorum` set to
`0.2`, `9.9` and `1.0`; `show` never printed the member at all.

The repair is two answers to one question. `show` renders the version the
record claims, first, because it names the rules every following line is read
under. Every command that judges a record answers that it cannot when the
version is not one this implementation reads, and writes nothing (CON-31).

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
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import variorum  # noqa: E402

EXAMPLE = ROOT / "examples" / "du-vortoj-mark" / "df678b70810c.variorum.json"

# RFC 8032 §7.1 TEST 1: a seed with its public key, so a signed record in these
# tests covers the same bytes the tool's own `sign` would cover.
SEED = bytes.fromhex("9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60")


def example_record() -> dict:
    return json.loads(EXAMPLE.read_text(encoding="utf-8"))


def run(command, **arguments) -> tuple[int, str, str]:
    """Run one command with a Namespace, capturing what it prints."""
    output, error = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(output), contextlib.redirect_stderr(error):
        status = command(argparse.Namespace(**arguments))
    return status, output.getvalue(), error.getvalue()


def write_key(directory: Path, name: str, *, private: bool) -> Path:
    """A JWK for the RFC 8032 TEST 1 seed — the private half, or only the public one."""
    public = variorum.ed25519_public_key(SEED)
    document = {"kty": "OKP", "crv": "Ed25519", "x": variorum._b64url_encode(public)}
    if private:
        document["d"] = variorum._b64url_encode(SEED)
    path = directory / name
    path.write_text(json.dumps(document), encoding="utf-8")
    return path


def signed_record(record: dict) -> dict:
    """The record with one ed25519 signature over its own JCS bytes (ATT-6)."""
    record = copy.deepcopy(record)
    signature = variorum.ed25519_sign(SEED, variorum.canonicalise(record))
    record["attestation"] = {
        "algorithm": "ed25519",
        "signature": variorum._b64url_encode(signature),
        "keyid": "probe-2026",
    }
    return record


class UnsupportedFormatTests(unittest.TestCase):
    """The one question, at the function that answers it (CON-31)."""

    def test_the_implementation_reads_the_format_it_ships(self) -> None:
        self.assertEqual((variorum.SPEC_VERSION,), variorum.IMPLEMENTED_FORMATS)

    def test_the_format_it_reads_is_not_a_refusal(self) -> None:
        self.assertIsNone(variorum.unsupported_format({"variorum": variorum.SPEC_VERSION}))

    def test_another_format_version_is_named(self) -> None:
        for version in ("0.2", "1.0", "9.9", "10.12"):
            with self.subTest(version=version):
                self.assertEqual(version, variorum.unsupported_format({"variorum": version}))

    def test_a_member_CORE_2_decides_names_no_version(self) -> None:
        """An absent, malformed or non-string member is CORE-2's finding, not a version."""
        for record in (
            {},
            {"variorum": None},
            {"variorum": 7},
            {"variorum": ""},
            {"variorum": "0.1.0"},
            {"variorum": "1"},
            {"variorum": "v1.0"},
            {"variorum": ["0.1"]},
        ):
            with self.subTest(record=record):
                self.assertIsNone(variorum.unsupported_format(record))
        self.assertIsNone(variorum.unsupported_format([]), "a record that is not an object")

    def test_the_sentence_names_both_versions_and_the_file(self) -> None:
        sentence = variorum.unsupported_format_sentence(Path("note.json"), "9.9")
        self.assertIn("note.json", sentence)
        self.assertIn("format version 9.9", sentence)
        self.assertIn("reads 0.1", sentence)


class FormatVersionCommandTests(unittest.TestCase):
    """Every command that judges a record refuses one written against another format."""

    def setUp(self) -> None:
        self._directory = tempfile.TemporaryDirectory()
        self.directory = Path(self._directory.name)
        self.private = write_key(self.directory, "signing.jwk", private=True)
        self.public = write_key(self.directory, "public.jwk", private=False)

    def tearDown(self) -> None:
        self._directory.cleanup()

    def write(self, name: str, record: object) -> Path:
        path = self.directory / name
        path.write_text(json.dumps(record, indent=2), encoding="utf-8")
        return path

    def another_format(self, version: str = "9.9") -> dict:
        record = example_record()
        record["variorum"] = version
        return record

    # validate ----------------------------------------------------------- #

    def test_validate_refuses_another_format_version(self) -> None:
        for version in ("0.2", "9.9"):
            with self.subTest(version=version):
                path = self.write(f"v-{version}.json", self.another_format(version))
                status, output, errors = run(variorum.command_validate, record=str(path), artifact=None)
                self.assertEqual(2, status)
                self.assertIn(f"written against format version {version}", errors)
                self.assertIn("this implementation reads 0.1", errors)
                self.assertNotIn("conforms", output)

    def test_validate_still_judges_the_format_it_reads(self) -> None:
        path = self.write("own.json", example_record())
        status, output, errors = run(variorum.command_validate, record=str(path), artifact=None)
        self.assertEqual(0, status, errors)
        self.assertIn("OK — record conforms to Variorum 0.1 (core)", output)

    def test_validate_leaves_a_malformed_version_to_CORE_2(self) -> None:
        record = self.another_format("0.1.0")
        path = self.write("malformed.json", record)
        status, output, errors = run(variorum.command_validate, record=str(path), artifact=None)
        self.assertEqual(1, status)
        self.assertIn("[CORE-2]", errors)
        self.assertNotIn("written against", errors)
        self.assertNotIn("OK", output)

    # sign and verify ----------------------------------------------------- #

    def test_sign_writes_nothing_for_another_format_version(self) -> None:
        path = self.write("sign.json", self.another_format())
        before = hashlib.sha256(path.read_bytes()).hexdigest()
        out = self.directory / "signed.json"
        status, output, errors = run(
            variorum.command_sign,
            record=str(path),
            key=str(self.private),
            artifact=None,
            keyid=None,
            output=str(out),
        )
        self.assertEqual(2, status)
        self.assertIn("written against format version 9.9", errors)
        self.assertIn("this implementation reads 0.1", errors)
        self.assertEqual("", output)
        self.assertEqual(before, hashlib.sha256(path.read_bytes()).hexdigest(), "the record was altered")
        self.assertFalse(out.exists(), "a half-written record was left behind")

    def test_verify_refuses_another_format_version(self) -> None:
        record = signed_record(self.another_format())
        path = self.write("signed-9.9.json", record)
        status, output, errors = run(
            variorum.command_verify, record=str(path), artifact=None, key=[str(self.public)]
        )
        self.assertEqual(2, status)
        self.assertIn("written against format version 9.9", errors)
        self.assertIn("this implementation reads 0.1", errors)
        self.assertNotIn("verified", output)

    def test_verify_still_judges_the_format_it_reads(self) -> None:
        record = signed_record(example_record())
        path = self.write("signed-0.1.json", record)
        status, output, errors = run(
            variorum.command_verify, record=str(path), artifact=None, key=[str(self.public)]
        )
        self.assertEqual(0, status, errors)
        self.assertIn("1 attestation(s) verified", output)

    # the two bridge checks ------------------------------------------------ #

    def test_check_spdx_refuses_another_format_version(self) -> None:
        path = self.write("spdx.json", self.another_format())
        status, output, errors = run(
            variorum.command_check_spdx,
            record=str(path),
            document=str(ROOT / "spec" / "vectors" / "fixtures" / "hello.spdx.json"),
            artifact=None,
        )
        self.assertEqual(2, status)
        self.assertIn("written against format version 9.9", errors)
        self.assertEqual("", output)

    def test_check_cyclonedx_refuses_another_format_version(self) -> None:
        path = self.write("cdx.json", self.another_format())
        status, output, errors = run(
            variorum.command_check_cyclonedx,
            record=str(path),
            document=str(ROOT / "spec" / "vectors" / "fixtures" / "hello.cdx.json"),
            artifact=None,
        )
        self.assertEqual(2, status)
        self.assertIn("written against format version 9.9", errors)
        self.assertEqual("", output)


class ShowFormatLineTests(unittest.TestCase):
    """`show` names the format version first, because it frames every other line."""

    def setUp(self) -> None:
        self._directory = tempfile.TemporaryDirectory()
        self.directory = Path(self._directory.name)

    def tearDown(self) -> None:
        self._directory.cleanup()

    def show(self, record: object) -> str:
        path = self.directory / "record.json"
        path.write_text(json.dumps(record, indent=2), encoding="utf-8")
        status, output, errors = run(variorum.command_show, record=str(path))
        self.assertEqual(0, status, errors)
        return output

    def test_the_first_line_is_the_format_version_the_record_claims(self) -> None:
        for version in ("0.1", "9.9"):
            with self.subTest(version=version):
                record = example_record()
                record["variorum"] = version
                lines = self.show(record).splitlines()
                self.assertEqual(f"format    {version}", lines[0])

    def test_an_absent_member_prints_the_value_the_record_holds(self) -> None:
        """`show` renders; the CORE-2 finding is `validate`'s (ADR-0044)."""
        record = example_record()
        del record["variorum"]
        self.assertEqual("format    None", self.show(record).splitlines()[0])


class ThisRepositoryWritesThisFormatTests(unittest.TestCase):
    """The suite's accepted records and the examples are records of this format.

    A reject vector may break any rule, `CORE-2` included — two of them break
    `variorum` itself — so the invariant covers the records the suite accepts,
    the `jcs` vector whose bytes a signature must cover and every graph
    vector's records. Without it a vector could carry a record written against
    another version, and the runner — which judges its own suite — would
    report a pass over a format it does not read. A 0.2 suite ships with a 0.2
    tool.
    """

    def test_every_accepted_vector_record_names_the_format_this_repository_defines(self) -> None:
        vectors, errors = variorum.load_vectors(ROOT / "spec" / "vectors")
        self.assertEqual([], errors)
        records: list[tuple[str, dict]] = []
        for vector in vectors:
            if vector.kind == "graph":
                records.extend((vector.name, record) for record in vector.records)
            elif isinstance(vector.record, dict) and (
                vector.kind == "jcs" or vector.expect.get("valid") is True
            ):
                records.append((vector.name, vector.record))
        self.assertGreaterEqual(len(records), 85, "the sweep stopped visiting the suite")
        for name, record in records:
            with self.subTest(vector=name):
                self.assertEqual(variorum.SPEC_VERSION, record.get("variorum"), name)

    def test_every_shipped_example_names_the_format_this_repository_defines(self) -> None:
        examples = sorted((ROOT / "examples").glob("*/*.variorum.json"))
        self.assertGreaterEqual(len(examples), 3)
        for path in examples:
            with self.subTest(example=path.name):
                record = json.loads(path.read_text(encoding="utf-8"))
                self.assertEqual(variorum.SPEC_VERSION, record.get("variorum"), str(path))


if __name__ == "__main__":
    unittest.main()
