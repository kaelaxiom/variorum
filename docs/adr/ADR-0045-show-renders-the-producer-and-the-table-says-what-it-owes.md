# ADR-0045 — The summary renders the producer, and the member table says what it owes

**Status:** accepted
**Date:** 2026-12-11

## Context

ADR-0032 gave `show` and `graph` a sentence for a member they could not read, and ADR-0043 found the hole one level down: `attestation` was not read at all, so a signed record printed a summary that said nothing about the signature, and a malformed `attestation` printed no marker while every other wrong-shaped member was named. The sweep behind ADR-0032 could not see it: it mutates members the readers already look at, and a member no code path touches cannot crash.

`producer` sat in exactly that silence. It is one of the eleven members of §5's record-structure table, `ID-10` requires it to be an object with at least a `name` when present, `ID-11` closes its `kind` vocabulary and `ID-12` recommends the software that made the bytes — and `command_show` never read it.

Measured at `755d0af` (tool 0.24.0) through the CLI over records built from the shipped example `examples/du-vortoj-mark/df678b70810c.variorum.json`, whose own `producer` is `{"name": "cazucito", "kind": "human"}`:

- **The shipped record printed five lines** — `format`, `id`, `artifact`, `scheme`, `created` — and no line about who produced the artifact.
- **Eleven shapes of the member produced a byte-identical summary, each exit `0`**: the string `"cazucito"`, `[]`, `null`, `7`, `true`, `{}`, `{"name": 42}`, `{"name": "a", "kind": "robot"}`, `{"name": "a", "kind": 5}`, `{"name": "a", "kind": "software", "software": "x"}`, and a readable `{"name": "a", "kind": "software", "software": {"name": "grok_video", "version": "0.9"}}`.
- **`validate` refused nine of the eleven**: `[ID-10] 'producer' must be an object` for the five non-objects, `[ID-10] 'producer.name' must be a non-empty string` for `{}` and `{"name": 42}`, `[ID-11] 'producer.kind' must be one of ['human', 'organization', 'software']` for the unknown and the non-string kind. The `software: "x"` shape exits `0` with a warning (`[ID-12]`), and the readable software shape exits `0` cleanly — the two controls.

A record `validate` refuses therefore read as one carrying no producer at all, and the summary could not answer the first question a reader asks of a sidecar: who says this.

## Options

1. **Leave it, and document that `show` does not render `producer`.** Rejected: silence about a present member is the defect ADR-0043 named one member over, and a summary that cannot distinguish two producers from none is the same unusable document.
2. **Print the raw member** (`producer  {"name": …}`). Rejected: one member rendered as JSON beside nine rendered as a line is a second vocabulary inside a summary, and it asks the reader to parse what the command exists to format.
3. **One line — name, kind, software, and a marker for each shape the reader cannot read.** Chosen.
4. **The same rendering, plus a test whose denominator is §5's table.** Chosen with 3: the table already lists the members, and after two members were found unrendered one at a time, the list of what the summary owes should be the format's own list rather than whichever member a session happens to notice.

## Decision

- **`render_producer(producer)`** returns one line:
  - a non-object → `(not an object)`;
  - a `name` that is not a non-empty string → `(unnamed)` (the word `artifact` already uses for a missing name);
  - a non-empty string `kind` → ` (<kind>)` — **whatever the string is**, because the summary renders the claim and `ID-11` decides it; an unknown kind prints as itself (`(robot)`);
  - a `kind` that is present but not a non-empty string → ` (kind unreadable)`;
  - a `software` object with a non-empty string `name` → ` via <name>`, plus ` <version>` when that is a non-empty string;
  - a `software` member present but not such an object → ` (software unreadable)`.
- **`command_show` prints `producer  <line>` after `created`**, the position the table gives the member, and only when the key is present — an absent member stays silent, as `ATT-1` and `ID-10` constrain the member "when present".
- **`ShowRendersTheMemberTableTests` (in `tests/test_docs.py`) makes §5's table the list of what the summary owes.** `member_table_rows` — the parser `RecordStructureTableTests` already used, now a module function — is read for the member names; the test asserts that the table's members minus `extensions` are exactly the members it measures, and that each one, when present, changes the summary and produces a line with its label (`format`, `id`, `artifact`, `scheme`, `created`, `producer`, `from`, `recipe`, `state`, `signed`). `extensions` is the one deliberate exclusion: `CORE-16` tells a consumer to ignore a claim it does not recognise, and the summary does not interpret what the reader cannot judge (ADR-0043). A member added to the table without a rendering now fails here rather than shipping as silence.

## Consequences

- **The measurement, before and after.** Before: the shipped example printed five lines and no `producer`; the eleven shapes were indistinguishable from its summary. After: `producer  cazucito (human)`; `producer  hermes-agent (software) via hermes` for the software shape; `producer  (not an object)` for a string, an array, a number, a boolean or `null`; `producer  (unnamed)` for `{}` and `{"name": 42}`; `producer  a (robot)` for an unknown kind; `producer  a (kind unreadable)` for a non-string one; and `via` omitted or marked as the software shape requires.
- **The bite proofs, each restored byte for byte (`dffa51db…`), the bytecode cache cleared between mutations.** Removing the print block from `command_show` failed 12 assertions: the producer subtest of the table test, all ten shape subtests of the command test, and the one-record test. Returning `""` for a non-object failed the five non-object subtests. Removing the `kind` marker branch failed its one subtest; removing the software clause failed three (both software readings and the `(software unreadable)` marker). Dropping `producer` from the test's own member map failed `test_the_table_and_this_test_name_the_same_members`, which is the proof that the table — not the test author — is the denominator.
- **Tool 0.24.0 → 0.25.0; 422 → 428 tests** — four in `ShowProducerTests` (the readable shapes, the markers, one record end to end, and every shape through the command) and two in `ShowRendersTheMemberTableTests`. No rule, vector, schema assertion, example or coverage number changes: `conform --coverage` stays 279/279 with `114/160` referenced, `46` exempt, `0` uncovered, because a rendering constrains no record.
- **The limitations, stated rather than fixed.** The markers are the reader's words, not a vocabulary the specification defines (ADR-0043); a rendering cannot have a vector, because no record decides whether a line is informative, so the evidence is a command run and a test. `producer` inside `state.transitions` is not rendered — `show` prints a transition count, and each actor is a separate rendering. `software.version` is printed only when it is a non-empty string and is not marked when it is not: `ID-12` asks for a name and a version in a SHOULD, and the software's name is the part that identifies it. The software clause prints whenever the member carries a readable name, whatever `kind` says, because the summary reports the record and `ID-12` judges the pairing. And the summary still renders rather than verifies: a `kind` outside the closed set prints as the record wrote it, and `validate` is the command that answers `[ID-11]`.
