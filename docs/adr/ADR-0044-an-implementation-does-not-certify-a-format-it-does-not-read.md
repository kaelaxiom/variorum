# ADR-0044 — An implementation does not certify a format version it does not read

**Status:** accepted
**Date:** 2026-12-10

## Context

`CORE-2` requires the member `variorum` to carry the record format version as `<major>.<minor>`, and the reference tool checked exactly that shape. Every command then applied this repository's rules to the record, whatever version the record named. The value was read twice in the whole tool: `validate` printed it back in its success line, and nothing else touched it — `show`, which now renders every other member, never printed it at all.

Measured at `e0117b9` (tool 0.23.0) through the CLI, in a scratch directory, over records built from the shipped example `examples/du-vortoj-mark/df678b70810c.variorum.json`:

- **`validate` printed `OK — record conforms to Variorum 0.2`, `… 9.9` and `… 1.0`, each with exit `0`** — a certification of a format this repository has never defined, made by applying 0.1's rules to it.
- **`sign`** with a fresh `keygen` key signed the record naming `9.9`, and **`verify`** answered `OK — 1 attestation(s) verified over the JCS bytes of the record with 1 key(s)`.
- **`check-spdx`** performed its comparison over the same record and printed `OK — the record, the document and the artifact agree about the same bytes (SPDX-7)`.
- **`show`** printed its summary with no mention of the version, so a reader could not tell a 0.1 record from a 9.9 one.
- **The control:** `variorum: "0.1.0"` was refused with `[CORE-2] 'variorum' must be present and formatted <major>.<minor>`, exit `1`. The shape was checked; the value never was.

Applying one version's rules to a record written against another is wrong in both directions: those rules can reject what that version permits and accept what it rejects, and the verdict printed names a document the record never claimed to be. The tool's own `--version` says `(spec 0.1)`, and `CON-1`/`CON-2` make a verdict a conformance claim that names its version.

## Options

1. **Leave it.** Rejected: the tool's output is a conformance claim, and a claim about a version nobody has read is the class `ATT-13` forbids for a digest a verifier was never given.
2. **Print the version the implementation reads instead of the record's** (`OK — record conforms to Variorum 0.1`), applying 0.1's rules to every record. Rejected: the verdict is true of the rules applied and false of the document; and the rejection direction is worse, because a record that its own version permits would be refused with a rule of another one.
3. **Warn and continue.** Rejected: a warning beside `OK` is the shape `CON-8` reserves for SHOULDs; a verdict that cannot be supported is not a recommendation.
4. **Refuse to judge, and say which versions the implementation reads.** Chosen.

## Decision

- **`IMPLEMENTED_FORMATS = (SPEC_VERSION,)`** — the record format versions whose rules this tool applies; today, the one it ships.
- **`unsupported_format(record)`** answers the version a record names when it is a `<major>.<minor>` string outside that tuple. An absent, malformed or non-string member names no version at all and stays `CORE-2`'s finding, so `validate` keeps reporting `[CORE-2]` for `0.1.0`.
- **The five commands that judge a record — `validate`, `sign`, `verify`, `check-spdx` and `check-cyclonedx` — ask first**, print `<path>: the record is written against format version 9.9, and this implementation reads 0.1` on stderr, and exit `2`: a refusal to judge, not a rule violation, the code `verify` already uses for "nothing to verify". `sign` writes nothing, which its test measures by hashing the input and checking that the output path was never created.
- **`show` prints `format    <value>` as its first line**, because the version names the rules every following line is read under. It renders the claim and leaves the verdict to `validate` — a reader renders, it does not judge (ADR-0032, ADR-0043). An absent member prints the value the record holds (`None`), like `id` and `created`; what a missing or malformed member means is `CORE-2`'s question.
- **`CON-31` (§7.3) states the rule** with its rationale: an implementation **MUST NOT** report a record as conformant when `variorum` names a version it does not implement, and **MUST** answer that it cannot judge it, naming the version or versions it implements. The rule constrains the claim an implementation makes, not the record: `CON-3` still defines record conformance, and this ADR declares no record of another version non-conformant — it says the implementation has no verdict.
- **The suite and the examples are this format's.** Two tests hold every record the suite accepts — the accepted record vectors, the `jcs` vector whose bytes a signature covers, and every graph vector's records — and every shipped example, to `SPEC_VERSION`. A reject vector may break `CORE-2` itself (two do), so the sweep covers the accepted corpus, which is where a record written against another version would hide.

## Consequences

- **The measurement, before and after.** Before: `0.2`, `9.9` and `1.0` each printed `OK — record conforms to Variorum <value>`, exit `0`; `sign` appended a signature, `verify` certified it, `check-spdx` performed its comparison, and `show` printed no version. After: the five commands print the sentence and exit `2`; `sign` leaves the bytes unchanged; `show` prints `format    9.9` first; and a record naming `0.1` behaves exactly as it did in every command, which is the control.
- **The bite proofs, each restored byte for byte (`2346241d…`).** Making `unsupported_format` answer `None` failed 10 assertions — the five command tests, `validate`'s two version subtests and the four unit subtests. Removing `command_show`'s print line failed 3 — both `format`-first subtests and the absent-member one. Removing `command_validate`'s call site alone failed exactly its 2 subtests, which is what a per-command sweep is for: the sentence and the exit code are asserted at each command, not at a shared helper.
- **Tool 0.23.0 → 0.24.0; 405 → 422 tests**, the 17 new ones in `tests/test_format_version.py`. No vector, example, record shape or schema assertion changes: `conform --coverage` stays 279/279 with `114/160` referenced, `46` exempt, `0` uncovered, because `CON-31` constrains an implementation and the coverage contract counts the rules that constrain a record (`CON-24`). The suite's accepted records and the examples all name `0.1` already.
- **The limitations, stated rather than fixed.** `conform` judges the suite that ships with the repository, and no runner rule refuses a vector written against another version — the invariant is a test, not `CON-14`; a suite for another version ships with a tool that reads it. The refusal is per record and per command: `graph` still reads records of any version, because it draws what they say and judges nothing. `IMPLEMENTED_FORMATS` is a constant rather than a declaration, so a future tool that reads two versions must widen it, and the sentence already joins the versions it names. And the rule's subject is the claim, not the record: a record of another version is left unjudged, never declared invalid.
