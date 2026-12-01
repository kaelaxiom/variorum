# ADR-0023 — The canonicaliser is JCS, not `json.dumps`

**Status:** accepted
**Date:** 2026-11-30

## Context

`ATT-6` says the signature covers "the JSON Canonicalization Scheme (JCS, RFC 8785) serialization of the record with the `attestation` member removed", and `ATT-7` says "no other transformation is permitted: no key ordering, no whitespace normalisation, no numeric reformatting beyond what JCS specifies".

The implementation was one line:

```python
json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
```

with a comment claiming it "matches JCS for the value types this specification permits (no floats are used for identifiers, and timestamps are strings)". The parenthetical is true of identifiers and false of the format: `recipe.parameters` is an open object, and the first thing a generative recipe puts in it is a number with a fractional part. Where the two differ:

- **Numbers.** Python writes `1e-07` where ECMAScript writes `1e-7`; it prints an integer exactly where ECMAScript prints the double the text parses to. A record carrying `{"steps": 100000000000000000000}` or `{"temperature": 1e-7}` canonicalises to different bytes in this tool and in any JavaScript implementation — both self-consistent, both "JCS" as far as each was written, and the signatures do not verify across them.
- **Property order.** `sort_keys=True` sorts by Unicode code point. RFC 8785 §3.2.3 sorts property names as arrays of UTF-16 code units, and the two orders disagree as soon as a name holds a character above U+FFFF: `"\uffff"` precedes `"\U00010000"` by code point and follows it in UTF-16. An extension key or a `parameters` name may hold an emoji.

Neither divergence is visible in this repository's own fixtures — the one `jcs` vector has no float and no astral key — which is exactly why it survived: the failure appears only when a record meets a second implementation.

## Options

1. **Keep `json.dumps` and document the float restriction.** Rejected: the format does not forbid floats in `parameters`, so the restriction would be a rule the specification does not state, enforced by one implementation and invisible to every other. It would also have to forbid astral characters in member names, which JSON permits.
2. **Delegate to a JCS package (test-only or optional).** Rejected on the same constraint as ADR-0022: `tools/` carries no dependencies, and canonicalisation is not a test-time concern — it is what a signature is computed over.
3. **Write the serialiser out, number algorithm included.** Chosen.

## Decision

- **`canonicalise` recurses explicitly.** Objects are emitted with their names sorted by `name.encode("utf-16-be")`; arrays keep order; strings go through `json.dumps(..., ensure_ascii=False)`, which escapes exactly what ECMAScript escapes; booleans and null are literals; numbers go through `_jcs_number`.
- **`_jcs_number` implements ECMAScript §7.1.12.1.** It takes the shortest round-tripping representation Python already produces, then lays it out under the four rules JCS borrows from ECMAScript: plain digits when the decimal point falls inside 21 digits, a decimal form when it falls between 0 and 21, `0.000…` down to the −6 boundary, and the exponent form beyond it with `e+`/`e-` and no zero padding.
- **Integers beyond ±(2^53 − 1) are rendered as the double they parse to**, because RFC 8785 note 2 says extended precision is not considered. Rendering them exactly would sign bytes no ECMAScript implementation produces.
- **`NaN` and `Infinity` are refused**, as RFC 8785 §3.2.2.3 requires ("occurrences of NaN or Infinity MUST cause a compliant JCS implementation to terminate with an appropriate error"), and so is an object whose member names are not strings.
- **The RFC's own samples are the test.** `tests/test_attestation.py::JcsNumberTests` applies all 24 rows of RFC 8785 Appendix B — the IEEE 754 double in hex, and the text ECMAScript writes for it — and `JcsSerialisationTests` reproduces the §3.2.2 object as §3.2.3 serialises it, character for character. Neither test derives its expectation from the implementation.

## Consequences

- **No shipped signature changes.** No record under `examples/` and no vector carries a signature that verifies — the `attestation` vectors are shape vectors, and the one `jcs` vector holds no number but `1` and no astral name, so its canonical bytes are identical before and after.
- **A record with a float now signs the same bytes everywhere.** That is the point: `{"temperature": 0.7}` is unchanged, `1e-7` is now `1e-7` and not `1e-07`.
- **The comment that claimed equivalence is gone**, replaced by a serialiser that earns it. `tests/test_docs.py` cannot read prose; the RFC table can.
- **Cost:** about forty lines and a test table, and a canonicalisation that is Python's `repr` plus a layout pass — the shortest-representation step is delegated to CPython, which implements the same shortest-round-trip rule ECMAScript specifies.

## What this ADR does not do

- **It does not change the record format.** No member, no rule id: 109/152 rules referenced, 43 exempted, 0 uncovered.
- **It does not implement JCS for values JSON cannot hold.** A Python `set`, a `bytes`, a non-string key and a lone surrogate are refused with a sentence rather than serialised, because a record is parsed JSON and none of them survives the parse.
- **It does not make the old bytes verifiable.** Any signature produced by the previous implementation over a record carrying a float or an astral member name would not verify anywhere else; none exists in this repository, and that is luck, not design.
