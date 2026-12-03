# STATE

**Phase:** 3 — Adoption (three of three case studies done; the site waits on a domain)
**Spec version:** 0.1.0-draft (record format `0.1`, vector suite `variorum-vectors/1`)
**Updated:** 2026-12-03

## What exists

- [x] Repository scaffold (AGENTS.md, GOVERNANCE.md, NAME.md, licences)
- [x] `spec/00-overview.md` — scope, principles, conformance classes, terminology
- [x] `spec/01-identity.md` — digest-based identity
- [x] `spec/02-scheme.md` — wrapping existing version schemes
- [x] `spec/03-lineage.md` — derivation graph
- [x] `spec/04-recipe.md` — production recipe, including generative
- [x] `spec/05-state.md` — lifecycle and transitions
- [x] `spec/06-attestation.md` — signatures and binding
- [x] `spec/07-conformance.md` — conformance targets, implementation levels, suite contract, coverage (`CON-1`…`CON-29`)
- [x] `spec/90-extensions/semver.md` — the SemVer 2.0.0 bridge (`SEM-1`…`SEM-7`), opt-in per record
- [x] `spec/90-extensions/c2pa.md` — the C2PA 2.2 bridge (`C2P-1`…`C2P-8`), a pointer to the manifest, opt-in per record
- [x] `spec/90-extensions/swhid.md` — the SWHID 1.2 bridge (`SWH-1`…`SWH-8`), a sibling identifier, opt-in per record
- [x] `spec/90-extensions/spdx.md` — the SPDX 2.3 bridge (`SPDX-1`…`SPDX-8`), a pointer to the bill of materials, opt-in per record
- [x] `spec/90-extensions/prov.md` — the W3C PROV bridge (`PROV-1`…`PROV-6`), a member-by-member projection rather than a pointer, opt-in per record
- [x] `spec/90-extensions/cyclonedx.md` — the CycloneDX 1.7/1.6 bridge (`CYC-1`…`CYC-10`), pinning a BOM revision as a serial number plus a counter, opt-in per record; §90.7 states the measured inventory of differences between the two editions
- [x] `spec/vectors/` — 267 vectors in fourteen groups, real fixtures, `exemptions.json` with reasons
- [x] `schema/variorum.schema.json` — JSON Schema 2020-12, including the `variorum:semver`, `variorum:c2pa`, `variorum:swhid`, `variorum:spdx`, `variorum:prov` and `variorum:cyclonedx` claim shapes; it asserts the timestamp offset as a pattern (not `format`, an annotation in 2020-12), only the shapes a rule states (ADR-0025 — each unasserted property says why), and `CON-30` makes the accepting direction a rule it is tested against
- [x] `tools/variorum.py` — reference CLI 0.16.0 (validator, `conform` runner with a suite profile under `--verbose`, six bridge checks, `check-spdx` performing `SPDX-7` and `check-cyclonedx` performing `CYC-8`/`CYC-9` for a consumer holding both files, `keygen`/`sign`/`verify` performing §6.4 with Ed25519 (RFC 8032) and JCS (RFC 8785) written out in the tool, `show` renders tool chains, `state` knows the two premises, every "when present" rule triggered by key membership and `in_vocabulary` guarding closed vocabularies, the shapes `REC-4`/`REC-7`/`REC-9`/`REC-14` name enforced instead of tested for truthiness, stdlib only)
- [x] `docs/adoption.md` — the core-only adoption path, performed on `instruisto`'s release `github-copilot-agents/v1.1.0` rather than summarised afterwards; §12 covers adopting an artifact you did not produce
- [x] `docs/case-studies/` — an index with the bar every case study must meet, plus three adopters: `software-tools.md` (an archive that publishes artifacts it did not make, one `core` record for a 2002 installer fetched back from its own live site), `3d-printerator.md` (a CAD repository that builds what it records, one record with `recipe`, `lineage` and a `state` ending in `rejected`) and `echo-language.md` (a content project whose four Suno takes carry generative recipes, a lineage edge to the lyric source and the `c2pa` bridge pointing at the provider's embedded manifest)
- [x] `examples/` — seven real records in five directories (records *this* repository ships; a case study's record lives in the adopter's)
- [x] `tests/` — 300 unit tests (validator + six bridges + vector-suite integrity + the suite profile + `check-spdx` and `check-cyclonedx` against the shipped fixtures and every refusal shape + attestation pinned to RFC 8032 §7.1 and RFC 8785 Appendix B + relative-link integrity + the README record must be a shipped one + every case study must be listed in its index + `show` must render both `recipe.tool` shapes + a path that is not a file gets a sentence, not a traceback + the schema and the tool must agree on every shared vocabulary + **every closed vocabulary in the spec's prose must agree with the tool — nine tables parsed from three shapes, including §5.4's transition matrix and `ID-11`'s inline list** + **every `§90.N` reference inside a bridge document must name a heading it defines** + **`CON-11` and `CON-12` measured over every record vector and every example** + every count a document states about the suite must be the suite's own + the schema must accept every accept vector and every example, and the rules it declares must be the ones it decides + **every mutation of every accept vector the tool accepts must be accepted by the schema**)
- [x] `.github/workflows/ci.yml` — tests, conformance with coverage, examples on Python 3.11/3.13; a separate `schema` job on 3.13 installs `jsonschema` (test-only) and runs `test_schema*.py`
- [x] ADRs 0001–0025

## Verified on the last session

- `python3 -m unittest discover -s tests` → 300 tests OK with `jsonschema` 4.26 (no skips) and OK without it (7 schema tests skip, 293 run).
- `python3 tools/variorum.py conform --coverage --verbose` → 267/267 PASS; 110/152 rules referenced, 43 exempt, 0 uncovered; the profile reads core 199 (86 without a bridge claim, 113 bridge-only), lineage 14, recipe 43, attestation 11, and the six bridges — SemVer 19, C2PA 16, SWHID 31, SPDX 18, PROV 11, CycloneDX 18 — closing with 86 of 267 run under a `core`-and-no-bridge claim, 181 skipped (113 bridge-only, 68 in other classes). The class rows sum to the total.
- **The vocabulary triangle is closed for every closed vocabulary, measured today.** The nine tables (plus `ID-11`'s inline list and §5.4's matrix) were parsed from the current specification and every one equaled the tool's constant on the first run; `ReferenceImplementationTests` exercised every record vector and every example, and the minimums it asserts (≥180 defined rules, ≥40 cited) were met. Two mutations — the `render` relation renamed in §3.2, and `## 90.7` renamed in `cyclonedx.md` — each failed its test (`test_lineage_relations`, `BridgeSectionReferenceTests` naming `90.7`), and both files were restored byte for byte (`git diff` empty).
- **The schema was measured against records it had never seen, not only against the vectors.** Every member of every accept vector's record was overwritten with one value of each JSON type: 14,885 mutations over 69 bases at `HEAD` produced 1,535 records the tool accepted and the schema rejected, and the same `HEAD` schema rejected outright the twelve new accept vectors, each pinning a freedom it had taken away; a second sweep over eight hand-built bases (3,295 mutations, both C2PA locations, a hybrid pipeline, every recipe kind) produced 443. After the correction: **0** in both sweeps, and 17,459 mutations over the suite's 81 accept bases now run as `SchemaMutationTests`.
- **The new test was proved to bite.** `artifact.name`'s `{"type": "string", "minLength": 1}` was put back by hand: both `SchemaMutationTests` failed, naming `identity/artifact-name-is-informational`; the schema was restored byte for byte and the suite went green. `tests/test_docs.py::VectorCountClaimTests` was also red on the first run of the session — the twelve groups that grew — and the table plus `README.md`'s total were recomputed from the files.
- **The remaining differences are the permitted direction and are counted.** 138 records over the eight-base sweep are rejected by the tool and accepted by the schema; every one is a rule JSON Schema cannot express (a foreign grammar, a cross-member comparison, a host-language number) or a member the schema requires but does not type (`REC-7`'s `model`). `CON-30` permits it, and `SCHEMA_ENFORCED` stays at 68 — no rule was added or removed.
- All seven records under `examples/*/*.variorum.json` validate (the `software-tools-inventory` record still emits its known `REC-5` warning about a missing tool version, which is a SHOULD by ADR-0005).
- The suite's sizes are still derived: `spec/vectors/README.md`'s `Vectors` column and the group total `README.md` states are recomputed by `VectorCountClaimTests`; this session's first red was exactly that test, for the twelve groups that grew.
- `tests/test_docs.py` also still holds the three older checks: every relative link resolves, the README quick example is a shipped record member for member, and §5.2's state table equals `variorum.STATES`.
- **Re-verified and committed on the second run of 2026-12-02.** The `HEAD` sweep was re-measured from an exported tree — 14,885 mutations over 69 bases, 1,535 findings, exact — and the twelve accept vectors the `HEAD` schema rejects are the twelve added here, not bases the old suite held (its own 69 are all accepted). The mutation test was proved to bite again and the schema restored byte for byte; the tree was committed and pushed.
- The attestation, CycloneDX, SPDX and PROV work of the previous sessions stands as verified then: their classes all still pass, unchanged.

## What does not exist yet

- [ ] Published site (no domain assigned)
- [ ] Registration in `u-onoma` and `_index`
- [ ] Owner review of the draft and decision to transfer to `cazucito`

## Next

See [HANDOFF.md](HANDOFF.md). Phase 3's case studies and normative questions are closed; the public site cannot start without a domain from the owner. The `null` audit the `ATT-1` fix exposed is closed — five sections, nine sub-members, the declaration, fifteen vectors, ADR-0024 and the **Present** definition in §4. The schema's unbacked assertions are closed the same way: 1,535 mutated records the schema rejected at `HEAD`, the shape each rule does and does not state, twenty-two vectors, ADR-0025, and a mutation test that measures the direction on every run. One documented deferral remains — `extensions["variorum:semver"].tag` holds one tag per record — and four questions are the owner's for 0.2: whether `ID-6`, `SCH-3`, `ID-10` and `REC-7` should each state "string", and what to do with a JSON number whose fractional part is zero (`1.0` is an integer to JSON Schema and a float to the tool). The published schema is held to `CON-30` by tests and a CI job, and `format` asserts nothing anywhere in it: a future rule that wants a machine-readable rendering must carry a pattern.
