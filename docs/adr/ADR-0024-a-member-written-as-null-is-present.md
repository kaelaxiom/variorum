# ADR-0024 — A member written as `null` is present, not absent

**Status:** accepted
**Date:** 2026-12-01

## Context

Half the rules in this specification constrain a member "when present": `LIN-1` and `REC-1` and `STA-1` and `CORE-9` say the member MUST be an object, `ID-4` says the size MUST be the exact length, `SCH-3` says `scheme.version` MUST be absent when the scheme is `none`, `CON-5` shapes the conformance declaration. None of them says what an explicit JSON `null` is.

The reference validator answered "nothing". Every member read with `record.get(name)` returned `None` for a key that was missing and for a key written as `null`, and every check was guarded by `is not None`, so `"lineage": null` was as silent as a record with no `lineage` at all — while the rule it should have violated was sitting in the same file. The pattern was found on 2026-12-01 while fixing `ATT-1`, which had the same defect and shipped a vector for it; measuring the siblings found it in five sections and in every sub-member read the same way:

- `lineage` (`LIN-1`), `recipe` (`REC-1`), `state` (`STA-1`), `producer` (`ID-10`) and `extensions` (`CORE-9`), typed as objects;
- `artifact.size` (`ID-4`), `artifact.mediaType` (`ID-5`), `producer.kind` (`ID-11`), `scheme.authority` (`SCH-4`), `scheme.sequence` (`SCH-8`), `recipe.source` (`REC-4`), `recipe.inputs` (`REC-14`) and `recipe.generatedAt` (`CORE-6`);
- `scheme.version` under a `none` scheme (`SCH-3`), which requires the member's *absence* — a key written as `null` is exactly the case that separates "absent" from "present with no value";
- `extensions["variorum:conformance"]` (`CON-5`), whose `null` was read as an undeclared record and drew no finding at all.

The published schema had always disagreed with the tool. `{"type": "object"}` does not admit `null`, `{"type": "integer"}` does not admit `null`, and `SCH-3`'s `not: {required: ["version"]}` tests the key, not the value. Measured with `jsonschema` 4.26: all fifteen vectors written for this decision are rejected by the schema as well as by the corrected tool. Two renderings of one contract, and only one of them had ever been read against a record.

## Options

1. **Keep the lenient reading and document it.** Rejected twice over. It contradicts the schema, which is normative for implementers, so a record with `"lineage": null` would pass `validate` and fail every standard validator — the exact class of drift `CON-30` exists to prevent. And it makes the section vanish: a record that writes `lineage` and fills it with nothing would be read as a record with no lineage, which is the one reading a producer who typed the key almost certainly did not mean.
2. **Make the schema admit `null`, and define "when present" as "when non-null".** Rejected: it would turn every optional object member into a member that may be written and ignored, delete the only shape that distinguishes "I forgot the value" from "there is none", and require a rule change in a dozen sections to bless a reading no section states.
3. **Report `null` under a dedicated rule.** Rejected: it would duplicate each member's own rule with a second identifier, and every vector would cite two rules where one defect exists — the accounting `CON-10` asks for, inverted.
4. **Read presence by membership and let each member's own rule decide.** Chosen.

## Decision

- **`if name not in record` is silence; anything else is a claim.** Each validator tests membership before reading, then applies the rule to the value it finds. `"lineage": null` is a lineage that is not an object and draws `LIN-1`; omitting the key is the only way to say nothing.
- **The term is defined where a reader meets it.** `spec/00-overview.md` §4 defines **Present**: a member whose key appears in its object, whatever its value; an explicit `null` is a present member carrying no value. No rule identifier was added — the reading is common to rules that already exist, and a new `CORE-` rule would have changed the coverage contract's denominator for a clarification.
- **One defect, one rule.** `CON-6` requires a declared class to be backed by its member; a member that is present and malformed is not reported a second time by `CON-6`, because the member's own rule (`LIN-1`, `REC-1`, `ATT-1`) already names the defect. The trigger for `CON-6` and for `CORE-7`'s declaration warning is key presence, the same test as everywhere else.
- **A malformed value never becomes a traceback.** Membership tests against a closed vocabulary take an `in_vocabulary` guard, because `value in {"a", "b"}` raises `TypeError: unhashable type` for an array or an object. Measured over sixteen malformed shapes — an array and an object in each vocabulary position — the version at `HEAD` ended in a traceback for thirteen of them; the corrected tool answers every one with a finding about the value (`LIN-4`, `REC-2`, `REC-19`, `STA-2`, `ATT-5`, `ID-11`, …).

## Consequences

- **Fifteen vectors, in seven groups.** One per member, each with a `null` patch and a single expected rule, plus `conformance/declaration-must-not-be-null` (`CON-5`) — which had no reject vector for its "when present" clause at all. The suite moves from 230 to 245 vectors in fourteen groups.
- **Coverage does not move: 109/152 rules referenced, 43 exempt, 0 uncovered.** Every rule the new vectors cite was already cited by another vector; the count of rules the suite references is unchanged, which is why the new vectors are all rejections of existing rules and not new rules.
- **The schema does not change.** It already said all fifteen records are invalid, and `SCHEMA_ENFORCED` stays at 68: `ID-4` and `CON-5` were outside the declaration before and remain outside it, because the schema's `size` cannot compare itself with the bytes and §7.3's rules are not record-family rules.
- **`TOOL_VERSION` 0.15.0.** A record that validated before still validates: the change is strictly narrower — values that used to be read as silence are now read as what they say.
- **One behaviour a reader should know about:** a record with `"lineage": null` and no conformance declaration now draws `LIN-1` and a `CORE-7` warning, because the key is written. The warning is true of what the producer wrote; the error is what the rule says.

## What this ADR does not do

- **It does not decide whether `null` is ever a useful value in this format.** No member of a record has a meaning for `null`; the format has no nullable member. If one is ever needed, it is a rule with an identifier, not an accident of `dict.get()`.
- **It does not change the schema, any existing vector, or any example.** The seven records under `examples/` are unchanged and still validate; no shipped record carried a `null` member.
- **It does not fix the same defect class in a foreign document.** `check-spdx` and `check-cyclonedx` read documents this repository does not own, and a `null` there is a property of the foreign standard's grammar, not of `CORE-1`.
- **`SCHEMA_ENFORCED` did not stay at 68, and this ADR named the wrong section.** The measurement here stands — the schema already rejected all fifteen records, and `ID-4` is still outside the declaration because `size` cannot compare itself with the bytes. But `CON-5` and `CON-6` live in §7.2, not §7.3, and [ADR-0031](ADR-0031-the-two-record-rules-of-the-conformance-section-are-counted.md) counts them; the declaration is now 71, the coverage denominator 158.
