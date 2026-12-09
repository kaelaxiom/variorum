# ADR-0039 — A pointer in the specification lands on what it names

**Status:** accepted
**Date:** 2026-12-08

## Context

The specification is read as a tree of documents, and a reader moves through it by following pointers: a section number, a document name, a link. Two families of pointer were measured at `1b13dcb`, the commit that shipped ADR-0038, and neither had ever been read by a test.

**The record-structure table.** §5 lists a record's eleven members and, in its fourth column, where each is defined. Measured: **two rows named `§6`**, which is "Conformance classes" and mentions neither `variorum` nor `created`; **eight rows named a document with no section** (`01-identity`, `02-scheme`, …), so the cell says where to start reading but not where the member is defined; one row, `extensions`, named `§7` and was right. Nothing compared the table with the schema either — the eleven members and the five required ones happened to agree with `schema/variorum.schema.json`, so no defect was visible, but a member added to the schema alone would have left the table describing a smaller record.

**The bare section reference.** `spec/00`–`07` carried **27 `§` references**: 14 name a heading of the file that holds them, 1 sits inside a markdown link, 6 name their document (`RFC 3339 §5.6`, `RFC 8259 §4`, `RFC 7493 §2.1`, `RFC 4648 §5`, `Debian Policy §5.6.12`, `semver.org §11`), and **6 were bare**. Four of the six bare occurrences — three distinct numbers — are also numbers this repository defines: `§5.6` (twice) is `05-state`'s "What state is not", `§4.3` is `04-recipe`'s "Generative", and `§2.3` is `02-scheme`'s "Ordering is not Variorum's business"; the other two, both `§5.7`, name no heading here. All six meant RFC 3339 or RFC 7493. The Timestamp definition shipped one commit earlier carried five of the six occurrences: `with its fields in the ranges §5.6 and §5.7 state` reads as one sentence and names documents only by proximity — the bullet's first clause says "RFC 3339", and a reader who follows the later numbers finds a section about lifecycle states.

The cause is one shape in two places. A pointer written by proximity is unambiguous to the author, who knows the paragraph's subject, and ambiguous to the reader, who does not; and nothing in the repository distinguished a reference to a foreign document from a reference to this one. `LinkIntegrityTests` checks that a relative link resolves to a file, `BridgeSectionReferenceTests` that a bridge's `§90.N` names a section of that bridge, and `NormativeProseTests` that a keyword sits in a rule or cites one — no check read a raw `§` number in the core documents, and no check read the table.

## Options

**For the table:**

1. **Leave the cells and document the convention.** Rejected: two cells are false, not merely terse, and `§6` is a section a reader can open and be wrong in.
2. **Name only the document, uniformly.** Rejected: it is the form eight rows already had, and it makes a reader search a 70–150-line document for one member. The table exists to answer "where is this defined?"
3. **Name the rule identifier instead** (`CORE-2`, `ID-1`, …). Rejected: the column is Section, and a rule is not a section; several members are defined by rationales and examples around their rules, and a reader following a rule identifier lands in the middle of the same page with no map.
4. **Name the document and the section, as a link where the document is not this one, and test that the section names the member.** Chosen.

**For the references:**

1. **Leave them; a careful reader resolves them from context.** Rejected: the document cannot tell a careful reader from one who follows the number, and this repository defines sections those numbers name.
2. **Write every foreign reference as a URL** (`https://www.rfc-editor.org/rfc/rfc3339#section-5.6`). Rejected: `LinkIntegrityTests` and CI must not depend on the network, and the house style cites a standard by name and section (`RFC 4648 §5`), which is stable in print.
3. **Renumber the overview so no number is defined twice.** Rejected *here*: `§1.1`–`§1.3` and `§6.1`–`§6.5` are defined both in `00-overview` (Introduction and conformance classes) and in `01-identity`/`06-attestation`, and a renumbering would make every section citation in the ADRs and the changelog — historical documents this repository annotates rather than rewrites — point somewhere else. It is a structural change with a cost the owner should weigh, so it is recorded in HANDOFF as a question, not decided by this session.
4. **Require every non-local reference to name its document, and scan for the three shapes that do.** Chosen.

## Decision

- **§5's member table names a document and a section in every row.** `variorum` and `created` point at §5, where `CORE-2` and `CORE-5` define them; `id`, `artifact`, `producer`, `scheme`, `lineage`, `recipe`, `state` and `attestation` name their document as a link and the section that defines the member (§1.2, §1.1, §1.3, §2.1, §3.1, §4.1, §5.1, §6.1); `extensions` keeps §7. A local cell stays `§N`, because a link to the file the reader already holds adds nothing.
- **`RecordStructureTableTests` (three tests)** holds three properties: the eleven rows are exactly the schema's `properties`, the Required column is exactly the schema's `required`, and every row's section exists and names the member in backticks. The first two are the cross-check the table never had; the third is what makes the cell a pointer rather than a label.
- **The six bare references name their document.** §4's Timestamp definition reads `RFC 3339 §5.6 and RFC 3339 §5.7`, `which RFC 3339 §5.7 places`, `(RFC 3339 §5.6, Note)` and `(RFC 3339 §4.3)`; `CORE-17`'s rationale splits its citation into "surrogate and noncharacter code points in RFC 7493 §2.1, duplicated names in RFC 7493 §2.3".
- **`SectionReferenceTests` (two tests)** scans `spec/00`–`07`: a `§` reference is allowed when the file defines that number, when it sits inside a markdown link or follows `](document.md)`, or when the document is named immediately before it; anything else fails naming file, line and number. A synthetic document carries one of each shape and proves that exactly the bare one is a finding.
- **No rule, vector, schema assertion, tool version, example or coverage number changes.** The edits are two tables' worth of prose and one definition's citations; the coverage line stays `114/160` referenced, `46` exempt, `0` uncovered.

## Consequences

- **The measurement, before and after.** Before: 2 of 11 table rows point at §6, which never names their member; 8 of 11 cells name no section; 6 of 27 references in `spec/00`–`07` are bare, and 4 of those 6 (three distinct numbers) name a section this repository also defines. After: 0, 0, 0. The table's member set and required set equal the schema's on the first run, which is the control: the new cross-check found no drift, and it will find the next one.
- **The bite proofs, one mutation at a time, each restored byte for byte.** Putting `variorum`'s cell back to `§6` failed `test_every_row_names_a_section_that_mentions_its_member` with `variorum: 00-overview.md §6 never names the member`. Putting `§5.6 and §5.7` back into the Timestamp definition failed `SectionReferenceTests` with `00-overview.md:91: §5.6` and the same line for `§5.7`. Turning `producer`'s Required cell to `yes` failed the required-column test, printing both lists. `sha256` of the restored overview is `4899e5f3…`, identical to the copy taken before the mutations.
- **372 → 377 tests**, with `jsonschema` 4.26 (no skips) and without it (8 schema tests skip, 369 run); `conform --coverage` stays 279/279 with `114/160`, `46`, `0`; the seven examples validate.
- **The limitations, stated rather than hidden.** The table test asserts that the section *names* the member, not that it defines it completely: a section could mention a member in passing, and the assertion would pass. The reference scan covers `spec/00`–`07` only: the bridge documents cite a foreign section under a document named once per paragraph by design, and their own `§90.N` references are `BridgeSectionReferenceTests`' subject. The scanner reads a line at a time, so a reference broken across a line boundary is invisible to it. And the numbering collision itself — `§1.1`–`§1.3` and `§6.1`–`§6.5` defined in two documents each — is not repaired here: only the shape that lets a reader follow one blindly is refused.
