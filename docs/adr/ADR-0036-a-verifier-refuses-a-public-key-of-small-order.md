# ADR-0036 — A verifier refuses a public key of small order

**Status:** accepted
**Date:** 2026-12-07

## Context

`attestation` exists so that a claim is attributable to a key holder. The reference tool verifies `ed25519` signatures with Ed25519 written out in `tools/variorum.py` (ADR-0022), following RFC 8032 §5.1.7: decode the public key and the commitment, decode `S` and check that it is smaller than the group order, then check `[S]B = R + [k]A` — the cofactorless form the RFC calls sufficient.

That procedure says nothing about the *order* of the points it decodes, and the encoding of a small-order point is canonical: `y = 1` gives the identity and `y = p − 1` gives a point of order two. Both decode. The verification equation then behaves as the group law requires, and with the identity as the public key it holds for the signature `(R = identity, S = 0)` over **every** message, because `[0]B = identity = identity + [k]·identity` whatever `k` is.

Measured at `70ea8e5`: the shipped example record `examples/du-vortoj-mark/df678b70810c.variorum.json`, carrying `{"algorithm": "ed25519", "signature": base64url(identity ‖ 0)}`, checked against a JWK whose `x` is the identity, printed

```
OK — 1 attestation(s) verified over the JCS bytes of the record with 1 key(s)
```

and exited `0`. No private key was involved. At the primitive, over a five-message probe (`b""`, `b"hello"`, `b'{"anything": true}'`, `b"b"`, `b"d"`), `ed25519_verify(identity, message, identity ‖ 0)` returned `True` for all five; the order-two key (`y = p − 1`) returned `True` for four of them — `b"hello"`, `b'{"anything": true}'`, `b"b"` and `b"d"`, every message whose challenge is even — and `False` for `b""`, the one whose challenge is odd. An attacker who can supply the key therefore writes a signature nobody made, and the tool reports it as verified.

Key generation cannot produce such a key: RFC 8032 §5.1.5 returns `[s]B` for a clamped, non-zero `s`, and the base point has prime order `L`. The identity is `[0]B`, which the clamp excludes; the other small-order points are not multiples of `B` at all. The format's rule for an algorithm it cannot perform is a failure (`ATT-5`), and its rule for a signature that does not verify is a failure (`ATT-8`); nothing said what a key that no signer can hold means.

## Options

1. **Leave it.** Rejected. The tool's answer is the format's evidence: a record that carries a signature nobody made would print `OK`, and `ATT-12` forbids calling a record verified without saying what was verified — here there was nothing to verify and the tool said there was.
2. **Refuse the JWK when it is loaded** (`load_verification_key` raises, exit `2`). Rejected. A key file whose `x` is a canonical 32-byte point is well-formed as a JWK; the answer "this attestation does not verify" is `ATT-8`'s, exit `1`, and it should not become a usage error about the file. The primitive also has callers that do not go through the CLI, and a key check in the loader would leave `ed25519_verify` willing to accept the identity.
3. **Require every key to be a point of the prime-order subgroup** (`[L]A = identity`, which also rejects the identity and any mixed-order point). Considered and not required: it rejects a class no signer produces and no demonstrated forgery needs, at the cost of a second full scalar multiplication on every check. The rule states the case that verifies without a private key; a later revision can widen it with its own measurement.
4. **Refuse a public key of small order inside `ed25519_verify`** (`[8]A = identity`). Chosen. One multiplication by the cofactor, the same shape as the decoding refusals already there, and it reaches every caller of the primitive.

## Decision

- **`ATT-15`** (§6.4): an `ed25519` verifier MUST treat a public key of small order — a point whose eightfold sum is the identity — as not verifying. The rule sits beside `ATT-8`, because both say what a verifier must refuse; its rationale records why key generation never yields such a point and what the identity accepts.
- **The check lives in `ed25519_verify`**, after decoding `A` and before the equation: `if a is None or _ed25519_has_small_order(a): return False`. `_ed25519_has_small_order` computes `[8]P` with the arithmetic already present and compares its encoding with `ED25519_IDENTITY`.
- **A refusal is an ordinary verification failure.** `verify` prints `[ATT-8] attestation[0] does not verify: the signature was not made over these bytes by a supplied key` and exits `1`; there is no new message and no new exit code.
- **The rule is exempt from the vector suite with the ground `signing key`**, for the reason that keeps `ATT-8` and `ATT-9` out: a vector describes one record and carries no key material, and the property is of the key, not of the record.

## Consequences

- **Through the CLI at `HEAD`, the forged record was accepted; after the change it is refused.** The same record and the same JWK now exit `1` with `[ATT-8]`, and the tool prints no `verified` line. The primitive refuses the identity and the order-two key over every message tried, and still accepts every RFC 8032 §7.1 vector.
- **Three tests, and they were proved to bite.** `Ed25519Tests.test_a_public_key_of_small_order_is_refused` (two keys × three messages, asserting first that both encodings decode, so the refusal is about order and not shape) and `test_the_base_point_is_not_of_small_order`; `VerifyCommandTests.test_a_key_of_small_order_verifies_nothing` builds the forged record and the identity JWK and asserts exit `1`, `[ATT-8]`, and that the success line is absent. Restoring `if a is None:` failed three subtests — both keys in the primitive test and `1 != 0` in the command test — and the file was restored byte for byte (`cmp`).
- **The limitation, stated rather than hidden.** A key outside the prime-order subgroup but not of small order (a mixed-order point) is still accepted; no signature can be forged under one without the private key of its prime-order component, and option 3 records what widening it would cost. A key of small order is refused, which is the class that verifies without a private key.
- **The format did not change shape.** No record member, schema assertion, vector, example or conformance class was added or removed; the coverage contract's denominator grew by the new rule: `114/159` referenced, `45` exempt, `0` uncovered (114 + 45 = 159). `TOOL_VERSION` 0.18.2 → 0.18.3; tests 344 → 347.
