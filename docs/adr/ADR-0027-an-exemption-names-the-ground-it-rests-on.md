# ADR-0027 — An exemption names the ground it rests on

**Status:** accepted
**Date:** 2026-12-03

## Context

`CON-25` is the only rule about the exemption list's own honesty. It said:

> An exemption MUST state a reason, and that reason MUST describe why no record can decide the rule — an obligation on a producer, a consumer, storage or a signing key. "Hard to test" is not a reason.

Nothing read the reasons. `load_exemptions` checked that a reason was a string of at least twenty characters, and that was the whole of the enforcement: the one sentence a rule makes about the content of an exemption was checked for length only. §7.6 calls the list "the honest accounting of what this standard cannot verify from a file", and the accounting had never been audited.

This session audited all 42 entries — each reason read against its rule, and each rule against what the repository can now decide. Three findings:

1. **Seventeen reasons named no bearer at all.** `REC-17` said "A preference between two valid ways of referencing an input"; `SCH-6` said "A delegation statement"; `ATT-11` said "Semantics, not structure". None of them answered CON-25's question, and nothing could tell.
2. **CON-25's enumeration described four kinds of rule and the file held at least six.** `ID-13` ("different bytes must have different identifiers") follows from `ID-8`; nobody bears it. `LIN-10` ("two artifacts belong to the same work if…") defines a term. A writer forced to choose between "producer" and "consumer" for those two would have to write a false sentence to satisfy a vocabulary.
3. **One reason had been false since the tool grew the ability to decide it** — `SWH-7`, treated in [ADR-0028](ADR-0028-swh-7-is-performed-by-validate-artifact.md), which retires the entry.

A list of free-text reasons cannot be audited: the audit's result is a document that is stale at the next edit, and this repository has measured that failure three times in prose counts ([ADR-0011](ADR-0011-c2pa-bridge-references-the-manifest.md)'s nineteen, six changelog entries, §90.7's difference list). The reason has to carry its own classification, in the file that CON-25 already governs.

## Options

1. **Leave the file as it is and write the audit as a document.** Rejected. A prose audit would restate facts that live in the file and drift from them silently; the classification has to be where the edit happens, not in a second document the editor never opens.
2. **Give each exemption a structured `ground` member** — `{"reason": "…", "ground": "producer"}` instead of a string. Rejected. `exemptions.json` is part of the suite (`variorum-vectors/1`): a runner that only needs the keys iterates `rules` as `{id: string}`. Making every value an object changes the file's shape for a fact the string can carry, and the suite has no second consumer that would use the structure.
3. **Open every reason with the ground and an em dash** — `producer — A record cannot express that…`. Chosen. The value stays a string, so the shape of the file is unchanged; the ground is the first word a reader sees and the first token a test reads; and an author adding an exemption must answer CON-25's question before writing the sentence.
4. **Keep CON-25's four obligations and force every rule into one.** Rejected. The four describe who bears an obligation; three entries are construction impossibilities (`CORE-15`, `ID-9`, `ID-13`) — no conformant record can take the shape — and six are definitions of how the format is read (`SCH-6`, `LIN-10`, `LIN-11`, `LIN-12`, `REC-20`, `ATT-11`). Calling `ID-13` a producer obligation to keep a four-word vocabulary would put a false sentence in the file the rule is about honesty.

## Decision

- **CON-25 now carries a table of six grounds**, and a reason must open with one of them, an em dash, and the explanation:

  | Ground | The rule is… | Why no record can decide it |
  |---|---|---|
  | `producer` | an obligation on what a producer does, intends or knows | the record is the output of the process, not an observation of it |
  | `consumer` | an obligation on what a reader may infer or must do | a record holds no reader's behaviour, and some comparisons need a second document |
  | `storage` | an obligation on retention, layout or transport | none of the three is a property of a record's content |
  | `signing key` | an obligation on a verifier | the key material the format deliberately does not distribute is not in the record |
  | `construction` | a shape no conformant record can take | the rule follows from another, or the file would have to be a fixed point of its own digest |
  | `definition` | a definition of how the format is read | it defines a term rather than constraining a record |

- **All 41 remaining reasons were rewritten to the form.** The audit's distribution, measured from the file: `producer` 8, `consumer` 18, `storage` 4, `signing key` 2, `construction` 3, `definition` 6. Several reasons also lost a sentence that was imprecise rather than wrong: `SCH-9` said "the suite decides one record at a time", which stopped being true when graph vectors arrived; it now says what is actually missing — a work resolver and a sequence expectation.
- **`EXEMPTION_GROUNDS` is a tool constant, and `load_exemptions` fails CON-25 on a reason without a ground.** The failure names the rule and the six acceptable words; it does not guess which one was meant.
- **The vocabulary triangle is closed for this list too.** A test parses CON-25's table's first column and compares it with the tool constant; another requires every reason's ground to be in it; a third requires every ground to be used at least once, so the table cannot grow a word nobody uses.
- **No rule identifier was added or removed, and the denominator does not move.** CON rules are outside the coverage contract's 152; the exemptions go from 42 to 41 only because `SWH-7` is retired by ADR-0028.

## Consequences

- A reader of `exemptions.json` gets the classification in the first word of every entry, and a reviewer gets a one-word diff when an entry is reclassified.
- A seventh ground is a normative change: a spec edit, a new constant value, a test run, and an ADR. The table is a closed vocabulary like the nine the specification already has, with the same rule: the prose and the tool agree or the suite fails.
- The audit is repeatable. It is a script over the file plus a test over the form; the next session that asks whether an exemption still holds has one that reads the ground first.
- The reasons still carry judgements (`CORE-11`'s "a question of intent", `STA-14`'s "no structural test separates"). The ground does not make them right; it makes them reviewable, and it makes a reason that names no obligation impossible to add.
