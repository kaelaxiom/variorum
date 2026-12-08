#!/usr/bin/env python3
"""Tests for the reader every JSON input goes through (CORE-1, CORE-17, ADR-0037).

Python's `json.loads` accepts three documents RFC 8259 and I-JSON do not give
one reading: `NaN`/`Infinity`/`-Infinity`, an unpaired surrogate or a
noncharacter in a string, and an object that repeats a member name. Each one
reached the validator as a conforming record before ADR-0037; the first two
also ended `verify` in a traceback, because the signature's bytes could not be
computed from them.

Run with:

    python3 -m unittest discover -s tests -v
"""

from __future__ import annotations

import argparse
import contextlib
import io
import json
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
    "artifact": {"digest": "sha256:" + "a" * 64, "size": 10, "mediaType": "video/mp4"},
    "scheme": {"name": "semver", "version": "1.4.2"},
    "created": "2026-11-22T12:00:00-06:00",
}


def run(handler, **arguments) -> tuple[int, str, str]:
    """Call a command with captured streams, as the interpreter does at the top level.

    A reader refuses a document with ``SystemExit(message)`` — the interpreter
    prints the message on stderr and exits ``1`` — so the helper does the same
    instead of letting the exception escape the test.
    """
    output, errors = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
        try:
            status = handler(argparse.Namespace(**arguments))
        except SystemExit as refusal:
            print(refusal, file=sys.stderr)
            status = 1 if not isinstance(refusal.code, int) else refusal.code
    return status, output.getvalue(), errors.getvalue()


class JsonDocumentTests(unittest.TestCase):
    """The shapes `json.loads` accepts and a record does not (ADR-0037)."""

    def setUp(self) -> None:
        self._directory = tempfile.TemporaryDirectory()
        self.directory = Path(self._directory.name)
        self.path = self.directory / "record.variorum.json"

    def tearDown(self) -> None:
        self._directory.cleanup()

    def write_text(self, text: str) -> None:
        self.path.write_text(text, encoding="utf-8")

    def validate_text(self, text: str) -> tuple[int, str, str]:
        self.write_text(text)
        return run(variorum.command_validate, record=str(self.path), artifact=None)

    # -- a token the grammar has no production for (CORE-1) ------------------

    def test_a_non_finite_number_is_not_a_json_document(self) -> None:
        for token in ("NaN", "Infinity", "-Infinity"):
            with self.subTest(token=token):
                with self.assertRaises(variorum.JsonDocumentError) as raised:
                    variorum.parse_json_document('{"probe": %s}' % token, self.path)
                self.assertIsNone(raised.exception.rule, "no record rule forbids a token that is not JSON")
                self.assertIn("not valid JSON", str(raised.exception))
                self.assertIn(token, str(raised.exception))
                self.assertIn(str(self.path), str(raised.exception))

    def test_a_record_carrying_one_is_refused_before_validation(self) -> None:
        for token in ("NaN", "Infinity", "-Infinity"):
            with self.subTest(token=token):
                record = dict(BASE_RECORD)
                text = json.dumps(record, indent=2).replace('"variorum": "0.1"', '"variorum": "0.1", "probe": %s' % token, 1)
                status, output, errors = self.validate_text(text)
                self.assertEqual(1, status)
                self.assertIn("not valid JSON", errors)
                self.assertIn(token, errors)
                self.assertNotIn("OK", output)

    # -- an object that repeats a name (CORE-17) -----------------------------

    def test_a_duplicate_member_name_is_refused(self) -> None:
        text = json.dumps(BASE_RECORD, indent=2).replace(
            '"id": "%s"' % BASE_RECORD["id"],
            '"id": "%s", "id": "%s"' % ("urn:variorum:sha256:" + "b" * 64, BASE_RECORD["id"]),
            1,
        )
        status, output, errors = self.validate_text(text)
        self.assertEqual(1, status)
        self.assertIn("[CORE-17]", errors)
        self.assertIn("duplicate member name 'id'", errors)
        self.assertNotIn("OK", output)

    def test_a_duplicate_inside_a_nested_object_is_refused(self) -> None:
        text = json.dumps(BASE_RECORD, indent=2).replace(
            '"size": 10',
            '"size": 10, "size": 11',
            1,
        )
        status, _output, errors = self.validate_text(text)
        self.assertEqual(1, status)
        self.assertIn("duplicate member name 'size'", errors)

    # -- a string I-JSON does not admit (CORE-17) ----------------------------

    def test_an_unpaired_surrogate_is_refused(self) -> None:
        text = json.dumps(BASE_RECORD, indent=2).replace(
            '"variorum": "0.1"',
            '"variorum": "0.1", "probe": "\\ud800"',
            1,
        )
        status, _output, errors = self.validate_text(text)
        self.assertEqual(1, status)
        self.assertIn("[CORE-17]", errors)
        self.assertIn("unpaired surrogate U+D800", errors)

    def test_a_noncharacter_is_refused(self) -> None:
        text = json.dumps(BASE_RECORD, indent=2).replace(
            '"variorum": "0.1"',
            '"variorum": "0.1", "probe": "\\uffff"',
            1,
        )
        status, _output, errors = self.validate_text(text)
        self.assertEqual(1, status)
        self.assertIn("[CORE-17]", errors)
        self.assertIn("noncharacter U+FFFF", errors)

    def test_a_paired_surrogate_is_a_character(self) -> None:
        # Emoji are written as a surrogate pair in JSON and are one code point
        # once parsed: I-JSON forbids the unpaired escape, not the character.
        text = json.dumps(BASE_RECORD, indent=2).replace(
            '"variorum": "0.1"',
            '"variorum": "0.1", "probe": "\\ud83d\\ude00"',
            1,
        )
        status, output, errors = self.validate_text(text)
        self.assertEqual(0, status, errors)
        self.assertIn("OK", output)

    # -- the command that ended in a traceback -------------------------------

    def test_verify_answers_with_a_sentence_and_not_a_traceback(self) -> None:
        record = dict(BASE_RECORD)
        record["attestation"] = {"algorithm": "ed25519", "signature": "A" * 86}
        record["conformance"] = ["core", "attestation"]
        text = json.dumps(record, indent=2).replace(
            '"variorum": "0.1"', '"variorum": "0.1", "probe": "\\ud800"', 1
        )
        self.write_text(text)
        status, _output, errors = run(variorum.command_verify, record=str(self.path), artifact=None, key=[])
        self.assertEqual(1, status)
        self.assertIn("[CORE-17]", errors)
        self.assertNotIn("Traceback", errors)

    # -- the suite and the key file go through the same reader ---------------

    def test_a_vector_file_that_repeats_a_name_is_a_malformed_suite(self) -> None:
        vectors = self.directory / "vectors"
        vectors.mkdir()
        (vectors / "core.json").write_text(
            '{"suite": "variorum-vectors/1", "suite": "variorum-vectors/1", "group": "core", "vectors": []}',
            encoding="utf-8",
        )
        _loaded, issues = variorum.load_vectors(vectors)
        self.assertEqual(["CON-14"], [issue.rule for issue in issues])
        self.assertIn("duplicate member name 'suite'", str(issues[0]))

    def test_a_key_file_that_repeats_a_name_is_a_usage_error(self) -> None:
        key = self.directory / "key.jwk"
        key.write_text(
            '{"kty": "OKP", "kty": "OKP", "crv": "Ed25519", "x": "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"}',
            encoding="utf-8",
        )
        with self.assertRaises(ValueError) as raised:
            variorum.load_jwk(key)
        self.assertIn("duplicate member name 'kty'", str(raised.exception))

    # -- the ordinary document still parses ----------------------------------

    def test_a_conforming_document_is_returned_unchanged(self) -> None:
        document = variorum.parse_json_document(json.dumps(BASE_RECORD), self.path)
        self.assertEqual(BASE_RECORD, document)


if __name__ == "__main__":
    unittest.main()
