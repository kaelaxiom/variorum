# 90 — CycloneDX bridge

How a Variorum record cites the CycloneDX bill of materials that describes an artifact's contents — and why this pointer has to carry two values where the SPDX bridge carries one.

**Status:** draft, format `0.1`. Purely additive: this bridge defines no rule that a record outside it must satisfy, and states no obligation a `core` record would have to meet (`CORE-3`; see [ADR-0020](../../docs/adr/ADR-0020-cyclonedx-bridge-pins-a-bom-revision.md)).

The vocabulary here follows the CycloneDX specification, version 1.7, published as ECMA-424 2nd edition (December 2025), and its JSON schema at `https://cyclonedx.org/schema/bom-1.7.schema.json` — the document the specification's own repository calls "the reference implementation for the standard". CycloneDX 1.6 is the edition ECMA-424 1st edition (June 2024) standardises, and its schema is `bom-1.6.schema.json`. Clauses are cited by number: §5.3 for the object model, §6.1–§6.5 for the BOM and its metadata, §6.6.1 for components, and §6.6.1.16 for their hashes.

Three edition facts belong before the first rule. 1.6 and 1.7 agree on the shape of every member this bridge reads: the two published schemas were compared in full, and the differences — all additions, deprecations or editorial edits elsewhere in the document — are enumerated in §90.7. Earlier editions are not named: this bridge was not verified against them, and a record that claimed one would state an edition the bridge does not define (`CYC-2`). CycloneDX exists in JSON, XML and Protocol Buffers renderings with one object model; this bridge names a document, and the reference command reads the JSON rendering (§90.10).

## 90.1 The claim

**CYC-1.** A record claims this bridge by carrying the member `extensions["variorum:cyclonedx"]`. When present, its value MUST be an object.

**CYC-2.** A record claiming this bridge MUST carry `specVersion`, the value of the BOM's `specVersion` (§6.2). This bridge defines two values, `"1.6"` and `"1.7"`, and a record MUST NOT claim an edition it does not name.

**CYC-3.** A record claiming this bridge MUST carry `serialNumber`, the value of the BOM's `serialNumber` (§6.3): the literal `urn:uuid:` followed by an RFC 4122 UUID written in lowercase hexadecimal, 8-4-4-4-12.

**CYC-4.** A record claiming this bridge MUST carry `revision`, the value of the BOM's `version` (§6.4): an integer of at least 1. A document that states no `version` has revision `1`, the default the same clause sets, and the claim states `1` for it.

**CYC-5.** A record claiming this bridge MAY carry `component`, the `bom-ref` (§6.6.1.3) of the component that describes this artifact: a non-empty string. It MUST NOT begin with `urn:cdx:`, the intro of the BOM-Link scheme (§5.3, §6.6.1.3): a BOM-Link names a BOM or an element inside one, not a component of the document the claim already names.

**CYC-6.** This bridge defines exactly four members: `specVersion`, `serialNumber`, `revision` and `component`. A record claiming it MUST NOT carry other members inside the claim object.

```json
"extensions": {
  "variorum:cyclonedx": {
    "specVersion": "1.7",
    "serialNumber": "urn:uuid:4298455f-c8de-4904-8e85-3fa0d1f5334d",
    "revision": 1,
    "component": "pkg:generic/hello.txt"
  }
}
```

That claim points at [`spec/vectors/fixtures/hello.cdx.json`](../vectors/fixtures/hello.cdx.json), a CycloneDX 1.7 document that ships with this repository and describes the 111-byte `hello.txt` fixture, whose digest is `sha256:a370e4f1…`. The document validates against the published 1.7 schema; its file component carries a `SHA-256` and a `SHA-1` hash of those bytes, and §90.3 takes them apart.

### Why the serial number is required, and why it is not enough

`serialNumber` is **optional** in a CycloneDX document (§6.3: "Every BOM generated should have a unique serial number … Use of serial numbers is recommended"). It is required in this claim, because a pointer with no name points at nothing: a claim that could not say which document it was written against would be a sentence about *some* bill of materials. CycloneDX recommends the member, so this refuses only the documents that declined the recommendation; such a document can still be described by a record, just not through this bridge.

One name is still not a document. §5.3, under the heading *BOM Identity*, says it in one sentence: "The bom element has properties for serialNumber and version. Together these two properties form the identity of a BOM." The integer `version` is a **revision counter**, incremented whenever the same BOM is modified (§6.4), and a system holding several BOMs with one serial number is told to use the most recent. So `serialNumber` alone names a lineage of revisions, and `serialNumber` with `revision` names one document. That is the whole difference from the SPDX bridge: an SPDX document must take a new namespace when it is reissued (§6.5 there), so one member identifies a revision; CycloneDX keeps the serial and increments the version, so the claim must carry both.

The member is called `revision` and not `version` on purpose. `version` already means the *edition* in the SPDX claim (`SPDX-2`), and a reader carrying one habit across both bridges would state an edition as an integer or a revision as a string. The mapping table in §90.6 makes the translation explicit: claim `revision` ← document `/version`.

### Why the claim carries no hash

The closed member set has the reason the C2PA and SPDX claims have ([ADR-0011](../../docs/adr/ADR-0011-c2pa-bridge-references-the-manifest.md), [ADR-0013](../../docs/adr/ADR-0013-spdx-bridge-points-at-the-sbom.md)), sharper here. CycloneDX's `hashes` array holds SHA-256 values, so a `hash` member would often be *numerically right*; and unlike SPDX, the document does not define what a hash covers for most component types (§90.3). Copying one into the record would import both defects at once: a statement the record is not entitled to make, about bytes nobody named.

## 90.2 What CycloneDX already guarantees

CycloneDX owns the document and this bridge does not restate it. For the purposes of this document the relevant guarantees are:

1. **A fixed format marker.** `bomFormat` is required and shall be `CycloneDX` (§6.1). It exists because BOMs have no filename convention and JSON Schema supports no namespace.
2. **An open edition string.** `specVersion` is required and holds "the version of the CycloneDX specification the BOM conforms to" (§6.2). Its value space is not enumerated: the schema offers an example, not a `const`. A claim's closed list is therefore a statement of what its bridge checked, not a copy of a constraint the document already has.
3. **An identity in two parts.** `serialNumber` (RFC 4122, `urn:uuid:` form) and `version` (integer ≥ 1, default 1, incremented on modification) form the identity of a BOM (§5.3, §6.3, §6.4). Neither is required in the document; together they are what the standard calls the BOM's identity.
4. **A subject.** `metadata.component` is "the component that the BOM describes" (§6.5.11). It is optional, and it may or may not carry a `bom-ref`.
5. **Components with referable identifiers.** A component requires `type` and `name` (§6.6.1.1, §6.6.1.10). Its optional `bom-ref` is unique within the BOM and should not start with `urn:cdx:` (§6.6.1.3). Components nest as assemblies — "This is not a dependency tree" (§6.6.1.28).
6. **Hashes attached to components.** A component may carry `hashes`: an array of objects with a required `alg` and `content` (§6.6.1.16). The algorithm is an enumeration of fourteen values in 1.7, `SHA-256` among them. The content pattern is shared by every algorithm and admits 32, 40, 64, 96 or 128 hex digits in either case (§6.6.1.16.3) — it does not bind the length to the algorithm.
7. **No version of the artifact, no lifecycle, no signature.** A component's `version` is a free string that "should ideally comply with semantic versioning but is not enforced" (§6.6.1.11); the BOM's `version` is a revision counter (§6.4); `metadata.timestamp` is when the BOM was created. There is no state machine and no signature over the BOM as a whole. It is a bill of materials, not a versioning system.

## 90.3 What a component's hash can be compared with

A CycloneDX document can carry hashes in fourteen algorithms, and only one of them is the algorithm Variorum names in a digest. The subject is the harder question.

**The algorithm.** `artifact.digest` is `sha256:` and nothing else (`ID-1`). A `SHA-256` hash can therefore equal it, digit for digit, when it is a hash of the same bytes. Every other value in the enumeration — `MD5`, `SHA-1`, `SHA-384`, `SHA-512`, the three `SHA3` sizes, the three `BLAKE2b` sizes, `BLAKE3`, and `Streebog-256`/`Streebog-512` in 1.7 — is a different function of the bytes, and none can stand in for the digest. The shared content pattern makes this concrete: a `SHA-256` entry whose `content` is 40 hex digits is schema-valid and is not a SHA-256 value, so a consumer that compares it is comparing a string it never checked.

**The subject.** ECMA-424 says exactly one thing about the array: "The hashes of the component" (§6.6.1.16). It does not say which bytes were hashed, and for most component types the answer is not determined by the standard. A component of type `file` is "a computer file" (§6.6.1.1) — a byte sequence, and a hash of that component is a hash of those bytes. A `library`, `application`, `container`, `operating-system`, `firmware`, `device`, `machine-learning-model`, `data` or `cryptographic-asset` is a *thing* that may be distributed as an archive, an image or a build output; its hash may cover a blob that contains the artifact, not the artifact. That is the SPDX package problem without even the promise of Annex K.2.2.3, so the bridge defines a comparison for a `file` component and for nothing else.

Take the fixture, and the same 111 bytes, [`spec/vectors/fixtures/hello.txt`](../vectors/fixtures/hello.txt), with its document:

| Where it sits | What it hashes | Value for `hello.txt` | Can it be the digest? |
|---|---|---|---|
| `hashes` entry `alg: "SHA-256"` on a component of type `file` | the file's bytes | `a370e4f11b0e59…bef14f7f` | **yes** — same bytes, same algorithm; the digest is that value written as `sha256:…` |
| `hashes` entry `alg: "SHA-1"` on the same component | the same bytes, another function | `affa1e6dfd52ba…5215286c` | no: twenty bytes, and the digest names its algorithm in the value |
| `hashes` entry `alg: "SHA-256"` on a component that is not a file | the component as its producer conceived it — possibly an archive or an image | not decidable from the document | no: the standard does not define the pre-image, so no comparison exists |
| `hashes` entry of any other algorithm on any component | the same bytes under a different function | not applicable | no: `CYC-10` forbids reading it as the digest |
| the BOM's `version` integer | nothing: it is a revision counter (§6.4) | `1` | no: it is not a hash and not a version of the artifact |

So the equality this bridge must not lose is narrow and precise: **a `SHA-256` hash of a component of type `file` is computed over the same bytes with the same function as `artifact.digest`, and the two values coincide.** Two documents can then be compared by anyone holding both, which is what `CYC-9` makes a consumer do, and `check-cyclonedx` performs (§90.5). Nothing else in the document can coincide with the digest, and the non-file component is the clearest example of a hash that looks comparable and is not.

Two details of the array matter for any implementation. It may carry more than one `SHA-256` entry for one component; the standard does not forbid it, and then the document states more than one value for the same component, so no single comparison exists. And `content` admits uppercase as well as lowercase hex (§6.6.1.16.3): unlike SPDX's `checksumValue`, an uppercase CycloneDX hash is conformant, and the comparison is case-insensitive because the bytes are the same.

## 90.4 Identity remains the digest

**CYC-7.** A record claiming this bridge MUST carry `id` in the `urn:variorum:` form derived from `artifact.digest` (`ID-7`, `ID-8`), and MUST NOT use the BOM's `serialNumber`, a BOM-Link (`urn:cdx:…`) or the `bom-ref` of the component as `id`.

The temptations are three and each is specific. A `serialNumber` is a URN that looks like an identifier for the artifact, but it names a BOM — an inventory — and the same artifact may appear in a thousand of them. A BOM-Link is more seductive still: it identifies a component *inside one revision of one BOM*, so it changes whenever the BOM is reissued, and no reader holding the artifact can derive it from the bytes. A `bom-ref` is unique only within its document, which is the smallest scope of the three. Identity in this format is the claim a reader verifies against the artifact in hand (`ID-1`), and a name is not a hash.

**What equal values mean.** When the file component's `SHA-256` equals the digest, the two documents agree about the same bytes. That agreement is evidence and it is not identity: the BOM is a statement made at a moment, the record is a statement made at a moment, and either can be regenerated while the other stays as it was. A reader who finds them equal has learned that both statements are about the same bytes; a reader who finds them different has learned that at least one of them is about something else — a repackaged archive, a rebuilt container image, a document for a neighbouring release.

## 90.5 What a reader can check

**CYC-8.** A consumer that holds the artifact, the document and the claim MUST confirm that the document declares `bomFormat` equal to `CycloneDX`, and that its `specVersion`, its `serialNumber` and its effective `version` (the default `1` when the member is absent) equal the claim's `specVersion`, `serialNumber` and `revision`, and MUST report a disagreement between the record and the document rather than silently preferring either. A document that states no `bomFormat`, no `specVersion` or no `serialNumber` cannot be read as the document the claim names; that is not agreement either.

**CYC-9.** A consumer that holds the artifact and a claim whose `component` names a component of type `file` carrying exactly one hash whose `alg` is `SHA-256` and whose `content` is 64 hexadecimal digits MUST recompute the artifact's SHA-256 and compare it with that value. When the claim names no component, or the component is of another type, carries no `SHA-256` entry, carries more than one, or carries a `SHA-256` value that is not 64 hexadecimal digits, no such comparison is defined.

**CYC-10.** A consumer MUST NOT treat a hash whose algorithm is not `SHA-256` as `artifact.digest`; MUST NOT treat a hash of a component that is not of type `file` as the artifact's bytes; MUST NOT conclude from a claim without `component` that any particular component describes the artifact — the absence says only that the artifact is within the document's scope; and MUST NOT conclude from two claims naming the same `serialNumber` at different revisions that the documents have the same contents, or that the artifacts are the same.

All three bind a reader rather than a record, and all three are exempted in [`spec/vectors/exemptions.json`](../vectors/exemptions.json) for that reason: `CYC-8` and `CYC-9` need the artifact and the document, and `CYC-10` is about conclusions a reader might draw, which no file can contain. The exemption is about the vector suite, not about the reference implementation: `check-cyclonedx` performs `CYC-8` and `CYC-9` for a consumer who holds both files.

A `component` the document does not define, or defines more than once, is a **disagreement** and not an absent comparison: the claim names one component, and the document either does not resolve it or resolves it to two. §6.6.1.3 requires every `bom-ref` to be unique within the BOM, so the second case is also a defect in the document — but the command's verdict is about the pair, and it refuses to pick whichever component came first.

**The reference tool performs this check.** `variorum check-cyclonedx <record> <document> [--artifact <file>]` validates the record, then reads the document the claim names and compares the four facts `CYC-8` lists; when the claim names a component it resolves that `bom-ref` in `metadata.component`, in `components`, and in the nested `components` of either (§6.6.1.28), and applies `CYC-9`. With `--artifact` it recomputes the artifact's hash and compares all three; without it the report says that two statements were compared and not a recomputation from the bytes. It exits `0` when every comparison the claim defines agreed, `1` when one disagreed — a different `bomFormat`, edition, serial number or revision, a component the document does not define, two components sharing one `bom-ref`, a different hash, or an artifact that does not match the record — and `2` when the claim defines no comparison at all: no `component`, a component that is not a file, no `SHA-256` entry, more than one, a value that is not 64 hexadecimal digits, or a document that is not a JSON object. The third answer is not a weaker pass; it is what `CYC-8`..`CYC-10` say when the claim licenses nothing to compare, and it is why the command never prints `OK` for a comparison it did not make — the same accounting `CON-29` requires of a conformance report. It does not decide whether the document is conformant CycloneDX, which §90.10 leaves to that document's own tools.

## 90.6 Mapping in both directions

| From | To | Rule |
|---|---|---|
| `specVersion` (§6.2) | claim `specVersion` | shape-checked against two named editions (`CYC-2`) |
| `serialNumber` (§6.3) | claim `serialNumber` | shape-checked only (`CYC-3`); absent in the document, the bridge cannot be claimed |
| `version` (§6.4) | claim `revision` | the revision counter, default `1` (`CYC-4`) |
| Component `bom-ref` (§6.6.1.3) | claim `component` | shape-checked only; a BOM-Link is refused (`CYC-5`) |
| `SHA-256` hash of a `file` component (§6.6.1.16) | `artifact.digest` | may be equal; the digest is computed from the bytes and the equality is a reader's check, never a copy (`CYC-9`) |
| `SHA-1`, `SHA-512`, `SHA3-*`, `BLAKE2b-*`, `BLAKE3` (and `Streebog-*` in 1.7) | `artifact.digest` | does not map: another function, and the digest names its algorithm in the value (`CYC-10`) |
| A hash of a component that is not of type `file` | `artifact.digest` | does not map: the standard does not define the pre-image, so there is nothing to compare (`CYC-10`) |
| `metadata.component` (§6.5.11) | claim `component` | maps only when the subject carries a `bom-ref`; otherwise the bridge cannot name the subject and the claim omits `component` |
| `metadata.timestamp` (§6.5.1) | `created` | does not map: when the BOM was made is not when the record was written |
| Component `version` (§6.6.1.11) | `scheme.version` | does not map: a free string, "should ideally comply with semantic versioning but is not enforced" |
| `dependencies` (§6.9) | `lineage` | does not map: a dependency is not a derivation, and neither end carries a digest |
| `pedigree.ancestors` (§6.6.1.26) | `lineage.parents` | does not map: component ancestry inside an inventory is not a derivation between artifacts, and the elements have no digest |
| `compositions`, `vulnerabilities`, `annotations`, `formulation` | — | no Variorum member: a BOM states contents and risk, a record states identity, lineage, production and lifecycle |
| Variorum `artifact.digest` | `hashes` entry `alg: "SHA-256"` | the same value; the document owns its own field and the record does not write it |
| Variorum `artifact.size` | — | does not map: CycloneDX 1.7 has no file-size field |
| Variorum `state`, `attestation` | — | no equivalent: an unsigned CycloneDX BOM has no lifecycle state; its `signature` covers the document, not the artifact ([05-state.md](../05-state.md), [06-attestation.md](../06-attestation.md)) |
| Variorum `recipe` | — | does not map: CycloneDX describes contents and, in 1.7, formulation; it does not describe how one artifact was produced ([04-recipe.md](../04-recipe.md)) |

A CycloneDX document never tells a record what its digest is. A record never tells a document what a component contains. The direction CycloneDX → Variorum produces one checkable statement — this artifact is the file that component names — and the direction Variorum → CycloneDX produces none at all, because the record has no way to say "what is inside".

## 90.7 Editions, and why 1.6 and 1.7 are both named

1.7 is the current edition and 1.6 is its predecessor, and for this bridge they are the same document model. The comparison behind this section was mechanical: every entry under `definitions`, every nested `properties` object and every `enum` in the two published schemas was walked and compared. 1.6 holds 91 definitions and 1.7 holds 108; none was removed, and no property in either document was removed or retyped. What 1.7 adds falls into four groups.

- **Seventeen definitions.** A patent structure (`patent`, `patentFamily`, `patentAssertions`, `priorityApplication`, and the scalar types `patentApplicationNumber`, `patentFilingDate`, `patentJurisdiction`); the IKEv2 transform model (`ikeV2Auth`, `ikeV2Enc`, `ikeV2Integ`, `ikeV2Ke`, `ikeV2Prf`); `citation`; `tlpClassification`; a shared `licensing` definition that `license.licensing` now references; and `relatedCryptographicAsset`/`relatedCryptographicAssets`.
- **Twenty-five properties.** On existing definitions: `metadata.distributionConstraints`, `component.isExternal`, `component.patentAssertions`, `component.versionRange`, `service.patentAssertions`, `externalReference.properties`, `cipherSuite.tlsGroups` and `cipherSuite.tlsSignatureSchemes`, plus the root `citations` array. Inside the cryptography block: eleven on `certificateProperties` (`activationDate`, `certificateExtensions`, `certificateFileExtension`, `certificateState`, `creationDate`, `deactivationDate`, `destructionDate`, `fingerprint`, `relatedCryptographicAssets`, `revocationDate`, `serialNumber`), two on `algorithmProperties` (`algorithmFamily`, `ellipticCurve`), two on `relatedCryptoMaterialProperties` (`fingerprint`, `relatedCryptographicAssets`) and one on `protocolProperties` (`relatedCryptographicAssets`).
- **Two extended enumerations.** `hash-alg` gains `Streebog-256` and `Streebog-512`; `externalReference.type` gains `patent`, `patent-family`, `patent-assertion` and `citation`.
- **Sixteen newly deprecated nodes, and editorial edits.** `component.modified`; the `tool` definition and the legacy branch of `metadata.tools` and `vulnerability.tools` that uses it; and twelve members of the cryptography block superseded by its reference model (`algorithmProperties.curve`, `certificateProperties.certificateExtension`, `signatureAlgorithmRef` and `subjectPublicKeyRef`, `protocolProperties.cryptoRefArray`, the five `ikev2TransformTypes` branches, `relatedCryptoMaterialProperties.algorithmRef` and `cryptoRefArray`). The remaining changes are descriptions, a `title` added on `refType` and one removed from `license.licensing`, and a `meta:enum` note on `component.type`.

None of this reshapes a member read here: `bomFormat`, `specVersion`, `serialNumber`, `version`, `metadata.component`, a component's required members, `type`, `bom-ref`, `hashes`, the hash object and its content pattern, and the nested `components` array are identical in shape in both editions, and the differences inside them are descriptive (`specVersion`'s example reads `1.7`, `bom-ref`'s description drops the word "optional"). So both editions are named and 1.5 is not: no one verified the older schema, and a claim is a statement about what was checked.

A future 1.8 is a new value in `CYC-2` after the same comparison, not a lenient reading of this one. If an edition ever changes what a hash covers, moves the BOM's identity or removes `bom-ref`, that edition needs a bridge revision — the reason `CYC-2` is a closed list rather than a pattern.

## 90.8 Who answers which question

| Question | Authoritative document | Where |
|---|---|---|
| Which exact bytes is this? | Variorum | `artifact.digest`, `id` (`ID-1`, `ID-7`) |
| Which BOM document is this, and which revision? | CycloneDX | `serialNumber` + `version` (§5.3), carried as `serialNumber` + `revision` (`CYC-3`, `CYC-4`) |
| Which component describes the artifact? | CycloneDX | `bom-ref` (§6.6.1.3), named by `component` (`CYC-5`) |
| What is inside the application? | CycloneDX | components, nested assemblies, dependencies, compositions |
| Is the artifact the file this component names? | both, by comparison | `CYC-9`: the file component's `SHA-256` against the digest |
| Which version is this? | the scheme named in `scheme` | `scheme` ([02-scheme.md](../02-scheme.md)); never the BOM's `version` or a component's `version` |
| What is its lineage, how was it produced, where in its lifecycle? | Variorum | `lineage`, `recipe`, `state` |
| Who asserts all of this? | Variorum | `attestation` ([06-attestation.md](../06-attestation.md)) |

## 90.9 Conformance

- Every rule here is exercised by [`spec/vectors/cyclonedx.json`](../vectors/cyclonedx.json). The vectors that exercise a bridge rule carry `"bridge": "variorum:cyclonedx"` (`CON-28`), plus one accept vector without the claim, which proves an unclaimed record stays a core record. `CYC-8`, `CYC-9` and `CYC-10` are exempted with a reason: all three bind a consumer. The fallback is real rather than nominal — [`tests/test_validate.py`](../../tests/test_validate.py) exercises `check-cyclonedx` against the shipped fixture and against every refusal it defines.
- An implementation that claims the CycloneDX bridge MUST pass those vectors. An implementation that does not claim it skips them and remains conformant at its declared level (`CON-9`).
- No rule here changes what a record with no CycloneDX claim means. A record for an artifact that happens to be listed in a BOM, without the claim, says nothing about the BOM: silence is not a denial, exactly as in the C2PA, SWHID and SPDX bridges.
- The fixture document is part of the suite's honesty. `tests/test_validate.py` parses [`spec/vectors/fixtures/hello.cdx.json`](../vectors/fixtures/hello.cdx.json), recomputes the file component's `SHA-256` and `SHA-1` from the bytes, asserts them against the document and against the digest, and asserts the base claim's `serialNumber`, `revision` and `component` against the document. A stored hash that drifts from the fixture fails a test, in the same spirit as `CON-19`. The document also validates against the published CycloneDX 1.7 schema, checked when the fixture was written; that schema is not vendored here, so the check is a recorded measurement rather than a test of this repository.

## 90.10 What this bridge does not do

- It does not look anything up while validating a record: it does not fetch a BOM by its serial number or confirm that a component exists in the document it is attributed to. `check-cyclonedx` resolves a `bom-ref` in the one document file the reader hands it, and never fetches one.
- It does not parse a CycloneDX document to decide anything about a record, and it does not validate one. The claim rules are decided from the record alone; whether the document is conformant CycloneDX is the document's problem and its tools'. The one command that opens a document, `check-cyclonedx` (§90.5), does so as a consumer performing `CYC-8` and `CYC-9`, not as part of record validation.
- It does not recompute the document's hashes while validating a record: the record carries neither the artifact nor the document, so `CYC-9` is stated as a consumer obligation. `check-cyclonedx` performs that obligation when a consumer holds both, and says so rather than letting `validate` imply a check it never made.
- It does not read the XML or Protocol Buffers renderings. They share the object model, but the reference command reads JSON; a document in another rendering is not refused as invalid, it is simply not something this command opens.
- It does not compare a hash of a component that is not of type `file`, and it does not compare any algorithm but `SHA-256`. A non-file component's hash may cover an archive or an image that contains the artifact, and a different algorithm hashes different bytes — in both cases the standard gives the bridge nothing to compare.
- It does not convert a CycloneDX hash into a digest, a version, a supplier or a licence, and it does not accept a service, a vulnerability or a composition where the record identifies one whole artifact (`ID-9`).
- It does not cover CycloneDX 1.5 or earlier, or any later edition before the comparison in §90.7 is repeated and `CYC-2` names it.
