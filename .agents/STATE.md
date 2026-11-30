# STATE

**Phase:** 3 — Adoption (three of three case studies done; the site waits on a domain)
**Spec version:** 0.1.0-draft (record format `0.1`, vector suite `variorum-vectors/1`)
**Updated:** 2026-11-30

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
- [x] `spec/vectors/` — 229 vectors in fourteen groups, real fixtures, `exemptions.json` with reasons
- [x] `schema/variorum.schema.json` — JSON Schema 2020-12, including the `variorum:semver`, `variorum:c2pa`, `variorum:swhid`, `variorum:spdx`, `variorum:prov` and `variorum:cyclonedx` claim shapes; it asserts the timestamp offset as a pattern (not `format`, an annotation in 2020-12), and `CON-30` makes the accepting direction a rule it is tested against
- [x] `tools/variorum.py` — reference CLI 0.13.0 (validator, `conform` runner with a suite profile under `--verbose`, six bridge checks, `check-spdx` performing `SPDX-7` and `check-cyclonedx` performing `CYC-8`/`CYC-9` for a consumer holding both files, `show` renders tool chains, `state` knows the two premises, stdlib only)
- [x] `docs/adoption.md` — the core-only adoption path, performed on `instruisto`'s release `github-copilot-agents/v1.1.0` rather than summarised afterwards; §12 covers adopting an artifact you did not produce
- [x] `docs/case-studies/` — an index with the bar every case study must meet, plus three adopters: `software-tools.md` (an archive that publishes artifacts it did not make, one `core` record for a 2002 installer fetched back from its own live site), `3d-printerator.md` (a CAD repository that builds what it records, one record with `recipe`, `lineage` and a `state` ending in `rejected`) and `echo-language.md` (a content project whose four Suno takes carry generative recipes, a lineage edge to the lyric source and the `c2pa` bridge pointing at the provider's embedded manifest)
- [x] `examples/` — seven real records in five directories (records *this* repository ships; a case study's record lives in the adopter's)
- [x] `tests/` — 217 unit tests (validator + six bridges + vector-suite integrity + the suite profile + `check-spdx` and `check-cyclonedx` against the shipped fixtures and every refusal shape + relative-link integrity + the README record must be a shipped one + every case study must be listed in its index + `show` must render both `recipe.tool` shapes + a path that is not a file gets a sentence, not a traceback + the schema and the tool must agree on every shared vocabulary + the spec's state table must agree with both + every count a document states about the suite must be the suite's own + the schema must accept every accept vector and every example, and the rules it declares must be the ones it decides)
- [x] `.github/workflows/ci.yml` — tests, conformance with coverage, examples on Python 3.11/3.13; a separate `schema` job on 3.13 installs `jsonschema` (test-only) and runs `test_schema*.py`
- [x] ADRs 0001–0021

## Verified on the last session

- `python3 -m unittest discover -s tests` → 217 tests OK (was 209; the eight new ones are `SchemaAgreementTests`' five and `SchemaPatternTests`' three). The same command with `jsonschema` installed runs all 217 (no skips); in a bare checkout the five schema tests skip and the other 212 pass.
- `python3 tools/variorum.py conform --coverage --verbose` → 229/229 PASS; 109/152 rules referenced, 43 exempt, 0 uncovered; the profile reads core 178 (68 without a bridge claim, 110 bridge-only), lineage 12, recipe 29, attestation 10, and the six bridges — SemVer 18, C2PA 16, SWHID 31, SPDX 17, PROV 11, CycloneDX 17 — closing with 68 of 229 run under a `core`-and-no-bridge claim.
- **The schema is now measured, not just published.** `tests/test_schema_vectors.py` applies it to all 69 accept vectors and all seven examples (`CON-30`), and `SCHEMA_ENFORCED` declares the 68 record rules it decides completely: of the 85 record rules a reject vector cites, 68 are complete, four halfway (`ID-4`, `REC-6`, `REC-19`, `SWH-2`) and thirteen not at all. `CON-5`/`CON-6` constrain records but sit in §7.3, outside `spec_rule_ids`' record families.
- Four schema mutations were applied by hand and each failed the tests: dropping `tool` from a `build` recipe (`REC-3`), removing `created`'s offset pattern (`CORE-5`), unconstraining `recipe.inputs[].ref` (`REC-15`), and deleting the `SEM-2` block; the file was restored and the unmutated run passed.
- All seven records under `examples/*/*.variorum.json` validate (the `software-tools-inventory` record still emits its known `REC-5` warning about a missing tool version, which is a SHOULD by ADR-0005).
- The suite's sizes are still derived: `spec/vectors/README.md`'s `Vectors` column, the group total `README.md` states, and the six bridge groups' "one unclaimed control" are recomputed by `VectorCountClaimTests`.
- `tests/test_docs.py` also still holds the three older checks: every relative link resolves, the README quick example is a shipped record member for member, and §5.2's state table equals `variorum.STATES`.
- The CycloneDX bridge stands as verified two sessions ago: `CyclonedxBridgeTests` recomputes the fixture's `SHA-256`/`SHA-1` from the bytes, `CheckCyclonedxTests` exercises every exit path, and §90.7's 1.6/1.7 inventory (91 definitions → 108, 17 added, none removed, 25 new properties, two extended enumerations, 16 newly deprecated nodes) came from walking both published schemas rather than from release notes.

## What does not exist yet

- [ ] Published site (no domain assigned)
- [ ] Registration in `u-onoma` and `_index`
- [ ] Owner review of the draft and decision to transfer to `cazucito`

## Next

See [HANDOFF.md](HANDOFF.md). Every bridge the repository had planned is now written — SemVer, C2PA, SWHID, SPDX, PROV and CycloneDX — and the normative questions the Phase 3 case studies produced are closed (ADR-0015, ADR-0016, ADR-0017). What remains in Phase 3 is the public site, which cannot start without a domain from the owner, and the announcement after the owner's review. One documented deferral remains — `extensions["variorum:semver"].tag` holds one tag per record. The published schema is now held to `CON-30` by tests and a CI job, and `format` asserts nothing anywhere in it: a future rule that wants a machine-readable rendering must carry a pattern.
