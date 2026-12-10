# 06 — Attestation

Binding a record to its producer with a signature.

## 6.1 The attestation object

**ATT-1.** The `attestation` member, when present, MUST be an object or an array of objects (multiple signatures).

**ATT-2.** Each attestation object MUST carry `algorithm` and `signature`.

**ATT-3.** `signature` MUST be base64url without padding, as defined in RFC 4648 §5.

**ATT-4.** `keyid`, when present, is a string that identifies the signing key. Its distribution and resolution are out of scope.

## 6.2 Algorithms

| Identifier | Meaning |
|---|---|
| `ed25519` | EdDSA over Ed25519 |
| `ecdsa-p256-sha256` | ECDSA P-256 with SHA-256 |
| `rsa-pss-sha256` | RSASSA-PSS with SHA-256 |

**ATT-5.** An algorithm not in this table MUST be treated as unsupported. A verifier MUST NOT silently skip an attestation it cannot verify.

## 6.3 What is signed

**ATT-6.** The signature MUST be computed over the JSON Canonicalization Scheme (JCS, RFC 8785) serialization of the record with the `attestation` member **removed**.

**ATT-7.** No other transformation is permitted: no key ordering, no whitespace normalisation, no numeric reformatting beyond what JCS specifies.

A number the canonical form cannot write leaves no bytes for `ATT-6` to cover. RFC 8785 §3.1 requires the data it canonicalises to be expressible in I-JSON; RFC 7493 §2.2 recommends that a number stay within an IEEE 754 double, and RFC 8785 §3.2.2.3 requires a canonicaliser to stop on `NaN` and `Infinity` rather than write one. A token such as `1e400`, and an integer beyond the double's range, name a value no double holds, so a record carrying `attestation` beside one cannot conform (`ATT-6`). The number alone is not a defect: RFC 7493 §2.2 states a recommendation, `CON-8` forbids rejecting a record on a recommendation alone, and a `core` record may carry the number — what cannot exist is the attestation beside it.

Rationale: signing the record-minus-attestation makes the signature self-contained and order-independent. Signing the artifact instead would say nothing about the claims; signing the whole record including a placeholder attestation would create a chicken-and-egg problem with no benefit.

## 6.4 Verification procedure

**ATT-13.** A verifier MUST fail when the artifact is available and its bytes do not match `artifact.digest`: the record then describes different bytes, and no signature over the record can change which bytes it names. A verifier given no artifact MUST NOT claim the digest was verified (`ATT-12`).

The remaining steps are applications of rules stated elsewhere, performed in this order:

1. Recompute the artifact digest when the artifact is available (`ID-3`); a mismatch is a failure under `ATT-13`.
2. Check that `id` equals `urn:variorum:sha256:` followed by the digest's hexadecimal component (`ID-8`).
3. Remove `attestation` from the record (`ATT-6`).
4. Serialise the result with JCS (`ATT-6`, `ATT-7`).
5. Verify each signature over those bytes, failing when any does not verify (`ATT-8`).

**ATT-8.** A verifier MUST fail if any declared attestation does not verify. Partial verification MUST be reported explicitly and MUST NOT be presented as a valid record.

**ATT-15.** An `ed25519` verifier MUST treat a public key of small order — a point whose eightfold sum is the identity — as not verifying.

Rationale: key generation produces a multiple of the base point, and the base point has prime order, so no conforming signer produces such a key. The identity point in particular accepts the signature `(identity, 0)` over every message: a verifier that accepted it would report a signature nobody made.

## 6.5 Multiple signatures

**ATT-9.** When `attestation` is an array, each element MUST verify independently against the same canonical bytes.

**ATT-10.** Two signatures do not imply agreement between signers beyond the shared bytes they signed. Consumers MUST NOT infer endorsement.

## 6.6 What attestation does not establish

**ATT-11.** An attestation establishes that the holder of a key asserted the record's contents. It does not establish that the contents are true, that the artifact is lawful, or that the artifact was produced by the claimed tool.

**ATT-12.** A consumer MUST NOT describe an attested record as "verified" without stating what was verified: the signature, the digest, or both.

**ATT-14.** A consumer SHOULD require attestation when the record's claims carry consequences. A record is an assertion by whoever hands it over; `attestation` is what makes the assertion attributable to a key holder, and its absence is not a defect in a record (`ATT-1`) but a fact a consumer weighs.

The distinction is not pedantry. A signed record that claims a model generated an image proves only that someone with a key made that claim.

## 6.7 Key material, and what an implementation owes

A record names a key and never carries one: `keyid` is a label (`ATT-4`), and its distribution and resolution are out of scope. Three obligations follow for a verifier, and each is a rule already stated above rather than a new one.

- **The key arrives out of band.** A record is portable and a key is not. A verifier is given the key by the same channel that told it to trust the signer, and no member of the record resolves one.
- **An algorithm it cannot perform is a failure, not a skip.** §6.2 lists three. An implementation may perform fewer; what it may not do is treat the others as absent. `ATT-5` refuses an algorithm outside the table, and `ATT-8` requires a failure when a declared attestation does not verify — an algorithm the implementation did not perform is one it did not verify.
- **Absence is not a violation.** `ATT-1` constrains the member when it is present. A record that makes no signature claim has nothing to verify, which is a different answer from a signature that failed — and a verifier that reports its answers separately keeps the two apart (`ATT-12`).

The reference tool takes an Ed25519 key as a JWK (RFC 8037) on each invocation, performs the `ed25519` algorithm of §6.2, reports the other two as unverified rather than checking them, compares the artifact's digest when one is supplied (`ATT-13`), and computes the bytes `ATT-6` defines with its own JCS serialiser rather than with a substitute ([ADR-0022](../docs/adr/ADR-0022-attestation-is-performed-in-the-standard-library.md), [ADR-0023](../docs/adr/ADR-0023-the-canonicaliser-is-jcs-not-json-dumps.md)).
