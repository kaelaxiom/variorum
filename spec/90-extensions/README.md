# Extensions

Bridges between Variorum and adjacent standards. Each file states what the other standard does, what Variorum does, and how the two coexist without either absorbing the other.

Nothing here modifies the core specification. An extension may add keys under `extensions`, and may define a mapping in both directions; it may not redefine a core member (`CORE-11`) and may not add an obligation to a core section.

## Written

| File | Standard | Question it answers |
|---|---|---|
| [semver.md](semver.md) | Semantic Versioning 2.0.0 | A project already versions its releases with SemVer. What exactly does the record claim, and where does a tag go? |
| [c2pa.md](c2pa.md) | Content Credentials (C2PA 2.2) | A media file carries a signed C2PA manifest. Where does the Variorum record point, and which one is authoritative for what? |
| [swhid.md](swhid.md) | Software Heritage identifier (SWHID 1.2, ISO/IEC 18670:2025) | A source tree has a SWHID. Is it a digest, a version, or something else — and what does the record therefore carry? |
| [spdx.md](spdx.md) | SPDX 2.3.1 (bill of materials) | A bill of materials lists what is inside a package. Which document describes this artifact, which element, and can an SPDX checksum be the digest? |
| [prov.md](prov.md) | W3C PROV (PROV-DM, PROV-O, PROV-CONSTRAINTS) | A record and a PROV graph describe overlapping things. Which members project onto entities, activities and agents, which two describe the record rather than the artifact, and what does the claim carry when PROV names no document? |
| [cyclonedx.md](cyclonedx.md) | CycloneDX 1.7 / 1.6 (ECMA-424 2nd / 1st edition) | A second bill-of-materials format, whose BOM identity is a serial number plus a revision counter. Which two values name one document, and what can a component's hash be compared with? |

All six bridges are opt-in: the rules bind only records that carry the bridge's extension key (`extensions["variorum:semver"]`, `extensions["variorum:c2pa"]`, `extensions["variorum:swhid"]`, `extensions["variorum:spdx"]`, `extensions["variorum:prov"]`, `extensions["variorum:cyclonedx"]`), and the class model stays at four ([ADR-0009](../../docs/adr/ADR-0009-semver-bridge-is-opt-in.md)). The C2PA bridge additionally refuses to copy anything out of the manifest it points at ([ADR-0011](../../docs/adr/ADR-0011-c2pa-bridge-references-the-manifest.md)); the SWHID bridge refuses to promote an identifier from another object model to the artifact's identity ([ADR-0012](../../docs/adr/ADR-0012-swhid-bridge-is-a-sibling-identifier.md)); the SPDX bridge refuses to copy a checksum that would often be numerically right ([ADR-0013](../../docs/adr/ADR-0013-spdx-bridge-points-at-the-sbom.md)); the PROV bridge is a projection rather than a pointer, because PROV gives a document no required identity to point at ([ADR-0014](../../docs/adr/ADR-0014-prov-bridge-is-a-profile-not-a-pointer.md)); the CycloneDX bridge pins a revision with two values because the serial number alone names a lineage of revisions, and refuses a component's hash for the same reason SPDX refuses a checksum ([ADR-0020](../../docs/adr/ADR-0020-cyclonedx-bridge-pins-a-bom-revision.md)).

Two bridges ship a consumer command: `variorum check-spdx <record> <document>` performs the comparison `SPDX-7` states ([ADR-0019](../../docs/adr/ADR-0019-the-consumer-check-is-a-command-not-a-validator.md)), and `variorum check-cyclonedx <record> <document>` performs `CYC-8` and `CYC-9`. Both answer `2` rather than `0` when the claim licenses no comparison.

## Planned

Nothing is planned. Every bridge this repository set out to write — SemVer, C2PA, SWHID, SPDX, PROV and CycloneDX — is written; a new one starts as an ADR, not as a row here.

## Rules for writing one

1. State what the other standard already guarantees. Do not re-specify it.
2. Give the mapping in both directions, including the cases that do not map.
3. Say which standard is authoritative for which question.
4. Make the bridge opt-in: define the extension key that claims it, and bind only the records that carry it. A bridge that applies implicitly to a scheme name makes core conformance stricter than `SCH-7` allows.
5. Add a vector in `spec/vectors/` for every rule the bridge defines, carrying `"bridge": "<extension key>"` (CON-28). `conform --coverage` fails on a rule that is neither exercised nor exempted with a reason (CON-24, CON-25). See [ADR-0010](../../docs/adr/ADR-0010-bridge-rules-are-conformance-rules.md).
