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
SCHEMA_ENFORCED = frozenset(
    """
    CORE-1 CORE-2 CORE-5 CORE-6 CORE-9
    ID-1 ID-2 ID-5 ID-7 ID-10 ID-11
    SCH-1 SCH-2 SCH-3 SCH-4 SCH-8
    LIN-1 LIN-2 LIN-3 LIN-4
    REC-1 REC-2 REC-3 REC-4 REC-14 REC-15 REC-24
    STA-1 STA-2 STA-3 STA-4 STA-5 STA-6 STA-12
    ATT-1 ATT-2 ATT-3 ATT-4 ATT-5
    SEM-1 SEM-2 SEM-4
    C2P-1 C2P-2 C2P-3 C2P-4 C2P-5 C2P-6
    SWH-1 SWH-3 SWH-5 SWH-6
    SPDX-1 SPDX-2 SPDX-3 SPDX-4 SPDX-5 SPDX-6
    PROV-1 PROV-2 PROV-3
    CYC-1 CYC-2 CYC-3 CYC-4 CYC-5 CYC-6 CYC-7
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


if __name__ == "__main__":
    unittest.main()
