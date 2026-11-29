# ADR-0019 — The consumer check is a command, not a validator

**Status:** accepted
**Date:** 2026-11-28

## Context

`SPDX-7` requires a consumer that holds the artifact, the document and a claim naming a file element to recompute the artifact's SHA-256 and compare it with that element's `SHA256` checksum, and to report a disagreement rather than silently preferring either. The rule is exempted from the vector suite with a reason that says exactly why: the comparison needs three things a record does not carry, and a vector holds one record.

The exemption is honest about the suite and was read as if it were a statement about the tool. It is not: the reference implementation is a consumer too, and it can be handed all three things. The repository's own rule — "if a rule cannot be tested, it is not a rule" (AGENTS.md) — was satisfied on paper by the exemption and not by an implementation: `SPDX-7` was the one rule with no code anywhere in the repository. `docs/adoption.md` never mentions SPDX, and the bridge's own §90.10 said the bridge "performs none itself, because the record carries neither the artifact nor the document". The sentence is true of validation and false of the tool, which is the kind of sentence that survives review until someone tries to run the rule.

The gap matters most for the case the bridge exists to serve. SPDX carries checksums in the same algorithms Variorum uses, so a record can point at a bill of materials whose file element describes *different bytes* and nothing in `validate` notices: the record is internally consistent, the document is well-formed, and the disagreement is the whole point. A reader handed a document whose namespace is not the one the claim names has no instruction beyond prose.

## Options

1. **`validate --spdx-document <file>`.** Rejected: a record's conformance would depend on which second file a reader happened to pass. `CON-8` and `CORE-3` treat a record as a self-contained claim, and a validator whose verdict changes with a neighbouring file cannot be the reference for a standard that ships records between repositories.
2. **Leave `SPDX-7` unperformed.** Rejected: the exemption says a *vector* cannot decide the rule, not that no implementation can. The repository ships a consumer; a consumer obligation with no consumer is a preference with a normative keyword, which is what §90.10 was written to avoid.
3. **A generic `variorum check` covering every bridge.** Rejected: only SPDX points at a foreign document this implementation can open. C2PA points at a manifest whose store may be embedded in bytes we do not parse, SWHID points at an archive, PROV hands out no document identity at all, and SemVer has no file. A command named `check` would exist for one bridge and imply a generality the other four do not have.
4. **A named consumer command, `variorum check-spdx <record> <document> [--artifact <file>]`.** Chosen.

## Decision

- **The command is a consumer, not a second validator.** It validates the record first — the digest and the claim must be well formed before two statements can be compared — and then reads exactly four things from the document: `documentNamespace`, `spdxVersion`, the element the claim names, and that element's checksums. It never decides whether the document is conformant SPDX; a document with an uppercase checksum, a missing licence or a broken relationship is not this command's verdict to give.
- **Three outcomes, three exit codes.** `0` when every comparison the claim defines agreed; `1` when one disagreed (a different namespace, a different edition, an element the document does not define, a different checksum, or a record whose digest does not match the artifact when `--artifact` is given); `2` when the claim defines no comparison at all — no `element`, a package element, a file element without `SHA256`, a value that is not a SHA-256, or a document that is not a JSON object. The report says which agreement it reached: three things compared when `--artifact` is given, two statements when it is not.
- **`2` is not a weaker pass.** It is the answer `SPDX-7` and `SPDX-8` give when the claim licenses nothing to compare, and it exists for the same reason `CON-29` made a report name what it skipped: a green mark over a comparison nobody made is an untraceable result, not an optimistic one.
- **A package element is always `2`, even when its checksum equals the digest.** §90.3 says a package checksum can coincide with the digest when the package is one blob and the artifact is that blob; `SPDX-7` says no comparison is defined for a package. Reporting that coincidence as agreement would be the copy ADR-0013 refuses — numerically right, and a statement the claim was never entitled to make. The command prints the package's checksums so a reader can see the value, and refuses to call it evidence.
- **Identity comparison is case-insensitive; nothing else is.** A document that writes an uppercase `checksumValue` is not conformant SPDX (§8.4), and this command is not the place that decides so — but the value names the same bytes, so the comparison holds. The alternative would turn a document defect into a false disagreement about the artifact.

## Consequences

- **Spec:** §90.5 gains a paragraph stating what the command does and what its three exit codes mean; §90.9 keeps the exemption and says it is about the suite, not the implementation; §90.10's "does not parse", "does not look anything up" and "does not recompute" bullets are scoped to record validation, which is what they were always describing.
- **Tool 0.12.0:** `check-spdx`, `compare_spdx`, `spdx_element`, `spdx_checksums`, `SpdxComparison`, `load_json_object`, and `SPDX_SHA256_VALUE`.
- **Tests:** `CheckSpdxTests` in `tests/test_validate.py` — the fixture pair agrees; each disagreement path cites its rule; every "no comparison" shape returns `2` (including a package whose checksum equals the digest); the artifact is recomputed when given; a document that is not a JSON object is refused with a sentence; the command's streams and exit codes are exercised end to end.
- **Exemptions:** `SPDX-7`'s reason gains one sentence — the reference tool performs it, the suite still cannot.
- **CHANGELOG:** the command, the tool version and the docs under `Added`.
- **No vector and no schema change.** A vector describes one record; this command's subject is a record and a document, and no record can encode the pair.

## What this ADR does not do

- **It does not make `SPDX-7` testable by the conformance suite.** The exemption stands: an implementation may claim the SPDX bridge and implement none of `check-spdx`; the rule binds a consumer that chose to compare, and the reference tool is one such consumer.
- **It does not turn `validate` into a document reader.** A record remains a self-contained claim; nothing in `schema/` or the validation path changed.
- **It does not cover SPDX 3.0, YAML, RDF or tag-value serialisations.** `check-spdx` reads the JSON form the fixture and the 2.3.1 schema share; a non-JSON document gets exit `2` rather than a half-parse.
- **It does not compare package verification codes, `SHA1` values or external document checksums.** `SPDX-8` forbids all three as stand-ins for the digest, and the command has no place to put a comparison that is wrong by construction.
