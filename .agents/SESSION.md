# SESSION — 2026-11-22

## Objective

Found the repository and produce a v0.1 draft of the Variorum specification.

## Done

- Created `/mnt/thoth/projects/variorum`, git init, local identity configured.
- Name selected (`variorum`) after validating nine candidates against `u-onoma` POLICIES §7 with live collision searches (Firecrawl local + GitHub).
- Owner decisions recorded: umbrella scope, public repo under `kaelaxiom` with later transfer, full v0.1 deliverables, 6-hour autonomous cadence.
- Wrote `NAME.md`, `README.md`, `AGENTS.md`, `GOVERNANCE.md`, `.agents/` protocol.
- Wrote `spec/00`–`06`, `schema/variorum.schema.json`, `tools/variorum.py`, three real examples.

## Decisions

- Identity is the digest (`urn:variorum:sha256:<hex>`); the record is a sidecar, never embedded — metadata cannot live inside the bytes whose hash it defines.
- The standard wraps existing schemes and never redefines ordering.
- Conformance is graded: `core`, `lineage`, `recipe`, `attestation`.

## Open

- Conformance suite and vectors.
- Whether `recipe` should allow free-form `extensions` at the top level or only per section (deferred to ADR-0004).
- A public domain for the specification site has not been decided.

---

# SESSION — 2026-11-23

## Objective

Close Phase 1 (testability): a normative conformance section, a machine-readable vector suite, a runner, and CI.

## Done

- Wrote `spec/07-conformance.md` (`CON-1`…`CON-27`): two targets (record, implementation), four implementation levels, the vector contract, exit codes, and the coverage obligation.
- Built `spec/vectors/`: 103 vectors across `core`, `identity`, `scheme`, `lineage`, `recipe`, `state`, `attestation` and `conformance`, plus fixture-backed digest vectors, `graph` (LIN-7) and `jcs` (ATT-6/7) kinds, and `exemptions.json` with a reason per exempt rule. Fixture digests are recomputed on every run (CON-19).
- Extended `tools/variorum.py` to 0.2.0: `conform` with `--vectors`, `--coverage`, `--verbose`; exit 0/1/2; vector loading, patching, graph and JCS runners; severity split (`Issue.severity`, `Report.errors`/`Report.warnings`).
- Added `tests/test_vectors.py`: suite structure, unique names, fixture freshness, and the stricter rule that the reference tool must cite every rule a reject vector lists.
- Added `.github/workflows/ci.yml`: unit tests, `conform --coverage`, example validation and JSON well-formedness on Python 3.11 and 3.13, with no dependency installation.
- ADR-0005 (SHOULD violations are warnings), ADR-0006 (vectors are the conformance contract), ADR-0007 (declared classes must be backed), ADR-0008 (scheme names are opaque unless reserved).
- Drift fixes the vectors exposed: `scheme.name` accepts any lowercase name (SCH-2) in schema and tool, with `SCH-10` as a SHOULD for the `x-` prefix; extensions may be unprefixed (CORE-10 warning, not error); two examples that declared `lineage` without carrying it now declare only what they contain.

## Numbers

- 67 unit tests OK.
- `conform --coverage`: 103/103 PASS; 72/102 rules referenced, 30 exempt with reasons, 0 uncovered.

## Decisions

- Conformance is defined by data, not by the reference implementation (ADR-0006).
- MUST and SHOULD are different severities in code, not just in prose (ADR-0005).
- A declared conformance class is a promise about presence; declaring too little stays a warning (ADR-0007).
- The reserved scheme table is a vocabulary, never a whitelist (ADR-0008).

## Open

- Phase 2: extension bridges (semver first, then C2PA, SWHID, SPDX).
- Owner review of the draft; transfer to `cazucito` after approval.
- Domain for a public site — owner decision, not an agent decision.

---

# SESSION — 2026-11-23 (second session, Phase 2)

## Objective

Open Phase 2 with the SemVer bridge: the worked wrapping example every other bridge will cite.

## Done

- `spec/90-extensions/semver.md` — `SEM-1`…`SEM-7`. The bridge is claimed by `extensions["variorum:semver"]`; a claimed record must use `scheme.name = "semver"` and a version matching the official SemVer 2.0.0 grammar, must not carry `scheme.sequence`, may carry the release `tag` (which must end with the version's precedence part), and should name the SemVer authority. Ordering stays SemVer's; no tiebreaker, no identity from version equality.
- `spec/vectors/semver.json` — 18 vectors, each marked `"bridge": "variorum:semver"` except the one that proves an unclaimed label stays opaque. Includes the three grammar traps: `v` prefix, leading zero, and a trailing newline that a `$` anchor would let through.
- `spec/07-conformance.md` — `CON-28` defines the vector `bridge` member; `CON-9` makes bridge vectors opt-in for implementations; `CON-24` extends coverage to `spec/90-extensions/`.
- `docs/adr/ADR-0009-semver-bridge-is-opt-in.md`, `docs/adr/ADR-0010-bridge-rules-are-conformance-rules.md`.
- `schema/variorum.schema.json` — the `variorum:semver` claim is typed (object, optional `tag` string).
- `tools/variorum.py` 0.3.0 — `validate_semver_bridge` (official regex under `re.ASCII`, applied with `fullmatch`), `SEM` added to the rule families, coverage scans the extension bridges.
- `examples/instruisto-guide-owasp/` — real release asset `guide.pdf` (637,290 B, tag `owasp-api-security/v1.3.1`, commit `1360025`), digest `c40d573a…` computed from the downloaded asset; recipe tool `typst 0.15.1` and `generatedAt` read from the PDF metadata; no `state` because nobody recorded an approval chain.
- Updated README, CHANGELOG, extension README, vectors README, examples README, PLAN, STATE, HANDOFF, CONTEXT, MEMORY.

## Numbers

- 77 unit tests OK.
- `conform --coverage`: 121/121 PASS; 78/109 rules referenced, 31 exempt, 0 uncovered.
- Five example records validate.

## Decisions

- A bridge binds only the records that claim it; it is not a conformance class (ADR-0009).
- Bridge rules are conformance rules: covered by vectors, marked with `bridge`, opt-in for implementations (ADR-0010).

## Open

- C2PA, SWHID, SPDX, PROV bridges.
- A single `tag` per record; a project publishing two equivalent tags for one release needs a future extension of the bridge.
- `conform --verbose` has no "skipped bridge vector" report yet; the reference runner implements every bridge, so it does not need one.

# SESSION — 2026-11-23 (evening, close-out of the SemVer bridge)

## Objective

Close the SemVer bridge session: the tree had been left uncommitted with one known citation defect, so nothing of the previous work was durable.

## Done

- Corrected the SemVer citation in `spec/90-extensions/semver.md` and `tools/variorum.py`: the normative grammar is the *Backus–Naur Form Grammar for Valid SemVer Versions* appendix; the regular expression is the pattern published in the SemVer FAQ. The earlier "§9" was wrong — item 9 of SemVer is the pre-release rule, not the grammar.
- Re-downloaded `guide.pdf` from the `owasp-api-security/v1.3.1` release and re-hashed it: `c40d573a4bbdfa17cdb6d5619c129868f753a46a82e87a3fa24adeb1fbcc1f6a`, 637,290 B. The example record matches the released bytes; the digest was not taken on trust from the previous session.
- Found and fixed five dead relative links: three in `spec/90-extensions/` (`../docs/adr/` → `../../docs/adr/`) and two in `docs/adr/ADR-0010` (`../spec/` → `../../spec/`).
- Added `tests/test_docs.py`: every relative markdown link must resolve, with fenced and inline code stripped first, plus a guard test that the checker actually finds links. The specification is read as prose; a dead citation is invisible to `validate` and `conform`.
- Gave the out-of-order `CON-28` a lead paragraph in §7.4 explaining why bridge vectors are marked, so the number's placement reads as deliberate rather than accidental.

## Numbers

- 79 unit tests OK.
- `conform --coverage`: 121/121 PASS; 78/109 rules referenced, 31 exempt, 0 uncovered.
- Five example records validate.

## Open

- C2PA bridge (next), then SWHID, SPDX, PROV.
- Owner review and the transfer to `cazucito` remain owner decisions.

---

# SESSION — 2026-11-24 (Phase 2: C2PA bridge)

## Objective

Close the C2PA bridge the previous run had left in the tree and red: no ADR, no vector group in the test, no docs.

## Done

- Wrote `docs/adr/ADR-0011-c2pa-bridge-references-the-manifest.md`: reference (the chosen shape) against absorption, application by presence, and no bridge at all. Records that a signed statement cannot be copied into an unsigned sidecar without losing the property that made it worth having.
- Verified the bridge's C2PA 2.2 citations against the published specification instead of trusting the draft. Two statements were wrong and are corrected: the active manifest is the last manifest in the store (§15.5.1), and the manifest store is normally — not mandatorily — an excluded range (§9.1, §9.2).
- Rewrote `C2P-2`: the "recorded verbatim" MUST was untestable (no vector knows what C2PA emitted), so it moved to prose in 90.1 and the rule kept only the checkable shape. The shape check accepts both hex cases and a colon-bearing claim generator; two accept vectors pin the leniency, since C2PA's ABNF is uppercase-only while its libraries emit lowercase UUIDs.
- `spec/vectors/c2pa.json` — 19 vectors (accept/reject), all marked `"bridge": "variorum:c2pa"` except the unclaimed-record accept vector; a rejected JSON `null` claim; `C2P-7`/`C2P-8` exempted with consumer-obligation reasons.
- Schema typed for the claim; `validate_c2pa_bridge` in tool 0.4.0; `C2P` added to the rule families; `C2paBridgeTests` (9 tests) in `tests/test_validate.py`; `c2pa` group expected in `tests/test_vectors.py`.
- Docs brought in line: README counts (138 vectors, ten groups), CHANGELOG, extensions README (c2pa moved to Written), vectors README, PLAN, CON-28 example, STATE, HANDOFF.

## Numbers

- 88 unit tests OK.
- `conform --coverage`: 138/138 PASS; 84/117 rules referenced, 33 exempt, 0 uncovered.
- Five example records validate.

## Decisions

- The bridge is a pointer: three members, nothing copied from the manifest (ADR-0011).
- Identity is still the digest; the C2PA URN never becomes `id` (`C2P-6`).
- The hard binding, ingredients and claim signature are non-mappings, written down as such.

## Open

- SWHID, SPDX, PROV bridges.
- SemVer bridge still treats an explicit `null` claim as absent while the C2PA bridge rejects it; aligning needs a decision and a vector.
- Owner review, transfer to `cazucito`, site domain.

---

# SESSION — 2026-11-24 (Phase 2: SWHID bridge, closed)

## Objective

Close the SWHID bridge the previous run had left in the tree, uncommitted and with one red test.

## Done

- Finished `spec/90-extensions/swhid.md` (`SWH-1`…`SWH-8`) as written by the previous run: one-member claim, strict scheme version 1 shape, context qualifiers held to SWHID's producer constraints, fragment qualifiers refused, identity never a SWHID.
- Took the three hashes of the same 111-byte fixture apart in 90.3 — `a370e4f1…` (digest), `affa1e6d…` (raw SHA-1, unused) and `bad480af…` (git blob SHA-1, the `cnt` SWHID) — and used them to answer the handoff question directly: **no SWHID can be the digest, because the pre-images differ**; for `dir`/`rev`/`rel`/`snp` the subject is not even the artifact's bytes.
- `spec/vectors/swhid.json` — 32 vectors marked `"bridge": "variorum:swhid"`, plus one unmarked accept vector. `SWH-7`/`SWH-8` exempted with consumer-obligation reasons.
- `docs/adr/ADR-0012-swhid-bridge-is-a-sibling-identifier.md`.
- Schema typed for the claim; the `SWH-4` combination rules are declared tool-enforced because JSON Schema cannot condition on another member's value.
- Tool 0.5.0 (`validate_swhid_bridge`, `SWH` rule family); `SwhidBridgeTests` (15 tests) in `tests/test_validate.py`, including `test_the_fixture_swhid_is_recomputed_not_stored` — it rebuilds `blob 111\0` + bytes, hashes it, and asserts the vector base carries that value, so the stored SWHID cannot go stale silently; `swhid` added to the expected groups in `tests/test_vectors.py`.
- Docs brought in line: README counts (170 vectors, eleven groups) and bridge list, CHANGELOG (Added and Changed), extensions README (swhid moved to Written, ADR-0012 cited), vectors README row, PLAN checkbox, STATE, HANDOFF, and the stale "Next session should" block, which still described the C2PA work.

## Numbers

- 103 unit tests OK.
- `conform --coverage`: 170/170 PASS; 90/125 rules referenced, 35 exempt, 0 uncovered.
- Five example records validate.

## Decisions

- Reference, never promote or absorb (ADR-0012): a content hash from another object model is a sibling identifier.
- One SWHID per record; the object type is the producer's choice and each type answers a different question.
- Context qualifiers yes, fragment qualifiers no — a record describes one artifact, and a fragment is not one.
- The record validator checks shape only; relating a `cnt` SWHID to the bytes is `SWH-7`'s consumer obligation, and no vector pretends otherwise.

## Open

- SPDX next; its checksums can coincide with the digest, which is the interesting difference from SWHID.
- SemVer bridge still treats an explicit `null` claim as absent while C2PA and SWHID reject it.
- Owner review, transfer to `cazucito`, site domain, `u-onoma`/`_index` registration.

---

# SESSION — 2026-11-24 (Phase 2: SPDX bridge, and Phase 2 closed)

## Objective

Close Phase 2 with its fourth bridge, answering the handoff's question: SPDX carries checksums in the same algorithms Variorum uses, so can one of them be the digest, and what should the bridge point at?

## Done

- `spec/90-extensions/spdx.md` (`SPDX-1`…`SPDX-8`). The claim is `extensions["variorum:spdx"]` with exactly `version`, `document` and an optional `element`. `version` is a closed list holding `"2.3"` — the `SPDXVersion` without its prefix — because SPDX 3.0 replaced the document model (`spdxId` as an IRI, `namespaceMap`, checksums behind `verifiedUsing`). `document` is the `documentNamespace` (§6.5: absolute URI, scheme required, no `#`, because SPDX reserves the fragment for element URIs). `element` is an `SPDXRef-[A-Za-z0-9.-]+` identifier (§7.2, §8.2), and `SPDXRef-DOCUMENT` is refused: a well-formed identifier and a category error as a subject.
- 90.3 is the load-bearing section: five checksums, three subjects. A file element's `SHA256` **can** equal the digest; its `SHA1` cannot; a package checksum can when the package is one blob and the artifact is that blob (Annex K.2.2.3); the package verification code **never** can, because §7.9 hashes the sorted concatenation of the files' SHA-1 *hex strings* — for the fixture, `SHA1("affa1e6d…5215286c") = 41b0f52089ef07…f7d5ae78`, a third value over text; an `ExternalDocumentRef` checksum covers the document's bytes. 90.3 pairs SPDX's own self-reference argument (Annex K.2.2.1) with `CORE-15`.
- `spec/vectors/fixtures/hello.spdx.json` — a real SPDX 2.3.1 document for the existing 111-byte fixture, with `SPDXRef-Package-hello` (`filesAnalyzed: true`, verification code) containing `SPDXRef-File-hello` (`SHA1` + `SHA256`). Its namespace is the claim's `document` in the vector base record.
- `spec/vectors/spdx.json` — 18 vectors marked `"bridge": "variorum:spdx"`: claim shape, `null`, version missing and `"3.0.1"`, document missing / schemeless / fragment-bearing, `DocumentRef-…`, `SPDXRef-`, underscore, `+`, `SPDXRef-DOCUMENT`, a copied `checksum` member, `id` as namespace and as element URI, plus four accepts (document-only claim, package element, dots-and-uppercase idstring, unclaimed record). `SPDX-7`/`SPDX-8` exempted with consumer-obligation reasons.
- `docs/adr/ADR-0013-spdx-bridge-points-at-the-sbom.md` — why a copy that would often be numerically right is the most dangerous kind.
- Schema typed (`const` version, namespace pattern, element pattern with a `not` guard); tool 0.6.0 (`validate_spdx_bridge`, `SPDX` family); `SpdxBridgeTests` (10 tests), one of which parses the fixture, recomputes both checksums and rebuilds the §7.9 code; `spdx` added to the expected groups. README, CHANGELOG, PLAN, extensions README and vectors README updated; STATE and HANDOFF rewritten.

## Numbers

- 113 unit tests OK.
- `conform --coverage`: 188/188 PASS; 96/133 rules referenced, 37 exempt, 0 uncovered.
- Five example records validate.

## Decisions

- Reference, never copy (ADR-0013): the equality between a file element's `SHA256` and the digest is a reader's check, not a licence to write the digest from the document.
- `version` is a closed list, because a 3.0 document under 2.3 rules would be a claim nobody specified.
- `element` is optional; absent means "in this document's scope", and `SPDXRef-DOCUMENT` is refused rather than silently ignored.
- Identity stays the digest; a namespace or an element URI is a name that changes when the document is reissued and cannot be recomputed from the bytes.

## Open

- Phase 2 is closed. Phase 3 starts with `docs/adoption.md`: the core-only path, written by actually recording one real release from a project already in `examples/`.
- SemVer bridge still treats an explicit `null` claim as absent while C2PA, SWHID and SPDX reject it.
- SPDX 3.0 and CycloneDX stay separate bridges; each needs its own claim shape and ADR.
- Owner review, transfer to `cazucito`, site domain, `u-onoma`/`_index` registration.

---

# SESSION — 2026-11-25 (Phase 3: the adoption guide and the README's front door)

## Objective

Close Phase 3's first task. The previous run had written `docs/adoption.md` and `examples/instruisto-release-copilot/` and left them uncommitted, with one open question about the README: its Quick example was reported to teach three shapes the validator rejects.

## Done

- **The guide was re-walked.** Downloaded both assets of `github-copilot-agents/v1.1.0` from `cazucito/instruisto`, confirmed sizes against the release API (73,506 B / 148,743 B) and recomputed both digests: `2605defcf2a7aafb…` and `60d62fe0bbe732bc…`, which are what the two records carry. `stamp` with the guide's exact flags reproduces `60d62fe0bbe7.variorum.json` member for member except `created`. `stamp` without `--scheme` writes `{"name": "none"}` as the guide says; the public asset URL answers `404` with a nine-byte body as pitfall 2 says.
- **Two imprecisions in `docs/adoption.md` fixed.** The §1 table now distinguishes the required `artifact.digest` (`ID-2`) from the descriptive `size`, `mediaType` and `name`; §3 no longer says `stamp` writes "the five required members and nothing else", because it also fills those three and writes `producer` when given one — what it never writes is a conformance declaration or an invented section.
- **The README Quick example replaced with a real record.** It had `lineage.parents` as an array of strings, `state.transitions[].actor` as a string and elided digests: a validator-rejected shape in the most copied block in the repository. It is now `examples/la-enpenso-shot-01/b0d1bfac8fc9.variorum.json` verbatim. The third reported defect (`recipe.tool` as an object) was not one: `$defs/tool` allows `{name, model, snapshot}`.
- **`ReadmeExampleTests`** in `tests/test_docs.py`: exactly one ```json block in the README, and it must equal a shipped record; validity is covered by `ExamplesTests` on the same bytes, so the test guards the copy.
- README's field table first row: `identity` → `artifact` and the derived `id`. These are the members; `identity` is a section title.
- `examples/README.md` gained the missing `instruisto-release-copilot` row. CHANGELOG: three `Added` entries and one `Changed`. PLAN: Phase 3 first box checked. STATE rewritten, HANDOFF prepended.

## Numbers

- 114 unit tests OK.
- `conform --coverage`: 188/188 PASS; 96/133 rules referenced, 37 exempt, 0 uncovered.
- Seven example records validate (one pre-existing `REC-5` warning, a SHOULD).

## Decisions

- The README's example is a shipped record rather than an invented skeleton. A storefront that teaches a shape the validator rejects makes every reader's first record invalid, and no other check in the repository reads prose.
- The test asserts equality with a shipped record instead of re-validating: the validator already runs on those bytes through `ExamplesTests`, and the failure mode being guarded is drift, not invalidity.

## Open

- Phase 3 continues with three case studies — adoption in a project's own repository, not another record under `examples/`.
- Owner review of the draft, transfer to `cazucito`, site domain, `u-onoma`/`_index` registration.
- SemVer bridge still treats an explicit `null` claim as absent while C2PA, SWHID and SPDX reject it.
- PROV bridge planned; `conform --verbose` still has no skipped-bridge report; one `semver.tag` per record.

# SESSION — 2026-11-25 (Phase 3: the first case study)

## Objective

Turn Phase 3's first case study from a plan into an adoption performed in another repository, then write it up from the adopter's side.

## Done

- **Read the adopter before designing the record.** `software-tools` is an archive, not a release pipeline: 58 fichas, a PHP 8.1 + SQLite site, 91 download rows in its exported inventory, and an admin panel that already stores a `sha256` per hosted file. Its ADR-011 splits downloads into four axes (work, version, variant, era) plus a year — which decides what `scheme.version` means for every artifact the archive will ever record.
- **Fetched the artifact back from production instead of trusting the catalogue.** Unlocked the private collection with the general password from BWS, downloaded `Gel86a.zip` (2,520,484 B, `Content-Length` agreeing), ran `unzip -t` (no errors) and hashed it: `fc0cadf23dc1…`, identical to the value the panel stored for the `gel` row. The digest came from the bytes; the panel's value was confirmed by it, not copied into it.
- **Wrote `ops/tools/variorum_record.py` in the adopter's repository** (218 lines, stdlib only): `stamp` computes digest and size and writes `<digest-prefix>.variorum.json` (`CORE-13`); `check` recomputes both and exits 1 when they diverge. There is deliberately no option that accepts a digest, and `--conformance` refuses to declare a class whose member the record does not carry.
- **Emitted one record and explained the ninety that were not emitted.** `ops/records/fc0cadf23dc1.variorum.json` (core) plus `ops/records/README.md` and `docs/variorum.md` (Spanish, the adopter's language for docs). The reason the rest stay unrecorded is written where the next agent of that repository will read it.
- **Decisions taken in the adopter's terms:** `version: "8.6"` (ADR-011 calls 8.6a the *variant*; `SCH-7` makes the label the project's and opaque), `authority` = the ADR that defines the scheme (`SCH-4`; a site URL would have been decoration), `producer` = `software-tools` with the script named (00-overview §4: the record's creator), and no `state`/`recipe`/`lineage` — `STA-7` would have forced `"draft"` on a file served since 2002.
- **On this side:** `docs/case-studies/README.md` (the bar: real adopter, computed digest, declaration, friction), `docs/case-studies/software-tools.md`, `docs/adoption.md` §12, README pointer and layout row, `CaseStudyIndexTests`, PLAN split into three boxes, CHANGELOG, STATE.
- `software-tools` commit `e0a739f` pushed.

## Numbers

- 115 unit tests OK (was 114; `CaseStudyIndexTests` added).
- `conform --coverage`: 188/188 PASS; 96/133 rules referenced, 37 exempt, 0 uncovered.
- Seven example records validate.
- Adopter's record: reference `validate --artifact` → `OK — record conforms to Variorum 0.1 (core)`; adopter's `check` → `0` on the real file, `1` on a different one.

## Decisions

- **A case study's record lives in the adopter's repository, not in `examples/`.** The example set holds records this repository ships; the case study is evidence that someone else can ship one, and its commit is the proof.
- **One record, not ninety-one, is the honest adoption.** A record copied from a catalogue is a claim wearing evidence's clothes; the case study says so in the adopter's own words instead of quietly producing ninety plausible files.
- **The version axis belongs to the adopter's taxonomy.** The record says `8.6` while the artifact is called `Gel86a.zip`; refining it would have been the adoption overruling the project it was adopted by.
- **The index is tested.** A case study with no row in `docs/case-studies/README.md` now fails the suite — the `examples/README.md` table had already drifted once.

## Open

- Two more case studies: a project that produces what it records, exercising `recipe` or `state`.
- Owner review, transfer to `cazucito`, site domain, `u-onoma`/`_index` registration.
- `software-tools` cannot serve the record beside the download without a streamer change: owner decision.
- SemVer bridge still treats an explicit `null` claim as absent while C2PA, SWHID and SPDX reject it; PROV bridge planned; `conform --verbose` still has no skipped-bridge report; one `semver.tag` per record.

# SESSION — 2026-11-25 (Phase 3: the second case study, in `3d-printerator`)

## Objective

Close the case study the previous run left uncommitted, then adopt the format in a second real repository — one that builds what it records — and write it up from the adopter's side.

## Done

- **Committed the previous run's work after re-verifying it.** `conform --coverage` 188/188, seven examples, the adopter's record still matching its artifact; commit `8dbb6dd` carries `docs/case-studies/` (index + `software-tools.md`), `docs/adoption.md` §12, the README pointer and `CaseStudyIndexTests`.
- **Chose `3d-printerator` as the second adopter** because it is the opposite direction from the archive: a CAD repository where the STL is the output of a text source and a declared toolchain, and where the repository's own convention (`designs/<solution>/vN/`, OpenSCAD 2021.01, `--export-format binstl`) already names the recipe Variorum asks for.
- **Wrote `tools/variorum_record.py` in the adopter's repository** (290 lines, stdlib): `stamp` computes the artifact's digest and size and the `--source` digest, writing both into `recipe.source` and `lineage.parents`; `check` recomputes all three. No option accepts a digest, and a claims file that states a `digest` or an `id` is rejected with exit 2 — this record has two digests in it, so the guard had to cover both.
- **Stamped one record** for `aw9-d2strap-case-v2-holder.stl` (374,684 B, `cf3a7707…`): `core`, `lineage` (`render` of the 28,155 B `.scad`, `916c01f5…`), `recipe` (build, `openscad 2021.01`, `part=holder`, `export_format=binstl`) and `state` `candidate → rejected`.
- **Measured instead of assuming determinism.** OpenSCAD 2021.01 was installed on this machine at the exact version the repository declares, so the build was re-run twice: the committed STL and both rebuilds hold the same 7,492 triangles *exactly* — same vertices, normals, attribute words, header and bounding box — and three different digests, because the facet order differs. That is why the record has no `determinism` member: `"full"` is forbidden by `REC-13`, `"none"` would misstate the geometry, and `REC-12` has no value for the case in between.
- **Exercised the guards before saying they work:** a claims file with a digest → exit 2 with the offending path; `check` against a different STL → exit 1 with both digests; `check` against a different `.scad` → exit 1 with both source digests and the parent mismatch.
- **Adoption found two defects on this side, both fixed:** `show` printed `recipe build via ?` for a legal `recipe.tool` array (`REC-5`, schema `oneOf`) — fixed in 0.6.1 with `ShowTests`; `docs/adoption.md` §1 and §9 called `state` a separate class when `CON-3` puts it inside `core` — fixed in both places.
- **On this side:** `docs/case-studies/3d-printerator.md`, the index row, the PLAN box, CHANGELOG and STATE. The case study quotes the adopter's record verbatim, checked by parsing both files and comparing them member for member.

## Numbers

- 120 unit tests OK (was 115; `ShowTests` adds five).
- `conform --coverage`: 188/188 PASS; 96/133 rules referenced, 37 exempt, 0 uncovered.
- Seven example records validate.
- Adopter's record: reference `validate --artifact` → `OK — record conforms to Variorum 0.1 (core, lineage, recipe)` with no warnings; adopter's `check` → `0` on both files, `1` on a different STL and a different `.scad`.
- `3d-printerator` commit `faa987c` (511 insertions, none in the design files).

## Decisions

- **One record out of seven files, again.** The fit tests never had a lifecycle (`STA-7` would force `draft` on files that already served their purpose) and v1 has no documented approval, so `superseded` — reachable only from `approved` or `published` — would have been invented. Silence is a legitimate answer.
- **`at` is the commit timestamp.** The project has no decision log apart from git; citing the moment the decision entered the history is verifiable, and reconstructing an hour nobody wrote down is not.
- **The first transition names the coding agent, not the owner.** `CLAUDE.md` is the agent's contract and the commit bodies narrate its work; the commits carry the owner's git identity, which is exactly why `attestation` exists and why the case study says it was not adopted.
- **No `sequence`.** The project's label orders design folders, and three STLs of one iteration would tie at the same number; an order that cannot increase strictly (`SCH-9`) is better omitted.
- **The `determinism` gap is written down, not patched.** A fourth enum value would be a normative change needing an ADR, schema, vectors and CHANGELOG, and one measurement does not justify changing a shipped format.

## Open

- Third case study: a content project with a generative recipe, or one willing to sign.
- The `determinism` value question — owner's call before 0.2.
- `CLAUDE.md` in `3d-printerator` was not edited (approval-protected, no approver in this run); the tool is documented in `docs/variorum.md` and the README.
- Owner review, transfer to `cazucito`, site domain, `u-onoma`/`_index` registration.
- The older consistency items unchanged: SEM `null`, `conform --verbose`, one `semver.tag`, `SPDX-7`, CycloneDX, PROV.

# SESSION — 2026-11-26 (Phase 3: the third case study, in `echo-language`)

## Objective

Ship the case study the previous run wrote but did not commit, after checking it against the files it describes, and close Phase 3's case studies.

## Done

- **Re-derived every number in `docs/case-studies/echo-language.md`.** SHA-256 and size of the four takes recomputed (3,650,777 / 3,548,907 / 4,286,810 / 4,097,358 B); durations read with `ffprobe` (158.280 / 152.880 / 186.648 / 178.128 s); the JSON block in the document parsed and compared member for member with the committed take-04 record (equal); the adopter's `check` run on all four records (`0`) and against a mismatched take (`1`, both digests printed); the C2PA hard binding recomputed for every take — SHA-256 over the file minus the 13,659-byte exclusion starting at byte 18,915 — reproducing `709d7fe7…` for take 04 against a Variorum digest of `ba774da9…`.
- **Corrected two statements the previous run left imprecise.** The "three takes are `revision` siblings" sentence belongs to the paragraph under `LIN-6`, not to `LIN-6`; and the prompt/`USLT` equality holds at 667 characters for takes 02–04 only — take 01's frame is 709 because the provider repeats the final `[Outro]` section. The case study now says the tag is a transcription that can drift, and the adopter's own `docs/variorum.md` carries the same correction.
- **Fixed two defects in the adopter's stamper** (`tools/variorum-record/main.py` in `echo-language`): `frame_language_text` returned the frame's content descriptor instead of its text, so every UTF-8 `USLT` decoded as `""`; `reject_derived` exited 1 where three documents promised 2. Added `tests/test_variorum_record.py` (13 tests). Adopter's suite 78 → 91, all green. Commit `2232272`, pushed.
- **Fixed a documentation defect in all three case studies:** "What a consumer can check" ran `python3 tools/variorum.py` with the adopter's paths, as if the two repositories were one directory; the comment now says the reference command runs in a checkout of this repository.
- **On this side:** the case study file, its row in `docs/case-studies/README.md`, the PLAN box, a CHANGELOG `Added` entry and a `Changed` entry, STATE and HANDOFF.

## Numbers

- 120 unit tests OK.
- `conform --coverage`: 188/188 PASS; 96/133 rules referenced, 37 exempt, 0 uncovered.
- Seven example records validate.
- `echo-language` commit `2232272` (4 files, 209 insertions); `software-tools` `e0a739f` and `3d-printerator` `faa987c` unchanged and clean.

## Decisions

- **The case study quotes the record, it does not paraphrase it.** Comparing the parsed JSON block with the committed file member by member is what caught nothing this time — and is the only reason to trust that it will next time.
- **A provider's tag is evidence, not a checksum.** Take 01 proves the distinction: the lyrics Suno wrote back repeat the outro, so the tag can drift from the prompt while the prompt is what was sung.
- **A defect found while documenting an adopter is fixed in the adopter's repository, not worked around in the case study.** The exit-code mismatch and the empty lyrics were both real; recording them as quirks would have left a tool that lies to its own documentation.

## Open

- Phase 3's remaining work is the site, which needs a domain (owner).
- Three normative questions for 0.2, each needing an ADR: `REC-12`'s missing determinism value, `REC-9`'s single prompt field, and a `generated` state.
- Owner review, transfer to `cazucito`, `u-onoma`/`_index` registration.
- The older consistency items unchanged: SEM `null`, `conform --verbose`, one `semver.tag`, `SPDX-7`, CycloneDX, PROV.

# SESSION — 2026-11-27 (the PROV bridge, closed)

## Objective

Finish the bridge the previous run left written, uncommitted and red — and decide whether what it claims about PROV is true.

## Done

- **Fixed the one failing test, and confirmed the rule was not at fault.** `ProvBridgeTests.test_the_claim_requires_no_section_and_forbids_none` passed its sections to `claimed(**claim)`, which places members inside `extensions["variorum:prov"]`; `PROV-3` closes that object, so the rejection was correct. The test now uses `record_with(extensions=..., producer=..., lineage=..., recipe=..., state=...)`. The bridge's own vector `prov/claim-survives-a-full-projection` already asserted the valid shape, which is what identified the helper as the defect.
- **Audited every PROV citation against the published documents** before committing. PROV-DM: §5.1.1/§5.1.2/§5.3.1 definitions; §2.1.2 "PROV does not attempt to specify the conditions under which derivations exist"; §5.2.2 revision, §5.2.3 quotation, §5.2.4 primary source; §5.7.1 "two entities (resp. activities, agents) are equal if they have the same identifier"; §5.7.2 the five reserved attributes; §5.7.2.5 `prov:value` may occur at most once, and Example 53's two entities sharing a value; §5.7.3 "interpretation is outside the scope of PROV"; §5.7.5 qualified name → IRI; §5.4 "a bundle is a named set of provenance descriptions, and is itself an entity"; §5.5.1 "a specialization is not, as defined here, also an influence"; §6 reserved extensibility attributes and Example 56 (a translation typed as a sub-relation of derivation). PROV-CONSTRAINTS: §1.2 anonymous toplevel instance and "PROV instances need not be valid"; §2.4 a graph is violated only by a cycle that includes a strictly-precedes edge; §7.2 "the names of its bundles are distinct". PROV-O: `generatedAtTime` "the time at which an entity was completely created and is available for use"; `invalidatedAtTime` "no longer usable".
- **Corrected one quotation.** The draft claimed §5.5.2 says alternates "fix some aspects of some common thing"; the section says "Two alternate entities present aspects of the same thing". Fixed in `spec/90-extensions/prov.md` 90.6.
- **Finished the documentation the previous run had not started:** README (both PROV mentions and the 188→200 vector count), `spec/00-overview.md` §8, `spec/90-extensions/README.md` (prov.md Written, five bridges, ADR-0014), `spec/vectors/README.md` (group row), CHANGELOG (Added/Changed), CONTEXT, PLAN, STATE, this file and HANDOFF.
- **One unrelated defect, fixed while verifying:** `variorum validate <directory>` raised `IsADirectoryError` as a traceback although `load_record`'s docstring promises a readable error. It now exits 1 with `<path>: not a file` — the sentence `digest` and `stamp` already use — and `RecordLoadingTests` covers a directory and a missing path.

## Numbers

- 128 unit tests OK.
- `conform --coverage`: 200/200 PASS; 99/139 rules referenced, 40 exempt, 0 uncovered.
- Seven example records validate.

## Decisions

- **A vector and a unit test are two implementations of one rule; when they disagree, read both before editing either.** The failing test said `PROV-3` was wrong; the vector exercising the same rule said the test was. The vector won because it is the conformance contract (`ADR-0006`) and the test is a convenience around it.
- **A projection bridge is worth writing even though it has no document to point at.** The four earlier bridges answer "where does the record point"; this one answers "what does each member become", and the three mistakes it names — `created` on the entity, `producer` as attribution, `generation` as Generation — are mistakes a reader would otherwise make plausibly.

## Open

- Owner review, transfer to `cazucito`, site domain, `u-onoma`/`_index` registration.
- Three normative questions for 0.2: `REC-12`'s determinism value, `REC-9`'s single prompt field, a `generated` state.
- The older consistency items: SEM `null`, `conform --verbose`, one `semver.tag`, `SPDX-7`, CycloneDX.

# SESSION — 2026-11-27 (afternoon): the PROV commit, and a null that was not a claim

## Objective

Commit and push the PROV bridge the previous run left in the tree, then close one open consistency item without inventing normative changes.

## Done

- **Committed and pushed the PROV bridge as `25bac33`.** Re-ran the suite and read the full diff before committing: 128 tests, 200/200 vectors, seven examples, schema claim closed, tool 0.7.0, `PROV` in `RULE_FAMILIES`, all docs updated. Nothing needed repair; the previous run's stop was purely the iteration limit. Pushed to `main`, HEAD equals remote.
- **Fixed the SemVer bridge's handling of an explicit `null` claim.** `validate_semver_bridge` read `extensions.get(...)` and returned on `None`, so a record carrying `"variorum:semver": null` skipped `SEM-1`..`SEM-5` and validated; the four bridges written later all test key membership and reject `null`. Changed to `if SEMVER_BRIDGE not in extensions: return`, then read the value. This is the implementation matching existing text, not a rule change: `SEM-1` says "When present, its value MUST be an object" and the schema types all five claims as objects.
- **Added `semver/claim-must-not-be-null`** to `spec/vectors/semver.json` (reject, `SEM-1`) and widened `SemverBridgeTests.test_claim_must_be_an_object` to five non-object values in subTests. Suite 200 → 201 vectors; tests stay 128.
- **Documentation:** CHANGELOG `Fixed` entry, README vector count, STATE counts, HANDOFF and this file. The four older HANDOFF sections keep their "SEM null" open item because they record what those sessions left open; the new section closes it.

## Numbers

- 128 unit tests OK.
- `conform --coverage`: 201/201 PASS; 99/139 rules referenced, 40 exempt, 0 uncovered.
- Seven example records validate.
- `25bac33` pushed; tree clean at the end of the PROV work before this commit.

## Decisions

- **A consistency defect in one bridge is not grounds for a normative change in the other four.** The tempting "fix" was to make the other bridges tolerate `null` the way SEM did; the text and the schema both said the opposite, so the one implementation that disagreed was the defect.
- **Extend the existing test rather than add a near-duplicate.** `test_claim_must_be_an_object` is exactly the rule under repair; a second test method would assert the same predicate for one more value.

## Open

- Owner review, transfer to `cazucito`, site domain, `u-onoma`/`_index` registration.
- Three normative questions for 0.2: `REC-12`'s determinism value, `REC-9`'s single prompt field, a `generated` state.
- Remaining consistency items: `conform --verbose` has no skipped-bridge report, one `semver.tag` per record, `SPDX-7` stated but not performed, CycloneDX still planned.

# SESSION — 2026-11-27 (evening): determinism gets a content grade

## Objective

Close one of the three normative questions the Phase 3 case studies produced, end to end: the `REC-12` gap the `3d-printerator` measurement exposed. No owner decisions involved.

## Done

- **`REC-12` gained a fourth grade, `content`, and the four are now defined.** `none`, `seeded`, `content` and `full` had only ever been listed; the table states what each claims. `content` is the measured middle: the same values under a stated normalization, not necessarily the same bytes. `REC-13` was extended rather than duplicated — a `content` claim requires a verified re-execution exactly as `full` does.
- **`REC-22` (new, SHOULD):** a `content` claim SHOULD state its normalization in `parameters.normalization` (on the recipe, or on the hybrid stage that carries the claim); the tool warns when it is absent. A dedicated member was considered and rejected — `parameters` already holds producer facts no rule can verify, and a member would add surface without adding a check.
- **Fixed the schema defect the member exposed:** `recipe.determinism` was an `enum`, although `REC-12` is a SHOULD, so a standard JSON Schema validator rejected a record `CON-8` calls conformant. The property now carries a description and no assertion.
- **`tests/test_schema.py` (new).** The schema had never been read by a test. It now pins every closed vocabulary the schema and the tool share (recipe kinds, the seven states in three places, the eight relations, actor kinds, algorithms, conformance classes, the five bridge keys) and asserts that `determinism` carries no `type`, `enum` or other assertion.
- **Three vectors, all accepts:** `content` with normalization, `content` without (warning, not invalidation), and an unrecognised grade (the over-strictness guard). Suite 201 → 204.
- **Case study brought forward:** `3d-printerator.md` dates its record's absence to stamping and says the gap is closed by ADR-0015; the record itself may add the grade in one edit (its rebuilds already satisfy `REC-13`), in the adopter's repository.
- ADR-0015; CHANGELOG (`Added`, `Changed`, `Fixed`); README and vectors README counts; PLAN gained the 0.2 questions with this one checked; STATE and HANDOFF updated.

## Numbers

- 139 unit tests OK (was 128).
- `conform --coverage`: 204/204 PASS; 100/140 rules referenced, 40 exempt, 0 uncovered (was 201/201, 99/139).
- Seven example records validate.

## Decisions

- **A grade, not a domain word.** `geometry` would name the CAD case and misname every other medium; `content` names what is determined, whatever the serializer calls it. `canonical` would assert a property of the artifact the record cannot know.
- **A SHOULD, not a MUST.** The case for `content` is that a vocabulary cannot foresee every case; a MUST on the value space would make the next unforeseen case invalid and teach producers to omit the member.
- **The schema must not be stricter than `CON-8`.** This is the same rule the extension-name pattern already followed; the test makes it hard to undo.
- **Extend `REC-13` instead of adding a near-duplicate rule.** Both grades are unverified-claim prohibitions; one identifier, two clauses.

## Open

- Owner review, transfer to `cazucito`, site domain, `u-onoma`/`_index` registration.
- Two normative questions for 0.2: `REC-9`'s single prompt field, a `generated` state.
- Remaining consistency items: `conform --verbose` has no skipped-bridge report, one `semver.tag` per record, `SPDX-7` stated but not performed, CycloneDX still planned.

# SESSION — 2026-11-28 (early): the prompt is one field, and the record names it

## Objective

Close the second normative question the Phase 3 case studies produced: `REC-9` assumed a generator with one prompt field, and Suno's Custom mode has six textual inputs and no box called "prompt".

## Done

- **`REC-9` rewritten.** `recipe.prompt` MUST hold, verbatim, the value of one field the generator accepts — never a concatenation, never a paraphrase — and an absent `recipe.promptField` leaves the mapping unspecified rather than implying the generator has one field.
- **`REC-23` (new, SHOULD):** a generator with more than one textual field SHOULD name the field `prompt` holds in `recipe.promptField`, using the provider's own name, and SHOULD record the remaining fields in `parameters` under their provider names (`REC-11`).
- **`REC-24` (new, MUST):** `promptField`, when present, MUST be a non-empty string and MUST NOT appear without `prompt`.
- `docs/adr/ADR-0016-the-prompt-is-one-field-and-the-record-names-it.md` — four options (an object of named fields, the provider's literal `prompt`, a semantic winner defined in the rule, one string with a declared field name), why the object repeats the split ADR-0015 refused and why the vendor's literal name would move the standard's answer with the vendor.
- Schema types `recipe.promptField` (`minLength: 1`) and binds it to `prompt` with `dependentRequired`; tool 0.9.0 checks both clauses, for a recipe and for every hybrid stage (`REC-19`), and warns on nothing when the member is absent.
- Four vectors in `spec/vectors/recipe.json` (one accept, three rejects); four tests in `tests/test_validate.py`, one pinning that an unnamed prompt draws no warning.
- `docs/case-studies/echo-language.md` records that the question it left open is closed and that `"promptField": "lyrics"` is one edit in the adopter's repository.

## Numbers

- 208 vectors in thirteen groups; `conform --coverage` 102/142 referenced, 40 exempt, 0 uncovered.
- 143 unit tests — re-run green at the start of the lifecycle session on the same day, because this commit did not update STATE, HANDOFF or this file.

## Decisions

- **Absence is silence, not completeness.** Making an absent `promptField` mean "the generator has one field" would repeat the defect ADR-0015 closed for `determinism`: a decision no producer made, read as a claim.
- **One string plus a label, not an object.** An object of named fields gives a member every consumer reads as a string a second grammar and duplicates `parameters` for the non-text half of the same call.

## Open

- The lifecycle question — whether a generated take gets a state of its own — closed later the same day by ADR-0017.
- Owner review, transfer to `cazucito`, site domain, `u-onoma`/`_index` registration.
- The documented deferrals: `conform --verbose` has no skipped-bridge report, one `semver.tag` per record, `SPDX-7` stated but not performed, CycloneDX planned.

# SESSION — 2026-11-28 (lifecycle): two premises, no `generated` state

## Objective

Close the last normative question the Phase 3 case studies produced: what a generated take that was produced but never judged records as its state.

## Done

- **`STA-7` and `STA-9` extended.** With no transitions, `current` MUST be `draft` or `candidate`; the first transition MUST start at `draft` or `candidate`. §5.3 now states the principle: only a premise may be held without a transition, and every state that asserts a decision requires one. §5.2's glosses and the seven values are untouched.
- **`candidate → archived` added to §5.4.** Shelving a batch nobody judged is a decision about activity, not a judgement of the work; without it a record would have to record a rework it never did.
- **`state` is not provenance.** §5.6 says why there is no `generated` state: that a model made the bytes is `producer.kind` and `recipe.kind` (tool, model, prompt, determinism), and `state` records decisions.
- **ADR-0017** records four options — add `generated` (refused: provenance in a section about decisions, and a second premise no rule can distinguish from `draft`), redefine `draft` as "undecided" (refused: answers by emptying the word, leaves finished work labelled unfinished), silence as the only answer (refused: makes the most common machine workflow inexpressible), two premises with no new vocabulary (chosen).
- **Schema:** a `description` on the `state` object; no new assertion. `STA-7`/`STA-9` are relational and were never expressible there.
- **Tool 0.10.0:** `INITIAL_STATES = {"draft", "candidate"}` gates both rules; `LEGAL_TRANSITIONS["candidate"]` gains `archived`.
- **Vectors:** two replaced, three added. `state/empty-transitions-mean-draft` became `state/empty-transitions-cannot-claim-a-decision` (`approved`, no transitions), and `state/first-transition-starts-at-draft` became `state/first-transition-starts-at-a-premise` (`approved → published` with no earlier history). New accepts: born a `candidate`, rejected without a draft step, archived without a judgement. 208 → 211.
- **Tests:** replaced `test_first_transition_must_start_at_draft` — its fixture used `candidate → candidate`, which `STA-10` rejects on its own — with `test_first_transition_must_start_at_a_premise`, and added four for the premises, the still-invalid decision state and the two new edges. `StateVocabularyTests` in `tests/test_docs.py` now compares §5.2's table with `variorum.STATES`.
- **Case studies:** `echo-language`, `software-tools` and `3d-printerator` no longer reason from the old clause; `echo-language` states that the batch can now carry `candidate` with no transitions.

## Numbers

- 148 unit tests OK (was 143).
- `conform --coverage`: 211/211 PASS; 102/142 rules referenced, 40 exempt, 0 uncovered.
- Seven examples validate; the `software-tools-inventory` record keeps its known `REC-5` warning.

## Decisions

- **A transition is an attestation; never require one to reach a state that asserts no decision.** The old rule forced a fabricated `draft → candidate` on every artifact born complete — the one thing a record must not do.
- **The vocabulary does not multiply with the number of ways an artifact can be made.** `candidate` was already the right word; the fix was to let it be held without a transition, not to add `generated`.
- **Two premises, one rule.** `draft` and `candidate` are the only states that assert no decision, and the only two an empty transition list may hold; the five decision states keep their actor-and-timestamp requirement.
- **A third rendering deserves a test.** The spec table defines the vocabulary; nothing read it. `StateVocabularyTests` closes the triangle with `tests/test_schema.py`.

## Open

- Owner review, transfer to `cazucito`, site domain, `u-onoma`/`_index` registration.
- Phase 3's remaining work is the site (domain) and the announcement; no normative question from the case studies is open.
- The documented deferrals: `conform --verbose` has no skipped-bridge report, one `semver.tag` per record, `SPDX-7` stated but not performed, CycloneDX planned.

# SESSION — 2026-11-28 (conformance profile): a report that accounts for what it skipped

## Objective

Close the oldest documented deferral: `conform --verbose` had no "skipped bridge vector" report, so `CON-9`'s permission to skip a bridge an implementation does not claim left the report unaccountable.

## Done

- **`CON-29` (new, §7.5).** A conformance report MUST account for every vector in the suite — passed, failed or skipped — and a skipped vector MUST name whether its class or its bridge was not claimed (`CON-9`). An implementation MAY produce the accounting on request, but MUST NOT state a pass total without the vectors it did not run.
- **`conform --verbose` prints the suite's profile.** One line per class (total, vectors without a bridge claim, bridge-only ones), one line per bridge (total and classes spanned), and one line reconciling a `core`-and-no-bridge claim with the suite total — 67 of 211 run, 144 skipped (93 bridge-only, 51 in other classes). Every number is derived from the loaded vectors; nothing is stored in a document.
- **`CONFORMANCE_CLASS_ORDER`** added beside `CONFORMANCE_CLASSES`, which is now derived from it, so the four class names have one ordered source (the profile's row order, and the order every other listing can adopt).
- **`ProfileTests`** in `tests/test_vectors.py` (six tests): class lines sum to the suite total, each bridge has exactly one line with its count, the reconciling line adds up, `--verbose` prints the block, the default report does not.
- **ADR-0018** — four options (leave it; a JSON report with its own schema; one line per skipped vector; a derived profile plus a rule), why `CON-10`'s argument applies one level up, and why the counts must be computed rather than documented.
- **Docs:** §7.5 defines the profile; `spec/vectors/README.md` and `README.md` point at it; CHANGELOG records `CON-29` and tool 0.11.0.

## Numbers

- 154 unit tests OK (was 148).
- `conform --coverage --verbose`: 211/211 PASS; 102/142 rules referenced, 40 exempt, 0 uncovered. `CON` rules stay outside the coverage denominator, so `CON-29` needs no vector and no exemption.
- Seven examples validate, unchanged.

## Decisions

- **A skip rule without a denominator is not a conformance result.** `CON-9` said implementations MUST skip unclaimed bridges; nothing said a report must say how many. The same argument `CON-10` makes for rejections — cite the rule, or the verdict is untraceable — applies to a pass over an unstated subset.
- **The profile describes the suite and a claim, not the run.** It prints when everything passes, which is exactly when a green report needs to say what it did not measure.
- **No stored counts.** A document with "67 of 211" would be stale at the next vector; the numbers are computed from the suite and the tests recompute them.

## Open

- Owner review, transfer to `cazucito`, site domain, `u-onoma`/`_index` registration.
- The documented deferrals left: one `semver.tag` per record, `SPDX-7` stated but not performed, CycloneDX planned.

---

# SESSION — 2026-11-28 (evening): `SPDX-7` performed, not only stated

## Objective

Close the oldest documented deferral a repository can close without an owner decision: `SPDX-7` required a consumer to compare a record's digest with a file element's `SHA256`, and no command in the repository took an SPDX document. CycloneDX needs a whole bridge and `semver.tag` needs a claim-shape decision; this one needed the implementation the exemption assumed.

## Done

- **`variorum check-spdx <record> <document> [--artifact <file>]`** (`compare_spdx`, `spdx_element`, `spdx_checksums`, `SpdxComparison`, `load_json_object`), tool 0.12.0. It validates the record first, then compares the claim's `document` with the document's `documentNamespace`, the claim's `version` with `SPDXVersion`, resolves the element the claim names among `files`/`packages`, and compares the file element's `SHA256` with `artifact.digest` — recomputing the artifact's hash when `--artifact` is given. Exit `0` agreement, `1` disagreement, `2` no comparison defined.
- **`2` is a separate answer, not a weaker pass.** No `element`, a package element, a file with no `SHA256`, a value that is not 64 hex digits, or a file that is not a JSON object all return `2`; the command never prints `OK` for a comparison it did not make. A package checksum equal to the digest is still `2`, because §90.3 says the value can coincide and `SPDX-7` says no comparison exists.
- **A defect in §90.5 fixed:** the prose promised a local check "on a package that is a single blob" while `SPDX-7` says no comparison is defined for a package. The paragraph now states what the rule states, and the command's behaviour is the rule's.
- **§90.10's three "does not" bullets scoped:** "does not parse", "does not look anything up", "does not recompute" were true of record validation and false of the tool. They now say so, and name `check-spdx` as the consumer that opens one document and never fetches one.
- **ADR-0019** records the four options — `validate --spdx-document` (refused: conformance would depend on a neighbouring file), leaving the rule unperformed (refused: an exemption about vectors is not permission for the tool to have no implementation), a generic `check` (refused: only SPDX has a document to open), a named consumer command (chosen) — plus why a package equality is not evidence and why an uppercase checksum still compares.
- **`CheckSpdxTests`** (18 tests) in `tests/test_validate.py`; `SPDX-7`'s exemption reason names the command; README, extensions README and CHANGELOG updated.

## Verified

- 172 unit tests OK (was 154).
- `conform --coverage`: 211/211 PASS; 102/142 rules referenced, 40 exempt, 0 uncovered.
- Seven examples validate.
- The command run by hand on the shipped fixture: `check-spdx <base spdx record> hello.spdx.json --artifact hello.txt` → 0, six lines, `OK — the record, the document and the artifact agree about the same bytes (SPDX-7)`; without `--artifact` it ends with the sentence that two statements were compared and not a recomputation from the bytes; a package element → 2 with `[SPDX-7]`; a document with another namespace → 1 with `[SPDX-3]`.

## Decisions

- **A consumer obligation with no consumer is a preference wearing a normative keyword.** The exemption is about what a *vector* can decide, not about what the implementation can do; the reference tool can hold three files even when a vector can hold one.
- **Disagreement and no-comparison are different exit codes.** Reporting `0` for a claim with no `element` would repeat the defect `CON-29` closed for skipped vectors, one level down: a green mark over a comparison nobody made.
- **The command is not a second validator.** It reads four facts and one checksum, never decides whether the document is conformant SPDX, and refuses to compare a verification code, a `SHA1` or an external document checksum (`SPDX-8`).

## Open

- Owner review, transfer to `cazucito`, site domain, `u-onoma`/`_index` registration — unchanged.
- Two documented deferrals left: one `semver.tag` per record, and CycloneDX as the one planned bridge.

---

# SESSION — 2026-11-29: the last planned bridge (CycloneDX)

## Objective

Close the sixth bridge — CycloneDX — which the previous run had left written but uncommitted and unwired: a spec document and half a validator, no vectors, no schema, no tests, no ADR, no CHANGELOG, suite state unknown.

## Done

- **Wired the bridge into the validator.** `validate_cyclonedx_bridge` (CYC-1..CYC-7) is called from `validate_record`, `CYC` joined `RULE_FAMILIES`, and the tool became 0.13.0. The rules: the claim is an object with exactly `specVersion`, `serialNumber`, `revision`, optional `component`; the edition is closed to `"1.6"`/`"1.7"`; the serial number is a lowercase `urn:uuid:` UUID; the revision is an integer ≥ 1 (a bool is not an int); the component is a non-empty `bom-ref` that must not begin `urn:cdx:`; `id` must not become the serial number, a BOM-Link or a `bom-ref`.
- **`variorum check-cyclonedx <record> <document> [--artifact <file>]`** (`command_check_cyclonedx`, `compare_cyclonedx`, `cyclonedx_components`, `cyclonedx_component`, `cyclonedx_hashes`, `CyclonedxComparison`). It validates the record, reads `bomFormat`, `specVersion`, `serialNumber` and effective `version`, resolves the named component through `metadata.component`, `components` and nested `components`, and compares the file component's `SHA-256` with the digest — case-insensitively, since §6.6.1.16.3 admits either case. Exit `0`/`1`/`2`; `2` for no `component`, a non-`file` component, no `SHA-256`, more than one, a non-64-hex value, or a document that is not a JSON object.
- **Vectors:** `spec/vectors/cyclonedx.json`, 18 vectors (rejects for claim shape, edition, serial, revision, component, fifth member and the three identity temptations; accepts for no `component`, `1.6`, revision `2`, and an unclaimed record). `CYC-8`..`CYC-10` added to `exemptions.json` with consumer reasons. Suite 211 → 229; coverage 109/152 referenced, 43 exempt, 0 uncovered.
- **Schema:** `variorum:cyclonedx` typed (closed `specVersion`, UUID-URN pattern in step with the tool's regex, integer `revision` ≥ 1, non-empty `component` refusing `urn:cdx:`, `additionalProperties: false`). `CYC-7` stays tool-enforced like `SPDX-6`.
- **Fixture:** `hello.cdx.json` validated against the published CycloneDX 1.7 schema — fetched fresh, checked with `jsonschema` in a throwaway venv, 0 errors. The schema is not vendored; the check is recorded, not a test.
- **Tests:** `CyclonedxBridgeTests` (10) and `CheckCyclonedxTests` (23) in `tests/test_validate.py`; `tests/test_schema.py` and `tests/test_vectors.py` updated for the sixth bridge and fourteenth group.
- **Docs:** `spec/90-extensions/cyclonedx.md` (written by the previous run, reviewed clause by clause here), `docs/adr/ADR-0020-cyclonedx-bridge-pins-a-bom-revision.md`, README, `spec/00-overview.md` §8, `spec/90-extensions/README.md` (Planned now empty), `spec/vectors/README.md`, CONTEXT, PLAN, CHANGELOG, STATE and HANDOFF.

## Verified

- 205 unit tests OK (was 172).
- `conform --coverage --verbose`: 229/229 PASS; 109/152 rules referenced, 43 exempt, 0 uncovered; profile core 178 (68 without a bridge claim, 110 bridge-only), lineage 12, recipe 29, attestation 10; six bridges: semver 18, c2pa 16, swhid 31, spdx 17, prov 11, cyclonedx 17; 68 of 229 run under `core` and no bridge.
- Seven examples validate (the known `REC-5` warning on `software-tools-inventory` is a SHOULD, ADR-0005).
- `check-cyclonedx` by hand on the fixture: `0` with all three values recomputed; a changed digest → `1 [CYC-9]`; no `component` → `2 [CYC-10]`; an `application` component → `2 [CYC-9]`.

## Decisions

- **One bridge document per BOM format.** The claim's identity members differ (namespace vs serial+counter), so folding CycloneDX into `spdx.md` would blur which standard owns which rule (ADR-0020).
- **`revision` not `version`.** `version` already means the edition in the SPDX claim; a reader carrying the habit across bridges would misstate one of them.
- **Closed editions.** `"1.6"` and `"1.7"` were compared member by member and agree on everything read here; `"1.5"` was not verified and `"1.8"` does not exist. A claim states what was checked.
- **A non-`file` component is `2`, never a guess.** The standard does not define the pre-image, so the only honest answer is that no comparison exists.

## Open

- Owner review, transfer to `cazucito`, site domain, `u-onoma`/`_index` registration — unchanged.
- One documented deferral left: `extensions["variorum:semver"].tag` holds one tag per record.

---

# SESSION — 2026-11-29 (second run): the bridge committed, and the list measured

## Objective

Commit the CycloneDX bridge the previous run left green but uncommitted, after re-verifying it, and audit the one paragraph that had already been corrected once: §90.7's enumeration of the differences between the 1.6 and 1.7 schemas.

## Done

- **Re-verified before touching anything.** 205 unit tests OK; `conform --coverage` 229/229 PASS (109/152 rules referenced, 43 exempt, 0 uncovered); the seven examples validate; `check-cyclonedx` on the shipped fixture returns `0` with the artifact recomputed from `hello.txt`; the fixture still validates against the published 1.7 schema in the throwaway venv (`jsonschema`, 0 errors).
- **The enumeration was still incomplete.** The previous run had widened it from three differences to the members under discussion; a mechanical walk of both published schemas (every `definitions` entry, every nested `properties`, every `enum`) found **91 definitions in 1.6 and 108 in 1.7**, none removed, no property removed or retyped, and: 17 new definitions (a patent structure, the IKEv2 transform model, `citation`, `tlpClassification`, a shared `licensing` block, `relatedCryptographicAsset(s)`), 25 new properties (nine on existing definitions and the root `citations`, sixteen inside the cryptography block), 2 extended enumerations (`hash-alg` + two Streebog values, `externalReference.type` + four types), 16 newly deprecated nodes, and 46 changed property objects that are otherwise descriptions, a title and one `meta:enum`.
- **§90.7 rewritten as the measurement.** A lead paragraph states the method and the counts, four bullets group the additions, and a closing paragraph names the members this bridge reads and why they are unchanged. The opening of `cyclonedx.md` and the `specVersion` bullet of ADR-0020 now scope their claim to the members read and point at §90.7 instead of carrying a partial list of their own.
- **No rule changed.** `CYC-2` still names `"1.6"` and `"1.7"`; no schema, vector, rule or test moved. The correction is prose plus a CHANGELOG `Fixed` entry and a MEMORY entry.

## Verified

- 205 unit tests OK.
- `conform --coverage` 229/229 PASS; 109/152 rules referenced, 43 exempt, 0 uncovered.
- Seven examples validate; `check-cyclonedx` → `0`.
- Committed as `366a1ed` and pushed to `main`; HEAD equals the remote.

## Decisions

- **A correction that widens a list without widening the method is not a correction.** The inventory now comes from a walk of the whole document, with counts a reader can check, not from the areas under discussion.
- **The claim stays narrower than the evidence.** What the bridge needs is that no member it reads changed; the bullets exist so a reader can see that the rest changed somewhere else, not to promise the bridge tracks those changes.

## Open

- Owner review, transfer to `cazucito`, site domain, `u-onoma`/`_index` registration — unchanged.
- One documented deferral left: `extensions["variorum:semver"].tag` holds one tag per record.

---

# SESSION — 2026-11-29 (third run): the counts the documents state about the suite

## Objective

Audit the counts this repository states about its own vector suite — the pending item the previous run left detected but unfixed — and make the ones a test can read impossible to get wrong again.

## Done

- **Eleven sentences, every one wrong in at least one number.** Six changelog entries and five ADR consequences described a bridge group's vectors. `spec/vectors/c2pa.json` was recorded as 19 in the changelog and in ADR-0011; `git log --diff-filter=A` shows one commit for that file and `git show` it with 17 vectors, so 19 was never true. Ten of the sentences said "each marked" beside a total, and each of the six bridge groups carries one unclaimed control — "18, each marked, plus one accept without the claim" cannot describe 18 vectors.
- **Measured instead of recalled.** The six groups at their creating commits: c2pa 17 (16 + 1), semver 18 at introduction (17 + 1; the `SEM-1` vector later made 19), spdx 18 (17 + 1), swhid 32 (31 + 1), prov 12 (11 + 1), cyclonedx 18 (17 + 1). `ast` over `tests/test_validate.py`: `CheckCyclonedxTests` has 23 methods and had 23 in `366a1ed` — the changelog's "22" was wrong at birth.
- **A rule with a home.** `spec/vectors/README.md`'s Layout table gains a `Vectors` column; the page states that prose may carry a delta ("adds 18 vectors") because a delta never goes stale, while a group's present size lives in that column and is checked. "Adding a vector" gains the step that keeps the column, the files and the total in step.
- **The eleven sentences rewritten**, each keeping its enumeration and naming what the file proves; semver's dates its numbers (18 then, 19 today, attributing the nineteenth), ADR-0011's 19 is gone, and ADR-0013's contradictory "each marked … plus an accept with no `element`" became "among them the document-only claim".
- **`VectorCountClaimTests`** (four tests in `tests/test_docs.py`): the table covers every group file and nothing else, every row equals its file, the table sums to `README.md`'s 229 in fourteen groups, and every bridge group carries exactly one unclaimed accept control.
- **The tests were mutated to prove they bite:** a wrong row, a wrong total and a dropped row each failed the corresponding test, and the files were restored byte for byte.

## Verified

- 209 unit tests OK (was 205).
- `conform --coverage` 229/229 PASS; 109/152 rules referenced, 43 exempt, 0 uncovered.
- Seven examples validate; `check-cyclonedx` unaffected.
- No vector, rule, schema, tool or example changed.

## Decisions

- **A present-tense count of a growing file is a claim nothing checks; a delta is not.** The repository already knew this for lists (§90.7, twice) and had not applied it to numbers about its own suite.
- **The table is the single source, so the test has one thing to read.** Scattering "N of them marked" through eleven paragraphs would have left eleven claims with the same half-life and no denominator.

## Open

- Owner review, transfer to `cazucito`, site domain, `u-onoma`/`_index` registration — unchanged.
- One documented deferral left: `extensions["variorum:semver"].tag` holds one tag per record.

---

# SESSION — 2026-11-30

## Objective

Finish the work the previous run left uncommitted — the published JSON Schema measured against the vector suite (`CON-30`) — verify it end to end, and close it with the README, the state files, a commit and a push.

## Done

- **Re-verified before touching anything:** the tree held the schema assertions, `CON-30`, ADR-0021, `tests/test_schema_vectors.py`, `SchemaPatternTests` and the `schema` CI job, all uncommitted. 217 tests passed with `jsonschema` and without it (5 skipped), `conform --coverage` 229/229, seven examples valid.
- **Two numbers in ADR-0021 were wrong and were measured, not kept.** "Four of the 152 record rules are decided halfway … and thirteen are not decided at all" named the right sets and the wrong denominator: the 152 includes rules no reject vector cites. Measured over the 226 record vectors, 85 record rules are cited by a reject vector — 68 complete, four halfway (`ID-4`, `REC-6`, `REC-19`, `SWH-2`), thirteen not at all. `CON-5`/`CON-6` constrain records but live in §7.3, outside `spec_rule_ids`' record families; the ADR now says so.
- **`SCHEMA_ENFORCED` stayed at 68.** Declaring `CON-5`/`CON-6` was tried and failed `test_every_declared_rule_exists_in_the_spec`; widening `spec_rule_ids` to count §7.3 would change the coverage contract and every count in the repository, so the attempt was reverted and the reason written down.
- **The README bullet the CHANGELOG already claimed** ("the schema is part of the contract and is tested against the same suite in CI") now exists in the Conformance list; until this session the CHANGELOG described a README that did not have it.
- **Four schema mutations proved the new tests bite:** `tool` dropped from a `build` recipe (`REC-3`), `created`'s offset pattern removed (`CORE-5`), `recipe.inputs[].ref` unconstrained (`REC-15`), the `SEM-2` block deleted. Each failed; the schema was restored byte for byte and the unmutated run passed.
- STATE, HANDOFF, SESSION and MEMORY updated; CHANGELOG's 68/85 split written where the declaration lives.

## Verified

- 217 unit tests OK with `jsonschema` (no skips) and OK without it (5 skipped, 212 run).
- `conform --coverage` 229/229 PASS; 109/152 rules referenced, 43 exempt, 0 uncovered.
- Seven examples validate; four schema mutations failed and the restored schema passed.

## Decisions

- **A declaration is only as true as its denominator.** The ADR's halfway/undecided split was right; the total it was divided by was not. Counting the rules a reject vector actually cites (85) reconciled 68 + 4 + 13, which the "152" could not.
- **The schema's declaration does not grow to look complete.** `CON-5`/`CON-6` are asserted by the schema and exercised by vectors, but they are conformance-section rules; counting them would redefine the coverage contract, which needs an ADR, not a patch.

## Open

- Owner review, transfer to `cazucito`, site domain, `u-onoma`/`_index` registration — unchanged.
- `CON-5`/`CON-6` sit outside the coverage contract's 152 by design; if a future session wants them counted, it is an ADR.
- One documented deferral left: `extensions["variorum:semver"].tag` holds one tag per record.

---

# SESSION — 2026-12-01

## Objective

Commit the work the previous run left uncommitted — attestation performed by the reference tool rather than only specified — after verifying it end to end, and close it with the documents, a commit and a push.

## Done

- **Re-verified before touching anything:** the tree held `keygen`/`sign`/`verify`, the JCS serialiser, the Ed25519 implementation, ADR-0022, ADR-0023, §6.7, `tests/test_attestation.py` and one vector, all uncommitted. 276 tests passed with `jsonschema` 4.26 and without it (5 skipped); `conform --coverage` 230/230; seven examples valid.
- **Exercised the CLI instead of reading it.** Declared the `attestation` class, signed with one key, signed again with a second, validated, and verified with both keys (`0`), one key (`1`), no key (`2`) and an unsigned record (`2`); changed one byte of `size` and got `[ATT-8]`. `keygen` wrote `0600`/`0644`, refused an existing path, and `--public-out` was checked before the private half was written. One probe used a top-level `conformance` member instead of `extensions["variorum:conformance"]` and drew the `CORE-7` warning it deserved — the tool was right, the probe was wrong.
- **A private-key scratch directory was found in the tree.** `.attest-check.gskFLG/` held eight files from the previous run's manual exercise, including two private JWKs. Removed; `.attest-check.*` added to `.gitignore`; manual exercises now belong in the scratch directory.
- **Measured the defect class the `ATT-1` fix exposed:** `lineage`, `recipe`, `state`, `producer` and `extensions` all accept an explicit `null` with no error and no warning, while `LIN-1`, `REC-1`, `STA-1`, `ID-10` and `CORE-9` say "when present, MUST be an object". Recorded for its own session; fixing it touches five sections, their vectors and every count.
- CHANGELOG, STATE, HANDOFF, SESSION and MEMORY updated; commit and push.

## Verified

- 276 unit tests OK with `jsonschema` 4.26 (no skips) and OK without it (5 skipped, 271 run).
- `conform --coverage --verbose` 230/230 PASS; 109/152 rules referenced, 43 exempt, 0 uncovered; profile 178 + 12 + 29 + 11 = 230 and 68 run + 162 skipped under `core`-and-no-bridge.
- Seven examples validate; the real attestation flow returns 0/1/2 as documented.

## Decisions

- **A command that cannot succeed is worse than a missing one.** `verify` reported `ATT-0` (a rule the spec never defined) and `ATT-1` for a conformant unsigned record, and could not exit `0` for any input. The fix is the ADR's three answers, not a fourth status.
- **A command that writes the member a rule requires validates a probe.** `sign` on a record declaring `attestation` was blocked by `CON-6`; the placeholder copy checks every other rule, and `ATT-6` removes the whole member from the signed bytes, so the stand-in never reaches a signature.
- **Key material never enters the repository.** The scratch directory was removed and its pattern ignored; the tool's `keygen` refuses to overwrite and never prints `d`.

## Open

- Owner review, transfer to `cazucito`, site domain, `u-onoma`/`_index` registration — unchanged.
- The five-member null audit (`lineage`, `recipe`, `state`, `producer`, `extensions`): same class as `ATT-1`, measured today, its own session.
- `ATT-8`/`ATT-9` stay exempt from the suite; a vector kind with a test key and a verdict would be a suite revision.
- One documented deferral left: `extensions["variorum:semver"].tag` holds one tag per record.

---

# SESSION — 2026-12-01 (second run: the null audit closed, and the red that was a count)

## Objective

Finish what the previous run left: the working tree held fifteen new `null` reject vectors and a corrected tool, seven red tests with `jsonschema` installed, and no commit. Diagnose the red, complete every count and document, and close the audit with a commit and a push.

## Done

- **The seven red tests were not seven defects.** The handoff guessed `tests/test_schema_vectors.py`; measured, all seven were `subTest` failures of `VectorCountClaimTests.test_every_layout_row_states_the_files_size` in `tests/test_docs.py` — one per group that had grown (`core` 9→10, `identity` 13→17, `scheme` 12→15, `lineage` 11→12, `recipe` 28→32, `state` 23→24, `conformance` 7→8). `tests/test_schema_vectors.py` passed untouched.
- **The table and the total were fixed from the files, not from the failure messages:** every row recomputed from its JSON, the sum 245, and `README.md`'s "230 … in fourteen groups" moved to 245.
- **The decision the previous run took was undocumented.** Wrote `docs/adr/ADR-0024-a-member-written-as-null-is-present.md` — the audit, the four options, and why no rule id was added — and defined **Present** in `spec/00-overview.md` §4, because a reader implementing from the specification alone met the same question the tool had answered by accident.
- **Two claims in the handoff were measured rather than inherited.** All fifteen new reject vectors are rejected by `jsonschema` 4.26 as well as by the tool (`type: object` never admitted `null`), so the schema was right and the tool was the only rendering that disagreed. And the traceback count: sixteen malformed shapes run against `git show HEAD:tools/variorum.py` and against the working tree — 13 ended in `TypeError: unhashable type` before, 0 after. The handoff said "14"; the measured number is 13 of that sixteen.
- CHANGELOG (three `Added`, two `Changed`), STATE, HANDOFF, SESSION and MEMORY updated; commit and push.

## Verified

- 276 unit tests OK with `jsonschema` 4.26 (no skips) and OK without it (5 schema tests skip, 271 run).
- `conform --coverage --verbose` 245/245 PASS; 109/152 rules referenced, 43 exempt, 0 uncovered; profile 188 + 13 + 33 + 11 = 245, and 78 run + 167 skipped under `core`-and-no-bridge.
- Seven examples validate; all fifteen new vectors draw exactly the single rule each expects, from both implementations.

## Decisions

- **Presence is the key, not the value.** `if name not in record` is the only silence; a written `null` is a member with no value and its own rule says what that is (ADR-0024). The published schema had always read it that way.
- **No new rule id.** The reading is common to rules that already exist; a new `CORE-` rule would have moved the coverage contract's denominator for a clarification.
- **One defect, one rule.** `CON-6` does not report a present-but-malformed member a second time; the member's own rule (`LIN-1`, `REC-1`, `ATT-1`) already names it.

## Open

- Owner review, transfer to `cazucito`, site domain, `u-onoma`/`_index` registration — unchanged.
- One documented deferral left: `extensions["variorum:semver"].tag` holds one tag per record.
- `ATT-8`/`ATT-9` stay exempt from the suite; a vector kind with a test key and a verdict would be a suite revision.

---

# SESSION — 2026-12-02

## Objective

Finish what the previous run left uncommitted: the schema and the reference tool measured against each other over mutations of every accept vector. The tree held the schema changes, the tool changes, twenty-two vectors and eleven tests; it had no ADR, no changelog entry, no session documents and no commit.

## Done

- **Re-verified before touching anything.** 287 tests passed with `jsonschema` 4.26 (no skips) and without it (5 skipped); `conform --coverage` 267/267, 110/152 rules referenced, 43 exempt, 0 uncovered; seven examples valid. The working tree was the only source; nothing in it needed repair.
- **Measured both sweeps before and after, instead of inheriting the numbers.** Over eight hand-built bases (3,295 mutations, both C2PA locations, a hybrid pipeline, every recipe kind): `HEAD` produced 443 records the tool accepted and the schema rejected, the working tree 0. Over every accept vector: 14,885 mutations over the 69 bases `HEAD` ships produced 1,535 findings, and the `HEAD` schema rejected outright the twelve new accept vectors (corrected by the next session: the twelve are the ones added here, not bases the old suite held); after the correction, 17,459 mutations over the suite's 81 bases produced 0.
- **The three pending bridge tests and the permanent sweep.** `SemverBridgeTests`, `SpdxBridgeTests` and `CyclonedxBridgeTests` gained the `null` case in their existing loops. `tests/test_schema_vectors.py::SchemaMutationTests` (two tests) now runs the accept-vector sweep on every suite run: every accept vector is a base, every member overwritten with one value of each JSON type, and a record the tool accepts must be accepted by the schema.
- **The test was proved to bite.** `artifact.name`'s old `{"type": "string", "minLength": 1}` was put back: both tests failed, naming `identity/artifact-name-is-informational: 7 is not of type 'string'`; the schema was restored byte for byte and `cmp` reported identical.
- **The count test was red first.** Twelve groups grew; `VectorCountClaimTests` named each row, and `spec/vectors/README.md`'s table and `README.md`'s total were recomputed from the files (267 in fourteen groups). The previous session's MEMORY entry described exactly this failure order; it held.
- **ADR-0025 written,** recording the four options (relax the schema everywhere; tighten the tool everywhere; keep the schema and declare its unbacked assertions; per member, keep what a rule states and correct the tool where it does not enforce it), the principle, every removed and added assertion, the two sweep counts, the mutation test, and the four questions left to 0.2.
- CHANGELOG (`Added`, `Changed`, `Fixed`), STATE, HANDOFF, SESSION and MEMORY updated. **The run ended before `git add`:** the commit and push, and the re-measurement that corrected the "twelve" sentence above, belong to the next session.

## Verified

- 289 unit tests OK with `jsonschema` 4.26 (no skips) and OK without it (7 skipped, 282 run).
- `conform --coverage --verbose` 267/267 PASS; 110/152 rules referenced, 43 exempt, 0 uncovered; profile core 199 (86 without a bridge claim, 113 bridge-only), lineage 14, recipe 43, attestation 11 = 267, closing with 86 run and 181 skipped under `core`-and-no-bridge.
- Seven examples validate; both agreement sweeps report 0 in the direction `CON-30` forbids.

## Decisions

- **An assertion needs a rule.** A schema property may assert a shape only where the specification states one; where it does not, the property documents the omission in a `description`, so the next reader does not restore it as a cleanup. Where a rule does state a shape, the tool is the rendering that moves.
- **The declaration does not grow to look complete.** `SCHEMA_ENFORCED` stays at 68 — no rule was added — and the mutation test measures the direction without declaring anything. Widening the declaration would re-derive every number in ADR-0021 for a measurement that already runs.
- **The permitted direction is counted, not hidden.** 138 records over the eight-base sweep are rejected by the tool and accepted by the schema; each is a rule a JSON Schema cannot express or a member required but untyped. The number is in the ADR.

## Open

- Owner review, transfer to `cazucito`, site domain, `u-onoma`/`_index` registration — unchanged.
- The four 0.2 questions in ADR-0025: `ID-6`, `SCH-3`, `ID-10` and `REC-7` stating "string"; `REC-7`'s `model` typed in the schema; and the `1.0` integer question, documented and not expressed.
- One documented deferral left: `extensions["variorum:semver"].tag` holds one tag per record.

---

# SESSION — 2026-12-02 (second run)

## Objective

Commit the schema/tool work the previous run left verified but uncommitted, after re-verifying it and re-measuring the numbers its ADR cites.

## Done

- **The tree was re-verified before anything was staged.** 289 unit tests OK with `jsonschema` 4.26 (no skips) and OK without it (7 skipped, 282 run); `conform --coverage --verbose` 267/267 PASS, 110/152 rules referenced, 43 exempt, 0 uncovered, profile 199 + 14 + 43 + 11 = 267 with 86 run and 181 skipped under `core`-and-no-bridge; all seven examples validate, the `software-tools-inventory` record with its known `REC-5` warning; `variorum 0.16.0 (spec 0.1)`.
- **The `HEAD` sweep was re-measured from an exported tree.** `git archive HEAD` into the scratch directory and the same mutation script re-run with `jsonschema` 4.26 produced **14,885 mutations over 69 bases and 1,535 records the tool accepted and the schema rejected** — the ADR's numbers exactly, from a source the previous run did not leave behind.
- **One sentence did not survive the re-measurement.** The ADR said "twelve accept vectors rejected outright" at `HEAD`; measured against the 69 accept vectors `HEAD`'s own suite ships, the count is **0** — the `HEAD` schema accepts them all. The twelve are the twelve *new* accepts added with this work, each pinning a freedom the old schema had taken away: running the `HEAD` schema against the working tree's 81 accept vectors rejects exactly those twelve and no other. ADR-0025, CHANGELOG (`Added` and `Fixed`), STATE, MEMORY and the previous HANDOFF entry now say so; no number was invented and none was dropped.
- **The mutation test was proved to bite again, and the schema restored.** With the working tree's schema copied to the scratch directory, `artifact.name`'s `{"type": "string", "minLength": 1}` was put back: both `SchemaMutationTests` failed, naming `identity/artifact-name-is-informational: 7 is not of type 'string'`. The backup was copied back and `cmp` reported the file identical byte for byte; the two tests then passed in 0.8 s. The first attempt at this exercised the wrong path (`$defs.artifact`, which does not exist) and failed with a `KeyError` before touching anything — the schema was never left mutated.
- **A commit that had not happened is no longer claimed.** The previous run's HANDOFF and SESSION entries ended "commit and push"; `git log` showed `ad50207` and a dirty tree. Both sentences now say the run ended before `git add` and name this session as the one that performed the commit and push.
- **Committed and pushed.** No schema, tool, vector or test was authored in this session: the commit is the previous run's tree plus these documentation corrections.

## Verified

- 289 unit tests OK with `jsonschema` 4.26 (no skips) and OK without it (7 skipped, 282 run).
- `conform --coverage --verbose` 267/267 PASS; 110/152 rules referenced, 43 exempt, 0 uncovered; profile 199 + 14 + 43 + 11 = 267, 86 run and 181 skipped under `core`-and-no-bridge.
- Seven examples validate; the `HEAD` sweep reports 14,885 mutations / 1,535 findings, the working-tree sweep 17,459 mutations / 0 findings; `HEAD` equals the remote after the push.

## Decisions

- **A historical count is re-derived, not inherited.** The two sweeps were re-run from an exported `HEAD` because the ADR's before-numbers are the evidence for the decision; one of them (the twelve) named a different set than the sentence around it implied, and the sentence moved to the measurement.
- **Corrections are annotated, not hidden.** The previous run's SESSION entry says in place that the next session corrected its "twelve" sentence, following the precedent that corrected a "HEAD equals the remote" sentence describing a push that had not happened.

## Open

- Owner review, transfer to `cazucito`, site domain, `u-onoma`/`_index` registration — unchanged.
- The four 0.2 questions in ADR-0025, unchanged: `ID-6`, `SCH-3`, `ID-10` and `REC-7` stating "string"; `REC-7`'s `model` typed in the schema; and the `1.0` integer question.
- One documented deferral left: `extensions["variorum:semver"].tag` holds one tag per record.

---

# SESSION — 2026-12-03 (the vocabulary triangle, documented and committed)

## Objective

Finish the work the previous run left green but undocumented: nine tests comparing every closed vocabulary in `spec/` with `tools/variorum.py`, one test resolving the bridges' internal `§90.N` references, and two tests measuring `CON-11`/`CON-12` over every record the repository ships — then write the documents and commit.

## Done

- **The suite was re-run before anything was written.** 300 tests OK with `jsonschema` 4.26 (no skips, Hermes venv) and OK without it (7 skipped, 293 run, system Python 3.13.5); `conform --coverage --verbose` 267/267 PASS, 110/152 rules referenced, 43 exempt, 0 uncovered; seven examples validate, the `software-tools-inventory` record with its known `REC-5` warning; `variorum 0.16.0 (spec 0.1)`.
- **Two of the new tests were proved to bite, not only to pass.** §3.2's `render` renamed to `renderx` failed `VocabularyTableTests.test_lineage_relations`; `## 90.7` renamed to `## 90.77` in `cyclonedx.md` failed `BridgeSectionReferenceTests` naming `90.7`. Both files were restored from copies taken in the scratch directory, and `git diff --stat` on each was empty afterwards. A first attempt renamed a heading in `c2pa.md`, which carries no internal `§90.N` reference: the test passed because there was nothing to resolve in that document, and the class's aggregate `checked > 0` assertion is what keeps the scan from being vacuous.
- **Documents written:** CHANGELOG (three `Added` entries: the nine-vocabulary class, the bridge-reference class, the `CON-11`/`CON-12` class, with the 289 → 300 delta), STATE (`Updated` date, the test-inventory bullet, the verification bullet with both mutations, counts 289 → 300 and 282 → 293), HANDOFF (this session, at the top), MEMORY (two lessons), this entry.
- **Nothing normative changed.** No spec rule, schema property, tool version, vector, example or ADR was authored or edited in this session; the code commit is the previous run's two test files, and the documentation commit records it.

## Verified

- 300 unit tests OK with `jsonschema` 4.26 (no skips); 300 OK without it, 7 skipped (293 run).
- `conform --coverage --verbose` 267/267 PASS, 110/152 rules referenced, 43 exempt, 0 uncovered; seven examples validate.
- The working tree carried only `tests/test_docs.py` and `tests/test_vectors.py` before the documents; `main` equals the remote after the push.

## Decisions

- **A per-document reference scan cannot require every document to cite itself.** `c2pa.md` holds no `§90.N` reference, so it passes with any heading; the assertion that the scan matched at least one reference across the six documents is what keeps the class from being silently empty. The docstring says foreign references are out of scope, so the next reader does not "fix" the test by widening it to `§6.6.1.16`.
- **The unit-test total lives in STATE as a measurement, and the changelog records only deltas.** No README sentence states the total; the count test that exists for vectors has no counterpart for tests, so the one place it is written is the file a session updates.

## Open

- Owner review, transfer to `cazucito`, site domain, `u-onoma`/`_index` registration — unchanged.
- The four 0.2 questions in ADR-0025, unchanged: `ID-6`, `SCH-3`, `ID-10` and `REC-7` stating "string"; `REC-7`'s `model` typed in the schema; and the `1.0` integer question.
- One documented deferral left: `extensions["variorum:semver"].tag` holds one tag per record.

# SESSION — 2026-12-03 (second run: the coverage line, made to add up)

## Objective

Audit the conformance report against its own denominator — the coverage line, the exemption list and the rule families behind them — and close whatever the audit found, without touching a normative rule.

## Done

- **Found the defect by adding up a sentence nobody had added up.** `conform --coverage` printed `110/152 rules referenced, 43 exempt, 0 uncovered`. Three correct counts, one impossible statement: 110 + 43 = 153 for 152 defined rules. `coverage_report` derived each count from a different expression — `len(defined & referenced)`, `len(set(exemptions) & defined)`, `defined - referenced - set(exemptions)` — so a rule that is both cited by a vector and listed as exempt was counted in both, and the subtraction that produces `uncovered` could not notice an overlap.
- **Named the overlap and dated it.** `ID-6` was listed as exempt with the reason "an obligation on consumers, which no record can demonstrate" and cited by `identity/artifact-name-is-informational`, the accept vector [ADR-0025](../docs/adr/ADR-0025-a-schema-assertion-needs-a-rule-behind-it.md) added as the first vector that rule ever had. Since that commit the reason was false: a record decides `ID-6`, by accepting a non-text `artifact.name` that the schema must not reject (`CON-30`).
- **Made the three counts a partition.** `listed = set(exemptions) & defined`, `exempted = listed - referenced`, `contradicted = sorted(listed & referenced)`, `uncovered = defined - referenced - listed`, so `covered + exempt + uncovered == len(defined)` by construction. A contradicted entry is a `CON-25` issue naming the rule — the rule whose premise ("why no record can decide it") a vector falsifies. No rule id added; `CON` rules are outside the 152, so the coverage contract's denominator does not move.
- **Removed `ID-6` from `exemptions.json`** (43 → 42 entries). The line now reads `110/152 rules referenced, 42 exempt, 0 uncovered` and adds up.
- **Moved the prose with the tool, without a new rule.** `spec/07-conformance.md` §7.5 names the second failure mode of `--coverage` and cites ADR-0026; §7.6 states that the counts partition the denominator and that an accept vector references a rule exactly as a reject does. `spec/vectors/README.md` step 4 states the retirement duty where a contributor adds an exemption.
- **[ADR-0026](../docs/adr/ADR-0026-an-exemption-a-vector-decides-is-stale.md)** records the four options and why the partition-plus-check is the only one that keeps the reason true at the moment it stops being true.
- **Two tests, both proved to bite.** `test_the_coverage_line_accounts_for_every_rule` parses the printed line, checks its denominator against `spec_rule_ids` and asserts the sum. `test_an_exemption_a_vector_decides_fails_under_con_25` builds the contradiction on a copy of the shipped list and asserts one `CON-25` issue naming the rule plus an exempt count equal to the listed rules no vector cites. Restoring the real stale `ID-6` entry failed the suite naming `ID-6`; reverting the summary to `len(listed)` failed the arithmetic test with `153 != 152`. Both files restored from the scratch directory; `git diff` then held only the intended edits.
- **Docs:** CHANGELOG `Fixed`, ADR-0025's present-tense "43 exempt" annotated, STATE (tool 0.16.1, 302 tests, 42 exempt, a verification bullet), HANDOFF, MEMORY, this entry.

## Verified

- 302 unit tests OK with `jsonschema` 4.26 (no skips; installed in a throwaway venv under the scratch directory, because no interpreter on the host carries the package) and OK without it (7 skipped, 295 run).
- `conform --coverage --verbose` 267/267 PASS, 110/152 rules referenced, 42 exempt, 0 uncovered.
- All seven examples under `examples/*/*.variorum.json` validate; `variorum 0.16.1 (spec 0.1)`.

## Decisions

- **An exemption is a claim with a falsifier, not a note.** The list says "no record can decide this rule"; a vector that cites the rule is the falsifier, and the check reports it at the moment the vector lands. Leaving the overlap visible in the line was refused because the line then cannot reconcile, and a report nobody can add up is the class `CON-29` already forbids one level down.
- **`CON-25` is the rule to cite, and no new identifier was invented.** The check does not add an obligation: it reads the one the rule already states. Adding a `CON-31` would have grown the conformance section for a defect that is a stale entry, not a missing rule.
- **An accept vector decides a rule.** `ID-6`'s only vector is an accept; coverage counted it from the day it landed. "Decide" in `CON-25` cannot mean "only a reject decides", or an accept that pins a freedom would count for nothing.
- **No exemption-audit script was written.** The remaining 42 entries were measured for one property — none is cited by a vector — and that is now the check. Whether each can be decided by a machine is a separate judgement per rule (a consumer command, a graph vector, a fixture) and was left as an open item rather than half-done here.

## Open

- Owner review, transfer to `cazucito`, site domain, `u-onoma`/`_index` registration — unchanged.
- The four 0.2 questions in ADR-0025, unchanged; the `1.0` integer question among them.
- One documented deferral left: `extensions["variorum:semver"].tag` holds one tag per record.
- An exemption audit rule by rule: whether any of the 42 remaining entries could now be decided by a machine.

# SESSION — 2026-12-03 (third run: the exemption list, audited rule by rule)

## Objective

Answer the open item the second run left: whether any of the 42 remaining exemptions could now be decided by a machine — and close what the answer turned up.

## Done

- **The audit read every reason against its rule and against what the tool can now do.** Two defects, of different kinds:
  1. **`SWH-7`'s reason was false.** It said "the record validator never sees them [the artifact's bytes], so it cannot recompute a content's SWHID" — but `validate --artifact` opens that file for `ID-3` and `ID-4`, and a `cnt` SWHID is `SHA-1("blob <size>" + NUL + bytes)`, one streaming pass in the standard library. Measured before editing: a record with `hello.txt`'s digest and size and a `cnt` claim of forty zeroes printed `OK`, exit `0`.
  2. **The vocabulary was narrower than the file.** CON-25 named four obligations; the file held six kinds (three construction impossibilities, six definitions), and seventeen reasons named no bearer at all.
- **`SWH-7` is now performed by `validate --artifact`.** `artifact_identifiers` streams the file once and returns the digest and the `cnt` hash; the comparison is over the **core** identifier (a qualifier names context the bytes cannot); a mismatch is an error citing `SWH-7` naming both values. Three vectors: `swhid/cnt-claim-must-match-the-bytes` (reject), `swhid/a-qualified-cnt-is-compared-by-its-core` (accept), `swhid/other-object-types-are-not-recomputed` (accept). Suite 267 → 270; coverage `110/152` → `111/152` referenced, `42` → `41` exempt. [ADR-0028](../docs/adr/ADR-0028-swh-7-is-performed-by-validate-artifact.md): four options; `check-swhid` refused because the artifact is the file the record is about, not a second document.
- **CON-25 gained six grounds, and all 41 reasons were rewritten.** `producer` 8, `consumer` 18, `storage` 4, `signing key` 2, `construction` 3, `definition` 6. `EXEMPTION_GROUNDS` and `EXEMPTION_REASON_PATTERN` in the tool; `load_exemptions` fails `CON-25` on a reason without a ground, naming the six words. [ADR-0027](../docs/adr/ADR-0027-an-exemption-names-the-ground-it-rests-on.md): four options; a structured `ground` member refused because `exemptions.json`'s shape is part of suite `variorum-vectors/1`.
- **Three tests, all proved to bite.** `tests/test_docs.py::VocabularyTableTests.test_exemption_grounds` parses CON-25's first column against the constant (renaming `definition` in the table failed with both lists printed); `tests/test_vectors.py::CoverageTests.test_every_exemption_names_a_ground` reads every reason (a reason stripped of its ground failed naming `CORE-4`); `test_every_ground_is_used_at_least_once` (moving all six `definition` entries to `storage` failed with `definition` missing). The first attempt at that last proof moved one entry and the test passed — five `definition` reasons remained — which is the lesson recorded in MEMORY.
- **`SWH-7` exercised through the CLI in four shapes:** false `cnt` + artifact → `1` (`[SWH-7]`, both values); false `cnt` without artifact → `0` `OK` (no comparison defined); true `cnt` → `0`; `dir` claim + artifact → `0`.
- **The half the previous run left undone:** three dead relative links (ADR-0027 → ADR-0011 filename, ADR-0028 → ADR-0019 filename, §7.6's `../../docs/`), the missing grounds tests, and the CHANGELOG entries. The tool, vectors, reasons and both ADRs were already in the tree and were re-verified, not rewritten.

## Verified

- 305 unit tests OK with `jsonschema` 4.26 (no skips; throwaway venv under the scratch directory) and OK without it (7 schema tests skip, 298 run).
- `conform --coverage --verbose` 270/270 PASS, 111/152 rules referenced, 41 exempt, 0 uncovered; profile core 202 (86 without a bridge claim, 116 bridge-only), lineage 14, recipe 43, attestation 11, bridges 19/16/34/18/11/18; 86 of 270 run and 184 skipped under `core`-and-no-bridge.
- All seven examples validate; `variorum 0.17.0 (spec 0.1)`.

## Decisions

- **An exemption is audited against the tool's capability, not only against the vectors' citations.** ADR-0026's check fires when a vector cites an exempt rule; nothing fired when the implementation grew the ability to decide one. `SWH-7` sat false through many releases for exactly that reason.
- **The classification lives in the reason's first token.** A prose audit of 42 reasons is a second document that goes stale at the next edit; `<ground> — <explanation>` makes the file self-describing and gives the tool something to check.
- **Six grounds, because the population has six kinds.** Forcing `ID-13` (which follows from `ID-8`) or `LIN-10` (a definition) into "producer" would have written a false sentence into the file CON-25 governs.
- **No rule id was added or removed, and the coverage denominator did not move.** `CON` rules are outside the 152; the only coverage movement is `SWH-7` leaving the exemption list because a vector now decides it.

## Open

- Owner review, transfer to `cazucito`, site domain, `u-onoma`/`_index` registration — unchanged.
- The four 0.2 questions in ADR-0025, unchanged; the `1.0` integer question among them.
- One documented deferral left: `extensions["variorum:semver"].tag` holds one tag per record.
- The 41 remaining reasons still carry judgements the ground does not make right (`CORE-11`, `STA-14`); the form makes them reviewable, which is the most a classification can do.

# SESSION — 2026-12-04 (the normative prose, given identifiers and a test)

## Objective

Close the audit an earlier run began: every sentence in `spec/00`–`06` that carries an RFC 2119 keyword should either be a rule (a stable identifier) or cite one, so `CON-24` and the coverage contract can see it. The tree already held the specification edits, ADR-0029 and `NormativeProseTests`; it had no SESSION, no MEMORY and no commit.

## Done

- **The measurement the audit rests on was wrong by one, and is now nine.** Scanning `spec/00`–`06` block by block with the test's own `prose_units` found **nine** blocks carrying a keyword outside a rule paragraph, not eight: §6.4's lead and its first step (two blocks, one obligation), §2.2's opaque scheme names, §10's MUST NOT and §10's SHOULD — five blocks, four obligations — plus §6.1, §2.2's duplicate of `SCH-10`, `P4` and `P3`. The test docstring had the split right and the total wrong; the ADR had both off; all three now say nine and name the five.
- **Four rule identifiers.** `ATT-13` (§6.4) states the digest comparison a verifier must fail on — the format's only clause that said so lived in a numbered step — and forbids claiming the digest was verified when none was supplied; `SCH-11` (§2.3) the opacity of an unknown scheme name; `CORE-16` (§7) the prohibition on acting on an unrecognised member; `ATT-14` (§6.6) the SHOULD about requiring attestation.
- **Every restatement now cites.** §6.4 is a procedure whose five steps cite `ID-3`, `ID-8`, `ATT-6`, `ATT-7` and `ATT-8`; `P4` cites `CORE-15`; §6.1 cites `ID-2`, `ID-7`, `ID-8`, `SCH-1` and `CORE-5`; §2.2's duplicate of `SCH-10` is deleted; `P3` says "does not require" because a property of the standard has no bearer. `CON-3`/`CON-4` now say "every MUST rule that constrains a record".
- **`NormativeProseTests`** reads `spec/00`–`06`, splits paragraphs and list items (joining a wrapped obligation), skips fenced blocks, and fails on any keyword outside a rule paragraph that neither opens a rule nor cites one. Removing `(CORE-16)` from §10 failed it naming `00-overview.md:191`; the file was restored byte for byte. The six bridge documents stay outside the scan: they quote other standards' normative text.
- **The previous run's own defects were repaired.** A `### Fixed` header inserted inside `### Added` had put two old entries under `Fixed` and created two `Fixed` sections; a `../spec/06-attestation.md` link was dead from `CHANGELOG.md`; and the `ATT-13` claims were wider than the command — measured, `verify --artifact` exits `1` with `[ID-3]` naming both digests before any key is read, and with no artifact answers `2` without claiming the digest was verified.
- **Coverage:** `111/152` → `112/156` referenced, `41` → `44` exempt, `0` uncovered (112 + 44 = 156). `SCH-11` is referenced by `scheme/project-name-accepted`; the other three are exempt with grounds `consumer`, `signing key`, `consumer`. No vector was added: 270 in fourteen groups. No record rule constrains a shape here, so the schema and `SCHEMA_ENFORCED` are untouched; tool 0.17.0.
- **Committed on the second run of the day, which re-ran every check, wrote this entry and the MEMORY lessons, and pushed.** No code, vector or schema was authored in that run.

## Verified

- 306 unit tests OK with `jsonschema` 4.26 (no skips; throwaway venv under the scratch directory) and OK without it (7 schema tests skip, 299 run).
- `conform --coverage --verbose` 270/270 PASS, 112/156 rules referenced, 44 exempt, 0 uncovered; profile core 202 (86 without a bridge claim, 116 bridge-only), lineage 14, recipe 43, attestation 11, bridges 19/16/34/18/11/18; 86 of 270 run and 184 skipped under `core`-and-no-bridge.
- All seven examples validate (the `software-tools-inventory` record with its known `REC-5` warning); `variorum 0.17.0 (spec 0.1)`.

## Decisions

- **An obligation belongs to a rule, not to a paragraph.** Coverage counts identifiers; a MUST written outside a rule paragraph is invisible to `CON-24`, to every vector and to every exemption. ADR-0029 records the four options and why a lint with an allowlist was refused: it can say "this is prose" but cannot make the prose citable.
- **A procedure cites the rules its steps apply.** §6.4 keeps its steps and loses its own MUST; the one clause no rule carried became `ATT-13`. `ATT-13` is not folded into `ATT-8` because the evidence differs — a key versus the artifact's bytes.
- **The bridges stay outside the scan.** They quote C2PA's, SPDX's and SWHID's own normative text; a foreign obligation is not this repository's to renumber, and a lint that flagged it would teach authors to mangle the quotation.
- **A count is re-derived from one scan.** The split and the total were written from a running count; re-measuring with the test's own scanner is what found the ninth block.

## Open

- Owner review of the whole draft, transfer to `cazucito`, site domain, `u-onoma`/`_index` registration — unchanged.
- The four 0.2 questions in ADR-0025, unchanged; the `1.0` integer question among them.
- One documented deferral left: `extensions["variorum:semver"].tag` holds one tag per record.
- The bridge documents' own sentences are not scanned: nothing yet tests that a future bridge quotes its foreign normative text without writing its own MUST outside a rule paragraph.

# SESSION — 2026-12-04 (the bridge documents, under the same prose contract)

## Objective

Close the exclusion ADR-0029 left: the six bridge documents were outside `NormativeProseTests` because they quote other standards' normative text, and nothing measured whether their own sentences carried a MUST with no rule behind it. Bring them into the scan without forcing a verbatim quotation to be paraphrased.

## Done

- **Measured first, with ADR-0029's own prose units.** Fifteen blocks in `spec/90-extensions/*.md` carried an RFC 2119 keyword that neither opened a rule paragraph nor cited a rule. They were four defects wearing one shape: **six** Status lines using MUST as a noun ("adds no MUST to `core`") for a property with no bearer; **five** foreign obligations spoken in the foreign capitals (C2PA §9.3's "soft bindings … MUST NOT be used as hard bindings", and SWHID's four producer constraints under `SWH-4`); **three** of this repository's own obligations that had lost their citation (`c2pa.md`'s digest boundary is `ID-3`, `cyclonedx.md`'s edition paragraph is `CYC-2`, `semver.md`'s warning is `CON-8`); and **one** permission addressed to a parser (`swhid.md`: "A lenient parser MAY accept an uppercase identifier"). `README.md` and `spec/90-extensions/README.md` carried the first defect in the same words.
- **Repaired at the sentence.** The six Status lines now say "states no obligation a `core` record would have to meet (`CORE-3`)"; the three restatements cite their rules; the five foreign obligations moved to the reporting voice with their foreign sections still cited; the parser permission became prose. No rule identifier was added or removed.
- **The scanner became a function with a test of its own.** `normative_units` collects every paragraph and list item carrying a keyword; `normative_offenders` drops the ones that open a rule paragraph, name a rule, or begin with `>`. `test_the_scan_reads_a_rule_a_citation_a_quotation_and_a_bare_keyword` feeds them a synthetic document with all four shapes plus a fenced block and asserts exactly one finding, on the bare sentence — before this, the allowances were exercised only by the real specification, where a wrong allowance fails nothing. `test_every_normative_sentence_in_a_bridge_is_a_rule_or_cites_one` reads `spec/90-extensions/*.md` and must see more than forty normative sentences.
- **Proved to bite:** `MUST NOT claim what was not checked` put back into `cyclonedx.md` failed naming `cyclonedx.md:9`; the file was restored from a scratch copy and compared byte for byte; the suite went green again.
- **ADR-0030** records the four options, why a regex over `§` was refused (a bridge cites its own `§90.N` and a foreign `§6.3.3` in the same paragraph), why a blockquote is the mark (mechanical, visible in a diff, already read as someone else's words), and the limitation that one citation licenses every keyword in the same paragraph. ADR-0029 is annotated where its present-tense consequence is now superseded.

## Verified

- 308 unit tests OK with `jsonschema` 4.26 (no skips; throwaway venv in the scratch directory) and OK without it (7 schema tests skip, 301 run).
- `conform --coverage --verbose` 270/270 PASS, 112/156 rules referenced, 44 exempt, 0 uncovered; profile core 202 (86 without a bridge claim, 116 bridge-only), lineage 14, recipe 43, attestation 11, bridges 19/16/34/18/11/18; 86 of 270 run and 184 skipped under `core`-and-no-bridge.
- All seven examples validate; `variorum 0.17.0 (spec 0.1)`.

## Decisions

- **A quotation is marked as one.** A blockquote is the only form the scan accepts for a verbatim foreign obligation; the alternative — teaching the scanner to recognise foreign text — cannot be implemented without guessing whether a sentence claims something on this document's authority.
- **A foreign obligation is reported, not restated.** "MUST NOT be used as hard bindings" states C2PA's rule as this repository's; "cannot serve as hard bindings (§9.3)" states it as C2PA's. `SWH-4` keeps its capitals because it binds a record, and the bullets under it lose theirs because they describe SWHID's constraints.
- **No new rule identifier.** Every one of the fifteen was a property statement, a lost citation or a foreign sentence; adding rules for them would have inflated the coverage denominator with obligations no implementation has.
- **The test is stated with its limits.** A citation licenses the whole paragraph, attribution is a reviewer's check, and whether a cited rule says what the sentence claims is not machine-decidable. All three are in ADR-0030.

## Open

- Owner review of the whole draft, transfer to `cazucito`, site domain, `u-onoma`/`_index` registration — unchanged.
- The four 0.2 questions in ADR-0025, unchanged; the `1.0` integer question among them.
- One documented deferral left: `extensions["variorum:semver"].tag` holds one tag per record.

# SESSION — 2026-12-05 (the two record rules counted, and the declaration measured)

## Objective

Finish the piece the previous run left uncommitted and unverified — `CON-5`/`CON-6` inside the coverage contract ([ADR-0031](../docs/adr/ADR-0031-the-two-record-rules-of-the-conformance-section-are-counted.md)) — and commit only after measuring every number its ADR states.

## Done

- **The tree was read before anything was edited.** `git status` held the previous run's tool changes (`rule_definitions`, `RECORD_RULES_IN_CONFORMANCE`, `ANY_RULE_PATTERN`, the duplicate-definition failure under `CON-24`, tool 0.17.1), the `CON-3`/`CON-24`/§7.6 spec edits, four `RuleDefinitionTests` and ADR-0031. The suite was green at 312 tests without `jsonschema`, `conform --coverage` printed `114/158`, and the seven examples validated — the missing piece was the declaration, the documentation and the commit.
- **`CON-5 CON-6` were added to `SCHEMA_ENFORCED`, and the declaration was measured rather than assumed.** With `jsonschema` 4.26 in the scratch venv: all 70 declared rules are cited by a reject vector and every reject vector citing one is rejected by the schema; the five rejections citing the two `CON` rules (three for `CON-5`, two for `CON-6`) are among them.
- **ADR-0021's split was re-derived instead of extended, and the ADR was wrong in both terms.** Over today's 270-vector suite the reject-cited record rules are **91 = 71 complete + 7 halfway + 13 not at all**. ADR-0031 said "87 = 70 complete + 4 halfway + 13 not at all": the 85 was ADR-0021's measurement at 226 record vectors (the suite now holds 267), and the halfway set has seven members, not four — `REC-7`, `SEM-5` and `STA-10` joined it with ADR-0025's reject vectors for shapes JSON Schema cannot express (an untyped `model`, a tag that omits the version, an edge between two legal states). 87 added a new declaration to an old denominator, the exact defect MEMORY records from 2026-11-30 and 2026-12-04.
- **A second hole in the declaration was found by the same measurement: `REC-9`.** The schema types `prompt` as a string and `REC-9`'s only reject vector writes a list, so the rule was decided completely and `SCHEMA_ENFORCED` had never named it; nothing failed, because the two older tests only ask whether a declared rule is cited and enforced. `REC-9` joins (68 → 71), and `test_every_rule_the_schema_decides_completely_is_declared` computes the complete set from the suite and fails when the declaration omits a member. Proved to bite: dropping `REC-9` from the declaration failed it naming `REC-9`; the file was restored from a scratch copy and `cmp` reported it byte for byte.
- **The two rules sit in §7.2, not §7.3.** ADR-0021 and ADR-0024 said §7.3 (implementation conformance) and the most recent handoff repeated it. Both ADRs keep their measurements and gain an annotation pointing at ADR-0031; ADR-0025 was added to that list because it also states "stays at 68" in the present tense. ADR-0031's own sentence now says §7.2 throughout.
- **Docs:** CHANGELOG (`Added`: the coverage contract and the definition scanner; `Changed`: `CON-3`/`CON-24`, `114/158`, 68 → 71, tool 0.17.1; `Fixed`: strings counted as rules), §7.6's sentence on which set is counted and why, ADR-0031's Decision/Consequences numbers, STATE, HANDOFF. No vector, schema assertion, record shape, conformance class or example changed.

## Verified

- 313 unit tests OK with `jsonschema` 4.26 (no skips) and OK without it (8 schema tests skip, 305 run).
- `conform --coverage` 270/270 PASS, `114/158` rules referenced, `44` exempt, `0` uncovered (114 + 44 = 158); the profile is unchanged — core 202 (86 without a bridge claim, 116 bridge-only), lineage 14, recipe 43, attestation 11, bridges 19/16/34/18/11/18 — and 86 of 270 run under a `core`-and-no-bridge claim, 184 skipped.
- All seven examples under `examples/*/*.variorum.json` validate; `variorum 0.17.1 (spec 0.1)`.
- `rule_definitions` over the real spec: 186 definitions (156 record-family + 30 `CON`), 0 duplicated; `spec_rule_ids` 158.
- Synthetic proofs through `coverage_report`: a spec defining `CORE-1` twice → `CON-24 rule identifiers defined more than once: CORE-1`; a vector citing `CON-31` → `CON-26 vectors cite rules that the specification does not define: CON-31`.

## Decisions

- **A declaration is complete only when a test measures the converse.** `SCHEMA_ENFORCED` said "the rules the schema decides completely" and two tests asked whether a declared rule was cited and enforced; neither could see a complete rule that was never declared, which is how `REC-9` stayed out. The new test is the missing direction, and it is the declaration's definition rather than an extra opinion: a rule is complete when every reject vector citing it is rejected by the schema.
- **A split inherited from an older ADR is re-measured, not extended.** "68 + the rules I am adding" produced 70 and then 87, two sums over a denominator that had moved. The correction is the same script that derives the parts; an ADR that states a split does not license the next session to do arithmetic on it.
- **`REC-9` joins the declaration in this session rather than waiting for one about `REC-9`.** The measurement that found it is the one ADR-0031 already performs, the fix is one token, and leaving it out would have made the ADR's own consequence ("the declaration is the measured set") false at the moment it was written.
- **Historical ADRs are annotated, not rewritten.** ADR-0021, ADR-0024 and ADR-0025 keep their measurements and gain a bullet that points at the change; the numbers in the changelog entries and old session records stay as written, because they were true when written and the history is context.

## Open

- Owner review of the whole draft, the transfer to `cazucito`, the site's domain, `u-onoma`/`_index` registration — unchanged.
- The four 0.2 questions recorded in ADR-0025, unchanged; the `1.0` integer question among them.
- One documented deferral left: `extensions["variorum:semver"].tag` holds one tag per record.
- The limitation of `SCHEMA_ENFORCED` is now written in HANDOFF: a reject vector can be rejected by an assertion unrelated to the rule it cites, so "complete" is what the suite measures, not that a JSON Schema reader can decide the rule's meaning.

---

# SESSION — 2026-12-05 (the readers name what they cannot read)

## Objective

Close the work the previous run left green but undocumented and uncommitted — `show` and `graph` naming the member they cannot read instead of ending in a traceback ([ADR-0032](../docs/adr/ADR-0032-a-reader-names-the-member-it-cannot-read.md)) — after re-measuring every number the ADR and the changelog state.

## Done

- **The tree was read before anything was edited.** `git status` held the previous run's tool changes (`object_member`/`array_member`, the guarded `show`, the warning `graph`, `build_graph` skipping a record it cannot read, `TOOL_VERSION` 0.17.2), `ReaderRobustnessTests` (eight methods), the `Fixed` changelog entry and ADR-0032. `python3 -m unittest discover -s tests` was already green at 321 (8 schema tests skipped without `jsonschema`). The missing pieces were STATE, HANDOFF, SESSION, MEMORY and the commit.
- **The measurement was re-derived from both trees, not inherited.** `git show HEAD:tools/variorum.py` was imported beside the working tree's and the same sweep ran over both: every member of every vector record overwritten with thirteen JSON values, both readers called per result. **`HEAD`: 104,728 calls, 7,179 crashes** (6,894 `AttributeError`, 285 `TypeError`); **working tree: 104,728 calls, 0 crashes**. A second pass validated each mutated record: 3,368 mutated records (6,736 calls) are accepted by `validate_record`, and none of those crashed at `HEAD` — the defect was confined to rejected records, which is exactly where `show` is used. The changelog's ten-site decomposition (2,926 + 2,926 + 391 + 289 + 175 + 206 + 78 + 70 + 78 + 40) sums to 7,179.
- **The bite proof was re-run and the file restored byte for byte.** `artifact = object_member(record, "artifact")` was replaced by `record.get("artifact", {})`; `test_no_mutation_of_a_vector_record_ends_in_a_traceback` failed with `attestation/empty-array: artifact = empty (show)` among the named findings (the exact string ADR-0032 cites), and the suite went green again after `cmp` confirmed the restore.
- **The CLI was exercised by hand in five shapes.** A record whose `artifact` is a string and `scheme` an array prints `artifact  (not an object)` and `scheme    (not an object)`; `state.transitions: null` prints `(transitions unreadable)`; `lineage.parents: null` prints `from      (parents unreadable)`; a file holding `[]` gets `<path>: the record is not a JSON object` and exit `1`; `graph` draws `warning: <path>: lineage is not an object` and `lineage.parents is not an array` on stderr and exits `0` with no edges — the graph is not silently incomplete.
- **Docs:** STATE's `Verified on the last session` bullet and ADR range (0001–0032), a new HANDOFF section, this SESSION entry and a MEMORY lesson. No rule, vector, schema assertion, example or coverage number changed; the reader-sweep scripts stayed in the scratch directory.

## Verified

- 321 unit tests OK with `jsonschema` 4.26 (no skips; throwaway venv in the scratch directory) and OK without it (8 schema tests skip, 313 run).
- `conform --coverage --verbose` 270/270 PASS, `114/158` rules referenced, `44` exempt, `0` uncovered; the profile is unchanged — core 202 (86 without a bridge claim, 116 bridge-only), lineage 14, recipe 43, attestation 11, bridges 19/16/34/18/11/18 — and 86 of 270 run under a `core`-and-no-bridge claim, 184 skipped.
- All seven examples under `examples/*/*.variorum.json` validate; `variorum 0.17.2 (spec 0.1)`.

## Decisions

- **A reader of a possibly-broken record cannot share the validator's assumption.** `show` and `graph` are used on records a person is repairing, so the members they read are the ones the rules reject; the guard belongs in `object_member`/`array_member`, and the marker for "present but unreadable" must differ from the one for "absent" because presence is the key (§4, ADR-0024).
- **The measurement is the test, not a note.** The sweep that found the defect runs as `ReaderRobustnessTests` over the whole suite, with a floor of 100,000 calls so an empty suite cannot pass — the same shape as `SchemaMutationTests` and for the same reason: a crafted fixture proves only the crafted path.
- **The limitation is stated.** A member no vector record carries cannot be covered by the sweep; the ADR says so, as `SchemaMutationTests` does for its bases.

## Open

- Owner review of the whole draft, the transfer to `cazucito`, the site's domain, `u-onoma`/`_index` registration — unchanged.
- The four 0.2 questions recorded in ADR-0025, unchanged; the `1.0` integer question among them.
- One documented deferral left: `extensions["variorum:semver"].tag` holds one tag per record.

---

# SESSION — 2026-12-06

## Objective

Hold the one command that writes a record from nothing to the standard the rest of the tool meets: every record it composes must be one `validate` accepts, and every value it cannot know must be refused rather than invented.

## Done

- **The measurement, before anything was edited.** `stamp --state X` wrote one transition, `draft → X`. Through the CLI: `approved`, `published`, `rejected` and `superseded` each produced a file `validate` refuses with `[STA-10]` (and `superseded` with `[STA-12]`), because §5.4 lets `draft` reach only `candidate` and `archived`. `--scheme 'Bad Name' 1.0` produced an `SCH-2` violation and `--parent not-an-id` an `LIN-3`. Every case exited `0` and left a file on disk. `grep stamp tests/` matched only `timestamp`: the command had no test at all.
- **`shortest_transition_path`** — breadth-first over `LEGAL_TRANSITIONS` from `INITIAL_STATES`, premises and neighbours in a fixed (sorted) order, returning the run of states ending at the target. The chain is computed from §5.4, so a future edit to the matrix changes the command in the same commit.
- **`command_stamp`** composes `state` from the run: `draft`/`candidate` are premises (`transitions: []`, no actor), `approved`/`rejected`/`archived` are one hop from `candidate`, `published` is `candidate → approved → published`, `superseded` is `candidate → approved → superseded`. A decision state requires `--producer` (`STA-6` names the actor); the old `"unknown"` actor is gone. `superseded` requires `--superseded-by` (`STA-12`), refused when passed without supersession. The composed record goes through `validate_record` before writing: warnings printed and written, errors printed with their rule and nothing written. Exit `1` for a rule violation, `2` for a refusal that is not one (the `keygen` convention).
- **`StampTests` (thirteen tests).** Every state stamped and validated; premises without transitions or producer; no `state` without the flag; a decision state without `--producer` refused naming `STA-6`; the `published` chain's edges and actor; `superseded` refused without the successor and carrying it with one; misplaced `--superseded-by` refused; `SCH-2` and `LIN-3` refusals with no file; a `CORE-7` warning printed and the record written; the digest, id and size recomputed from the fixture; the default output beside the artifact, with the printed path.
- **Both bite proofs.** Restoring the one-hop history (`return ["draft", target]`) failed six cases naming `[STA-10]`; filtering the report to warnings — silencing the probe — failed the two refusal tests. `cmp` confirmed both restores byte for byte, and the suite went green again.
- **Schema direction checked too:** all seven stamped records were run through `jsonschema` 4.26 against `schema/variorum.schema.json` and accepted, so the `CON-30` direction holds for what the command writes.
- **Docs:** ADR-0033 (four options; the derivation; the stated limitation that the chain is the shortest history consistent with the asserted state, not a reconstruction), CHANGELOG (two `Added`, one `Fixed`), `docs/adoption.md`'s paragraph on what `stamp` writes (its "never writes a `lineage` or `state`" contradicted the flags), STATE, HANDOFF, this entry and MEMORY.

## Numbers

- Tool 0.17.2 → **0.18.0**; tests 321 → **334**.
- Suite unchanged: 270 vectors in fourteen groups; coverage `114/158` referenced, `44` exempt, `0` uncovered; profile unchanged.
- No rule identifier, vector, schema assertion, example or conformance class was added or removed.

## Decisions

- **The tool composes the shortest legal run, not a history.** `--state` asserts an end state; the matrix says which decisions that state implies. A run derived from §5.4 cannot drift from it, and the transitions it writes name the actor the user supplied (`--producer`) at the moment of stamping — the minimum the format allows, stated in ADR-0033.
- **A value the command cannot observe is refused, not invented.** `supersededBy` is the first such value; `"unknown"` as an actor was the second, and both are now `2`-exit refusals with a sentence.
- **The probe is the pattern, not a one-off.** A command whose output must satisfy rules validates what it will write, as `sign` already does with its placeholder; warnings pass, errors stop the write.

## Open

- Owner review of the whole draft, the transfer to `cazucito`, the site's domain, `u-onoma`/`_index` registration — unchanged.
- The four 0.2 questions recorded in ADR-0025, unchanged; the `1.0` integer question among them.
- One documented deferral left: `extensions["variorum:semver"].tag` holds one tag per record.

---

# SESSION — 2026-12-06 (second run: an unreadable input gets a sentence)

## Objective

Close the work the 2026-12-06 first run left green but undocumented and uncommitted — an input the reference tool cannot decode or open becomes one sentence naming the path ([ADR-0034](../docs/adr/ADR-0034-an-unreadable-input-gets-a-sentence-naming-the-path.md)) — and commit only after re-measuring every number its ADR states.

## Done

- **The tree was read before anything was edited.** `git status` held `read_text_file`/`unreadable_sentence`, the guarded readers (`load_record`, `load_json_object`, `load_jwk`, `load_vectors`, `load_exemptions`, `coverage_report`, `file_digest`, `artifact_identifiers`), `TOOL_VERSION` 0.18.1, `UnreadableInputTests` (nine tests), the `Added` changelog entry and ADR-0034. The suite was green at 343 both ways; the missing pieces were the `Fixed` entry, the documents and the commit.
- **The measurement was re-derived from two exported trees, not inherited.** `git archive 93cbe5f` and the working tree, each with the same fifteen shapes and the same fixtures, both tools run in the same session: at `93cbe5f` **13 of 15 ended in a traceback** and **2 of 15 printed a codec message with no path**; in the working tree **0 and 0**, every message naming the file. The two pathless shapes are `sign` and `verify` with a key that is not UTF-8, already exiting `2`.
- **One precision was added to the ADR by the re-measurement.** `verify` answers `no attestation to verify` before it reads any key, so a key fixture alone never reaches the decode; its row was measured over a record carrying an attestation, and the ADR's Context now says so. The first attempt at the sweep reproduced the pathless message against a record with no attestation and proved the point.
- **Both bite proofs were re-run, not inherited.** A bare `path.read_text` in `read_text_file` failed eight of the nine tests (`failures=6, errors=2`; the artifact test stays green because its readers have their own `OSError` branch). Removing `coverage_report`'s handler failed `test_a_specification_file_that_is_not_utf8_is_a_coverage_error` with the `ValueError` escaping. Each file was restored from a scratch copy and `cmp` reported it byte for byte; the suite went green again at 343.
- **Docs:** the `Fixed` changelog entry (the defect, the fifteen shapes, the seven callers and their exit codes, the nine tests), STATE (`Verified on the last session`, the test bullet, tool 0.18.1, 343 tests, ADRs 0001–0034), HANDOFF (this session's entry; the 2026-12-06 first run demoted to `Previous`), this entry and MEMORY.
- **A cosmetic defect in the new code was fixed before the commit:** three blank lines between `read_text_file` and `record_id_for` reduced to two, so the module keeps PEP 8's separation.

## Numbers

- Tool 0.18.0 → **0.18.1**; tests 334 → **343**.
- Suite unchanged: 270 vectors in fourteen groups; coverage `114/158` referenced, `44` exempt, `0` uncovered; profile unchanged (core 202 = 86 + 116, lineage 14, recipe 43, attestation 11, bridges 19/16/34/18/11/18; 86 run, 184 skipped under `core`-and-no-bridge).
- No rule identifier, vector, schema assertion, example or conformance class was added or removed.

## Decisions

- **The sentence is built once and each caller keeps its own contract.** `read_text_file` raises `ValueError`; `load_record`/`load_json_object` turn it into `SystemExit` (`1`), `load_jwk` lets it out (`2` for `sign`/`verify`), `load_vectors` reports `CON-14` (`2`), `load_exemptions` and the specification scan report `CON-24` (`1`). Catching at eleven call sites was refused: the next reader would forget the pattern, which is how these two shapes survived ADR-0032.
- **A decoder must not guess.** `errors="replace"` was refused: U+FFFD would move the failure to a JSON error describing the substitution, and a record whose damaged bytes fall outside the asserted members could be accepted.
- **`CON-24` on an unreadable specification names the contract that could not be evaluated, not a rule the file violated** — the same use `load_exemptions` already makes of it for a missing file.

## Open

- Owner review of the whole draft, transfer to `cazucito`, site domain, `u-onoma`/`_index` registration — unchanged.
- The four 0.2 questions in ADR-0025, unchanged; the `1.0` integer question among them.
- One documented deferral left: `extensions["variorum:semver"].tag` holds one tag per record.
- The permission shapes of `UnreadableInputTests` skip where the process can read anything or the platform has no mode bits; `Path.is_file()` still answers `False` for a directory whose mode denies traversal, and the text path covers text inputs only (an artifact is refused by the `OSError` branch). Stated in ADR-0034.

---

# SESSION — 2026-12-06 (third run: the signer reports the rule a non-object record breaks)

## Objective

Close the piece the 2026-12-06 second run left green but undocumented and uncommitted: `sign` is the one command that edits the record it reads, and over a file whose JSON is not an object its placeholder probe raised instead of reporting the rule the file breaks ([ADR-0035](../docs/adr/ADR-0035-the-signer-reports-the-rule-a-non-object-record-breaks.md)). Re-measure every number the ADR states before committing.

## Done

- **The tree was read before anything was edited.** `git status` held the guarded probe in `command_sign` (`probe_ok = isinstance(record, dict) and …`), `TOOL_VERSION` 0.18.2, the new `SignCommandTests` case with five subtests, and ADR-0035 as an untracked file. The suite was green at 344 both ways. Missing: the `Fixed` changelog entry, STATE, HANDOFF, SESSION, MEMORY and the commit.
- **The 72-call sweep was re-derived from two exported trees, not inherited.** `git archive 9b4fd69` into the scratch directory, beside the working tree; one fresh scratch directory and one fresh key per call; nine commands (`digest`, `stamp`, `validate`, `check-spdx`, `check-cyclonedx`, `show`, `graph`, `verify`, `sign`) against eight shapes (`[]`, `"hello"`, `42`, `null`, `true`, an empty file, whitespace, `{}`). At `9b4fd69`: **72 calls, 5 tracebacks, every one in `sign`**, one per non-object shape — `TypeError: list indices must be integers or slices, not str`, `'str' object does not support item assignment`, `argument of type 'int' is not iterable`, and the same for `NoneType` and `bool`. In the working tree: **72 calls, 0 tracebacks**; each of the five shapes exits `1` with `[CORE-1] the record must be a JSON object`, then `refusing to sign a record that does not conform`, and the file's SHA-256 is identical before and after. The empty file and whitespace answer with `not valid JSON` on both trees; `{}` takes the ordinary refusal on both.
- **The bite proof was re-run.** Replacing the guarded probe with the old one-line expression failed the new test with `errors=5`, one `TypeError` per subtest; the tool was restored from a scratch copy and `cmp` reported it byte for byte (`f52aa52845c2139ef4d0fe24b1a06e76593cb7977c3b262b7e978bf90e574721`), after which `SignCommandTests` was green at twelve tests.
- **Docs:** the `Fixed` changelog entry (the defect, the sweep, the guard, the five subtests, the ADR link), STATE (the new bullet, the test bullet, tool 0.18.2, 344 tests, ADRs 0001–0035), HANDOFF (this entry; the second run demoted to `Previous`), this entry and MEMORY.

## Numbers

- Tool 0.18.1 → **0.18.2**; tests 343 → **344**.
- Suite unchanged: 270 vectors in fourteen groups; coverage `114/158` referenced, `44` exempt, `0` uncovered; profile unchanged (core 202 = 86 + 116, lineage 14, recipe 43, attestation 11, bridges 19/16/34/18/11/18; 86 run, 184 skipped under `core`-and-no-bridge).
- No rule identifier, vector, schema assertion, example or conformance class was added or removed.

## Decisions

- **A non-object record gets the rule it breaks, not a reader's sentence.** `sign` already has a refusal path whose shape is "print the rule, decline, exit `1`, write nothing", and `[CORE-1]` is what `validate` prints for the same bytes; giving the command a different answer (`<path>: the record is not a JSON object`) would leave a reader reconciling two messages for one file (ADR-0035, four options recorded).
- **The guard lives in the command, not in the probe**, because the probe's other caller does not exist yet and `load_record` must keep letting `validate` judge a malformed document; the limitation is stated in the ADR rather than hidden.
- **No new rule and no new sentence:** `CORE-1` already says "a record MUST be a JSON object encoded in UTF-8", and the refusal message already existed.

## Open

- Owner review of the whole draft, transfer to `cazucito`, site domain, `u-onoma`/`_index` registration — unchanged.
- The four 0.2 questions in ADR-0025, unchanged; the `1.0` integer question among them.
- One documented deferral left: `extensions["variorum:semver"].tag` holds one tag per record.
- The guard is in the command that probes, not in the probe: a future command that deep-copies a record and edits a member must ask the same question; the sweep is the measurement behind ADR-0035, not a test.

---

# SESSION — 2026-12-07 (a verifier refuses a public key of small order)

## Objective

Close the piece the 2026-12-06 third run left green but undocumented and uncommitted: `ed25519_verify` accepted a public key of small order, and the identity in particular verified `(identity, 0)` over every message, so a record carrying a signature nobody made printed `OK` ([ADR-0036](../docs/adr/ADR-0036-a-verifier-refuses-a-public-key-of-small-order.md)). Re-measure every number the ADR and the changelog state before committing.

## Done

- **The tree was read before anything was edited.** `git status` held the guard in `ed25519_verify` (`if a is None or _ed25519_has_small_order(a)`), `ED25519_IDENTITY`, `_ed25519_has_small_order`, `TOOL_VERSION` 0.18.3, three tests across `Ed25519Tests` and `VerifyCommandTests`, `ATT-15` and its rationale in §6.4, the exemption entry, one `Added` pair and one `Fixed` entry in the changelog, and ADR-0036 as an untracked file. The suite was green at 347 both ways. Missing: STATE, HANDOFF, SESSION, MEMORY and the commit.
- **The measurement was re-derived from an exported tree and through the CLI, not inherited.** `git archive 70ea8e5` into the scratch directory, beside the working tree, the same forged record and the same JWK: at `70ea8e5` **exit `0`** with `OK — 1 attestation(s) verified over the JCS bytes of the record with 1 key(s)`; in the working tree **exit `1`**, `[ATT-8] attestation[0] does not verify`, no `verified` line. At the primitive, `70ea8e5` returned `True` for the identity over all five probe messages (`b""`, `b"hello"`, `b'{"anything": true}'`, `b"b"`, `b"d"`) and for the order-two point (`y = p − 1`) over four of them; the working tree returns `False` for both over all five, and the base point is not of small order.
- **The parity behind the order-two pattern was computed, not assumed.** For each of the five messages, `k = SHA-512(R ‖ A ‖ M) mod L` with `A` the order-two encoding: `b""` is odd and the other four are even, exactly the set the old primitive accepted — the equation holds iff `k` is even, which is why the zero scalar signature is not universal under this key.
- **A precision the re-measurement added to the ADR.** Its Context enumerated two messages for the order-two key, which reads as the set it was a sample of; the sentence now states the five-message probe and the accepted set, so a future audit can reproduce it.
- **The bite proof was re-run.** Restoring `if a is None:` failed three subtests — `identity`, `order 2` and the command's `1 != 0` — and the tool was restored from a scratch copy with `cmp` reporting it byte for byte (`2c325691852f66b2be48c5c04d698ddcadd439b9749005a72d4782bac7ce4828`), after which `tests.test_attestation` was green at 60 tests.
- **Docs:** STATE (the new bullet, `ATT-15` in `spec/06`'s line, tool 0.18.3, 347 tests, ADRs 0001–0036, `159` in `Next`), HANDOFF (this entry; the third run of 2026-12-06 demoted to `Previous`), this entry and MEMORY.

## Numbers

- Tool 0.18.2 → **0.18.3**; tests 344 → **347**; defined rules 186 → **187**, exactly `ATT-15`.
- Suite unchanged: 270 vectors in fourteen groups; coverage `114/159` referenced, `45` exempt, `0` uncovered (114 + 45 = 159) — the referenced count did not move, the denominator grew by the rule and the exemption by its reason.
- Profile unchanged (core 202 = 86 + 116, lineage 14, recipe 43, attestation 11, bridges 19/16/34/18/11/18; 86 run, 184 skipped under `core`-and-no-bridge).
- No record member, schema assertion, vector, example or conformance class was added or removed.

## Decisions

- **The refusal is an ordinary verification failure, not a usage error about the file.** A JWK whose `x` is a canonical 32-byte point is well formed; `verify` prints `[ATT-8]` and exits `1`, with no new message and no new exit code (ADR-0036, options 1–2 recorded and refused).
- **The guard lives in `ed25519_verify`, not in the JWK loader.** It reaches every caller of the primitive, including the tests; a check in `load_verification_key` would leave the primitive willing to accept the identity, and would turn a verdict into a file error.
- **Small order is refused; full subgroup membership is not required.** `[8]P = identity` is one multiplication and refuses the class that verifies without a private key; `[L]A = identity` would cost a second full scalar multiplication for a class no demonstrated forgery needs. The mixed-order limitation is stated in the ADR rather than hidden.
- **The rule is exempt from the vector suite with the ground `signing key`**, for the reason that keeps `ATT-8`/`ATT-9`/`ATT-13` out: a vector describes one record and carries no key material.

## Open

- Owner review of the whole draft, transfer to `cazucito`, site domain, `u-onoma`/`_index` registration — unchanged.
- The four 0.2 questions in ADR-0025, unchanged; the `1.0` integer question among them.
- One documented deferral left: `extensions["variorum:semver"].tag` holds one tag per record.
- A mixed-order key (outside the prime-order subgroup but not of small order) is still accepted; ADR-0036 records what widening the rule to `[L]A = identity` would cost.

---

# SESSION — 2026-12-08 (a document with no single reading is not a record)

## Objective

Close the piece the 2026-12-07 run left green but undocumented and uncommitted: Python's `json.loads` accepted three documents no reader can hold one value for, `validate` said `OK` to all three, `verify` ended in a traceback over two and printed `OK` over the third, and `sign` silently rewrote the third ([ADR-0037](../docs/adr/ADR-0037-a-document-with-no-single-reading-is-not-a-record.md)). Re-measure every number the ADR and the changelog state before committing.

## Done

- **The tree was read before anything was edited.** `git status` held `JsonDocumentError`, `parse_json_document`, `_object_without_repeated_names`, `_string_problem`/`_first_string_problem`, `_reject_non_finite`, the five readers routed through the parser, `TOOL_VERSION` 0.19.0, `CORE-17` and its rationale in §5, the exemption entry with the ground `producer`, and `tests/test_json_document.py` (eleven tests). The suite was green at 358 both ways. Missing: ADR-0037, the changelog, STATE, HANDOFF, SESSION, MEMORY, the bite proof and the commit.
- **The measurement was re-derived from an exported tree and through the CLI, not inherited.** `git archive 5d219a8` into the scratch directory, beside the working tree, over one signed record — `examples/la-enpenso-shot-01/b0d1bfac8fc9.variorum.json`, declaring the `attestation` class and carrying a signature `verify` accepts — with each shape injected into the same bytes: at `HEAD`, `validate` printed `OK` and exited `0` for all three; `verify` tracebacked over `NaN` (`ValueError: NaN and Infinity are not permitted in JSON (RFC 8785 §3.2.2.3)` from `_jcs_number`) and over `"\ud800"` (`ValueError: the record holds a string that is not valid Unicode` from `canonicalise`), and over a record naming `id` twice — the true value last — printed `OK — 1 attestation(s) verified over the JCS bytes of the record with 1 key(s)` and exited `0`; `sign` refused the first two with exit `2` (the canonicaliser's `ValueError`, caught) and wrote the third with the top-level `id` once where the input named it twice. In the working tree every command exits `1`, no traceback, `[CORE-17]` on the two record shapes and `not valid JSON` on the token that is not JSON.
- **The bite proof, one guard at a time.** Removing `parse_constant` failed six subtests (three tokens × the primitive test and the command test); removing `object_pairs_hook` failed four (top-level duplicate, nested duplicate, vector file, JWK); removing the string walk failed three (surrogate, noncharacter, the `verify` sentence). The three together are the pre-change parser and failed all thirteen. The tool was restored from a scratch copy and `cmp` reported it byte for byte (`1c1ff11a…`).
- **Docs:** ADR-0037, CHANGELOG (one `Added` pair and one `Fixed` entry), STATE (the new bullet, `CORE-17` in `spec/00`'s line, tool 0.19.0, 358 tests, ADRs 0001–0037, `160` in `Next`), HANDOFF (this entry; the 2026-12-07 entry demoted to `Previous`), this entry and MEMORY.

## Numbers

- Tool 0.18.3 → **0.19.0**; tests 347 → **358**; defined rules 187 → **188**, exactly `CORE-17`.
- Suite unchanged: 270 vectors in fourteen groups; coverage `114/160` referenced, `46` exempt, `0` uncovered (114 + 46 = 160) — the referenced count did not move, the denominator grew by the rule and the exemption by its reason.
- Profile unchanged (core 202 = 86 + 116, lineage 14, recipe 43, attestation 11, bridges 19/16/34/18/11/18; 86 run, 184 skipped under `core`-and-no-bridge).
- No record member, schema assertion, vector, example or conformance class was added or removed; all seven examples still validate.

## Decisions

- **The token that is not JSON gets no rule; the two shapes that are still JSON get one.** `NaN`/`Infinity`/`-Infinity` is not a JSON document at all, `CORE-1` already requires one, and the tool has always answered a syntax error with `not valid JSON` and no identifier. A duplicate member name and a noncharacter are valid UTF-8 and valid JSON — a noncharacter is `EF BF BF` — so no existing rule forbade them and `CORE-17` states them (ADR-0037, options 1–3 recorded and refused).
- **One parser, five readers, each maps the refusal to the contract it already had** (ADR-0034's discipline): `load_record` and `load_json_object` exit `1` — the record with `[CORE-17]` in front, an SPDX or CycloneDX document citing no record rule; `load_jwk` raises `ValueError`, exit `2`; `load_vectors` reports `CON-14`, `load_exemptions` `CON-24`.
- **`CORE-17` sits beside `CORE-1` in §5 and leaves it untouched.** Rewriting the format's most-cited rule to carry a condition only a canonicalising reader meets would change what every existing citation means; the new rule states the extra condition and its own rationale (RFC 8259 §4, RFC 7493 §2.1/§2.3, RFC 8785 §3.1).
- **The rule is exempt from the vector suite with the ground `producer`,** because a vector's record is a JSON value inside the vector file where the parser that read the suite has already resolved the repetition, and the string shapes would make the vector file itself the document under test; deciding it needs a vector kind that carries raw text (`CON-22`).

## Open

- Owner review of the whole draft, transfer to `cazucito`, site domain, `u-onoma`/`_index` registration — unchanged.
- The four 0.2 questions in ADR-0025, unchanged; the `1.0` integer question among them.
- One documented deferral left: `extensions["variorum:semver"].tag` holds one tag per record.
- The limitations of ADR-0037, stated rather than hidden: the check runs on the decoded text, so non-UTF-8 bytes are refused earlier by `read_text_file` with a different sentence and a UTF-16 document is not read at all; and a consumer whose parser resolves repetitions itself cannot apply `CORE-17`, which is why its ground is `producer`.

---

# SESSION — 2026-12-08 (a timestamp names an instant, and the validator reads the calendar)

## Objective

Close the piece the previous run left green but undocumented and uncommitted: `CORE-5`, `CORE-6` and `STA-5` imported "an RFC 3339 timestamp" and both renderings tested the spelling, so six strings that name no instant were accepted and a lower-case form the RFC permits was refused ([ADR-0038](../docs/adr/ADR-0038-a-timestamp-names-an-instant-and-the-validator-reads-the-calendar.md)). Re-measure every number, finish the ADR, the changelog and the session documents, prove the checks bite, and commit.

## Done

- **The tree was read before anything was edited.** `git status` held `TIMESTAMP_PATTERN` with the §5.6/§5.7 ranges and `[Tt]`/`[Zz]`, `_days_in_month`/`_shift_date`/`_offset_minutes`/`timestamp_problem`, the three record checks routed through it, `TOOL_VERSION` 0.20.0, the **Timestamp** definition in §4, `CORE-5`/`STA-5` citing it, the schema's three patterns, eight vectors, `SCHEMA_ENFORCED` 71 → 69 and `tests/test_timestamps.py` (thirteen tests). The suite was green at 371 both ways. Missing: ADR-0038, the changelog, STATE, HANDOFF, SESSION, MEMORY, the bite proof and the commit.
- **The measurement was re-derived from an exported tree and through the CLI, not inherited.** `git archive 30d8f21` beside the working tree, over a record whose `created` carried each value: at `HEAD`, `2026-13-45T99:99:99Z`, `2026-00-00T00:00:00Z`, `2026-02-30T00:00:00Z`, `2026-12-08T24:00:00Z`, `2026-12-08T12:00:00+24:00` and `2026-06-30T12:00:60Z` each printed `OK` and exited `0`, and `2026-12-08t12:00:00z` exited `1` with `[CORE-5]`; in the working tree the six exit `1` with the rule and a sentence naming the field, and the lower-case form prints `OK`. `2026-12-08T12:00:00-00:00` and `1990-12-31T15:59:60-08:00` are accepted by both, which is the control.
- **A second over-strictness was found before the merge, by reading the RFC against the implementation.** The first draft of the calendar admitted a leap second only in June and December, taking §5.7's "to date: June ... or December" for the range of opportunities; RFC 3339 Appendix D names four — December and June by first preference, March and September by second. `2026-03-31T23:59:60Z` and `2026-09-30T23:59:60Z` were refused, which is the direction `CON-30` forbids. `LEAP_SECOND_MONTHS = frozenset({3, 6, 9, 12})`, a shift that lands before year 0000 is refused, a vector accepts the March opportunity, and a test measures the twelve months instead of restating the set.
- **The bite proofs, three mutations, each restored byte for byte.** `LEAP_SECOND_MONTHS` back to `{6, 12}` failed five subtests naming `2026-03-31T23:59:60Z`, `2026-09-30T23:59:60Z`, the offset-shifted March instant, the March vector and the twelve-month sweep; `[Tt]`/`[Zz]` removed from the pattern failed eleven (the lowercase test three times, the vector, both conform runs, the schema comparison and the profile tests); the day-of-month branch removed failed nineteen (the February cases, the three record members and the CLI sentence). `sha256` of the restored tool `9aba2480…`, identical to the scratch copy; the suite green again at 372.
- **RFC 3339 was read, not cited from memory.** §5.6's ABNF and its Note on lower case and on a space separator, §5.7's table and its leap-second paragraph, §5.8's five examples, §4.3's `-00:00`, Appendix C's leap-year rule and Appendix D's four months. The `datetime.fromisoformat` measurement (accepts a space, refuses lower case and year 0000) is in the ADR's option 3.
- **Docs:** ADR-0038, CHANGELOG (two `Added`, three `Changed`, one `Fixed`), STATE (the new bullet, the test bullet, tool 0.20.0, 372 tests, 279 vectors, ADRs 0001–0038), HANDOFF, this entry and MEMORY.

## Numbers

- Tool 0.19.0 → **0.20.0**; tests 358 → **372** (13 from the previous run, one from the twelve-month sweep); defined rules unchanged at **188** — the term is a definition, not a rule.
- Suite 270 → **279** in fourteen groups (`core` 11 → 18, `state` 27 → 29); coverage `114/160` referenced, `46` exempt, `0` uncovered (114 + 46 = 160), because every rule the new vectors cite already had a vector.
- `SCHEMA_ENFORCED` 71 → **69**: `CORE-5` and `STA-5` leave the declaration because a pattern can reject month 13 and hour 24 and cannot reject 30 February or a leap second at 12:00:60.
- Profile grows by the `core` vectors: core 210 (94 without a bridge claim, 116 bridge-only), lineage 14, recipe 43, attestation 11, bridges 19/16/34/18/11/18; 94 run and 184 skipped under `core`-and-no-bridge. *(Re-measured 2026-12-09 at `1b13dcb`: core 211 (95 + 116) and 95 run, 184 skipped; 94 + 184 is not 279.)*
- No record member, example or conformance class was added or removed; all seven examples validate.

## Decisions

- **A definition, not a rule.** §4's **Timestamp** defines the term the rules import; no identifier, like **Present**, so the denominator does not move. `CORE-5`/`STA-5` cite it (ADR-0038).
- **The pattern decides the grammar's ranges, the tool decides the calendar.** A regular expression cannot count February's days or place a leap second; `timestamp_problem` does both, and the schema's description says which half it decides.
- **Lower case is not narrowed.** RFC 3339 §5.6's Note permits it, says generators SHOULD use upper case, and lets a specification narrow it; this one does not, because narrowing buys nothing and would refuse a string the RFC defines.
- **`-00:00` is an offset**, per §4.3's unknown-local-offset convention; refusing it would conflate it with the absence of an offset, which `CORE-6` forbids.
- **A space separator is refused.** §5.6's second Note is addressed to a protocol that defines its own syntax; Variorum's rules say "RFC 3339 date-time", and the ABNF spells it with `T`.
- **Appendix D's four months, not §5.7's history.** A leap second is checked where one can be inserted, not against the IERS table, because a table would make the tool's answer depend on its build date; §5.7 makes generating an unannounced one a producer obligation.

## Open

- Owner review of the whole draft, transfer to `cazucito`, site domain, `u-onoma`/`_index` registration — unchanged.
- The four 0.2 questions in ADR-0025, unchanged; the `1.0` integer question among them.
- One documented deferral left: `extensions["variorum:semver"].tag` holds one tag per record.
- The limitations of ADR-0038: whether a leap second was announced is not decidable from the string; a subtracted leap second (second 58) leaves no structural trace; and the list of members that hold a timestamp is maintained by hand.

---

# SESSION — 2026-12-09 (a pointer in the specification lands on what it names)

## Objective

Close the piece the 2026-12-08 second run left green but undocumented and uncommitted: §5's record-structure table pointed two rows at `§6`, a section that names neither member, and eight at a document with no section, while six `§` references in `spec/00`–`07` named no document ([ADR-0039](../docs/adr/ADR-0039-a-pointer-in-the-specification-lands-on-what-it-names.md)). Re-measure every number, correct what the measurement contradicts, finish the changelog and the session documents, prove the checks bite, and commit.

## Done

- **The tree was read before anything was edited.** `git status` held the table's eleven rewritten cells, the six citations naming their documents, `RecordStructureTableTests` (three tests) and `SectionReferenceTests` (two tests) in `tests/test_docs.py`, and ADR-0039 as an untracked file. The suite was green at 377 both ways. Missing: the changelog, STATE, HANDOFF, SESSION, MEMORY and the commit.
- **The measurement was re-derived from an exported tree, not inherited.** `git archive 1b13dcb` beside the working tree: the table's 2 of 11 rows at `§6` and 8 of 11 at no section reproduce; `§6` contains neither `variorum` nor `created`; the reference census reproduces exactly — 27 references, 14 local, 1 linked, 6 named, 6 bare, with `§5.6` twice, `§5.7` twice, `§4.3` and `§2.3` bare. In the working tree: 35 references, 18 local, 5 linked, 12 named, 0 bare, 0 rows at `§6`, 0 rows without a section.
- **One sentence of the ADR was wrong, and is corrected.** It said "five of the six bare ones are also numbers this repository defines"; measured, it is four occurrences — three distinct numbers (`§5.6` twice, `§4.3`, `§2.3`), the other two being `§5.7` twice, which names no heading here. The ADR's own enumeration named three numbers, so the count could not be five. Both sentences (Context and Consequences) now say four occurrences and three distinct numbers.
- **The bite proofs, one mutation at a time, each restored byte for byte.** `variorum`'s cell back to `§6` failed `test_every_row_names_a_section_that_mentions_its_member` with `variorum: 00-overview.md §6 never names the member`; `§5.6 and §5.7` back into the Timestamp definition failed `SectionReferenceTests` with two findings on `00-overview.md:91`; `producer`'s Required cell turned to `yes` failed the required-column test printing both lists. `sha256` of the restored overview `4899e5f3…`, identical to the copy taken before the mutations.
- **The previous session's profile numbers were one short, and are annotated here and in HANDOFF.** The tool at `1b13dcb` prints core 211 (95 + 116) and 95 of 279 run, 184 skipped; the older entries said 210 (94 + 116) and 94 run, and 94 + 184 is not 279.
- **The prose contract now reads `spec/07-conformance.md`.** `NormativeProseTests` scanned `range(0, 7)`, leaving the conformance section outside the scan ADR-0029 opened. Measured before extending: `07` holds 29 normative sentences, 0 offenders — the exclusion hid nothing today, it was a gap in the mechanism. The range is `range(0, 8)`, 141 normative sentences across the eight documents (was 112), and a bare MUST appended to `07` failed the scan naming `07-conformance.md:135`; the file was restored byte for byte (`3898acbe…`).
- **Docs:** the two ADR sentences, CHANGELOG (`Added` ×2, `Changed` ×1, `Fixed` ×1), STATE (the new bullet, the test bullet, 377 tests, ADRs 0001–0039), HANDOFF (the new entry, the older entry annotated, the renumbering question), this entry and MEMORY.

## Numbers

- Tests 372 → **377** (five new in `tests/test_docs.py`: three in `RecordStructureTableTests`, two in `SectionReferenceTests`), OK with `jsonschema` 4.26 (no skips) and OK without it (8 schema tests skip, 369 run).
- The prose scan grows from 112 to **141** normative sentences: `spec/07` adds 29 and 0 offenders; the test count does not move, because the extension is one existing method reading one more document.
- `conform --coverage --verbose` 279/279 PASS, `114/160` rules referenced, `46` exempt, `0` uncovered (114 + 46 = 160); profile core 211 (95 + 116), lineage 14, recipe 43, attestation 11, bridges 19/16/34/18/11/18, closing at 95 of 279 run and 184 skipped under `core`-and-no-bridge.
- No rule, vector, schema assertion, tool version, example, example digest or conformance class changed; `variorum 0.20.0 (spec 0.1)`; all seven examples validate.

## Decisions

- **A table cell is a pointer, and a pointer names its document and its section.** `variorum` and `created` point at §5, where `CORE-2` and `CORE-5` define them; every other row names its document as a link and the section that defines the member. Naming only the document was the form eight rows had and it makes a reader search a page; a rule identifier is not a section (ADR-0039, option 4).
- **A `§` reference is allowed in exactly three shapes:** the file defines the number, the number sits inside a link or after `](document.md)`, or the document is named immediately before it. Anything else is the shape with no single reading, and a synthetic document pins all three allowances with the bare number as the only finding.
- **The numbering collision is not repaired here.** Renumbering `§1.1`–`§1.3` and `§6.1`–`§6.5` would make every historical citation point somewhere else; it is a structural change the owner should weigh, recorded in HANDOFF as a question (ADR-0039, option 3 refused *here*, not decided).
- **The conformance section belongs to the prose contract.** `spec/07` states the rules an implementation is measured by; a bare MUST there would be invisible to `CON-24` exactly as a bare MUST in §5 was before ADR-0029. The scan now reads it, measured first: 29 normative sentences, 0 offenders — the exclusion was a gap in the mechanism, not a defect in the document, and the range is now `00`–`07`.

## Open

- Owner review of the whole draft, transfer to `cazucito`, site domain, `u-onoma`/`_index` registration — unchanged.
- **New owner question:** whether to renumber `§1.1`–`§1.3` and `§6.1`–`§6.5`, today defined in two documents each.
- The four 0.2 questions in ADR-0025, unchanged; the `1.0` integer question among them.
- One documented deferral left: `extensions["variorum:semver"].tag` holds one tag per record.
- The limitations of ADR-0039: the table test asserts that a section names the member, not that it defines it; the scan covers `spec/00`–`07` and reads a line at a time; the numbering collision stands.

---

# SESSION — 2026-12-09 (second run: a number the canonical form cannot write leaves no bytes to sign)

## Objective

Close the piece the first run of 2026-12-09 left green but undocumented and uncommitted: a record declaring `attestation` and carrying a number JCS cannot write (`1e400`, a 400-digit integer) printed `OK` under `validate`, ended `verify` in a traceback, made `sign` refuse in a sentence that named no file, and made `conform` traceback over a `jcs` vector ([ADR-0040](../docs/adr/ADR-0040-a-number-the-canonical-form-cannot-write-leaves-no-bytes-to-sign.md)). Re-measure every number from an exported tree and through the CLI, write the ADR and the §6.3 paragraph, finish the changelog and the session documents, prove the guards bite, and commit.

## Done

- **The tree was read before anything was edited.** `git status` held the four tool changes (`unrepresentable_number`, `canonical_form_problem`, the `ATT-6` report in `validate_attestation`, the guards in `canonicalise`, `verify_attestation` and `load_vectors`), `TOOL_VERSION` 0.21.0, `UnwritableNumberTests` (seven tests) plus one `SignCommandTests` case and two `VerifyCommandTests` cases, the `jcs` suite case in `tests/test_vectors.py`, and an untracked `head-tree/` export of `776475c`. The suite was green at 388 both ways. Missing: ADR-0040, the §6.3 paragraph, the changelog, STATE, HANDOFF, SESSION, MEMORY and the commit.
- **The measurement was re-derived from the export and through the CLI, not inherited.** `head-tree/tools/variorum.py` is byte-identical to `git show 776475c:tools/variorum.py` (`9aba2480…`). The record is `examples/du-vortoj-mark/df678b70810c.variorum.json` with `extensions["variorum:conformance"] = ["core","attestation"]`, signed by the tool, and `extensions["probe:x"]` written as the token `1e400`; four shapes through both trees: `validate` `OK`/exit `0` at `776475c` vs `[ATT-6]`/exit `1` naming `extensions.probe:x`; `verify` `ValueError: NaN and Infinity … (RFC 8785 §3.2.2.3)`/exit `1` vs `[ATT-6]`/exit `1` with no `verified` line, the control without the token verifying both trees; `sign` over a `core` record carrying the token printing the pathless sentence/exit `2` vs `<path>: the number at extensions.probe:x …`/exit `2` with `sha256` unchanged; `conform` over a one-vector suite `ValueError`/exit `1` vs `[CON-21] … a jcs vector's record has no canonical form`/exit `2`.
- **The bite proofs were run one guard at a time, each restored byte for byte (`e724a422…`).** `validate_attestation`'s guard removed: 1 failure (`test_a_record_that_claims_attestation_cannot`). `canonicalise`'s removed: 6 failures (inf, -inf, nan subcases, the 400-digit integer, the indexed path, and the `sign` command test). `verify_attestation`'s removed: 1 error (`test_verify_attestation_answers_rather_than_raising`) — the CLI test still passes because `command_verify` returns on `validate_record`'s errors first, which is the reason the ADR describes that guard as the function's own answer. `load_vectors`' removed: 1 error (the `jcs` suite case).
- **The RFCs were opened before the citations were written.** RFC 8785 §3.1: the data to be canonicalised **MUST** be adapted for I-JSON, and "JSON number data MUST be expressible as IEEE 754 double-precision values"; §3.2.2.3: "occurrences of NaN or Infinity MUST cause a compliant JCS implementation to terminate with an appropriate error". RFC 7493 §2.2 states the range as **SHOULD NOT**, with `1E400` as its own example. That difference is the whole design: JCS makes the number impossible for the bytes, I-JSON alone does not make it illegal for the record — so the finding is `ATT-6`'s and `CON-8` protects the `core` record that carries the number without an attestation.
- **Docs:** ADR-0040 (four options, the two routes by which the shapes arrive, why `CON-8` forbids a record-level rule, why `ATT-16` would restate `ATT-6`, four bite proofs, the limitations), §6.3's paragraph (cites RFC 8785 §3.1/§3.2.2.3, RFC 7493 §2.2, `ATT-6` and `CON-8`; no rule identifier, denominator stays 160), CHANGELOG (`Added` ×2, `Changed` ×1, `Fixed` ×1), STATE (the new bullet, the test bullet, 388 tests, ADRs 0001–0040, tool 0.21.0), HANDOFF, this entry and MEMORY.

## Numbers

- Tests 377 → **388** (eleven new: seven in `UnwritableNumberTests`, one in `SignCommandTests`, two in `VerifyCommandTests`, one in `tests/test_vectors.py`), OK with `jsonschema` 4.26 (no skips) and OK without it (8 schema tests skip, 380 run).
- `conform --coverage --verbose` 279/279 PASS, `114/160` rules referenced, `46` exempt, `0` uncovered (114 + 46 = 160); profile core 211 (95 + 116), lineage 14, recipe 43, attestation 11, bridges 19/16/34/18/11/18, closing at 95 of 279 run and 184 skipped under `core`-and-no-bridge.
- Tool 0.20.0 → **0.21.0**; rule definitions unchanged at **188** — the paragraph in §6.3 cites `ATT-6`, it does not define a rule.
- No vector, schema assertion, example, example digest or conformance class changed; all seven examples validate; `variorum 0.21.0 (spec 0.1)`.

## Decisions

- **The finding is `ATT-6`'s, not a new rule's.** `ATT-6` requires the signature over the JCS serialisation; a record for which none exists cannot satisfy it. A new `CORE` rule would reject a number RFC 7493 §2.2 only recommends (breaking `CON-8`), and a new `ATT-16` would restate `ATT-6` and move the coverage denominator (ADR-0040, options 2 and 3).
- **The validator rejects the record, the primitive refuses the bytes, the signer refuses the file, the runner refuses the vector.** Four places produce or read the bytes, and each has its own contract already: `validate` reports a rule, `canonicalise` raises with the path, `sign` exits `2` writing nothing, `conform` treats a `jcs` vector with no canonical bytes as a malformed suite (`CON-21`).
- **`core` keeps the number.** A record with no `attestation` may carry `1e400` and conforms; the control is pinned by a test, so the next session cannot "fix" the over-strict direction into existence.
- **The refusal names the member.** `_jcs_number` sees a value and not a path; `unrepresentable_number` walks the record minus `attestation` and returns `extensions.probe:x` or `extensions.x[1].y`, which is the fact a person repairing the file can act on (ADR-0032's discipline applied to the serialiser).

## Open

- Owner review of the whole draft, transfer to `cazucito`, site domain, `u-onoma`/`_index` registration — unchanged.
- The renumbering question of ADR-0039 and the four 0.2 questions of ADR-0025 — unchanged, and neither is touched here.
- The limitations of ADR-0040: only the first unwritable number is named; the check covers numbers and not every disagreement between JCS implementations; a big-decimal consumer holds a value no JCS bytes exist for either; `2**53 + 1` is canonical by design.

---

# SESSION — 2026-12-09 (third run: a file that cannot be written gets one sentence)

## Objective

First commit and push the tree the second run left green and complete ([ADR-0040](../docs/adr/ADR-0040-a-number-the-canonical-form-cannot-write-leaves-no-bytes-to-sign.md)), after re-verifying it. Then take one new piece: the write side, which ADR-0034 never measured — the three commands that write a file (`keygen`, `stamp`, `sign`) and what each does when the operating system will not create the output ([ADR-0041](../docs/adr/ADR-0041-a-file-that-cannot-be-written-gets-one-sentence-naming-it.md)).

## Done

- **The previous run's tree was re-verified and committed first.** `git status` held exactly the ADR-0040 work; 388 tests green with `jsonschema` 4.26 and with 8 skips without it; `conform` 279/279 PASS, `114/160` / `46` / `0`; the seven examples validated. The `1e400` shapes were re-measured through the CLI — `validate` exit `1` with `[ATT-6]` naming `extensions.probe:x`, `verify` exit `1` with no `verified` line, the control verifying — and the tree became `aaaa2c8` (`fix(tools): report ATT-6 when a number has no JCS bytes to sign`), pushed; `main` equals the remote.
- **The new measurement, at `aaaa2c8` through the CLI.** Thirteen write shapes across `keygen`, `stamp` and `sign` — a parent directory that does not exist, a parent that is a file, a directory that denies the create, a target that is a directory, a record made read-only: **twelve ended in a traceback** (`FileNotFoundError`, `NotADirectoryError`, `PermissionError`, `IsADirectoryError`, exit `1`), and the thirteenth (`keygen` at an existing directory) was already refused. The worst shape: `keygen --public-out` under a missing parent **wrote the private key, printed its success line and then tracebacked**, leaving a `0600` JWK on disk and no public half. The command's `published.exists()` pre-check answers "does this path exist", not "can it be created".
- **What landed.** `unwritable_sentence` mirrors `unreadable_sentence`; `write_text_file` is the one place `stamp` and `sign` write; `create_key_file` is the one place a key half is created (it keeps `FileExistsError` for the two sentences the command already had and maps every other `OSError` to the sentence); `discard_key_file` closes and removes the empty private file when the public half cannot be created; `keygen` creates both halves before writing either and prints its success lines only after both; `stamp` and `sign` print the sentence and return `2` — usage failures, not rule violations.
- **The bite proofs, one guard at a time, each restored byte for byte (`a553c628…`).** A bare `path.write_text` in `write_text_file`: 10 errors. `os.open` back in the private half: 3 errors. The `discard_key_file` call removed: 1 failure (`test_keygen_creates_both_halves_before_writing_either`, on the private key left behind). `target.write_text` back in `stamp`: 4 errors. In `sign`: 4 errors.
- **Docs:** ADR-0041 (four options — leave the traceback; pre-flight with `os.access`, rejected because it answers for the process and not the operation; catch at each call site; one writer and one exclusive creator, each raising the sentence while each command keeps its exit — plus the half-key defect and the limitations), CHANGELOG (`Added` ×2, `Changed` ×1, `Fixed` ×1), STATE (the new bullet, the test bullet, 397 tests, ADRs 0001–0041, tool 0.22.0), HANDOFF, this entry and MEMORY.

## Numbers

- Tests 388 → **397** (nine new: two primitive shapes, three `keygen` create shapes, the half-job control, three `stamp` shapes plus the denied directory, three `sign` shapes plus the read-only record — nine methods, several with subtests), OK with `jsonschema` 4.26 (no skips) and OK without it (8 schema tests skip, 389 run).
- `conform --coverage --verbose` 279/279 PASS, `114/160` rules referenced, `46` exempt, `0` uncovered (114 + 46 = 160); profile core 211 (95 + 116), lineage 14, recipe 43, attestation 11, bridges 19/16/34/18/11/18, closing at 95 of 279 run and 184 skipped under `core`-and-no-bridge.
- Tool 0.21.0 → **0.22.0**; rule definitions unchanged at **188**; no vector, schema assertion, example, rule identifier or conformance class changed; `variorum 0.22.0 (spec 0.1)`.

## Decisions

- **The open is the authority.** `os.access` and `Path.exists` answer with the process's rights and a moment in time; the create is what actually decides, so the sentence must come from the operation that failed. The pre-flight stays only for the question it can answer — an existing public file, which already had its sentence.
- **A usage failure exits `2`, not `1`.** `stamp` and `sign` exit `1` for a record the rules reject; at the write the record has already passed the validator, so an unwritable path is the same kind of failure as a missing key or a bad flag — `2`.
- **Both key halves are created before either is written.** This is the only ordering that makes "nothing was written" true when the public half cannot be created; the empty private file is closed and removed, and the success lines move after both writes so the command never announces a key that is not on disk.
- **The sentence mirrors the reading side.** `<path>: cannot be written — <strerror>` beside `<path>: cannot be read — <strerror>`; one shape for both directions of the disk (ADR-0034, ADR-0041).
- **No rule identifier.** This binds the reference implementation, not a record; a vector describes a record, and no record carries an output path.

## Open

- Owner review of the whole draft, transfer to `cazucito`, site domain, `u-onoma`/`_index` registration — unchanged.
- The renumbering question of ADR-0039 and the four 0.2 questions of ADR-0025 — unchanged, and neither is touched here.
- **Measured but not fixed:** the `_ed25519_member` refusals name no file (`a JWK for Ed25519 needs 'x' …`, `'x' must decode to 32 bytes …`), while `load_jwk`'s do; with several `--key` arguments `verify` does not say which key. A path prefix is compatible with the substring assertions in `KeyFileTests`; it is the next candidate, and it is a message change rather than a rule.
- The limitations of ADR-0041: a write that fails after the open (a full disk) is not covered; the permission shapes skip as `root`; `strerror` may differ by locale; a future writer that bypasses the helpers fails nothing.

# SESSION — 2026-12-10 (a key member the tool cannot read names the file it came from)

## Objective

First commit and push the tree the third run of 2026-12-09 left green and complete ([ADR-0041](../docs/adr/ADR-0041-a-file-that-cannot-be-written-gets-one-sentence-naming-it.md)), after re-verifying it. Then take the candidate that handoff had measured and not touched: `_ed25519_member`'s three refusals named no file ([ADR-0042](../docs/adr/ADR-0042-a-key-member-that-cannot-be-read-names-the-file-it-came-from.md)).

## Done

- **The previous run's tree was re-verified and committed first.** `git status` held exactly the ADR-0041 work; 397 tests green with `jsonschema` 4.26 and with 8 skips without it; `conform` 279/279 PASS, `114/160` / `46` / `0`; the seven examples validated. The tree became `d8db60e` (`fix(tools): a file that cannot be written gets one sentence naming it`), pushed; `main` equals the remote.
- **The new measurement, at `d8db60e` (0.22.0) through the CLI, over ten shapes.** `verify`: `x` missing, not a string, not base64url, three bytes. `sign`: `d` missing, not a string, not base64url, three bytes, and a valid `d` beside an `x` that is not a string or is three bytes. **Every one printed its sentence with no path** (`a JWK for Ed25519 needs 'x' as a base64url string`, `'x' is not base64url: …`, `'x' must decode to 32 bytes, not 3`), exit `2`, the record unchanged; `verify --key good.jwk --key broken.jwk` printed only the member. The controls — a repeated member name, a file that is not JSON, a file that is UTF-16 — already named the path, all exit `2`, so the family under measure is exactly the six member shapes.
- **What landed.** `_ed25519_member(document, name, source)` takes the path its three callers already hold and prefixes each refusal; `load_verification_key` passes it for `x`, `load_signing_key` for `d` and for the `x` compared with the derived public key. `load_jwk`'s own sentences and `KeyFileTests`' substring assertions are unchanged; no rule, vector, schema assertion, example or coverage number moves.
- **The bite proofs, one message at a time, each restored byte for byte (`f684b5d9…`).** 5 failures without the prefix in "needs … as a base64url string", 2 without it in "is not base64url", 5 without it in "must decode to 32 bytes". **The first attempt at the proof was wrong and is recorded:** all three mutations remove the same ten characters, so their files have the same size, and a `.pyc` compiled for the first was reused for the other two when the mtime fell in the same second — the run reported 5/5/5 with all three failure lists naming the first message. Clearing `tools/__pycache__` between mutations produced 5/2/5 and the right messages.
- **Docs:** ADR-0042 (four options — leave it; catch at the two loaders; move the member checks into `load_jwk`, refused because which member is required depends on the half being read; give the member reader the path, chosen — plus the limitations), CHANGELOG (`Added` ×2, `Changed` ×1, `Fixed` ×1), STATE (the new bullet, the tool and test bullets, 402 tests, ADRs 0001–0042, tool 0.22.1), HANDOFF, this entry and MEMORY.

## Numbers

- Tests 397 → **402** (five new: the public shapes, the private shapes, the valid-`d`/malformed-`x` site, the two-key `verify`, the `sign` command), OK with `jsonschema` 4.26 (no skips) and OK without it (8 schema tests skip, 394 run).
- `conform --coverage --verbose` 279/279 PASS, `114/160` rules referenced, `46` exempt, `0` uncovered (114 + 46 = 160); profile core 211 (95 + 116), lineage 14, recipe 43, attestation 11, bridges 19/16/34/18/11/18, closing at 95 of 279 run and 184 skipped under `core`-and-no-bridge.
- Tool 0.22.0 → **0.22.1**; rule definitions unchanged at **188**; no vector, schema assertion, example, rule identifier or conformance class changed; `variorum 0.22.1 (spec 0.1)`.

## Decisions

- **The member reader takes the path, not a catcher at each loader.** Catching at `load_verification_key`/`load_signing_key` is the shape ADR-0034 replaced: a third loader would forget, and the sentence would be assembled twice. `_ed25519_member` requires `source`, so a future caller must supply one.
- **The member checks do not move into `load_jwk`.** A public JWK carries no `d`, so which member is required depends on the half the caller is reading; typing both at load time would refuse a public key for the absence of a private one.
- **The sentence keeps `load_jwk`'s shape** — `<path>: <sentence>` — so one file is described one way; the em-dash reason form stays the two primitives' (`unreadable_sentence`, `unwritable_sentence`).
- **`TOOL_VERSION` moves by a patch.** This is a message change on the reference implementation, like ADR-0035's; no rule, vector or schema assertion moves, so the coverage denominator stays `160`.

## Open

- Owner review of the whole draft, transfer to `cazucito`, site domain, `u-onoma`/`_index` registration — unchanged.
- The renumbering question of ADR-0039 and the four 0.2 questions of ADR-0025 — unchanged, and neither is touched here.
- **The candidate of the previous session is closed.** Two neighbours remain stated rather than fixed: the sentence names the file and not the key's `kid`, and nothing enforces the prefix on a future message added inside `_ed25519_member`.
- The limitations of ADR-0041 stand: a write that fails after the open (a full disk) is not covered; the permission shapes skip as `root`; `strerror` may differ by locale; a future writer that bypasses the helpers fails nothing.

# SESSION — 2026-12-10 (second run: `show` renders the attestation it never read)

## Objective

First commit and push the tree the previous run left complete ([ADR-0042](../docs/adr/ADR-0042-a-key-member-that-cannot-be-read-names-the-file-it-came-from.md)), after re-verifying it. Then close the silence ADR-0032 had left one level down: `show` never read the `attestation` member at all ([ADR-0043](../docs/adr/ADR-0043-show-renders-the-attestation-it-never-read.md)).

## Done

- **The previous run's tree was re-verified and committed first.** `git status` held exactly the ADR-0042 work; 402 tests green with `jsonschema` 4.26 and with 8 skips without it; `conform` 279/279 PASS, `114/160` / `46` / `0`; the seven examples validated. The tree became `e7d5816` (`fix(tools): a key member that cannot be read names the file it came from`), pushed; `main` equals the remote.
- **The new measurement, at `e7d5816` (0.22.1) through the CLI.** Records built from `examples/la-enpenso-shot-01/b0d1bfac8fc9.variorum.json` and declaring `attestation`: a record signed by the tool's own `keygen --kid kael-2026` and `sign` printed its seven-line summary with no mention of the signature while `verify` printed `OK — 1 attestation(s) verified …`; `attestation: "signed by cazucito"` printed the identical summary with no marker, exit `0`; an array of two entries printed nothing either. Every other member the reader touches either renders or names its shape, which is the control.
- **What landed.** `render_attestation` returns one line per signature entry (algorithm, `(keyid …)` when present) and the marker for a shape it cannot read (`?`, `(not an object)`, `(empty array)`, `(not an object or an array)` — `ATT-1`'s words); `command_show` prints each as `signed    <line>` after `recipe`; absent stays silent. The reader sweep now exercises the new lines over every mutation of every vector record.
- **The bite proofs, each restored byte for byte (`d99181fa34f7…`).** Removing the print block failed 6 assertions; returning `[]` for a non-object shape failed 4. `tools/__pycache__` cleared between mutations.
- **Docs:** ADR-0043, CHANGELOG (`Added` ×2), STATE (the new bullet, tool 0.23.0, 405 tests, ADRs 0001–0043), HANDOFF, this entry and MEMORY.

## Numbers

- Tests 402 → **405** (three new methods: the eight-shape unit of `render_attestation`, the signed record end to end, the five markers), OK with `jsonschema` 4.26 (no skips) and OK without it (8 schema tests skip, 397 run).
- `conform --coverage --verbose` 279/279 PASS, `114/160` rules referenced, `46` exempt, `0` uncovered (114 + 46 = 160); profile core 211 (95 + 116), lineage 14, recipe 43, attestation 11, bridges 19/16/34/18/11/18, closing at 95 of 279 run and 184 skipped under `core`-and-no-bridge.
- Tool 0.22.1 → **0.23.0**; rule definitions unchanged at **188**; no vector, schema assertion, example, rule identifier or conformance class changed; `variorum 0.23.0 (spec 0.1)`.

## Decisions

- **A new rendering is a minor bump.** Unlike ADR-0042's message change (a patch), `show` now prints a line it never printed; no rule or format moves, so the spec version and the coverage denominator stay.
- **One line per signature, not a count and not a dump.** The algorithm and keyid are what a person checking which key signed needs; `cat` already prints the raw member, and `verify` is the command that answers whether a signature holds.
- **The markers use the specification's own words.** `(not an object or an array)` is `ATT-1`'s phrase; inventing a vocabulary here would become a second, untested definition.
- **Absent stays silent.** `ATT-1` constrains the member when present; a missing member is what its absent key means, and `validate` reports `CON-6` when a declaration claims the class without the member.

## Open

- Owner review of the whole draft, transfer to `cazucito`, site domain, `u-onoma`/`_index` registration — unchanged.
- The renumbering question of ADR-0039 and the four 0.2 questions of ADR-0025 — unchanged, and neither is touched here.
- The limitations of ADR-0043: `show` is not a verifier, `extensions` stays unrendered under `CORE-16`, the signature bytes are not printed, and a rendering cannot have a vector.
- The limitations of ADR-0042 stand: the path is the caller's, nothing enforces the prefix on a fourth message, and the `kid` is not echoed.

# SESSION — 2026-12-10 (third run: an implementation does not certify a format version it does not read)

## Objective

Close the tree the previous run left complete but uncommitted: `CON-31` and [ADR-0044](../docs/adr/ADR-0044-an-implementation-does-not-certify-a-format-it-does-not-read.md) — every command applied 0.1's rules to a record whatever format version it named, and `validate` certified versions this repository never defined.

## Done

- **The tree was read, re-verified and is being committed as one piece.** `git status` held `spec/07-conformance.md` (`CON-31` in §7.3 with its rationale), `tools/variorum.py` (0.24.0, `IMPLEMENTED_FORMATS`, `unsupported_format`, `unsupported_format_sentence`, the five call sites, `show`'s `format` line), ADR-0044 untracked and `tests/test_format_version.py` untracked. 422 tests green both ways; `conform --coverage --verbose` 279/279 PASS with `114/160` / `46` / `0`; the seven examples validate.
- **The measurement was re-derived through the CLI from the working tree, not inherited.** Records built from `examples/du-vortoj-mark/df678b70810c.variorum.json`: `validate` on `9.9` prints `<path>: the record is written against format version 9.9, and this implementation reads 0.1`, exit `2`; `0.1` prints `OK — record conforms to Variorum 0.1 (core)`, exit `0` (control); `0.1.0` still draws `[CORE-2]`, exit `1`; `show` prints `format    9.9` first; `sign` prints the sentence, writes no output file and leaves the record's sha256 unchanged; `verify`, `check-spdx` and `check-cyclonedx` each print the sentence and exit `2`; `graph` still renders a record of any version, by design.
- **The bite proof reproduced exactly.** `unsupported_format` made to answer `None` failed ten assertions in `tests/test_format_version.py`; the tool was restored from a scratch copy and `cmp` reported it byte for byte (`2346241d…`, the hash ADR-0044 records).
- **Docs:** CHANGELOG (`Added` ×2), STATE (the new bullet, `spec/07`'s `CON-31`, tool 0.24.0, 422 tests, ADRs 0001–0044), HANDOFF, this entry and MEMORY.

## Numbers

- Tests 405 → **422** (seventeen new in `tests/test_format_version.py`), OK with `jsonschema` 4.26 (no skips) and OK without it (8 schema tests skip, 414 run).
- `conform --coverage --verbose` 279/279 PASS, `114/160` rules referenced, `46` exempt, `0` uncovered (114 + 46 = 160); profile core 211 (95 + 116), lineage 14, recipe 43, attestation 11, bridges 19/16/34/18/11/18, closing at 95 of 279 run and 184 skipped under `core`-and-no-bridge.
- Tool 0.23.0 → **0.24.0**; rule definitions 188 → **189**, exactly `CON-31`, and the coverage denominator does not move because the rule constrains an implementation, not a record (`CON-24`); no vector, schema assertion, example, record shape or conformance class changed; `variorum 0.24.0 (spec 0.1)`.

## Decisions

- **The rule constrains the claim, not the record.** A record naming another version is left unjudged, never declared non-conformant: `CON-3` still defines record conformance. That is why the coverage denominator stays at 160 — the contract counts the rules that constrain a record.
- **Exit 2, not 1.** A refusal to judge is not a rule violation; it is the code `verify` already uses for "nothing to verify", and `sign` writes nothing under it.
- **`show` renders the version first and judges nothing.** The version names the rules every following line is read under; a reader renders, `validate` decides (ADR-0032, ADR-0043).
- **The malformed member stays `CORE-2`'s.** `unsupported_format` answers only a well-formed `<major>.<minor>` outside the implemented set, so `0.1.0` still gets `[CORE-2]` rather than "cannot judge".

## Open

- Owner review of the whole draft, transfer to `cazucito`, site domain, `u-onoma`/`_index` registration — unchanged.
- The renumbering question of ADR-0039 and the four 0.2 questions of ADR-0025 — unchanged, and neither is touched here.
- The limitations of ADR-0044: `conform` judges the suite that ships with the repository and no runner rule refuses a vector written against another version (the invariant is a test, not `CON-14`); `graph` still reads records of any version; `IMPLEMENTED_FORMATS` is a constant a two-version tool must widen; and the rule leaves a record of another version unjudged, never invalid.
- The limitations of ADR-0043 and ADR-0042 stand as recorded in the previous entry.

# SESSION — 2026-12-11 (the summary renders the producer, and the table says what it owes)

## Objective

Close the last member `show` never read — `producer` — and give the member list a mechanism, so the next member the summary forgets fails a test: [ADR-0045](../docs/adr/ADR-0045-show-renders-the-producer-and-the-table-says-what-it-owes.md).

## Done

- **The tree was clean before anything was edited.** `HEAD` equalled `origin/main` at `755d0af` (0.24.0); 422 tests green with `jsonschema` 4.26 and with 8 skips without it; `conform --coverage --verbose` 279/279 PASS with `114/160` / `46` / `0`; the seven examples validated.
- **The measurement, at `755d0af`, through the CLI.** `examples/du-vortoj-mark/df678b70810c.variorum.json` carries `producer: {"name": "cazucito", "kind": "human"}` and `show` printed five lines with no producer line. Eleven shapes of the member — `"cazucito"`, `[]`, `null`, `7`, `true`, `{}`, `{"name": 42}`, an unknown `kind`, a non-string `kind`, `software: "x"`, and a readable software object — produced a byte-identical summary, each exit `0`; `validate` refused nine with `[ID-10]`/`[ID-11]` and warned `[ID-12]` on the tenth.
- **What landed.** `render_producer`: `(not an object)`, `(unnamed)`, ` (<kind>)` (any non-empty string — the summary renders the claim), ` (kind unreadable)`, ` via <software>[ <version>]`, ` (software unreadable)`; `command_show` prints `producer  <line>` after `created`, silence when the member is absent.
- **The mechanism.** `ShowRendersTheMemberTableTests` (two tests in `tests/test_docs.py`) reads §5's table with `member_table_rows` (the parser `RecordStructureTableTests` used, now a module function) and asserts the table's members minus `extensions` are exactly the members it measures, and that every present member changes the summary and produces a line with its label. A row added without a rendering fails here.
- **Bite proofs, each restored byte for byte (`dffa51db…`), the bytecode cache cleared between mutations.** Removing the print block failed 12 assertions; `""` for a non-object failed 5; the kind marker 1; the software clause 3; dropping `producer` from the test's map failed the table-versus-test equality.
- **Docs:** ADR-0045, CHANGELOG (`Added` ×2), STATE (the new bullet, tool and test bullets, 428 tests, 0.25.0, ADRs 0001–0045), HANDOFF, this entry and MEMORY.

## Numbers

- Tests 422 → **428** (four in `ShowProducerTests`, two in `ShowRendersTheMemberTableTests`), OK with `jsonschema` 4.26 (no skips) and OK without it (8 schema tests skip, 420 run).
- `conform --coverage --verbose` 279/279 PASS, `114/160` referenced, `46` exempt, `0` uncovered; profile core 211 (95 + 116), lineage 14, recipe 43, attestation 11, bridges 19/16/34/18/11/18, closing at 95 of 279 run and 184 skipped under `core`-and-no-bridge.
- Tool 0.24.0 → **0.25.0**; no rule, vector, schema assertion, example or coverage number changed — a rendering constrains no record.

## Decisions

- **A member no code path reads is invisible to both the crash sweep and the present-member rule.** ADR-0032 swept what the readers read; ADR-0043 and this session each found one member outside it, one at a time. The list of what a summary owes is now §5's table, not a session's attention.
- **The summary renders the claim; `validate` judges it.** A `kind` outside the closed set prints as written (`(robot)`); only a value the reader cannot use at all is marked (`(kind unreadable)`).
- **`extensions` stays unrendered**, and the test says why in one word: `CORE-16` forbids acting on a member the reader does not recognise.

## Open

- Owner review of the draft, transfer to `cazucito`, site domain, `u-onoma`/`_index` registration — unchanged.
- The renumbering question of ADR-0039 and the four 0.2 questions of ADR-0025 — unchanged, not touched here.
- The limitations of ADR-0045: markers are the reader's words; a rendering cannot have a vector; `producer` inside `state.transitions` is not rendered; an unreadable `software.version` is not marked; the software clause prints whatever `kind` says.
- The limitations of ADR-0044, ADR-0043, ADR-0042 and the older entries stand as recorded.
