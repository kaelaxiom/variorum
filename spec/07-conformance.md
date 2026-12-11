# 07 — Conformance

What it means for a record, and for an implementation, to claim Variorum.

Conformance here is not a compliment. It is a testable statement with a name and a version.

## 7.1 Two targets

**CON-1.** A conformance claim MUST name its target: a **record** or an **implementation**. The rules for each are different and neither implies the other.

**CON-2.** A conformance claim MUST name the record format version it is made against (for example `0.1`).

A record can conform to the format while the program that wrote it is wrong; a program can be correct while emitting records that violate the rules elsewhere.

## 7.2 Record conformance

**CON-3.** A record conforms to `core` if and only if it satisfies every MUST rule that constrains a record in [00-overview.md](00-overview.md), [01-identity.md](01-identity.md), [02-scheme.md](02-scheme.md) and — when `state` is present — [05-state.md](05-state.md), and the two declaration rules of §7.2, `CON-5` and `CON-6`.

**CON-4.** A record conforms to `lineage`, `recipe` or `attestation` if and only if it conforms to `core` and carries the corresponding member satisfying every MUST rule of its section that constrains a record ([03-lineage.md](03-lineage.md), [04-recipe.md](04-recipe.md), [06-attestation.md](06-attestation.md)).

The member is what defines the class. A record without `recipe` is not a `recipe` record, whatever its producer intended.

**CON-5.** `extensions["variorum:conformance"]`, when present, MUST be an array of strings drawn from `core`, `lineage`, `recipe`, `attestation`.

**CON-6.** A record that declares a class other than `core` MUST carry the member that class requires. Declaring `lineage` without a `lineage` member is a validation error.

Rationale: a declaration a consumer can trust only saves work if it cannot be false. See [ADR-0007](../docs/adr/ADR-0007-declared-classes-must-be-backed.md).

**CON-7.** The classes a record satisfies are determined by its content, not by its declaration. A declaration MAY be incomplete; the highest satisfied class still describes the record.

**CON-8.** A record that violates only a SHOULD rule remains conformant. An implementation MUST NOT reject a record on the sole ground that a SHOULD was not followed.

See [ADR-0005](../docs/adr/ADR-0005-should-violations-are-warnings.md). Warnings are useful; they are not the contract.

## 7.3 Implementation conformance

Four levels, mirroring the record classes:

| Level | Requirement |
|---|---|
| `core` | Passes every vector of class `core` |
| `lineage` | Passes `core` plus every vector of class `lineage` |
| `recipe` | Passes `core` plus every vector of class `recipe` |
| `attestation` | Passes `core` plus every vector of class `attestation` |

Levels are not a ladder: an implementation may claim `recipe` without claiming `lineage`.

**CON-9.** An implementation claiming level `L` MUST accept every accept vector whose class is `L` or `core`, and MUST reject every reject vector of those classes. A vector carrying `bridge` is required only of implementations that claim that bridge; every other implementation MUST skip it rather than fail it.

**CON-10.** On a reject vector, the implementation MUST report at least one of the rule identifiers listed in the vector. Reporting additional rules is permitted.

**CON-11.** An implementation MUST NOT pass a reject vector by accident — that is, it MUST NOT reject a record for a reason absent from the specification, since its verdict would then disagree with every other implementation on some other record.

**CON-12.** An implementation MUST NOT alter the record it validates. Normalising a version string in flight (SCH-7) is a non-conformance even when the verdict is right.

**CON-13.** A conformance claim MUST name the suite version against which it was established, not only the record format version.

**CON-31.** An implementation MUST NOT report a record as conformant when the record's `variorum` names a record format version the implementation does not implement. For such a record it MUST answer that it cannot judge it, and the answer MUST name the format version or versions the implementation implements.

A version names the rules that decide a record, and an implementation holds the rules of the versions it implements. Applying one version's rules to a record written against another can accept what that other version rejects and reject what it accepts — a verdict about a document the record never claimed to be. `CON-3` says what record conformance means against this document's rules; this rule constrains the claim an implementation makes about a record whose own version it has not read, the same discipline `ATT-13` states for a digest a verifier was never given ([ADR-0044](../docs/adr/ADR-0044-an-implementation-does-not-certify-a-format-it-does-not-read.md)).

## 7.4 The vector suite

The suite lives in [`spec/vectors/`](vectors/README.md). It is data, not code: any implementation in any language can run it.

**CON-14.** A vector file MUST be a JSON object with `suite` (the suite version, currently `variorum-vectors/1`), `group` (a short name) and `vectors` (a non-empty array).

**CON-15.** Every vector MUST carry `name`, `class` and `expect`. `class` MUST be one of the four conformance classes.

**CON-16.** Every vector MUST carry either `record` — a complete JSON value — or `patch`, a JSON object merged shallowly onto the file's `base` member. A vector carrying neither, or a `patch` in a file without `base`, is a suite error.

Shallow means exactly that: a `patch` key replaces the whole value at that key. Nested objects are not merged.

**CON-17.** `expect.valid` MUST be a boolean. When it is `false`, `expect.rules` MUST be a non-empty array of rule identifiers.

**CON-18.** Vector names MUST be unique across the whole suite, so that a failure can be cited in a bug report without ambiguity.

**CON-19.** A vector MAY carry `artifact`, a path relative to the vector file. The runner MUST resolve it and validate the record against those bytes. When the vector also sets `fixture` to `true`, the record's `artifact.digest` and `artifact.size` MUST equal the file's; the runner MUST verify this and treat a mismatch as a **stale suite** error (exit code 2), never as a pass or a failure of the record. A vector whose fixture moved must be repaired, not interpreted.

**CON-20.** A vector of kind `graph` MUST carry `records` (an array of complete records) and `expect.acyclic` (a boolean) instead of `record`. It tests graph-level rules that no single record can decide, currently LIN-7.

**CON-21.** A vector of kind `jcs` MUST carry `record` and `expect.jcs`, the exact UTF-8 string produced by the JSON Canonicalization Scheme (RFC 8785) of the record with `attestation` removed. It fixes the bytes a signature covers (ATT-6, ATT-7).

**CON-22.** `kind`, when present, MUST be one of `record`, `graph`, `jcs`. When absent it is `record`.

An extension bridge contributes vectors of its own. They live in the same suite and are marked so that a runner which does not implement the bridge can skip them honestly instead of failing them ([ADR-0010](../docs/adr/ADR-0010-bridge-rules-are-conformance-rules.md)).

**CON-28.** A vector MAY carry `bridge`, naming the extension bridge it exercises. Its value MUST equal the extension key the bridge defines — for example `variorum:semver` or `variorum:c2pa`. A bridge vector carries a `class` like any other, and is obligatory only for implementations that claim that bridge (`CON-9`).

The suite exercises the reference implementation. The repository also publishes [`schema/variorum.schema.json`](../schema/variorum.schema.json), the same contract rendered as JSON Schema 2020-12, and the two renderings must not disagree about which records are admissible.

**CON-30.** The JSON Schema published with a record format version MUST accept every record that conforms to that version. A record the schema rejects is a defect in the schema, not in the record.

The converse is not a rule and cannot be. A JSON Schema cannot recompute a digest (`ID-3`), compare two members of one record (`STA-7`), or parse a foreign grammar such as SemVer's (`SEM-3`), so the schema encodes the structural rules and leaves the rest to an implementation: a record that passes the schema has not thereby been shown to conform, and a consumer that needs a verdict runs the suite. `tests/test_schema_vectors.py` measures both halves — it applies the schema to every accept vector and every shipped example, and it declares, in `SCHEMA_ENFORCED`, each rule the schema decides completely, which a reject vector then proves.

## 7.5 Running the suite

```
python3 tools/variorum.py conform [--vectors <dir>] [--coverage] [--verbose]
```

**CON-23.** The runner MUST exit `0` when every vector passes, `1` when any vector fails, and `2` when the suite itself is malformed or stale.

`--coverage` additionally reports which rule identifiers of sections 00–06 and of the extension bridges under `spec/90-extensions/` are exercised by the suite and fails (exit `1`) when a rule is neither referenced nor exempted, or when an exemption names a rule a vector already cites — the reason would claim that no record can decide a rule one does (CON-25, [ADR-0026](../docs/adr/ADR-0026-an-exemption-a-vector-decides-is-stale.md)).

**CON-29.** A conformance report MUST account for every vector in the suite: each one passed, failed or skipped, and a skipped vector MUST name whether its class or its bridge was not claimed (CON-9). A reporting implementation MAY produce the accounting on request rather than by default, but MUST NOT state a pass total without the vectors it did not run.

`--verbose` prints that accounting: the suite's **profile**, computed from the vectors themselves — one line per class separating the vectors every implementation at that level runs from those that also need a bridge claim, one line per bridge with the classes it spans, and one line reconciling a claim of `core` with no bridge against the suite total — followed by the provenance of every failing vector. The profile describes the suite and a claim, not the run; printing it when everything passes is the point, because a report that only appears on failure cannot say what a green pass skipped ([ADR-0018](../docs/adr/ADR-0018-a-conformance-report-accounts-for-what-it-skipped.md)).

## 7.6 Coverage

**CON-24.** Every rule identifier that constrains a record — every identifier defined in `spec/00-overview.md` through `spec/06-attestation.md`, every identifier defined by an extension bridge under `spec/90-extensions/`, and `CON-5` and `CON-6` of §7.2 — MUST be referenced by at least one vector or listed in [`spec/vectors/exemptions.json`](vectors/exemptions.json).

**CON-25.** An exemption MUST state a reason, and that reason MUST describe why no record can decide the rule. The reason MUST open with the ground the rule rests on, an em dash, and the explanation — `<ground> — <explanation>` — where the ground is one of:

| Ground | The rule is… | Why no record can decide it |
|---|---|---|
| `producer` | an obligation on what a producer does, intends or knows | the record is the output of the process, not an observation of it |
| `consumer` | an obligation on what a reader may infer or must do | a record holds no reader's behaviour, and some comparisons need a second document |
| `storage` | an obligation on retention, layout or transport | none of the three is a property of a record's content |
| `signing key` | an obligation on a verifier | the key material the format deliberately does not distribute is not in the record |
| `construction` | a shape no conformant record can take | the rule follows from another, or the file would have to be a fixed point of its own digest |
| `definition` | a definition of how the format is read | it defines a term rather than constraining a record |

"Hard to test" is not a reason, and neither is a ground with no sentence after it.

**CON-26.** A rule identifier that appears in a vector but is not defined in the specification is a suite error; the same applies to an exemption for a rule that does not exist.

**CON-27.** Coverage MUST be checked on every push by CI.

The exemption list is the honest accounting of what this standard cannot verify from a file. It is expected to shrink as the tooling grows; it must never grow silently. The set of rules the line counts is named rather than inferred from a section heading — most rules of this section bind an implementation, a claim or the suite, and only `CON-5` and `CON-6` constrain a record — and coverage counts rule paragraphs rather than mentions, because a citation is not a rule ([ADR-0031](../docs/adr/ADR-0031-the-two-record-rules-of-the-conformance-section-are-counted.md)). The coverage line's three counts partition the defined rules — referenced, exempt and not referenced, or neither — so they add up to the denominator, and a rule a vector cites is referenced whether that vector accepts or rejects the record: an accept pins the freedom the rule grants. Every reason names the ground it rests on, which is what makes the list auditable rather than merely readable; [ADR-0027](../docs/adr/ADR-0027-an-exemption-names-the-ground-it-rests-on.md) records the audit that widened the vocabulary from four obligations to six grounds, and retired `SWH-7`'s exemption when the reference tool began performing the comparison the rule requires.

## 7.7 What conformance does not mean

A conformant record is not a true record. Conformance says the record is well-formed and internally consistent; it says nothing about whether the artifact was produced as claimed, whether the producer had the right to produce it, or whether a signature is valid — the last requires key material that this format deliberately does not distribute.

An implementation that claims conformance claims to agree with these vectors. Nothing more, and nothing less.
