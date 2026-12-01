# ADR-0022 — Attestation is performed, in the standard library

**Status:** accepted
**Date:** 2026-11-30

## Context

Section 06 specifies attestation in full: three algorithms (`ATT-5`), JCS over the record minus `attestation` (`ATT-6`, `ATT-7`), and a five-step verification procedure (§6.4) whose fourth step is "verify each signature over those bytes". The reference tool had a `verify` command that performed none of it.

What it did instead was worse than a gap. It imported `cryptography` when the package happened to be installed, then reported `ATT-0` — an identifier the specification has never defined — and returned early; when the package was absent it reported `ATT-0` again. It also reported `ATT-1` for a record that carried no `attestation` at all, which `ATT-1` does not forbid: the rule constrains the member "when present". So `variorum verify` could not exit `0` for any input, cited a rule that does not exist, and told a conformant unsigned record that it violated a rule about signed ones. `CHANGELOG`'s first entry had recorded the gap honestly ("signing and verification are specified but not implemented in the CLI (needs a key distribution story first)"), and a documented gap is still a command that lies about why it failed.

Two constraints bound the answer:

- **`tools/` carries no dependencies** (AGENTS.md). "A standard whose reference implementation needs a package manager is a standard nobody runs", and a verifier that refuses to run on a bare Python install is the same defect one level down.
- **No key distribution exists, by design.** `ATT-4` puts `keyid`'s distribution and resolution out of scope. Whatever the tool does, the key arrives from the caller.

## Options

1. **Keep `cryptography` as an optional dependency and implement all three algorithms with it.** Rejected on the first constraint, and on a second: the command would work on the machines where a package happened to be installed and fail on the ones where it did not, which is the kind of conditional behaviour a reference implementation exists to remove.
2. **Verify only, and leave signing to the reader's library.** Rejected: nothing in the repository would produce an attestation to verify. The vectors carry signatures that are well-formed strings, no example is signed, and the verification path would be exercised only by fixtures written by the same hand — a test of the verifier against itself.
3. **Perform all three algorithms in the standard library.** Rejected: P-256 needs its own field and scalar arithmetic and RSA-PSS needs `MGF1`, PSS encoding and a key parser for a modulus, all of them written out and each of them needing its own published test vectors. The record format does not privilege any of the three, and Ed25519 is the one this project's adjacent work (C2PA's claim signature, the Suno provenance assertion in the `echo-language` case study) actually meets.
4. **Perform Ed25519 only, refuse the other two by name, and supply keys as JWK files.** Chosen.

## Decision

- **Ed25519 is implemented in `tools/variorum.py`** from RFC 8032 §5.1: extended coordinates, the unified addition formula for `a = -1`, the clamped scalar, deterministic nonces. It is checked against that RFC's own §7.1 vectors — TEST 1, TEST 2, TEST 3 and TEST SHA(abc), each asserting the derived public key, the exact signature over the published message, and its verification.
- **An algorithm in §6.2's table that this implementation does not perform is a failure, not a skip.** `ATT-8` requires a verifier to fail when a declared attestation does not verify; an algorithm it cannot perform is one it did not verify, and reporting `OK` would make the tool's silence look like a signature. The message names the algorithm and says it is not performed.
- **Keys are JWK files (RFC 8037), supplied on every invocation.** `kty: "OKP"`, `crv: "Ed25519"`, `x` for the public key, `d` for the seed, `kid` optional. A JWK is a published format, is JSON, and needs no parser that this repository would have to invent. `keyid` in a record selects among labelled keys; a key without a `kid` is a candidate for every signature, because a caller handing over one bare key has already said which key matters.
- **`variorum sign` exists**, because a verifier with nothing to verify is untested. It validates the record first (signing a record the specification rejects would attest to a claim no validator accepts) and preserves any existing signature by appending to the array instead of replacing it — the canonical bytes exclude the whole `attestation` member, so a second signature does not invalidate the first (§6.5).
- **`variorum keygen` exists**, writes mode `0600`, refuses to overwrite, and never prints the private key: a key written to a terminal or a log is a key disclosed. It prints the path and the public key, which is what a verifier needs.
- **`verify` answers three things, like the bridge checks.** `0` the record is valid and every declared attestation verified; `1` it is not, including an algorithm this implementation does not perform; `2` there is nothing to verify — no attestation, or no key supplied. The absence of an attestation is not a rule violation and is no longer reported as one.

## Consequences

- **Tools:** `TOOL_VERSION` 0.14.0. `verify` performs §6.4 steps 3–5 and leaves steps 1–2 to `validate_record`, which already recomputes the digest when `--artifact` is given (`ID-3`) and compares `id` (`ID-7`).
- **Tests:** `tests/test_attestation.py` — the RFC 8032 §7.1 vectors and the RFC 8785 Appendix B samples, the JWK checks, `keygen`'s permissions, refusals and `--public-out`, and the three answers of `verify` end to end through `command_sign` and `command_verify`.
- **Spec:** §6.7 states what a verifier owes when the key arrives out of band, and cites `ATT-5`, `ATT-8` and `ATT-12` rather than adding a rule. One vector was added — `attestation/claim-must-not-be-null`, a reject for an explicit `null` under the key, which the tool had read as absence (the `dict.get()` defect MEMORY records from 2026-11-27) while `ATT-1` constrains the member "when present". The suite moves to 230 vectors; coverage stays 109/152 referenced, 43 exempt, 0 uncovered, because `ATT-1` was already cited.
- **Exemptions:** `ATT-8` and `ATT-9` stay exempt from the *suite* — a vector describes one record and carries no key — and their reasons now name `variorum verify`, as `SPDX-7` and `CYC-8` name their commands.
- **A defect found while wiring the command:** `file_digest` opened the path without checking it, so `validate --artifact /nope` ended in a traceback where `load_record` already produced a sentence. It now raises the same `<path>: not a file`, and one test holds it.

## What this ADR does not do

- **It does not make the tool a hardened signer.** Python's big integers are not constant-time; the arithmetic here is a reference implementation, and a producer whose signing key is valuable should sign with a reviewed library and use this tool to verify. Verification handles public data only. The tool's docstring says both.
- **It does not implement `ecdsa-p256-sha256` or `rsa-pss-sha256`.** They remain in §6.2, and a record that declares one is reported as unverified rather than unsupported-by-the-format. A future implementation adds them without changing the record format.
- **It does not define key distribution.** `ATT-4` still says it is out of scope. The JWK file is an interchange the tool accepts, not a registry.
- **It does not add an attestation vector kind.** The suite could carry a test key and a vector that expects a verification verdict, but the vector contract (`CON-19`…`CON-23`) has three kinds and adding a fourth is a suite revision with its own decision. Until then the command and its tests are where `ATT-8` is performed, and the exemption says so.
