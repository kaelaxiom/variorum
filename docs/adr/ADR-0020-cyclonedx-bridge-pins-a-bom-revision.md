# ADR-0020 — The CycloneDX bridge pins a BOM revision, not a document name

**Status:** accepted
**Date:** 2026-11-29

## Context

CycloneDX is the second bill-of-materials format Variorum coexists with, and it was the one planned bridge left in `spec/90-extensions/README.md`. Folding it into `spdx.md` is the obvious first idea and it does not survive the first clause read: the two standards do not name their documents the same way, they do not version them the same way, and they do not say what a hash covers the same way.

**The identity of a CycloneDX BOM is a pair.** §5.3, under *BOM Identity*: "The bom element has properties for serialNumber and version. Together these two properties form the identity of a BOM." `serialNumber` is optional in the document (§6.3 recommends it); `version` is an integer revision counter, default `1`, incremented whenever the same BOM is modified (§6.4). A system holding several BOMs with one serial number is told to use the most recent. So a serial number names a *lineage of revisions*, and a serial number with a revision names one document. SPDX is the opposite: a reissued document must take a new `documentNamespace` (§6.5 there), so one member identifies one revision. The two bridges' claims cannot share a shape without one of them lying about what its member means.

**CycloneDX does not define the pre-image of a component's hash for most component types.** §6.6.1.16 says "The hashes of the component" and stops. A component of type `file` is "a computer file" (§6.6.1.1) — a byte sequence — so its `SHA-256` is a hash of those bytes and can equal `artifact.digest`. A `library`, `application`, `container`, `operating-system`, `firmware`, `machine-learning-model` and the rest are things that may be distributed as an archive, an image or a build output; their hash may cover a blob that contains the artifact, not the artifact. SPDX at least offers Annex K.2.2.3 for a package that is one blob; CycloneDX offers no equivalent sentence, so the bridge defines a comparison for a `file` component and for nothing else.

**The hash model has its own trap.** CycloneDX can carry fourteen algorithms in 1.7, and the `content` pattern is shared by all of them: it admits 32, 40, 64, 96 or 128 hex digits in either case (§6.6.1.16.3) without binding the length to the algorithm. A `SHA-256` entry with 40 digits is schema-valid and is not a SHA-256 value. Unlike SPDX's lowercase `checksumValue`, an uppercase CycloneDX hash is conformant and names the same bytes, so the comparison is case-insensitive while the shape check is not.

## Options

1. **One bridge document for both BOM formats.** Rejected. The claims would have to disagree member by member — `document` vs `serialNumber` + `revision`, a closed edition vs another closed edition, SPDX's `element` vs CycloneDX's `bom-ref` — and a single document would blur which standard owns which rule. The repository already separated C2PA from SWHID for the same reason (ADR-0011, ADR-0012); a shared BOM document is that mistake with a larger surface.
2. **Name the BOM by `serialNumber` alone.** Rejected: the serial names a lineage of revisions (§5.3). Two records could claim the same BOM and mean different documents, and a consumer could not tell which revision it was asked to compare. The whole point of a pointer is to point at one thing.
3. **Carry the component's hash in the claim.** Rejected, and more sharply than ADR-0013 rejected the SPDX copy. The value would often be *numerically right* — for a file component it is the digest — and for a non-file component it would be a statement the record is not entitled to make, about bytes nobody named. The claim would import both defects at once: a copy ADR-0011 and ADR-0013 refuse, in a member no rule here can check.
4. **A closed four-member claim, `specVersion` + `serialNumber` + `revision` + optional `component`, and a named consumer command.** Chosen.

## Decision

- **`extensions["variorum:cyclonedx"]` carries exactly four members** (`CYC-1`, `CYC-6`): `specVersion` (the document's `specVersion`, §6.2), `serialNumber` (the document's `serialNumber`, §6.3, lowercase `urn:uuid:` UUID), `revision` (the document's integer `version`, §6.4, default `1`), and an optional `component` (the `bom-ref` of the component that describes the artifact, §6.6.1.3).
- **The member is `revision`, not `version`.** `version` already means the *edition* in the SPDX claim (`SPDX-2`), and a reader carrying one habit across both bridges would state an edition as an integer or a revision as a string. The mapping table in §90.6 makes the translation explicit: claim `revision` ← document `/version`.
- **`specVersion` is a closed list of `"1.6"` and `"1.7"`.** 1.7 is the current edition and 1.6 its predecessor; the two published schemas were compared in full — every definition, every property and every enumeration — and agree on the shape of every member this bridge reads. 1.7's additions are the patent structure, the IKEv2 transform model, `citation`, `tlpClassification`, a shared `licensing` block, a larger cryptography model, `metadata.distributionConstraints`, three component members, the root `citations` array, two Streebog algorithms and four external-reference types; sixteen nodes gain `deprecated`, and the rest is editorial. No member read here was removed or retyped (§90.7 enumerates the differences). 1.5 and earlier were not verified, and a claim is a statement about what was checked.
- **`component` is a `bom-ref`, and a BOM-Link is refused** (`CYC-5`). A BOM-Link (`urn:cdx:…`) names a BOM or an element inside one (§5.3, §6.6.1.3); the claim already names one document and has no member for a second, exactly as `SPDX-4` refuses a `DocumentRef-…:SPDXRef-…` element.
- **Identity stays the digest** (`CYC-7`). Neither the serial number (a URN that names an inventory), nor a BOM-Link (a place in one revision of one BOM), nor a `bom-ref` (unique only within its document) may become `id`; none can be recomputed by a reader holding the artifact.
- **`CYC-8`, `CYC-9` and `CYC-10` bind a consumer**, and the reference tool performs the first two: `variorum check-cyclonedx <record> <document> [--artifact <file>]` validates the record, reads the four identity facts, resolves the named component through `metadata.component`, `components` and nested `components`, and compares the file component's `SHA-256` with the digest. It answers `0` agreement, `1` disagreement, `2` no comparison defined — the third is not a weaker pass, and the command never prints `OK` for a comparison it did not make. This is the same accounting `CON-29` demanded of a report and ADR-0019 gave `SPDX-7`.

## Consequences

- **Spec:** `spec/90-extensions/cyclonedx.md` (`CYC-1`…`CYC-10`), with §90.3 as the load-bearing section: the table of what a component's hash can be compared with, the shared content pattern, the two-`SHA-256` case, and the uppercase case. §90.5 states the three consumer outcomes the way `SPDX-7` does.
- **Schema:** `extensions["variorum:cyclonedx"]` typed, with `additionalProperties: false`, a closed `specVersion`, the serial number pattern kept byte-for-byte in step with the tool's regex, an integer `revision` with `minimum: 1`, and a `component` that refuses `urn:cdx:` by shape. `CYC-7` is a cross-member rule and stays tool-enforced, as `SPDX-6` is.
- **Tool 0.13.0:** `validate_cyclonedx_bridge` (`CYC` rule family), `compare_cyclonedx`, `cyclonedx_components`, `cyclonedx_component`, `cyclonedx_hashes`, and `command_check_cyclonedx`.
- **Vectors:** 18 in `spec/vectors/cyclonedx.json`, each marked `"bridge": "variorum:cyclonedx"`, plus one accept vector without the claim. `CYC-8`, `CYC-9` and `CYC-10` are exempted with reasons: all three bind a consumer.
- **Tests:** `CyclonedxBridgeTests` recomputes the fixture document's `SHA-256` and `SHA-1` from `hello.txt` and asserts the base claim against the document; `CheckCyclonedxTests` exercises every exit path of the command, including a nested component, a duplicate `bom-ref` and a document whose `version` defaults to `1`.
- **CHANGELOG:** the bridge, its vectors, the ADR, the schema claim and tool 0.13.0 under `Added`.

## What this ADR does not do

- **It does not compare a hash of a non-`file` component.** The standard does not define the pre-image, so there is nothing to compare; `CYC-10` states the prohibition and the command answers `2` rather than guessing.
- **It does not validate a CycloneDX document.** `check-cyclonedx` reads four identity facts and one component; whether the document is conformant CycloneDX is its own tools' question (§90.10). The fixture was checked against the published 1.7 schema when it was written; that schema is not vendored, so the check is a recorded measurement rather than a test of this repository.
- **It does not read the XML or Protocol Buffers renderings.** They share the object model, but the reference command reads JSON; a document in another rendering is not refused as invalid, it is simply not something this command opens.
- **It does not make a future 1.8 claimable.** A new edition is a new value in `CYC-2` after the same comparison, not a lenient reading of this one.
