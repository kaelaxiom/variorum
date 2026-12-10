# ADR-0040 — A number the canonical form cannot write leaves no bytes to sign

**Status:** accepted
**Date:** 2026-12-09

## Context

`ATT-6` defines the bytes a signature covers as the JCS (RFC 8785) serialisation of the record with `attestation` removed. RFC 8785 §3.1 says the data to be canonicalised **MUST** be adapted for I-JSON, and names three consequences — no duplicate property names, strings expressible as Unicode, and **numbers expressible as IEEE 754 double-precision values**. RFC 8785 §3.2.2.3 adds that `NaN` and `Infinity` must stop a compliant canonicaliser rather than be written.

A JSON number token can name a value no double holds. `1e400` parses to infinity; an integer with four hundred digits overflows `float`. Both are ordinary JSON text that a parser accepts, and neither has a canonical form. Measured at `776475c` (tool 0.20.0) through the CLI, with a record built from a shipped example (`examples/du-vortoj-mark/df678b70810c.variorum.json`), its `extensions["variorum:conformance"]` declaring `core` and `attestation`, a signature the tool itself had written, and `extensions["probe:x"]` carrying the token `1e400`:

- **`validate` printed `OK — record conforms to Variorum 0.1 (core, attestation)` and exited `0`.** The record that the format calls conformant is one whose signature cannot be recomputed.
- **`verify` ended in a traceback**: `ValueError: NaN and Infinity are not permitted in JSON (RFC 8785 §3.2.2.3)`, raised from `_jcs_number` inside `canonicalise`, exit `1` as an uncaught exception. The same record without the token printed `OK — 1 attestation(s) verified over the JCS bytes of the record with 1 key(s)` and exited `0`, which is the control: the key, the signature and the record were all sound.
- **`sign`** over a `core` record (no attestation, so the record validates) carrying the token printed the serialiser's sentence with **no path** — `NaN and Infinity are not permitted in JSON (RFC 8785 §3.2.2.3)` — and exited `2` without writing, which is the right outcome in the wrong voice: it names neither the file nor the member.
- **`conform` over a one-vector suite** whose `jcs` vector's record carried the token ended in the same uncaught `ValueError`, exit `1`, instead of reporting a malformed suite. A `jcs` vector pins the exact bytes `ATT-6` signs (`CON-21`), and a record with no canonical form has none to pin.

The two shapes reach the tool by different routes, and both matter. A file can only deliver an overflow token (`1e400`, `-1e400`, or a long integer literal); `parse_json_document` already refuses `NaN`/`Infinity` as tokens (`CORE-17`). A program that builds a record in memory can hold `float("inf")` or a 400-digit `int` directly, and `sign` and `verify` accept records from either route.

The defect is a contradiction between two rules already in force, not a missing rule: `ATT-6` cannot be satisfied over bytes that do not exist, while `CON-8` keeps the *number* legal for a `core` record — RFC 7493 §2.2 states its range as a **SHOULD**, not a MUST. A validator that rejected the number outright would break `CON-8`; one that accepted the attestation beside it broke `ATT-6`.

## Options

1. **Leave it, and document that such a record is unverifiable.** Rejected: `validate` says `OK` and `verify` ends in a traceback — the tool contradicts itself about the same bytes, which is the class of defect ADRs 0032, 0034 and 0037 closed.
2. **Forbid the number in every record (a new `CORE-` rule).** Rejected: RFC 7493 §2.2 states the range as a recommendation, and `CON-8` forbids rejecting a record on the sole ground that a SHOULD was not followed. It would also make `core` stricter than the identity rules need: the digest of the artifact is unaffected by a number in `extensions`.
3. **State the obligation as a new rule identifier (`ATT-16`).** Rejected: the obligation is `ATT-6` already — the signature **MUST** be computed over the JCS serialisation, and a record for which none exists cannot carry one that is. A second identifier would restate the first, and the coverage contract would gain a rule whose only content is that another rule cannot be satisfied.
4. **Report it under `ATT-6`, at the four places that produce or read the bytes.** Chosen.

## Decision

- **`unrepresentable_number(value, path)`** walks a JSON value and returns the dotted path of the first number the canonical form cannot write — `extensions.x`, `extensions.x[1].y`, `recipe.parameters[0]` — or `None`. It refuses a non-finite `float` and an `int` that `float()` overflows; it accepts a number that merely loses precision, because JCS defines that double (`2**53 + 1` is canonical, and a test pins it) and `bool` is not a number here.
- **`canonical_form_problem(record)`** removes the top-level `attestation` — the member `ATT-6` removes, so a number inside it cannot make the signed bytes disappear — and returns one sentence, or `None`: *the number at `<path>` is not expressible as an IEEE 754 double, so there are no JCS bytes for a signature to cover (RFC 8785 §3.1)*.
- **The validator reports `ATT-6`.** `validate_attestation`, when the member is present and well-formed, adds `the record carries 'attestation' but <sentence>`. The record is then non-conformant, and the finding names the rule the record breaks and the member that breaks it. A `core` record without the member is untouched (`CON-8`).
- **`canonicalise` refuses before the serialiser runs**, raising `ValueError` with the same sentence — `_jcs_number` sees a value but not the path a reader can act on.
- **`verify_attestation` answers instead of raising**: it adds `ATT-6` and returns the report. `verify` reaches the same answer through `validate_record` first, so this guard is what keeps a direct caller of the function from ending in a traceback (ADR-0032's discipline, applied to the one function that produces the bytes).
- **`command_sign` prefixes the refusal with the path** and keeps exit `2`, writing nothing: the record may be conformant as `core`, so the refusal is about the attestation the command cannot produce, not about the record.
- **`load_vectors` treats a `jcs` vector whose record has no canonical form as a malformed suite** — `CON-21`, exit `2` — because a `jcs` vector pins the bytes `ATT-6` signs and a record with none has nothing to compare.
- **§6.3 gains one paragraph** stating the consequence, citing RFC 8785 §3.1/§3.2.2.3, RFC 7493 §2.2, `ATT-6` and `CON-8`. No rule identifier is added: the paragraph is the reasoning `ATT-6` already implies, and the coverage denominator stays `160`.

## Consequences

- **The measurement, before and after.** Before: `validate` exited `0` with `OK` over a record declaring `core` and `attestation` whose signed bytes do not exist; `verify` tracebacked; `sign` printed a pathless sentence; `conform` tracebacked over the vector. After: `validate` exits `1` with `[ATT-6]` naming `extensions.probe:x`; `verify` exits `1` with `[ATT-6]` and prints no `verified` line; `sign` exits `2` with the file and the member and leaves the bytes untouched (`sha256` identical before and after); `conform` exits `2` with `[CON-21] probe/jcs-overflow: a jcs vector's record has no canonical form — …`.
- **The bite proofs, one at a time, each restored byte for byte (`e724a422…`).** Removing the `validate_attestation` guard failed `test_a_record_that_claims_attestation_cannot` (1 failure). Removing the `canonicalise` guard failed six: both non-finite subcases, the 400-digit integer, the indexed path, and the `sign` command test. Removing the `verify_attestation` guard failed `test_verify_attestation_answers_rather_than_raising` (1 error; the CLI test still passes through the validator, which is why the guard is described as the primitive's own answer). Removing the `load_vectors` guard failed the `jcs` suite test (1 error).
- **`TOOL_VERSION` 0.20.0 → 0.21.0; 377 → 388 tests; eleven new ones.** No vector, schema assertion, example, conformance class or rule identifier changes; `conform --coverage` stays 279/279 with `114/160` referenced, `46` exempt, `0` uncovered.
- **The limitations, stated rather than fixed.** Only the first unwritable number is named; a second one is a second edit. The check covers numbers, not every way two JCS implementations can disagree. A consumer whose parser maps `1e400` onto a big-decimal type holds a value for which no JCS bytes exist either — the refusal is available to it under the same reasoning, but this repository implements only the reference tool. And `float(value)` on an int distinguishes overflow from precision loss, not from *meaning*: a 400-digit integer and `2**53 + 1` are both accepted by the parser and only the first is refused, which is what RFC 7493 §2.2 says.
