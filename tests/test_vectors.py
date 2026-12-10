#!/usr/bin/env python3
"""Tests for the conformance vector suite itself.

These are stricter than `variorum conform`: they require the reference tool to
cite *every* rule a reject vector lists, and they check that each fixture's
digest still matches the bytes on disk. A suite that drifts from the reference
implementation must fail here before it fails an implementer.
"""

from __future__ import annotations

import contextlib
import copy
import io
import json
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import variorum  # noqa: E402

VECTORS = ROOT / "spec" / "vectors"

#: A rule paragraph's identifier, at the start of a block: `**ID-7.** …`.
RULE_DEFINITION = re.compile(r"^\*\*([A-Z][A-Z0-9]*-\d+)\.\*\*", re.MULTILINE)


def defined_rule_ids() -> set[str]:
    """Every rule the specification defines, the CON rules included.

    `variorum.spec_rule_ids` filters to the record families, because the coverage
    contract counts the rules a *record* can violate. `CON-11` is about any rule
    an implementation cites, and the conformance rules are defined ones, so this
    scanner takes every rule paragraph in `spec/` and its extensions.
    """
    spec = ROOT / "spec"
    documents = sorted(spec.glob("*.md")) + sorted((spec / "90-extensions").glob("*.md"))
    return {match.group(1) for path in documents for match in RULE_DEFINITION.finditer(path.read_text(encoding="utf-8"))}


def run_cli(*arguments: str) -> int:
    """Call the CLI in-process so the test does not depend on a shell."""
    return variorum.main(list(arguments))


class SuiteIntegrityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.vectors, cls.suite_errors = variorum.load_vectors(VECTORS)

    def test_suite_has_no_structural_errors(self) -> None:
        self.assertEqual(self.suite_errors, [], "the suite must load cleanly (CON-14..CON-22)")

    def test_suite_is_not_trivially_small(self) -> None:
        self.assertGreaterEqual(len(self.vectors), 90, "the suite should cover the specification, not a sample of it")

    def test_every_group_is_present(self) -> None:
        groups = {vector.group for vector in self.vectors}
        expected = {"core", "identity", "scheme", "lineage", "recipe", "state", "attestation", "conformance", "semver", "c2pa", "swhid", "spdx", "prov", "cyclonedx"}
        self.assertEqual(groups, expected)

    def test_bridge_vectors_name_a_written_bridge(self) -> None:
        """CON-28: a bridge marker must point at a bridge the repository actually defines."""
        bridges = {vector.bridge for vector in self.vectors if vector.bridge}
        self.assertIn("variorum:semver", bridges)
        documents = "\n".join(
            path.read_text(encoding="utf-8") for path in sorted((ROOT / "spec" / "90-extensions").glob("*.md"))
        )
        for bridge in bridges:
            with self.subTest(bridge=bridge):
                self.assertIn(bridge, documents, f"{bridge} has vectors but no bridge document")

    def test_every_vector_passes(self) -> None:
        for vector in self.vectors:
            with self.subTest(vector=vector.name):
                self.assertEqual(variorum.run_vector(vector), [])

    def test_reject_vectors_cite_every_listed_rule(self) -> None:
        """The reference tool must report all listed rules, not merely one of them."""
        for vector in self.vectors:
            if vector.kind != "record" or vector.expect.get("valid") is not False:
                continue
            with self.subTest(vector=vector.name):
                report = variorum.validate_record(vector.record, vector.artifact)
                cited = {issue.rule for issue in report.errors}
                missing = set(vector.expect["rules"]) - cited
                self.assertEqual(missing, set(), f"{vector.name} does not cite {sorted(missing)}")

    def test_accept_vectors_produce_no_errors(self) -> None:
        for vector in self.vectors:
            if vector.kind != "record" or vector.expect.get("valid") is not True:
                continue
            with self.subTest(vector=vector.name):
                report = variorum.validate_record(vector.record, vector.artifact)
                self.assertEqual(report.errors, [])


class FixtureTests(unittest.TestCase):
    def test_every_fixture_matches_its_record(self) -> None:
        """Recompute each declared digest from the real bytes (never trust a stored hash)."""
        checked = 0
        for path in sorted(VECTORS.glob("*.json")):
            if path.name == "exemptions.json":
                continue
            document = json.loads(path.read_text(encoding="utf-8"))
            base = document.get("base", {})
            for entry in document["vectors"]:
                if "artifact" not in entry or entry.get("fixture") is not True:
                    continue
                record = entry.get("record") or {**base, **entry.get("patch", {})}
                fixture = (path.parent / entry["artifact"]).resolve()
                with self.subTest(vector=entry["name"]):
                    self.assertTrue(fixture.is_file(), f"{fixture} is missing")
                    self.assertEqual(variorum.file_digest(fixture), record["artifact"]["digest"])
                    self.assertEqual(fixture.stat().st_size, record["artifact"]["size"])
                    checked += 1
        self.assertGreaterEqual(checked, 1, "at least one vector must check a real fixture")


class CoverageTests(unittest.TestCase):
    def test_every_rule_is_exercised_or_exempted(self) -> None:
        vectors, errors = variorum.load_vectors(VECTORS)
        self.assertEqual(errors, [])
        exemptions, exemption_errors = variorum.load_exemptions(VECTORS / "exemptions.json")
        self.assertEqual(exemption_errors, [])
        _summary, coverage_errors = variorum.coverage_report(vectors, ROOT / "spec", exemptions)
        self.assertEqual(coverage_errors, [])

    def test_the_coverage_line_accounts_for_every_rule(self) -> None:
        """Referenced + exempt + uncovered must partition the defined rules.

        The three counts were once independent answers to three questions, so a
        rule could be both cited by a vector and listed as exempt and the line
        still read `0 uncovered` — 110 + 43 over a denominator of 152. A report
        whose parts can exceed its denominator is hiding an overlap (ADR-0026).
        """
        vectors, _errors = variorum.load_vectors(VECTORS)
        exemptions, _exemption_errors = variorum.load_exemptions(VECTORS / "exemptions.json")
        summary, _coverage_errors = variorum.coverage_report(vectors, ROOT / "spec", exemptions)
        match = re.search(r"(\d+)/(\d+) rules referenced, (\d+) exempt, (\d+) uncovered", summary[0])
        if match is None:
            self.fail(f"the coverage line does not state its three counts: {summary[0]}")
        covered, defined, exempt, uncovered = (int(n) for n in match.groups())
        self.assertEqual(defined, len(variorum.spec_rule_ids(ROOT / "spec")))
        self.assertEqual(covered + exempt + uncovered, defined, "the three counts must partition the rules")

    def test_an_exemption_a_vector_decides_fails_under_con_25(self) -> None:
        """A rule a vector cites is decided by that record, so the reason is false.

        This is how `ID-6`'s stale exemption was found: ADR-0025 gave the rule
        its first vector (`identity/artifact-name-is-informational`) and left
        the exemption standing, which made the coverage line add up to 153 for
        152 rules without any single count being wrong.
        """
        vectors, _errors = variorum.load_vectors(VECTORS)
        exemptions, _exemption_errors = variorum.load_exemptions(VECTORS / "exemptions.json")
        cited = sorted({rule for vector in vectors for rule in vector.rules if variorum.RULE_PATTERN.fullmatch(rule)})
        self.assertTrue(cited, "the suite cites no rule at all")
        contradicted = cited[0]
        self.assertNotIn(contradicted, exemptions)
        synthetic = dict(exemptions)
        synthetic[contradicted] = "A reason long enough to pass the shape check, and false."
        summary, errors = variorum.coverage_report(vectors, ROOT / "spec", synthetic)
        self.assertEqual([issue.rule for issue in errors], ["CON-25"])
        self.assertIn(contradicted, errors[0].message)
        expected_exempt = len({rule for rule in synthetic if rule not in cited})
        self.assertIn(f"{expected_exempt} exempt", summary[0], "a contradicted entry is not an exemption")

    def test_exemptions_state_a_reason(self) -> None:
        document = json.loads((VECTORS / "exemptions.json").read_text(encoding="utf-8"))
        for rule, reason in document["rules"].items():
            with self.subTest(rule=rule):
                self.assertIsInstance(reason, str)
                self.assertGreaterEqual(len(reason.split()), 8, "an exemption reason must explain itself (CON-25)")

    def test_every_exemption_names_a_ground(self) -> None:
        """Every reason opens with one of CON-25's six grounds (ADR-0027).

        `load_exemptions` already fails a reason without one; this test reads
        the file directly so the property is stated where a contributor editing
        the list will look for it, and so the loader's check cannot be the only
        copy of the rule.
        """
        document = json.loads((VECTORS / "exemptions.json").read_text(encoding="utf-8"))
        self.assertTrue(document["rules"], "the exemption list is empty; the check would be vacuous")
        for rule, reason in document["rules"].items():
            with self.subTest(rule=rule):
                match = variorum.EXEMPTION_REASON_PATTERN.match(reason)
                if match is None:
                    self.fail(f"{rule}: the reason does not open with a ground and an em dash")
                self.assertIn(match.group("ground"), variorum.EXEMPTION_GROUNDS)

    def test_every_ground_is_used_at_least_once(self) -> None:
        """A ground in CON-25's table that no reason uses is a word the audit does not need."""
        document = json.loads((VECTORS / "exemptions.json").read_text(encoding="utf-8"))
        grounds = set()
        for rule, reason in document["rules"].items():
            match = variorum.EXEMPTION_REASON_PATTERN.match(reason)
            if match is None:
                self.fail(f"{rule}: the reason does not open with a ground and an em dash")
            grounds.add(match.group("ground"))
        self.assertEqual(
            sorted(variorum.EXEMPTION_GROUNDS),
            sorted(grounds),
            "a ground the table defines is used by no reason, or a reason names one the table lacks",
        )

    def test_referenced_rules_exist_in_the_specification(self) -> None:
        vectors, _errors = variorum.load_vectors(VECTORS)
        defined = defined_rule_ids()
        referenced = {rule for vector in vectors for rule in vector.rules}
        self.assertEqual(sorted(referenced - defined), [], "a vector cites a rule the spec does not define")


class RuleDefinitionTests(unittest.TestCase):
    """CON-24 counts rule paragraphs, and one identifier names one rule (ADR-0031).

    Until ADR-0031 the coverage scanner matched every mention of a rule-shaped
    token in `spec/`, so a citation typo would have entered the denominator and
    two paragraphs defining one identifier would have collapsed into a single
    element of a set. Nothing was wrong at `HEAD` — 186 mentions, 186
    definitions — which is exactly why the difference could not be seen.
    """

    @classmethod
    def setUpClass(cls) -> None:
        cls.definitions = variorum.rule_definitions(ROOT / "spec")

    def test_every_rule_identifier_is_defined_once(self) -> None:
        duplicates = {rule: places for rule, places in self.definitions.items() if len(places) > 1}
        self.assertEqual({}, duplicates, "a rule identifier is defined more than once")
        self.assertGreaterEqual(len(self.definitions), 180, "the definition scanner stopped finding rule paragraphs")

    def test_every_rule_mention_in_the_specification_resolves(self) -> None:
        """A rule-shaped citation with no rule paragraph behind it is a typo, not a rule."""
        documents = sorted((ROOT / "spec").glob("*.md")) + sorted((ROOT / "spec" / "90-extensions").glob("*.md"))
        undefined = []
        for path in documents:
            for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                for match in variorum.ANY_RULE_PATTERN.finditer(line):
                    if match.group(0) not in self.definitions:
                        undefined.append(f"{path.name}:{line_number} {match.group(0)}")
        self.assertEqual([], undefined, "the specification cites a rule it does not define")

    def test_the_two_declaration_rules_are_defined_and_counted(self) -> None:
        counted = variorum.spec_rule_ids(ROOT / "spec")
        self.assertEqual(
            set(variorum.RECORD_RULES_IN_CONFORMANCE) - counted,
            set(),
            "a rule of §7.2 that constrains a record is missing from the coverage set",
        )
        for rule in variorum.RECORD_RULES_IN_CONFORMANCE:
            self.assertIn(
                "07-conformance.md",
                self.definitions.get(rule, []),
                f"{rule} is not a rule paragraph of the conformance section",
            )
        self.assertEqual(
            sorted(rule for rule in counted if rule.startswith("CON-")),
            sorted(variorum.RECORD_RULES_IN_CONFORMANCE),
            "the coverage set counts a CON rule the constant does not name, or misses one it names",
        )

    def test_a_duplicate_definition_fails_under_con_24(self) -> None:
        """The tool, not only this test, notices an identifier defined twice."""
        with tempfile.TemporaryDirectory() as directory:
            spec = Path(directory)
            (spec / "00-overview.md").write_text(
                "**CORE-1.** The record MUST be an object.\n\n**CORE-1.** The same rule again.\n",
                encoding="utf-8",
            )
            _summary, issues = variorum.coverage_report([], spec, {})
        messages = [issue.message for issue in issues if issue.rule == "CON-24"]
        self.assertTrue(
            any("defined more than once" in message and "CORE-1" in message for message in messages),
            f"a duplicate definition was not reported: {messages}",
        )


class ReferenceImplementationTests(unittest.TestCase):
    """`CON-11` and `CON-12` bind an implementation, so no vector can decide them.

    `CON-11` forbids rejecting a record for a reason the specification never
    states: a verdict cited to an identifier nobody defined cannot be compared
    with another implementation's, and the reference tool once reported `ATT-0`
    exactly that way while no input could make `verify` succeed (MEMORY,
    2026-12-01). `CON-12` forbids altering the record in flight: normalising a
    version string while validating it makes the verdict depend on a record the
    caller no longer has.

    Both are measured over the widest input this repository owns — every record
    vector, with its fixture when it has one, and every shipped example.
    """

    @classmethod
    def setUpClass(cls) -> None:
        vectors, errors = variorum.load_vectors(VECTORS)
        if errors:
            raise AssertionError(f"the suite is malformed: {[error.message for error in errors]}")
        cls.vectors = [vector for vector in vectors if vector.kind == "record"]
        cls.example_paths = sorted((ROOT / "examples").glob("*/*.variorum.json"))
        cls.examples = [json.loads(path.read_text(encoding="utf-8")) for path in cls.example_paths]

    def test_every_reported_rule_is_defined_in_the_specification(self) -> None:
        """`CON-11`: a verdict's citation must name a rule a reader can open."""
        defined = defined_rule_ids()
        self.assertGreaterEqual(len(defined), 180, "the rule scanner stopped finding rule paragraphs")
        cited: set[str] = set()
        for vector in self.vectors:
            report = variorum.validate_record(vector.record, vector.artifact)
            cited.update(issue.rule for issue in report.errors + report.warnings)
        for record in self.examples:
            report = variorum.validate_record(record)
            cited.update(issue.rule for issue in report.errors + report.warnings)
        self.assertGreaterEqual(len(cited), 40, "the suite exercises too few rules for this check to mean anything")
        self.assertEqual(
            sorted(cited - defined),
            [],
            "the reference tool cites a rule the specification does not define (CON-11)",
        )

    def test_validation_does_not_alter_the_record(self) -> None:
        """`CON-12`: the validator judges a record; it does not produce a new one."""
        altered: list[str] = []
        for vector in self.vectors:
            record = copy.deepcopy(vector.record)
            variorum.validate_record(record, vector.artifact)
            if record != vector.record:
                altered.append(vector.name)
        for path, record in zip(self.example_paths, self.examples):
            subject = copy.deepcopy(record)
            variorum.validate_record(subject)
            if subject != record:
                altered.append(str(path.relative_to(ROOT)))
        self.assertEqual([], altered, "validate_record altered the record it judged (CON-12)")


class ProfileTests(unittest.TestCase):
    """CON-29: a report accounts for every vector, and the profile is its proof."""

    CLASS_LINE = re.compile(r"^profile    (\w+)\s+(\d+) vectors \((\d+) without a bridge claim, (\d+) bridge-only\)$")
    BRIDGE_LINE = re.compile(
        r"^bridge     (\S+)\s+(\d+) vectors \((.+)\) — only with the bridge claimed \(CON-9\)$"
    )

    @classmethod
    def setUpClass(cls) -> None:
        cls.vectors, _errors = variorum.load_vectors(VECTORS)
        cls.lines = variorum.conformance_profile(cls.vectors)

    def class_lines(self) -> dict[str, tuple[int, int, int]]:
        parsed: dict[str, tuple[int, int, int]] = {}
        for line in self.lines:
            match = self.CLASS_LINE.match(line)
            if match:
                parsed[match.group(1)] = (int(match.group(2)), int(match.group(3)), int(match.group(4)))
        return parsed

    def test_every_vector_appears_in_exactly_one_class_line(self) -> None:
        parsed = self.class_lines()
        self.assertEqual(list(parsed), list(variorum.CONFORMANCE_CLASS_ORDER), "the profile is fixed-order")
        self.assertEqual(sum(total for total, _free, _bridged in parsed.values()), len(self.vectors))

    def test_the_class_split_matches_the_vectors(self) -> None:
        for class_name, (total, without_bridge, bridge_only) in self.class_lines().items():
            with self.subTest(class_name=class_name):
                in_class = [vector for vector in self.vectors if vector.class_name == class_name]
                self.assertEqual(total, len(in_class))
                self.assertEqual(bridge_only, sum(1 for vector in in_class if vector.bridge))
                self.assertEqual(without_bridge + bridge_only, total)

    def test_every_bridge_has_one_line_with_its_count(self) -> None:
        named: dict[str, int] = {}
        for line in self.lines:
            match = self.BRIDGE_LINE.match(line)
            if match:
                named[match.group(1)] = int(match.group(2))
        expected: dict[str, int] = {}
        for vector in self.vectors:
            if vector.bridge:
                expected[vector.bridge] = expected.get(vector.bridge, 0) + 1
        self.assertEqual(named, expected)

    def test_the_smallest_claim_adds_up(self) -> None:
        closing = [line for line in self.lines if line.startswith("profile    core and no bridge claim:")]
        self.assertEqual(len(closing), 1, "the profile ends with one reconciling line")
        run, total, skipped, bridge_only, other_classes = (int(value) for value in re.findall(r"\d+", closing[0]))
        self.assertEqual(total, len(self.vectors))
        self.assertEqual(run + skipped, total)
        self.assertEqual(bridge_only + other_classes, skipped)

    def test_verbose_prints_the_profile(self) -> None:
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            status = variorum.main(["conform", "--verbose"])
        self.assertEqual(status, 0)
        self.assertIn("profile    core and no bridge claim:", output.getvalue())
        self.assertIn("bridge     variorum:semver", output.getvalue())

    def test_the_default_report_does_not_print_the_profile(self) -> None:
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            status = variorum.main(["conform"])
        self.assertEqual(status, 0)
        self.assertNotIn("profile    ", output.getvalue())


class CommandTests(unittest.TestCase):
    def test_conform_passes(self) -> None:
        self.assertEqual(run_cli("conform"), 0)

    def test_conform_with_coverage_passes(self) -> None:
        self.assertEqual(run_cli("conform", "--coverage"), 0)

    def test_stale_fixture_is_a_suite_error(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            copy = Path(directory) / "vectors"
            shutil.copytree(VECTORS, copy)
            fixture = copy / "fixtures" / "hello.txt"
            fixture.write_bytes(fixture.read_bytes() + b"drift\n")
            self.assertEqual(run_cli("conform", "--vectors", str(copy)), 2)

    def test_a_failing_vector_returns_one(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            copy = Path(directory) / "vectors"
            shutil.copytree(VECTORS, copy)
            document = json.loads((copy / "core.json").read_text(encoding="utf-8"))
            for entry in document["vectors"]:
                if entry["name"] == "core/version-is-major-minor":
                    entry["expect"] = {"valid": True}
                    break
            (copy / "core.json").write_text(json.dumps(document), encoding="utf-8")
            self.assertEqual(run_cli("conform", "--vectors", str(copy)), 1)

    def test_an_empty_suite_is_a_suite_error(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            self.assertEqual(run_cli("conform", "--vectors", directory), 2)

    def test_a_jcs_vector_whose_record_has_no_canonical_form_is_a_suite_error(self) -> None:
        # A jcs vector pins the bytes ATT-6 signs; a record with no canonical
        # form has none to compare, so the suite is malformed (CON-21) rather
        # than failing, and the runner answers instead of ending in a traceback
        # (ADR-0040).
        with tempfile.TemporaryDirectory() as directory:
            record = {
                "variorum": "0.1",
                "id": "urn:variorum:sha256:" + "a" * 64,
                "artifact": {"digest": "sha256:" + "a" * 64, "size": 10, "mediaType": "text/plain"},
                "scheme": {"name": "semver", "version": "1.0.0"},
                "created": "2026-12-09T00:00:00Z",
                "extensions": {"probe": "__number__"},
            }
            text = json.dumps(
                {
                    "suite": "variorum-vectors/1",
                    "group": "probe",
                    "vectors": [
                        {
                            "name": "probe/jcs-overflow",
                            "class": "core",
                            "kind": "jcs",
                            "record": record,
                            "expect": {"jcs": "{}"},
                        }
                    ],
                }
            ).replace('"__number__"', "1e400")
            (Path(directory) / "probe.json").write_text(text, encoding="utf-8")
            errors = io.StringIO()
            with contextlib.redirect_stderr(errors):
                status = run_cli("conform", "--vectors", directory)
            self.assertEqual(2, status)
            self.assertIn("[CON-21]", errors.getvalue())
            self.assertIn("no canonical form", errors.getvalue())


if __name__ == "__main__":
    unittest.main()
