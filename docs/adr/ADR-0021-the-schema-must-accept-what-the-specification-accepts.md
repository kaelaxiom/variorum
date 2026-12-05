# ADR-0021 — The schema must accept what the specification accepts

**Status:** accepted
**Date:** 2026-11-30

## Context

`schema/variorum.schema.json` is published as the machine-readable rendering of the same contract as the prose, and `README.md` calls it "normative for implementers". Nothing had ever run it against a record. The suite runs `tools/variorum.py`; `tests/test_schema.py` compared vocabularies — every `enum` against the tool's set — and never asked the schema for a verdict.

The first run, over the 226 record vectors, found two defects of opposite sign:

- **The schema rejected a record the specification accepts.** `prov/claim-survives-a-full-projection` wrote `recipe.source.ref` as an object `{uri, commit}` while the schema types `ref` as a string. Reading `REC-4` against `spec/04-recipe.md`'s own example and both `examples/` records that carry `source` decided which side was wrong: `ref` is a repository URI and `commit` is its sibling. The vector had invented a third shape that no document described, and the ambiguity in `REC-4`'s parenthetical ("a repository URI plus commit") is what allowed it.
- **The schema did not enforce three rules it appeared to enforce.** `created`, `recipe.generatedAt` and `state.transitions[].at` carried `"format": "date-time"` and no pattern. In JSON Schema 2020-12 `format` is an annotation: a validator applies it only when the dialect requires the Format-Assertion vocabulary, and this schema's dialect does not. Even with a format checker, `jsonschema`'s `date-time` accepts a timestamp with no offset, which is exactly what `CORE-5`, `CORE-6` and `STA-5` forbid. Three MUSTs had no machine-readable rendering at all.

A published schema that rejects a conformant record invalidates it for every consumer who uses the schema instead of the CLI. A schema that accepts an invalid one is the milder error, because the record is still wrong under the prose — but it is the error a consumer cannot see.

## Options

1. **Leave the schema untested.** It is a convenience rendering; the suite is the contract. Rejected: the schema is what a consumer in another language can use without running Python, and a defect in it is invisible until a user hits it — which is the history this ADR records.
2. **Require the schema and the vectors to agree in both directions.** Rejected: impossible without turning the schema into a second validator. `ID-3` needs the artifact's bytes, `STA-7` needs two members compared, `LIN-5` needs `$data` (not in 2020-12), and `SEM-3` needs an external grammar. Encoding all of that with `if`/`then` chains and patterns would duplicate `validate_recipe_body` in a second language of constraints, and the two would drift in behaviour — the failure mode this repository has spent three sessions removing.
3. **Delete the schema and point at the CLI.** Rejected: it would make every implementer re-derive the record shape from prose or from Python, and the schema is the artifact other standards' tooling can consume.
4. **One direction as a rule, the other as a declaration that is measured.** Chosen.

## Decision

- **`CON-30` is new (§7.4).** The JSON Schema published with a record format version MUST accept every record that conforms to that version; a record the schema rejects is a defect in the schema, not in the record.
- **The converse is prose, not a rule.** The schema encodes the structural rules and leaves bytes, cross-member comparisons and foreign grammars to an implementation; a record that passes the schema has not thereby been shown to conform.
- **`tests/test_schema_vectors.py` measures both halves.** It applies the schema, with `format` asserted, to every accept vector and every shipped example (CON-30), and it holds `SCHEMA_ENFORCED` — the 68 rules the schema decides completely. Every entry must be cited by a reject vector (no stale claim) and every reject vector citing it must be rejected by the schema (the claim is true).
- **The schema gained the assertions it was missing:** the timestamp pattern on all three timestamp members, `tool` required for a `build` recipe (`REC-3`), a visible character in `promptField` (`REC-24`), the tool's two `REC-15` patterns on `recipe.inputs[].ref`, `none` excluded from the scheme branch that carries a version (`SCH-3`), and `if`/`then` blocks for `CON-6` (a declared class must be backed) and `SEM-2`/`SEM-4` (a claimed SemVer bridge constrains the scheme). Each was already a rule; none is a new obligation.
- **The two patterns are the tool's, character for character,** and `tests/test_schema.py::SchemaPatternTests` compares them, so the two renderings cannot accept different timestamps or references.
- **`REC-4` was sharpened** to say that `ref` is the URI and `commit` its sibling — the reading the schema, the specification's own example and both shipped records already had. The `prov` vector was corrected to that shape; it has one job and the recipe was never it.
- **`jsonschema` is a test-only dependency in its own CI job.** `tools/` stays stdlib-only (AGENTS.md), `python3 -m unittest discover -s tests` still passes in a bare checkout (the module skips, five tests), and the job that installs the package states that it tests the *schema*, not the reference implementation.

## Consequences

- **Spec:** `spec/07-conformance.md` §7.4 gains `CON-30` and the paragraph that scopes it; `spec/04-recipe.md` `REC-4` names the shape of `source`.
- **Schema:** the assertions listed above; every one is a rendering of an existing rule.
- **Tests:** `tests/test_schema_vectors.py` (five tests, skipped without `jsonschema`), `SchemaPatternTests` (three) in `tests/test_schema.py`. Suite total 209 → 217.
- **CI:** a second job, `schema`, on Python 3.13, installing `jsonschema` and running `discover -s tests -p 'test_schema*.py'`. The main job keeps its "no pip install" comment, which is still true of the reference implementation.
- **No vector changes the suite's size:** 229 vectors in fourteen groups, 109/152 rules referenced, 43 exempt, 0 uncovered. The `prov` vector was corrected, not added or removed.
- **`format` is not an assertion anywhere in this repository now.** A future rule that wants one must carry a pattern.

## What this ADR does not do

- **It does not make the schema a validator.** Of the 85 record rules a reject vector cites, the schema decides 68 completely, four halfway (`ID-4`, `REC-6`, `REC-19`, `SWH-2` — the inside of a tool that may be an array, the body of a hybrid stage, the SWHID qualifier grammar) and thirteen not at all; `SCHEMA_ENFORCED` names only what is complete. `CON-5` and `CON-6` constrain a record but live in §7.3, so `spec_rule_ids` — which counts the record families only — excludes them; the schema asserts both and the accept/reject vectors exercise them, they are simply outside the coverage contract's 152.
- **It does not change the record format.** Every assertion added rejects a record the tool already rejected; every accept vector still validates.
- **It does not settle whether a consumer may rely on the schema alone.** `CON-30` says what the schema will not do to a conformant record; §7.7 already says a record that passes any check is not thereby true.
- **The arithmetic above was measured at 226 record vectors and is superseded.** Over today's suite the reject-cited record rules are 91: the schema decides 71 completely, 7 halfway (`ID-4`, `REC-6`, `REC-7`, `REC-19`, `SEM-5`, `STA-10`, `SWH-2`) and 13 not at all, and `SCHEMA_ENFORCED` names all 71. This ADR also placed `CON-5`/`CON-6` in §7.3; they are in §7.2, and [ADR-0031](ADR-0031-the-two-record-rules-of-the-conformance-section-are-counted.md) counts them — the coverage denominator becomes 158 and the declaration moves 68 → 71, because the same measurement found `REC-9` decided completely and undeclared.
