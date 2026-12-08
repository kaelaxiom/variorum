# ADR-0037 — A document with no single reading is not a record

**Status:** accepted
**Date:** 2026-12-08

## Context

Every record the reference tool reads arrives through Python's `json.loads`, and that parser accepts three documents that no reader can hold one value for:

1. **`NaN`, `Infinity` and `-Infinity`.** Python's extension. RFC 8259 §6's grammar has no production for them, so a file carrying one is not a JSON document at all.
2. **A string holding an unpaired surrogate or a noncharacter.** `json.loads` decodes the escape `"\ud800"` to a lone surrogate in the `str`, and a noncharacter (U+FDD0–U+FDEF, and every code point whose two last hexadecimal digits are `FFFE` or `FFFF`) is ordinary text that UTF-8 encodes without complaint. Both are valid JSON text; I-JSON forbids both (RFC 7493 §2.1), and RFC 8259 §8.1 says the behaviour of a lone surrogate is unpredictable.
3. **An object that repeats a member name.** RFC 8259 §4 leaves the value to the receiver — Python keeps the last one — and I-JSON forbids the repetition (RFC 7493 §2.3).

Why this is a defect of the format and not a parser preference: `ATT-6` signs the JCS bytes of the record, and RFC 8785 §3.1 requires the data it canonicalises to be I-JSON. A shape I-JSON forbids has no canonical form, so a signature over it is a signature over a document whose bytes are defined by whichever reader you ask. Two implementations that resolve a repetition differently sign, or verify, two different records from one file.

Nothing in the specification forbade the second and third shapes. `CORE-1` says a record is "a JSON object encoded in UTF-8", and a duplicate name and a noncharacter are both: a noncharacter is valid UTF-8 (`EF BF BF` is U+FFFF) and valid JSON, and a repeated name is valid JSON however many times it appears. Only the first shape was covered, and only because a file that is not JSON is not a JSON object.

Measured at `5d219a8` through the CLI, over one signed record — `examples/la-enpenso-shot-01/b0d1bfac8fc9.variorum.json`, declaring the `attestation` class and carrying a genuine signature that `verify` accepts — with each shape injected into those same bytes:

| shape | `validate` | `verify` | `sign` |
|---|---|---|---|
| `"probe": NaN` | exit `0`, `OK` | **traceback**, `ValueError: NaN and Infinity are not permitted in JSON (RFC 8785 §3.2.2.3)` from `_jcs_number` | exit `2`, the canonicaliser's message, no file |
| `"probe": "\ud800"` | exit `0`, `OK` | **traceback**, `ValueError: the record holds a string that is not valid Unicode` from `canonicalise` | exit `2`, `the record holds a string that is not valid Unicode`, no file |
| `"id"` repeated (the true value last) | exit `0`, `OK` | **exit `0`, `OK — 1 attestation(s) verified over the JCS bytes of the record with 1 key(s)`** | exit `0`, writes a record in which the top-level `id` appears once where the input carried it twice |

The third row is the sharpest. The signature covers the JCS bytes of the *resolved* document, so a file that names `id` twice verifies against a signature over the record the last-wins parser imagined — and a reader that keeps the first value holds a different record under the same signature. No private key is needed to produce the file, and nothing in the output says the document had two readings.

## Options

1. **Leave it and document the divergence.** Rejected. The tool's answer is the format's evidence. A record that verifies in this implementation and nowhere else is worse than one refused, and the refusal is what tells the producer which bytes are the problem.
2. **One new rule per shape.** Rejected. The first shape is not a record shape: the file is not JSON, `CORE-1` already requires a JSON object, and the tool has always answered a syntax error with `not valid JSON` and no identifier. A rule for it would have to restate that the document is not a document, and every implementation would then owe a vector for "a file that is not JSON", which no record value can be.
3. **Check the shapes inside `validate_record`, member by member.** Rejected, and it cannot work for the repetition: by the time the function receives a record, `json.loads` has already collapsed the duplicate into one value, so the evidence is gone before the first rule runs. A string walk would work there, but the same walk is needed for the vector files, the exemption list and the JWKs, where no record rule governs; one check at the parser is one place instead of five.
4. **Refuse all three in one parser that every JSON input goes through, with one rule for the two shapes that are still JSON.** Chosen.

## Decision

- **`CORE-17`** (§5, beside `CORE-1`): a record MUST NOT contain duplicate member names, and MUST NOT contain an unpaired surrogate or a noncharacter in any member name or string value. The rationale cites RFC 8259 §4, RFC 7493 §2.1 and §2.3, and RFC 8785 §3.1, and states why the property belongs to the record and not to its parser. One rule for the two shapes because they are one property — a document that two I-JSON readers read differently — and one refusal; `CORE-1` is left untouched, because rewriting the format's most-cited rule to carry a condition that only a canonicalising reader meets would change what every existing citation means.
- **One parser, `parse_json_document(text, path)`.** It parses with `object_pairs_hook` (refusing a repeated name) and `parse_constant` (refusing a non-finite number), then walks the value once for an unpaired surrogate or a noncharacter. It raises `JsonDocumentError`, a `ValueError` carrying the rule it broke (`CORE-17`) or `None` for a token RFC 8259's grammar has no production for.
- **The five readers use it, and each maps the refusal to the contract it already had** ([ADR-0034](ADR-0034-an-unreadable-input-gets-a-sentence-naming-the-path.md)): `load_record` and `load_json_object` exit `1` — the record printing `[CORE-17]` in front of the sentence, an SPDX or CycloneDX document citing no record rule; `load_jwk` raises `ValueError`, exit `2`; `load_vectors` reports `CON-14` and `load_exemptions` `CON-24`, each with the sentence. A hook compares member names **after** JSON unescaping, so `"id"` and `"\u0069d"` are one name and the repetition is caught.
- **The rule is exempt from the vector suite with the ground `producer`.** A vector's record is a JSON value inside the vector file, and the parser that reads the suite has already resolved the repetition by the time a vector exists; the string shapes survive that parse, but a vector cannot hold them either, because the vector file that carried a lone surrogate would itself be the document under test. Deciding the rule needs a vector kind that carries raw text (`CON-22`), which the suite does not have. The shape is a producer defect: the reader who meets it is holding bytes no signature can bind, and the tool refuses them as it reads.
- **`TOOL_VERSION` 0.18.3 → 0.19.0.** A new rule and a behaviour change in every command that reads a record.

## Consequences

- **Before and after, re-derived from an exported tree at `5d219a8` and from the working tree, over the same three fixtures.** At `HEAD`, `validate` printed `OK` and exited `0` for all three and `verify` tracebacked on the first two and printed `OK` on the third; in the working tree, every command exits `1` with a sentence, no traceback, and `[CORE-17]` on the two shapes that are records. The forged-`id` file is refused by `validate`, `verify` and `sign` alike.
- **`tests/test_json_document.py`, eleven tests**, each shape end to end: the three tokens refused with no rule and with the token named; a record carrying one refused before validation; a duplicate at the top level and inside a nested object; an unpaired surrogate and a noncharacter, each naming the code point; a **paired** surrogate accepted, because an emoji is one code point once parsed and I-JSON forbids the escape, not the character; `verify` answering with a sentence where it used to traceback; a vector file that repeats `suite` reported as `CON-14`, a JWK that repeats `kty` as a usage error; and a conforming document returned unchanged.
- **The bite proof, one guard at a time, and the tool restored byte for byte.** Removing `parse_constant` failed six subtests (three tokens × the primitive and the command test); removing `object_pairs_hook` failed four (the two duplicate tests, the vector file and the JWK); removing the string walk failed three (the surrogate, the noncharacter and the `verify` sentence). The three together are the pre-change parser, and they failed all thirteen. `sha256` of the restored file: `1c1ff11a…`, identical to the copy taken before the mutations.
- **Counts:** 347 → 358 unit tests; 187 → 188 rule definitions; coverage `114/159` → `114/160` referenced, `45` → `46` exempt, `0` uncovered (114 + 46 = 160). The suite is unchanged at 270 vectors in fourteen groups, no record member, schema assertion, example or conformance class was added or removed, and all seven examples still validate.
- **The limitation, stated rather than hidden.** The check runs on the decoded text, so a record whose *bytes* are not UTF-8 is refused earlier by `read_text_file` with a different sentence, and a document encoded as UTF-16 is not read at all (`CORE-1` says UTF-8). A consumer that reads the file with a parser which resolves repetitions itself cannot apply `CORE-17` — the rule is a producer obligation for that reason, and the exemption says so. And the string walk covers member names and values; a noncharacter in the whitespace between tokens would be skipped by any JSON reader, which is why the rule does not speak of the document's text as a whole.
