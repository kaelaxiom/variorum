# ADR-0042 — A key member the tool cannot read names the file it came from

**Status:** accepted
**Date:** 2026-12-10

## Context

ADR-0034 gave every *reader* one sentence naming the path when the tool cannot open or decode a file, and ADR-0041 gave the writing side the same shape. `load_jwk` follows the discipline: `not a file`, `a JWK is a JSON object`, `a key for this tool must be an Ed25519 JWK`, `'kid' must be a string` all begin with the path. The one member reader did not: `_ed25519_member`, which turns `x` or `d` into thirty-two bytes, raised three sentences that named the member and never the file — `a JWK for Ed25519 needs 'x' as a base64url string`, `'x' is not base64url: …`, `'x' must decode to 32 bytes, not 16`.

Measured at `d8db60e` (tool 0.22.0) through the CLI, in a scratch directory, over the shapes a key file can carry a member defect in.

- **`verify`**: four shapes — `x` missing, `x` not a string, `x` not base64url, `x` decoding to three bytes — each printed its sentence with no file and exited `2`.
- **`sign`**: six shapes — `d` missing, `d` not a string, `d` not base64url, `d` decoding to three bytes, and a valid `d` beside an `x` that is not a string or is three bytes (the third call site, the check that `x` is the public key of `d`) — each printed its sentence with no file and exited `2`, and the record was not modified.
- **`verify` holding two keys, a good one and a broken one**, printed `'x' must decode to 32 bytes, not 3` and exited `2`: the reader could not tell which of the two arguments to look at.
- **The controls**: a key with a repeated member name, one that is not JSON and one that is UTF-16 each already named the path (`dup.jwk: duplicate member name 'kty'`, `notjson.jwk: not valid JSON — …`, `utf16.jwk: not valid UTF-8 — …`), all exit `2`, and a well-formed key signs and verifies. So the family under measure is exactly the six member shapes, not the file shapes around them.

The defect is the one ADR-0034 named: a message from a reference implementation is part of the format's usability, and a sentence that does not name the file is a sentence about an exception rather than about the thing the person can open.

## Options

1. **Leave it and document that a member defect names no file.** Rejected: `verify` takes several `--key` arguments, so the sentence is ambiguous by construction, and `load_jwk` already names the path for every other defect in the same file — the tool would speak two dialects about one JWK.
2. **Catch at the two loaders (`load_verification_key`, `load_signing_key`) and re-raise with the path.** Rejected: that is the catch-at-each-call-site shape ADR-0034 replaced. A third loader, or a future caller inside the same module, would forget, and the sentence would be assembled in more than one place.
3. **Move the member checks into `load_jwk`, so every refusal there names the path.** Rejected: which member is required depends on the half being read. A public JWK carries no `d`, and typing both members at load time would refuse a public key for the absence of a private one — the load function cannot decide without the caller's intent.
4. **Give `_ed25519_member` the path its three callers already hold, and prefix each refusal with it.** Chosen.

## Decision

- **`_ed25519_member(document, name, source)`** takes the path the document was read from and prefixes all three refusals with it: `<path>: a JWK for Ed25519 needs 'x' as a base64url string`, `<path>: 'x' is not base64url: <reason>`, `<path>: 'x' must decode to 32 bytes, not <n>`. The shape is `load_jwk`'s — `<path>: <sentence>` — so one file is described one way.
- **The three call sites pass the path they already hold**: `load_verification_key` for `x`, `load_signing_key` for `d` and for the `x` it compares against the derived public key. No other call site exists, and the parameter is required, so a future caller must supply one.
- **No rule identifier, vector, schema assertion or conformance class changes.** This is a property of the reference implementation, as ADR-0034's sentence and ADR-0041's writer are; the coverage denominator stays `160`.

## Consequences

- **The measurement, before and after.** Before, ten shapes across `verify` and `sign` printed a sentence with no path, and the two-key case did not say which key had failed. After, the same ten print `x-short.jwk: 'x' must decode to 32 bytes, not 3`, `d-not-b64.jwk: 'd' is not base64url: Only base64 data is allowed`, `d-missing.jwk: a JWK for Ed25519 needs 'd' as a base64url string` and so on, all exit `2`; the two-key case prints the broken path; and the control still signs and prints `OK — 1 attestation(s) verified over the JCS bytes of the record with 1 key(s)`.
- **The bite proofs, one message at a time, each restored byte for byte (`f684b5d9…`).** Removing `{source}: ` from the "needs … as a base64url string" message failed five tests (both the public and the private shape tests, both subtests of each, and the valid-`d`/malformed-`x` test). Removing it from the "is not base64url" message failed two — exactly the two subtests that reach that branch. Removing it from the "must decode to 32 bytes" message failed five (three load tests, the valid-`d` case, and the `sign` command test, whose broken key is three bytes).
- **`TOOL_VERSION` 0.22.0 → 0.22.1; 397 → 402 tests; five new ones.** `KeyMemberSentenceTests` holds the public shapes, the private shapes, the valid-`d`/malformed-`x` site, the two-key `verify` and the `sign` command; `KeyFileTests`' existing assertions are substrings and were satisfied unchanged. No vector, schema assertion, example, rule identifier or coverage number moves: `conform --coverage` stays 279/279 with `114/160` referenced, `46` exempt, `0` uncovered.
- **The limitations, stated rather than fixed.** The path is the one the caller read the file from; a document that arrived some other way would need a label, and the parameter makes that a decision rather than a default. `_ed25519_member` is private, so nothing fails if a future refusal added inside it omits the prefix — the test measures the three messages that exist, not the function's shape. And the sentence names the file, not the key's `kid`: two JWK files carrying the same member defect are told apart by path only, which is the argument an operator already has.
