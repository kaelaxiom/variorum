# ADR-0043 — `show` renders the attestation member it never read

**Status:** accepted
**Date:** 2026-12-10

## Context

ADR-0032 gave `show` and `graph` a discipline: a reader that meets a member it cannot read names it (`(not an object)`, `(transitions unreadable)`) instead of ending in an `AttributeError`. That repair was measured over every member of every vector record, and every member it exercised was one the two readers already looked at. `attestation` was never read at all: `command_show` printed identity, scheme, `created`, state, lineage and recipe, and stopped.

Measured at `e7d5816` (tool 0.22.1) through the CLI, in a scratch directory, over records built from the shipped example `examples/la-enpenso-shot-01/b0d1bfac8fc9.variorum.json` and declaring the `attestation` class:

- **A record signed by the tool's own `keygen` and `sign`** printed its seven-line summary with no mention of the signature, while `verify` on the same file printed `OK — 1 attestation(s) verified over the JCS bytes of the record with 1 key(s)`. The one command that summarises a record could not say it was signed.
- **A record whose `attestation` is the string `"signed by cazucito"`** printed the identical summary, exit `0`, with no marker — while `artifact`, `scheme`, `state`, `lineage` and `recipe` in the same shape are each named `(not an object)`.
- **A record whose `attestation` is an array of two entries** printed nothing about them either.
- **The control:** every other member the reader touches either renders its value or names the shape it cannot read, and `verify` and `validate` answer the attestation member as they always did.

Silence about a present member reads as absence — the failure ADR-0032 named, one level down: there the reader crashed on the member it tried to read, here it never tried.

## Options

1. **Leave it and document that `show` is a summary of identity and production.** Rejected: `show` is the only command that summarises a record, the tool's own `sign` writes the member, and a summary that cannot distinguish a signed record from an unsigned one is the one silence a reader of signatures will act on.
2. **Print a count only (`signed 2`).** Rejected: the algorithm and the keyid are what a person checking *which* key signed needs, and both sit in the entry; a count of signatures without them is a number with no bearer.
3. **Print the raw member as JSON.** Rejected: `show` is a reading, not a dump — `cat` already prints the member, and a blob of base64url inside a summary costs the reader the one thing the command is for.
4. **One `signed` line per signature entry, and one marker per shape the reader cannot read.** Chosen.

## Decision

- **`render_attestation(attestation)`** returns one line per entry: the algorithm, and `(keyid <kid>)` when the entry carries a non-empty string keyid. An entry naming no algorithm prints `?`; an entry that is not an object prints `(not an object)`; an empty array prints `(empty array)`; any other shape — a string, a number, `null` — prints `(not an object or an array)`, the words `ATT-1` uses.
- **`command_show` prints them as `signed    <line>` after `recipe`**, and prints nothing when the member is absent: absence is what a missing key means, and `ATT-1` constrains the member "when present". The label is ten columns wide like every other line of the summary.
- **The shape rendered is the one `ATT-1` allows** — an object or a non-empty array of objects, each carrying `algorithm`, `signature` and optionally `keyid` — and no rule identifier is added or cited in the output: `show` renders, `verify` verifies, and neither writes a verdict into the summary.
- **No rule, vector, schema assertion or conformance class changes.** This is the reference implementation's reader, like ADR-0032's naming and ADR-0041's writer; the coverage denominator stays `160`.

## Consequences

- **The measurement, before and after.** Before, the signed record, the wrong-shaped member and the two-entry array all printed the same seven lines. After, the same three print `signed    ed25519 (keyid kael-2026)`, `signed    (not an object or an array)` and `signed    ed25519 (keyid kael-2026)` / `signed    rsa-pss-sha256`; `verify` still prints `OK — 1 attestation(s) verified …` on the signed record, and `validate` still reports `[ATT-1]` over the string and `[ATT-1] 'attestation' must not be an empty array` over the empty one.
- **The bite proofs, each restored byte for byte (`d99181fa34f7…`).** Removing the print block from `command_show` failed six assertions — the signed-line test and all five subtests of the malformed-shape test. Returning `[]` instead of the marker for a non-object shape failed four — the two unit subtests that reach the branch and the two command subtests for the string and `null`.
- **`TOOL_VERSION` 0.22.1 → 0.23.0; 402 → 405 tests; three new ones.** `ShowTests.test_attestation_renders_every_shape_the_member_allows` holds the eight shapes of the unit (single, keyid, array, no algorithm, empty array, string, `null`, non-object entry); `ReaderRobustnessTests.test_show_renders_the_attestation_the_record_carries` and `test_show_names_an_attestation_it_cannot_read` hold the command end to end. The reader sweep (`test_no_mutation_of_a_vector_record_ends_in_a_traceback`) now also exercises the new lines over every mutation of every vector record. No vector, schema assertion, example, rule identifier or coverage number moves: `conform --coverage` stays 279/279 with `114/160` referenced, `46` exempt, `0` uncovered.
- **The limitations, stated rather than fixed.** `show` is not a verifier: a signature that does not verify prints exactly as one that does, and the line says nothing about verification — `verify` is the command that answers that. `extensions` stays unrendered by design: `CORE-16` makes an extension key opaque, and printing a claim's contents would invite a reader to take semantics the implementation does not have. The signature bytes are not printed, so two signatures under the same algorithm and the same keyid are told apart by count only. And a rendering is not a rule: no vector can decide whether a line is informative, so this ADR's evidence is a command run and a test, not a suite vector.
