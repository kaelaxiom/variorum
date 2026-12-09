#!/usr/bin/env python3
"""The JSON Schema measured against the vector suite (CON-30).

`schema/variorum.schema.json` is published beside the specification as the
machine-readable rendering of the same contract, and until this module existed
no test had ever run it against a record. The first run found two things:

* the schema **rejected a record the specification accepts** — the
  `prov/claim-survives-a-full-projection` vector wrote `recipe.source.ref` as an
  object, a shape no document describes, while the schema's `ref` is a string.
  The vector was the defect and was corrected; the schema's reading is the one
  `spec/04-recipe.md` now states.
* the schema trusted `format: "date-time"` for `CORE-5`, `CORE-6` and `STA-5`.
  In JSON Schema 2020-12 `format` is an annotation: a validator may ignore it
  unless the dialect requires the Format-Assertion vocabulary, and this schema
  does not. The three timestamps now carry a `pattern` as well, and
  `tests/test_schema.py` pins that pattern to the reference tool's.

CON-30 makes one direction a rule: the schema MUST accept every record the
specification accepts, so a schema rejection of a conformant record is a defect
in the schema. The other direction cannot be a rule. A JSON Schema cannot
recompute a digest (`ID-3`), compare two members (`STA-7`), or parse a foreign
grammar (`SEM-3`), so the schema is not a second validator. `SCHEMA_ENFORCED`
declares the rules it does encode, and both halves of that declaration are
checked: every declared rule is exercised by a reject vector (the claim is not
stale) and every reject vector citing it is rejected by the schema (the claim is
true).

The module needs `jsonschema`, which is deliberately not a dependency of the
reference implementation: `tools/` runs on the standard library alone
(AGENTS.md). It skips when the package is absent, so `python3 -m unittest
discover -s tests` still works in a bare checkout; CI runs it in its own job.
"""

from __future__ import annotations

import copy
import json
import sys
import unittest
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import variorum  # noqa: E402

SCHEMA = json.loads((ROOT / "schema" / "variorum.schema.json").read_text(encoding="utf-8"))


def build_validator() -> Any:
    """A Draft 2020-12 validator with `format` asserted, or None when the package is absent.

    `jsonschema` is not a dependency of the reference implementation, so the
    module has to work without it; asserting `format` here means this check is
    stricter than a plain validator, which is the direction CON-30 wants.
    """
    try:
        from jsonschema import Draft202012Validator, FormatChecker
    except ImportError:
        return None
    return Draft202012Validator(SCHEMA, format_checker=FormatChecker())


VALIDATOR = build_validator()

#: Rules whose every reject vector is also rejected by the schema. A rule enters
#: this list only when the schema decides it completely; a rule the schema
#: decides halfway (for example the inside of a tool that may also be an array)
#: stays out, because declaring it would make the obligation below false.
#: `CORE-5` and `STA-5` left it when the suite began to decide the calendar: the
#: pattern rejects month 13 and cannot reject 30 February or a leap second out
#: of position, which need arithmetic (ADR-0038).
SCHEMA_ENFORCED = frozenset(
    """
    CORE-1 CORE-2 CORE-6 CORE-9
    ID-1 ID-2 ID-5 ID-7 ID-10 ID-11
    SCH-1 SCH-2 SCH-3 SCH-4 SCH-8
    LIN-1 LIN-2 LIN-3 LIN-4
    REC-1 REC-2 REC-3 REC-4 REC-9 REC-14 REC-15 REC-24
    STA-1 STA-2 STA-3 STA-4 STA-6 STA-12
    ATT-1 ATT-2 ATT-3 ATT-4 ATT-5
    SEM-1 SEM-2 SEM-4
    C2P-1 C2P-2 C2P-3 C2P-4 C2P-5 C2P-6
    SWH-1 SWH-3 SWH-5 SWH-6
    SPDX-1 SPDX-2 SPDX-3 SPDX-4 SPDX-5 SPDX-6
    PROV-1 PROV-2 PROV-3
    CYC-1 CYC-2 CYC-3 CYC-4 CYC-5 CYC-6 CYC-7
    CON-5 CON-6
    """.split()
)


def record_vectors() -> list[variorum.Vector]:
    vectors, errors = variorum.load_vectors(variorum.default_vectors_dir())
    if errors:  # a malformed suite is CON-14..CON-22's business, not this module's
        raise AssertionError(f"the suite is malformed: {[e.message for e in errors]}")
    return [vector for vector in vectors if vector.kind != "graph"]


@unittest.skipUnless(VALIDATOR is not None, "jsonschema is not installed (see the module docstring)")
class SchemaAgreementTests(unittest.TestCase):
    """CON-30, and the reject side the schema does not decide."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.validator = VALIDATOR
        cls.vectors = record_vectors()

    def errors_for(self, record: Any) -> list[str]:
        found = sorted(self.validator.iter_errors(record), key=lambda error: list(error.absolute_path))
        return [f"{'/'.join(str(part) for part in error.absolute_path) or '<root>'}: {error.message}" for error in found]

    def test_every_accept_vector_validates(self) -> None:
        """CON-30: the schema must not reject what the specification accepts."""
        self.assertTrue(self.vectors, "the suite has no record vectors to check")
        failures = []
        for vector in self.vectors:
            if not vector.expect.get("valid"):
                continue
            errors = self.errors_for(vector.record)
            if errors:
                failures.append(f"{vector.name} [{vector.group}]\n    " + "\n    ".join(errors[:3]))
        self.assertEqual([], failures, "accept vectors the schema rejects:\n" + "\n".join(failures))

    def test_every_shipped_example_validates(self) -> None:
        """The seven records under examples/ are the ones a reader copies first."""
        paths = sorted((ROOT / "examples").glob("*/*.variorum.json"))
        self.assertGreaterEqual(len(paths), 7, "the examples directory lost records")
        failures = []
        for path in paths:
            errors = self.errors_for(json.loads(path.read_text(encoding="utf-8")))
            if errors:
                failures.append(f"{path.relative_to(ROOT)}\n    " + "\n    ".join(errors[:3]))
        self.assertEqual([], failures, "example records the schema rejects:\n" + "\n".join(failures))

    def test_every_declared_rule_is_exercised(self) -> None:
        """A declared rule with no reject vector is a claim nobody measured."""
        cited = {rule for vector in self.vectors if not vector.expect.get("valid") for rule in vector.rules}
        self.assertEqual(set(), SCHEMA_ENFORCED - cited, "declared as enforced, but no reject vector cites it")

    def test_every_declared_rule_is_enforced(self) -> None:
        """A reject vector citing a declared rule must be rejected by the schema too."""
        failures = []
        for vector in self.vectors:
            if vector.expect.get("valid"):
                continue
            declared = sorted(set(vector.rules) & SCHEMA_ENFORCED)
            if not declared:
                continue
            if not self.errors_for(vector.record):
                failures.append(f"{vector.name} cites {', '.join(declared)} and the schema accepts the record")
        self.assertEqual([], failures, "the schema no longer enforces a rule it declares:\n" + "\n".join(failures))

    def test_every_declared_rule_exists_in_the_spec(self) -> None:
        """A typo in the declaration would silently weaken the two tests above."""
        defined = variorum.spec_rule_ids(ROOT / "spec")
        self.assertEqual(set(), SCHEMA_ENFORCED - defined, "declared rules the specification does not define")

    def test_every_rule_the_schema_decides_completely_is_declared(self) -> None:
        """The declaration is the measured set, not the set someone remembered.

        A rule is decided completely when every reject vector citing it is
        rejected by the schema. The two tests above hold that claim to what is
        declared; this one holds the declaration to what is true, because the
        missing direction is silent: `REC-9` was decided by the `prompt` string
        the schema has always typed and was never declared, so the declaration
        understated the schema by one and nothing failed (ADR-0031).
        """
        defined = variorum.spec_rule_ids(ROOT / "spec")
        outcomes: dict[str, list[bool]] = {}
        for vector in self.vectors:
            if vector.expect.get("valid"):
                continue
            rejected = bool(self.errors_for(vector.record))
            for rule in vector.rules:
                if rule in defined:
                    outcomes.setdefault(rule, []).append(rejected)
        complete = {rule for rule, flags in outcomes.items() if all(flags)}
        self.assertEqual(
            sorted(complete - set(SCHEMA_ENFORCED)),
            [],
            "rules the schema decides completely but the declaration omits",
        )


def member_paths(value: Any, prefix: tuple[Any, ...] = ()) -> list[tuple[Any, ...]]:
    """Every path inside a record: members of objects and items of arrays."""
    paths: list[tuple[Any, ...]] = []
    if isinstance(value, dict):
        for key, child in value.items():
            path = prefix + (key,)
            paths.append(path)
            paths.extend(member_paths(child, path))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            path = prefix + (index,)
            paths.append(path)
            paths.extend(member_paths(child, path))
    return paths


def set_member(record: Any, path: tuple[Any, ...], value: Any) -> None:
    node = record
    for part in path[:-1]:
        node = node[part]
    node[path[-1]] = value


#: One value of each JSON type, plus the empty forms a producer writes by mistake.
#: The sweep replaces a member rather than removing it: presence is the key (§4),
#: so an omission is a different record and not a value the member may take.
MUTATION_VALUES = {
    "null": None,
    "true": True,
    "false": False,
    "int": 7,
    "zero": 0,
    "neg": -1,
    "float": 1.5,
    "str": "zz",
    "empty": "",
    "space": " ",
    "arr": [],
    "obj": {},
    "nested": {"k": "v"},
}


@unittest.skipUnless(VALIDATOR is not None, "jsonschema is not installed (see the module docstring)")
class SchemaMutationTests(unittest.TestCase):
    """`CON-30` measured over mutations, not only over the vectors the suite ships.

    An assertion the specification never authorised is invisible to the accept
    vectors, because they use ordinary values: `artifact.name` was typed as a
    non-empty string while `ID-6` states no shape, so a record writing
    `"name": 7` conformed and was rejected by the schema. Every member of every
    accept vector is therefore overwritten with one value of each JSON type, and
    a record the tool accepts must still be accepted by the schema.

    Measured before the correction (ADR-0025): 1,535 such records over 14,885
    mutations, and the twelve accept vectors added with the correction — each
    pinning a freedom the old schema had taken away — rejected outright. After
    it, none. A base the schema rejects would make this test fail for that
    finding's reason and not its own, so the accept-vector test above is left
    to name it.
    """

    @classmethod
    def setUpClass(cls) -> None:
        cls.validator = VALIDATOR
        cls.records = [vector for vector in record_vectors() if vector.expect.get("valid")]

    def test_every_base_is_a_record_both_renderings_accept(self) -> None:
        self.assertGreaterEqual(len(self.records), 60, "the suite lost its accept vectors")
        rejected = [
            f"{vector.name}: " + "; ".join(error.message for error in self.validator.iter_errors(vector.record))
            for vector in self.records
            if list(self.validator.iter_errors(vector.record))
        ]
        self.assertEqual([], rejected, "an accept vector is not a base: the schema rejects it")

    def test_a_record_the_tool_accepts_is_never_rejected_by_the_schema(self) -> None:
        """The direction `CON-30` makes a rule, over every member of every base."""
        findings = []
        for vector in self.records:
            for path in member_paths(vector.record):
                for label, value in MUTATION_VALUES.items():
                    record = copy.deepcopy(vector.record)
                    set_member(record, path, value)
                    if not variorum.validate_record(record).ok:
                        continue
                    if list(self.validator.iter_errors(record)):
                        findings.append(f"{vector.name}: {'.'.join(str(part) for part in path)} = {label}")
        self.assertEqual(
            [],
            findings,
            "records the tool accepts and the schema rejects (CON-30):\n" + "\n".join(findings[:20]),
        )


if __name__ == "__main__":
    unittest.main()
