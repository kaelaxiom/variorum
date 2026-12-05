# ADR-0029 — A normative sentence is a rule, or it cites one

**Status:** accepted
**Date:** 2026-12-04

## Context

`AGENTS.md` states the discipline: every normative statement gets a stable identifier, so that implementations can cite it and conformance suites can test it. `CON-24` states the consequence: every rule identifier defined in `spec/00`–`06` and in the bridges must be referenced by a vector or exempted with a reason.

Both sentences measure the same thing — the set of rule *identifiers* — and neither reads a paragraph. A sentence that says MUST inside a section whose neighbours carry identifiers was, until this session, invisible to every mechanism the repository has:

- no vector can cite it, because there is no identifier to cite;
- no exemption can retire it, because `CON-24` never asks about it;
- `conform --coverage` reports `0 uncovered` while the obligation exists in prose.

The specification was scanned block by block — paragraphs and list items, fenced code excluded — for the RFC 2119 keywords of §4. In `spec/00`–`06` **nine blocks** carried a keyword outside a rule paragraph. Five of them carried an obligation that no rule stated anywhere — four obligations, because §6.4's procedure spans two blocks:

1. §6.4's verification procedure — two blocks, its lead ("A verifier MUST, in order: …") and its numbered steps — including the only clause in the format that says verification fails when the bytes do not match `artifact.digest`.
2. §2.2: "a consumer that does not know a scheme name MUST treat it as opaque".
3. §10: "Consumers MUST NOT act on unrecognised members".
4. §10: "Consumers SHOULD require attestation when the record's claims carry consequences".

Three more were restatements that had lost their citation: §6.1's description of `core`; §2.2's duplicate of `SCH-10` ("Custom schemes outside this list SHOULD use the `x-` form", immediately above the rule that says it); and `P4`'s embedding prohibition, which is `CORE-15` in other words. The ninth, `P3`, carried a MUST NOT addressed to the standard itself — no implementation can violate "adopting Variorum must not require renumbering", so the keyword claimed a rule with no bearer.

The bridge documents are a different case and are not in scope: they quote other standards' normative text ("soft bindings … MUST NOT be used as hard bindings", §9.3 of C2PA), and a foreign obligation is not this repository's to renumber. Their own sentences about vectors already cite `CON-9` and `CON-28`. ([ADR-0030](ADR-0030-a-bridge-reports-a-foreign-rule-or-cites-its-own.md) later brought them into a scan that reads a blockquote as a quotation, after measuring fifteen blocks in the six documents that the exclusion had left unread.)

## Options

1. **Leave the prose and write the inventory as a document.** Rejected. An inventory of prose is stale at the next edit — this repository has measured that failure in changelog counts, ADR-0011's nineteen vectors and §90.7's difference list. Worse, the obligations would remain uncitable: a reader implementing §6.4 could not name the rule they were implementing, and `CON-24` would keep reporting `0 uncovered` over them.
2. **Add a lint with an allowlist of permitted sentences, and no new identifiers.** Rejected. The lint can say "this paragraph is prose"; it cannot make the prose citable, and an allowlist of exact sentences is a second copy of the document that fails when the original is edited — the pattern ADR-0025 refused for schema assertions.
3. **Demote every consumer sentence to rationale and drop the keywords.** Rejected. The obligations are real: a verifier that ignores a digest mismatch reports a signature over bytes the record does not name; a consumer that honours an unknown member is exactly the attack `CORE-3`'s tolerance enables. Deleting the keyword would delete the obligation from the contract while leaving it in the reader's head.
4. **Give each obligation an identifier, make every restatement cite its rule, and pin the property with a test.** Chosen. Each sentence becomes citable, `CON-24` can account for it, and the test fails the next MUST that tries to live outside a rule paragraph.

## Decision

- **Four rule identifiers are added; no record shape changes.**
  - **`ATT-13`** (§6.4) — a verifier MUST fail when the artifact is available and its bytes do not match `artifact.digest`, and MUST NOT claim the digest was verified when it was given none. It is separate from `ATT-8` because the two rest on different evidence: `ATT-8` needs a key, `ATT-13` needs the artifact, and the exemption grounds differ (`signing key` for both, but the comparison in `ATT-13` is a hash a verifier can compute without any key material).
  - **`SCH-11`** (§2.3) — a consumer MUST treat an unknown scheme name as opaque and MUST NOT reject the record for being absent from the informative registry. The behaviour was already pinned by an accept vector (`scheme/project-name-accepted`), which is the repository's own evidence that the rule existed and had no name; the vector now cites `SCH-11`, so the rule is referenced rather than exempt.
  - **`CORE-16`** (§7) — a consumer MUST NOT act on a member it does not recognise. It lives in §7, where extension keys are defined, rather than in §10, which states the consequence.
  - **`ATT-14`** (§6.6) — a consumer SHOULD require attestation when the record's claims carry consequences. It is a SHOULD for the same reason `CORE-12`–`CORE-14`, `SCH-10` and `REC-22` are: a recommendation about how a record is used, not a constraint on what it contains.
- **§6.4 is a procedure, not a rule.** Its lead no longer says "A verifier MUST, in order"; each step cites the rule it applies (`ID-3`, `ID-8`, `ATT-6`, `ATT-7`, `ATT-8`), and the one clause no rule carried became `ATT-13`.
- **The restatements cite.** `P4` cites `CORE-15`; §6.1 cites `ID-2`, `ID-7`, `ID-8`, `SCH-1` and `CORE-5`; §10's two bullets cite `ATT-14` and `CORE-16`. §2.2's duplicate of `SCH-10` is deleted rather than cited — one rule, one place.
- **`P3` loses its keyword.** "Adopting Variorum MUST NOT require a project to renumber its releases" is a property of the standard, not an obligation on an implementation; it now says "does not require", which is what it meant.
- **`CON-3` and `CON-4` now say "every MUST rule that constrains a record".** §6 has carried verifier rules since `ATT-8`/`ATT-9`, and §7 has carried consumer rules since `CORE-3`/`CORE-4`; adding `ATT-13` made the literal reading of "satisfies every MUST rule of its section" unsatisfiable for a record. The clarification describes what the suite and the tool already do.
- **`NormativeProseTests` measures the property.** It reads `spec/00`–`06`, splits paragraphs and list items, and fails on any RFC 2119 keyword outside a rule paragraph that neither starts a rule nor cites one. Two allowances, both explicit in the code: the paragraph that defines the keywords, and nothing else. The scan must see more than a hundred normative sentences, so an empty match cannot pass.
- **Coverage moves from `111/152` to `112/156` referenced, `41` to `44` exempt, `0` uncovered** (112 + 44 = 156). No vector was added: the suite is still 270 vectors in fourteen groups, and one accept vector gained a citation.

## Consequences

- An implementer reading §6.4 can now cite `ATT-13` for the digest comparison, exactly as they cite `ATT-8` for the signature comparison. `variorum verify --artifact` fails on that comparison before any key is involved — the finding cites `ID-3`, the rule that defines the digest — and a verifier given no artifact never reports the digest as verified.
- A consumer can cite `SCH-11` and `CORE-16` instead of paraphrasing §2.2 and §10. The exemptions record why no record can decide them: the first is a reading of a name, the second is a reader's decision.
- The coverage line is honest in a way it was not before: four obligations that existed only as prose are now counted, three as exemptions with grounds and one as referenced. `0 uncovered` still holds, and now it covers the rules the spec actually states.
- The blind spot is closed rather than documented. A future sentence that writes MUST outside a rule paragraph fails `NormativeProseTests` with the file and line, so the choice between "make it a rule" and "cite the rule it restates" is made where the sentence is added.
- The bridge documents stayed outside the scan when this ADR was accepted. [ADR-0030](ADR-0030-a-bridge-reports-a-foreign-rule-or-cites-its-own.md) extended it to them with a blockquote as the mark of a quotation, after measuring fifteen blocks in the six documents that the exclusion had left unread.
- `SCHEMA_ENFORCED` does not move. No rule added here constrains a record, so the schema asserts nothing new and ADR-0021's arithmetic is untouched.
