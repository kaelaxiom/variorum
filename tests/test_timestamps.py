#!/usr/bin/env python3
"""RFC 3339 timestamps: what `CORE-5`, `CORE-6` and `STA-5` import.

The rule says "an RFC 3339 timestamp", and RFC 3339's ranges live in an ABNF
comment (§5.6) while its calendar lives in a table (§5.7). A regular expression
cannot decide either, so the tests are pinned to the RFC's own examples and to
the values its Restrictions section names — not to the pattern the tool happens
to carry. Three directions matter, and two were wrong before ADR-0038:

- the tool accepted impossible values (`2026-02-30T00:00:00Z`, `24:00`, an
  offset of `+99:00`) because the pattern only counted digits,
- it refused the lower-case `t` and `z` that §5.6's Note permits, which is a
  record the specification accepts and the schema therefore had to accept too
  (`CON-30`), and
- the first implementation of the calendar refused a leap second at the end of
  March or September, because §5.7's "to date: June ... or December" reports
  the history while Appendix D names the four months in which a leap second can
  be inserted — the same over-strict direction, found by reading the appendix a
  second time.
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


def record_with(**overrides) -> dict:
    record = json.loads(json.dumps(BASE_RECORD))
    record.update(overrides)
    return record


class TimestampTests(unittest.TestCase):
    def assert_timestamp(self, value: str) -> None:
        self.assertIsNone(variorum.timestamp_problem(value), f"{value!r} should be a timestamp")

    def assert_not_a_timestamp(self, value: str) -> None:
        self.assertIsNotNone(variorum.timestamp_problem(value), f"{value!r} should not be a timestamp")

    def test_the_rfc_s_own_examples_are_timestamps(self) -> None:
        """RFC 3339 §5.8's five examples, including both spellings of 1990's leap second."""
        for value in (
            "1985-04-12T23:20:50.52Z",
            "1996-12-19T16:39:57-08:00",
            "1990-12-31T23:59:60Z",
            "1990-12-31T15:59:60-08:00",
            "1937-01-01T12:00:27.87+00:20",
        ):
            with self.subTest(value=value):
                self.assert_timestamp(value)

    def test_lower_case_t_and_z_are_the_same_timestamp(self) -> None:
        """§5.6's Note permits both letters; this format does not narrow them."""
        for value in (
            "2026-12-08t12:00:00z",
            "2026-12-08T12:00:00z",
            "2026-12-08t12:00:00Z",
        ):
            with self.subTest(value=value):
                self.assert_timestamp(value)

    def test_a_negative_zero_offset_is_an_offset(self) -> None:
        """§4.3's unknown-local-offset convention is a written offset, not silence."""
        self.assert_timestamp("2026-12-08T12:00:00-00:00")
        self.assert_timestamp("2026-12-08T12:00:00+23:59")
        self.assert_timestamp("2026-12-08T12:00:00+00:00")

    def test_the_year_zero_is_inside_the_rfc_s_range(self) -> None:
        """§1 says the range is 0000AD–9999AD; Python's `datetime` cannot hold year 0."""
        self.assert_timestamp("0000-01-01T00:00:00Z")
        self.assert_timestamp("0000-02-29T00:00:00Z")  # year 0 is divisible by 400
        self.assert_timestamp("9999-12-31T23:59:59.999Z")

    def test_a_day_the_month_does_not_have_is_refused(self) -> None:
        """§5.7's table, including the leap year rule of Appendix C."""
        self.assert_timestamp("2024-02-29T00:00:00Z")
        for value in (
            "2026-02-29T00:00:00Z",  # 2026 is not a leap year
            "2026-02-30T00:00:00Z",
            "2026-04-31T00:00:00Z",
            "2026-06-31T00:00:00Z",
            "2026-09-31T00:00:00Z",
            "2026-11-31T00:00:00Z",
            "1900-02-29T00:00:00Z",  # a centennial year not divisible by 400
        ):
            with self.subTest(value=value):
                self.assert_not_a_timestamp(value)
        self.assertEqual(
            "2026-02-30 is not a day that month has in the Gregorian calendar",
            variorum.timestamp_problem("2026-02-30T00:00:00Z"),
        )

    def test_a_leap_second_is_only_at_the_instant_the_rfc_places_it(self) -> None:
        """§5.7: 23:59:60 UTC at the end of a month Appendix D names, shifted by the offset."""
        for value in (
            "2026-06-30T23:59:60Z",
            "2026-12-31T23:59:60Z",
            "2026-03-31T23:59:60Z",  # Appendix D's second preference: end of March
            "2026-09-30T23:59:60Z",  # ... and end of September
            "2026-04-01T00:59:60+01:00",  # the same instant as 2026-03-31T23:59:60Z
            "1991-01-01T00:59:60+01:00",  # the same instant as 1990-12-31T23:59:60Z
        ):
            with self.subTest(value=value):
                self.assert_timestamp(value)
        for value in (
            "2026-01-15T23:59:60Z",  # not the end of a month
            "2026-06-29T23:59:60Z",  # not the last day
            "2026-06-30T12:00:60Z",  # not 23:59 UTC
            "2026-12-31T23:59:60+01:00",  # that instant is 22:59:60 UTC
            "2026-06-30T23:59:60-08:00",  # that instant is 07:59:60 UTC on 1 July
            "0000-01-01T00:59:60+01:00",  # shifts a day before the year the profile covers
        ):
            with self.subTest(value=value):
                self.assert_not_a_timestamp(value)

    def test_exactly_the_four_months_of_appendix_d_admit_a_leap_second(self) -> None:
        """Measured over the twelve months: a validator that took §5.7's "to date"
        for the range would refuse March and September, which Appendix D permits."""
        last_day = {1: 31, 2: 28, 3: 31, 4: 30, 5: 31, 6: 30, 7: 31, 8: 31, 9: 30, 10: 31, 11: 30, 12: 31}
        accepted = set()
        for month, day in last_day.items():
            value = f"2026-{month:02d}-{day:02d}T23:59:60Z"
            if variorum.timestamp_problem(value) is None:
                accepted.add(month)
        self.assertEqual(variorum.LEAP_SECOND_MONTHS, accepted)
        self.assertEqual({3, 6, 9, 12}, accepted)

    def test_every_range_of_the_grammar_is_refused_at_its_edge(self) -> None:
        """§5.6's commented ranges and §5.7's hour restriction, one field at a time."""
        for value in (
            "2026-00-01T00:00:00Z",
            "2026-13-01T00:00:00Z",
            "2026-12-00T00:00:00Z",
            "2026-12-32T00:00:00Z",
            "2026-12-08T24:00:00Z",
            "2026-12-08T12:60:00Z",
            "2026-12-08T12:00:61Z",
            "2026-12-08T12:00:00+24:00",
            "2026-12-08T12:00:00+12:60",
            "2026-12-08T12:00:00",
            "2026-12-08 12:00:00Z",
            "2026-1-08T12:00:00Z",
            "٢٠٢٦-12-08T12:00:00Z",  # `\d` is [0-9]; RFC 3339 is ASCII
        ):
            with self.subTest(value=value):
                self.assert_not_a_timestamp(value)

    def test_a_non_string_is_not_a_timestamp(self) -> None:
        for value in (None, 7, True, [], {}, "2026-12-08"):
            with self.subTest(value=value):
                self.assertIsNotNone(variorum.timestamp_problem(value))

    def test_created_february_30_is_a_record_that_does_not_conform(self) -> None:
        report = variorum.validate_record(record_with(created="2026-02-30T00:00:00Z"))
        self.assertFalse(report.ok)
        self.assertIn("CORE-5", {issue.rule for issue in report.errors})

    def test_generated_at_is_held_to_the_same_calendar_under_core_6(self) -> None:
        report = variorum.validate_record(
            record_with(recipe={
                "kind": "generative",
                "tool": {"name": "x", "model": "y", "snapshot": "s"},
                "prompt": "p",
                "generatedAt": "2026-02-30T00:00:00Z",
            })
        )
        self.assertFalse(report.ok)
        self.assertIn("CORE-6", {issue.rule for issue in report.errors})

    def test_a_transition_timestamp_is_held_to_the_same_calendar_under_sta_5(self) -> None:
        report = variorum.validate_record(
            record_with(state={
                "current": "candidate",
                "transitions": [{
                    "from": "draft",
                    "to": "candidate",
                    "actor": {"name": "cazucito"},
                    "at": "2026-06-30T12:00:60Z",
                }],
            })
        )
        self.assertFalse(report.ok)
        self.assertIn("STA-5", {issue.rule for issue in report.errors})

    def test_the_cli_names_the_rule_and_the_reason(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "record.json"
            path.write_text(json.dumps(record_with(created="2026-02-30T00:00:00Z")), encoding="utf-8")
            stderr = io.StringIO()
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(stderr):
                status = variorum.command_validate(argparse.Namespace(record=str(path), artifact=None))
        self.assertEqual(1, status)
        self.assertIn("[CORE-5]", stderr.getvalue())
        self.assertIn("2026-02-30 is not a day that month has", stderr.getvalue())

    def test_every_record_the_suite_accepts_carries_a_real_created_timestamp(self) -> None:
        """The corpus is the population, not one crafted value."""
        vectors, errors = variorum.load_vectors(variorum.default_vectors_dir())
        self.assertEqual([], errors)
        checked = 0
        for vector in vectors:
            if not vector.expect.get("valid") or not isinstance(vector.record, dict):
                continue
            created = vector.record.get("created")
            if created is None:
                continue
            checked += 1
            with self.subTest(vector=vector.name):
                self.assertIsNone(variorum.timestamp_problem(created))
        self.assertGreater(checked, 60, "the sweep stopped seeing the accept vectors")
        for path in sorted((ROOT / "examples").glob("*/*.variorum.json")):
            record = json.loads(path.read_text(encoding="utf-8"))
            with self.subTest(example=path.name):
                self.assertIsNone(variorum.timestamp_problem(record["created"]))


if __name__ == "__main__":
    unittest.main()
