# HANDOFF

## Last session — 2026-12-03 (second run: the coverage line adds up, and `ID-6` leaves the exemption list)

**Did:** closed the defect the previous session's own work had created — `ID-6`'s exemption outlived the vector [ADR-0025](../docs/adr/ADR-0025-a-schema-assertion-needs-a-rule-behind-it.md) gave it — and made the coverage line a partition that cannot hide the class again.

- **The defect, measured before anything was edited.** `python3 tools/variorum.py conform --coverage` printed `110/152 rules referenced, 43 exempt, 0 uncovered`. Every individual count was right and the sentence was impossible: 110 + 43 + 0 = 153 for 152 defined rules. `coverage_report` computed the three as independent answers — `len(defined & referenced)`, `len(set(exemptions) & defined)`, `defined - referenced - exemptions` — so a rule cited by a vector *and* listed as exempt was counted in both, and `uncovered`, being a subtraction, could not notice. `ID-6` was that rule. Its reason ("an obligation on consumers, which no record can demonstrate") was true until `identity/artifact-name-is-informational` — the accept vector ADR-0025 added, the first vector `ID-6` ever had — began citing it in `rules`; from that commit the exemption claimed that no record decides a rule a record decides.
- **The fix, in the tool.** `listed = set(exemptions) & defined`; `exempted = listed - referenced`; `contradicted = sorted(listed & referenced)`; `uncovered = defined - referenced - listed`. The three printed counts are now a partition, so `covered + exempt + uncovered == len(defined)` by construction rather than by coincidence, and a listed-and-cited rule is a `CON-25` issue that names it — `CON-25` is exactly the rule whose reason clause a vector falsifies. No rule identifier was added; `CON` rules were already outside the coverage contract's 152, so the denominator does not move. `TOOL_VERSION` 0.16.1.
- **The spec prose moved with the tool, without a new rule.** §7.5's `--coverage` paragraph names the second failure mode and cites ADR-0026; §7.6 states that the counts partition the denominator and that a rule a vector cites is referenced whether the vector accepts or rejects the record — the `ID-6` vector is an accept, and an accept pins the freedom the rule grants. `spec/vectors/README.md`'s "Adding a vector" step 4 states the retirement duty where a contributor meets it.
- **[ADR-0026](../docs/adr/ADR-0026-an-exemption-a-vector-decides-is-stale.md):** four options — allow the overlap and print both counts (refused: the reason stays false and the line cannot reconcile); delete the vector and keep the exemption (refused: the vector is the record that proves the schema must accept a non-text `artifact.name`, so removing it would re-open the 1,535-mutation defect); make the counts a partition and fail under `CON-25` (chosen); require the file to be edited by hand with no check (refused: that is the state that produced the defect).
- **The tests, and both were proved to bite.** `CoverageTests.test_the_coverage_line_accounts_for_every_rule` parses the printed line, checks its denominator against `spec_rule_ids` and asserts the three counts sum to it. `test_an_exemption_a_vector_decides_fails_under_con_25` adds a cited rule to a copy of the shipped exemptions and asserts exactly one `CON-25` issue naming it and an exempt count equal to the number of listed rules no vector cites. With the real stale `ID-6` entry restored, the suite failed naming `ID-6` under `CON-25`; with the summary line reverted to `len(listed)`, the arithmetic test failed `153 != 152`. Both files were restored from the scratch directory afterwards and `git diff` held only the intended edits.
- **Counts:** exemptions 43 → 42; everything else unchanged — 267 vectors in fourteen groups, 152 defined rules, 0 uncovered, `SCHEMA_ENFORCED` 68; tests 300 → 302; tool 0.16.0 → 0.16.1. **No normative rule, vector, schema or example changed**; the two spec edits are descriptive sentences about what the runner prints and what its counts mean.
- **Docs:** CHANGELOG (`Fixed`), ADR-0025's "43 exempt" annotated where it now reads as a present-tense claim, STATE, SESSION and MEMORY.

**Verified:** 302 tests OK with `jsonschema` 4.26 (no skips; a throwaway venv in the scratch directory, since no interpreter on the host has the package) and OK without it (7 skipped, 295 run); `conform --coverage --verbose` 267/267 PASS, 110/152 rules referenced, 42 exempt, 0 uncovered; all seven examples validate; `variorum 0.16.1 (spec 0.1)`.

**Left open:**
- Owner review of the whole draft and the transfer to `cazucito`. Unchanged, still the only blocker on a public announcement.
- **Phase 3's case studies and normative questions are complete; the site is what remains**, and it cannot start without a domain. Owner decision.
- **Four questions for 0.2, recorded in ADR-0025 and not decided here:** whether `ID-6` (`artifact.name`), `SCH-3` (`scheme.version`), `ID-10` (`producer`) and `REC-7` (`tool.name`/`model`) should each state "string" — the schema is presence-only for three of them so 0.1 keeps accepting what it accepted, while the tool reads `name` and `model` as text because a number identifies nothing; and whether `REC-7`'s `model` should be typed in the schema, which today requires it but leaves it untyped. A fifth, smaller one: a JSON number with a zero fractional part (`"sequence": 1.0`) is an integer to JSON Schema draft 2020-12 and a float to the tool, so the schema accepts what `SCH-8` rejects; the difference is documented, not expressed.
- One documented deferral left: `extensions["variorum:semver"].tag` holds one tag per record.
- **An exemption audit, rule by rule, has not been done.** This session measured one property of the list — no entry is cited by a vector — and the remaining 42 all pass it. Whether any of them could now be decided by a machine (a consumer command, a graph vector, a fixture) is a separate question per rule, and answering it with a script rather than a judgement would be its own session.
- `ATT-8`/`ATT-9` remain exempt from the suite by design: a vector describes one record and carries no key. `variorum verify` is where the comparison is performed, and the exemption says so.
- `CON-5`/`CON-6` live in §7.3 and stay outside the coverage contract's 152; counting them would be an ADR and a re-derivation of every coverage number.
- Domain for the public site, `u-onoma`/`_index` registration: owner decisions, nothing in the repository invents a URL.

## Previous session — 2026-12-03 (the vocabulary triangle closed for every closed vocabulary, and the tree committed)

**Did:** finished the work the previous run left green but undocumented — nine tests comparing every closed vocabulary in the specification with the reference tool, one test resolving each bridge's internal `§90.N` references, and two tests measuring `CON-11` and `CON-12` over every record the repository ships — then wrote the documents and committed.

- **Verified before anything else.** 300 unit tests OK with `jsonschema` 4.26 (no skips, in the Hermes venv) and OK without it (7 schema tests skip, 293 run, system Python 3.13); `conform --coverage --verbose` 267/267 PASS, 110/152 rules referenced, 43 exempt, 0 uncovered; seven examples validate (the `software-tools-inventory` record with its known `REC-5` warning); `variorum 0.16.0 (spec 0.1)`.
- **The three new classes were proved to bite.** Renaming §3.2's `render` relation to `renderx` failed `VocabularyTableTests.test_lineage_relations`; renaming `## 90.7` in `cyclonedx.md` failed `BridgeSectionReferenceTests` naming `90.7`. Both files were restored from a scratch copy and `git diff` was empty afterwards. A first attempt mutated `c2pa.md`, which carries no internal `§90.N` reference — a document with nothing to resolve passes by design, and the aggregate `checked > 0` guard is what keeps the scan from being vacuous.
- **What the tests establish.** Nine vocabularies — §2.2 scheme registry (`RESERVED_SCHEMES`), §3.2 relations (`RELATIONS`), §4.1 recipe kinds (`RECIPE_KINDS`), §4.3 determinism grades (`DETERMINISM_GRADES`), §5.2 states (`STATES`), §5.4 transition matrix (`LEGAL_TRANSITIONS`), §6.2 algorithms (`ALGORITHMS`), `ID-11` producer kinds (`ACTOR_KINDS`), §7.3 conformance levels (`CONFORMANCE_CLASSES`, in the profile's order) — are parsed from the spec and compared with the tool's constants; all nine agreed on the first run. `BridgeSectionReferenceTests` checks only `§90.N` because foreign citations are not this repository's numbering. `ReferenceImplementationTests` collects every rule `validate_record` cites over every record vector (with its fixture) and every example and asserts each is a rule paragraph in `spec/` or `spec/90-extensions/` (the `CON` rules included), and deep-copies each record before validating to assert `CON-12`.
- **Docs:** CHANGELOG (three `Added`), STATE (test bullet, verification bullet, counts 289 → 300 and 282 → 293), SESSION, MEMORY. No spec rule, schema property, tool version, vector, example or ADR changed in this session: the commit is the previous run's test files plus these documents.
- **Committed and pushed.** The tree held only `tests/test_docs.py` and `tests/test_vectors.py` before the documents; both commits are ordinary `test(...)` history and `main` equals the remote after the push.

**Verified:** 300 tests OK with `jsonschema` 4.26 (no skips) and OK without it (7 skipped, 293 run); `conform --coverage --verbose` 267/267 PASS, 110/152 referenced, 43 exempt, 0 uncovered; seven examples validate.

**Left open:**
- Owner review of the whole draft and the transfer to `cazucito`. Unchanged, still the only blocker on a public announcement.
- **Phase 3's case studies and normative questions are complete; the site is what remains**, and it cannot start without a domain. Owner decision.
- **Four questions for 0.2, recorded in ADR-0025 and not decided here:** whether `ID-6` (`artifact.name`), `SCH-3` (`scheme.version`), `ID-10` (`producer`) and `REC-7` (`tool.name`/`model`) should each state "string" — the schema is presence-only for three of them so 0.1 keeps accepting what it accepted, while the tool reads `name` and `model` as text because a number identifies nothing; and whether `REC-7`'s `model` should be typed in the schema, which today requires it but leaves it untyped. A fifth, smaller one: a JSON number with a zero fractional part (`"sequence": 1.0`) is an integer to JSON Schema draft 2020-12 and a float to the tool, so the schema accepts what `SCH-8` rejects; the difference is documented, not expressed.
- One documented deferral left: `extensions["variorum:semver"].tag` holds one tag per record.
- `ATT-8`/`ATT-9` remain exempt from the suite by design: a vector describes one record and carries no key. `variorum verify` is where the comparison is performed, and the exemption says so.
- `CON-5`/`CON-6` live in §7.3 and stay outside the coverage contract's 152; counting them would be an ADR and a re-derivation of every coverage number.
- Domain for the public site, `u-onoma`/`_index` registration: owner decisions, nothing in the repository invents a URL.

## Last session — 2026-12-02 (second run: the uncommitted schema work verified and committed)

**Did:** performed the commit and push the previous run documented but did not make, after re-verifying the tree and re-measuring the two sweeps its ADR cites — and corrected the one sentence the re-measurement found imprecise.

- **Re-verified before committing.** Nothing in the tree needed repair: 289 unit tests OK with `jsonschema` 4.26 (no skips) and OK without it (7 skipped, 282 run); `conform --coverage --verbose` 267/267 PASS, 110/152 rules referenced, 43 exempt, 0 uncovered, profile 199 + 14 + 43 + 11 = 267 with 86 run and 181 skipped under `core`-and-no-bridge; all seven examples validate; `variorum 0.16.0 (spec 0.1)`.
- **The `HEAD` sweep re-measured from an exported tree, not inherited.** `git archive HEAD` into the scratch directory, the ADR's mutation script re-run with `jsonschema` 4.26: **14,885 mutations over 69 bases, 1,535 records the tool accepted and the schema rejected** — exactly the ADR's numbers.
- **The "twelve accept vectors" sentence was imprecise, and is corrected.** The `HEAD` schema accepts all 69 accept vectors its own suite ships (0 rejected); the twelve rejected outright are the twelve *new* accepts added here, each pinning a freedom it had taken away. Verified by running the `HEAD` schema against the working tree's 81 accept vectors: exactly those twelve fail, and no other. ADR-0025, CHANGELOG (`Added` and `Fixed`), STATE, MEMORY, HANDOFF and SESSION now say so.
- **The mutation test was proved to bite again.** `artifact.name`'s `{"type": "string", "minLength": 1}` put back with the working tree's schema backed up first: both `SchemaMutationTests` failed, naming `identity/artifact-name-is-informational: 7 is not of type 'string'`; the file was restored and `cmp` reported it byte for byte.
- **A commit that had not happened is no longer claimed.** The previous run's HANDOFF and SESSION entries ended "commit and push"; `git log` showed no such commit. Both sentences now say the run ended before `git add` and name this session as the one that performed it.
- **Committed and pushed.** No schema, tool, vector or test was authored in this session: the commit is the previous run's tree plus these corrections.

**Verified:** 289 tests OK with `jsonschema` 4.26 (no skips) and OK without it (7 skipped, 282 run); `conform --coverage` 267/267 PASS, 110/152 rules referenced, 43 exempt, 0 uncovered; seven examples validate; the re-measured sweep reports 14,885 mutations / 1,535 findings at `HEAD` and 17,459 mutations / 0 findings in the working tree.

**Left open:**
- Owner review of the whole draft and the transfer to `cazucito`. Unchanged, still the only blocker on a public announcement.
- **Phase 3's case studies and normative questions are complete; the site is what remains**, and it cannot start without a domain. Owner decision.
- **Four questions for 0.2, recorded in ADR-0025 and not decided here:** whether `ID-6` (`artifact.name`), `SCH-3` (`scheme.version`), `ID-10` (`producer`) and `REC-7` (`tool.name`/`model`) should each state "string" — the schema is presence-only for three of them so 0.1 keeps accepting what it accepted, while the tool reads `name` and `model` as text because a number identifies nothing; and whether `REC-7`'s `model` should be typed in the schema, which today requires it but leaves it untyped. A fifth, smaller one: a JSON number with a zero fractional part (`"sequence": 1.0`) is an integer to JSON Schema draft 2020-12 and a float to the tool, so the schema accepts what `SCH-8` rejects; the difference is documented, not expressed.
- One documented deferral left: `extensions["variorum:semver"].tag` holds one tag per record.
- `ATT-8`/`ATT-9` remain exempt from the suite by design: a vector describes one record and carries no key. `variorum verify` is where the comparison is performed, and the exemption says so.
- `CON-5`/`CON-6` live in §7.3 and stay outside the coverage contract's 152; counting them would be an ADR and a re-derivation of every coverage number.
- Domain for the public site, `u-onoma`/`_index` registration: owner decisions, nothing in the repository invents a URL.

## Previous session — 2026-12-02 (the schema's assertions measured against every mutation of every accept vector)

**Did:** finished the work the previous run left uncommitted — the schema and the tool made to agree wherever a rule says something and to say nothing wherever no rule does — and made the measurement permanent. The tree held the schema, the tool, twenty-two vectors and eleven tests; it had no ADR, no changelog, no session documents and no commit.

- **What the previous run had measured, now verified from scratch.** At `HEAD` the two renderings disagreed in the direction `CON-30` forbids: with every member of every accept vector overwritten by a value of each JSON type, 1,535 mutated records were accepted by the tool and rejected by the schema, and the `HEAD` schema rejected outright the twelve new accept vectors — each one pinning a freedom it had taken away. Over eight hand-built bases (both C2PA locations, a hybrid pipeline, every recipe kind) the count was 443 over 3,295 mutations. After the corrections: **0** in both sweeps, and **17,459 mutations over 81 accept bases** run green.
- **The principle, written down in [ADR-0025](../docs/adr/ADR-0025-a-schema-assertion-needs-a-rule-behind-it.md):** an assertion in the published schema must be a rendering of a rule. Assertions no rule backs were deleted — `artifact.name`'s type, `producer.software`'s object, `tool.version`/`model`/`snapshot`, `seed`, `parameters`, `environment`, `steps`, `note`, `reason`, `supersededBy` outside supersession, `extensions`' key pattern, `recipe.tool` outside the two kinds that have a rule — and each property keeps a `description` saying why it asserts nothing. Where a rule *does* state a shape, the tool was the rendering that moved: `REC-4` (`source.ref`, `source.digest`), `REC-7` (`name`, `model` as text), `REC-9` (`prompt` wherever it appears), `REC-14` (`ref`, `role` as non-empty strings), `STA-10` (a transition naming a value outside §5.2), plus the last three `null` members of ADR-0024's family (`SEM-5`, `SPDX-4`, `CYC-5`) and `SCH-3`'s other branch (`version: null` is present under a named scheme).
- **The permanent test, and the proof it bites.** `tests/test_schema_vectors.py::SchemaMutationTests` (two tests) uses every accept vector as a base and asserts that a record the tool accepts is accepted by the schema; 0.8 s, skipped without `jsonschema`. Putting `artifact.name`'s type back by hand failed both tests by name; the schema was restored byte for byte.
- **The count test was red first, by design.** Twelve groups grew; `VectorCountClaimTests` named every row, and the table plus `README.md`'s total were recomputed from the files — the lesson the previous session wrote into MEMORY, working as intended.
- **Coverage moved by one, and it is a gain:** 109/152 → 110/152, because `identity/artifact-name-is-informational` is the first vector `ID-6` has ever had. `SCHEMA_ENFORCED` stays at 68: no rule was added or removed, so ADR-0021's arithmetic is untouched.
- CHANGELOG (`Added`, `Changed`, `Fixed`), STATE, SESSION and MEMORY updated. **The run ended before `git add`:** the next session re-measured both sweeps, corrected this entry's "twelve accept vectors" to say they are the twelve *added* accepts, and performed the commit and push.

**Verified:** 289 unit tests OK with `jsonschema` 4.26 (no skips) and OK without it (7 skipped, 282 run); `conform --coverage --verbose` 267/267 PASS, 110/152 rules referenced, 43 exempt, 0 uncovered, profile 199 + 14 + 43 + 11 = 267 with 86 run and 181 skipped under `core`-and-no-bridge; all seven examples validate; the two sweeps report 0 records the tool accepts and the schema rejects.

**Left open:**
- Owner review of the whole draft and the transfer to `cazucito`. Unchanged, still the only blocker on a public announcement.
- **Phase 3's case studies and normative questions are complete; the site is what remains**, and it cannot start without a domain. Owner decision.
- **Four questions for 0.2, recorded in ADR-0025 and not decided here:** whether `ID-6` (`artifact.name`), `SCH-3` (`scheme.version`), `ID-10` (`producer`) and `REC-7` (`tool.name`/`model`) should each state "string" — the schema is presence-only for three of them so 0.1 keeps accepting what it accepted, while the tool reads `name` and `model` as text because a number identifies nothing; and whether `REC-7`'s `model` should be typed in the schema, which today requires it but leaves it untyped. A fifth, smaller one: a JSON number with a zero fractional part (`"sequence": 1.0`) is an integer to JSON Schema draft 2020-12 and a float to the tool, so the schema accepts what `SCH-8` rejects; the difference is documented, not expressed.
- One documented deferral left: `extensions["variorum:semver"].tag` holds one tag per record.
- `ATT-8`/`ATT-9` remain exempt from the suite by design: a vector describes one record and carries no key. `variorum verify` is where the comparison is performed, and the exemption says so.
- `CON-5`/`CON-6` live in §7.3 and stay outside the coverage contract's 152; counting them would be an ADR and a re-derivation of every coverage number.
- Domain for the public site, `u-onoma`/`_index` registration: owner decisions, nothing in the repository invents a URL.

## Previous session — 2026-12-01 (second run: the `null` audit closed, and the red that was a count)

**Did:** closed the audit the previous run measured and the previous handoff left red and uncommitted — every "when present" rule in the reference tool read an explicit `null` as silence — after finding that the seven failures were not seven defects but one count test with seven subtests.

- **The seven failures were the count table.** The handoff guessed `tests/test_schema_vectors.py`; measured, all seven were `subTest` failures of `VectorCountClaimTests.test_every_layout_row_states_the_files_size` — one per group that grew (`core` 9→10, `identity` 13→17, `scheme` 12→15, `lineage` 11→12, `recipe` 28→32, `state` 23→24, `conformance` 7→8). The schema module passed without a change. The table and `README.md`'s total were recomputed from the files: 245 in fourteen groups.
- **The audit itself, shipped.** `validate_identity`, `validate_scheme`, `validate_lineage`, `validate_recipe` (and its body), `validate_state`, `validate_attestation`, `validate_extensions` and `validate_declaration` test key membership before reading. `SCH-3` tests `"version" in scheme`, because it requires the member's *absence*. `CON-6` no longer reports a present-but-malformed member a second time (the member's own rule names it), and `CORE-7`'s warning follows the same test. `in_vocabulary` guards every closed-vocabulary membership test. `TOOL_VERSION` 0.15.0.
- **The decision was undocumented, and is now [ADR-0024](../docs/adr/ADR-0024-a-member-written-as-null-is-present.md):** presence is the key, not the value; four options recorded; no rule id added, because the reading is common to rules that already exist and a new `CORE-` rule would have moved the coverage contract's denominator. `spec/00-overview.md` §4 defines **Present**, so a reader implementing from the specification alone meets the same answer the tool now gives.
- **Two claims were measured instead of inherited.** Every one of the fifteen new reject vectors is rejected by `jsonschema` 4.26 as well as by the tool — `{"type": "object"}`, `{"type": "integer"}` and `SCH-3`'s `not: {required: […]}` never admitted `null` — so the schema was right and the tool was the only rendering that disagreed. And the traceback count: sixteen malformed shapes (an array and an object in each vocabulary position) run against `git show HEAD:tools/variorum.py` and the working tree — 13 ended in `TypeError: unhashable type` before, 0 after.
- **Docs:** CHANGELOG (three `Added`, two `Changed`), `spec/vectors/README.md`, `README.md`, STATE, SESSION.

**Verified:** 276 unit tests OK with `jsonschema` 4.26 (no skips) and OK without it (5 skipped, 271 run); `conform --coverage --verbose` 245/245 PASS, 109/152 rules referenced, 43 exempt, 0 uncovered, profile 188 + 13 + 33 + 11 = 245 with 78 run and 167 skipped under `core`-and-no-bridge; all seven examples validate; the fifteen new vectors each draw exactly the one rule they expect, from both implementations.

**Left open:**
- Owner review of the whole draft and the transfer to `cazucito`. Unchanged, still the only blocker on a public announcement.
- **Phase 3's case studies and normative questions are complete; the site is what remains**, and it cannot start without a domain. Owner decision.
- One documented deferral left: `extensions["variorum:semver"].tag` holds one tag per record.
- `ATT-8`/`ATT-9` remain exempt from the suite by design: a vector describes one record and carries no key. `variorum verify` is where the comparison is performed, and the exemption says so.
- `CON-5`/`CON-6` live in §7.3 and stay outside the coverage contract's 152; counting them would be an ADR and a re-derivation of every coverage number.
- Domain for the public site, `u-onoma`/`_index` registration: owner decisions, nothing in the repository invents a URL.

## Previous session — 2026-12-01 (attestation performed, not only specified)

**Did:** committed the work the previous run left uncommitted — §6.4 implemented as three commands — after re-verifying it end to end, cleaning a scratch directory that held private keys, and writing the documents the previous run ran out of time for.

- **What the previous run found, now shipped.** `keygen`, `sign` and `verify`; the JWK loader (RFC 8037); the JCS serialiser (RFC 8785); Ed25519 (RFC 8032 §5.1) written out in the tool because `tools/` takes no dependencies ([ADR-0022](../docs/adr/ADR-0022-attestation-is-performed-in-the-standard-library.md), [ADR-0023](../docs/adr/ADR-0023-the-canonicaliser-is-jcs-not-json-dumps.md)); `tests/test_attestation.py` (56 tests pinned to the RFCs' own vectors); §6.7; one vector (`attestation/claim-must-not-be-null`); and the `ATT-8`/`ATT-9` exemption reasons that now name the command.
- **The defect that started it.** `verify` could not exit `0` for any input: it reported `ATT-0` — a rule the specification never defined — and reported `ATT-1` for a record with no `attestation`, which `ATT-1` does not forbid ("when present").
- **Three defects found by exercising the CLI, not by reading it.** An explicit `null` under `attestation` was read as absence (`record.get()`; the `dict.get()` lesson from 2026-11-27) and is now a reject for `ATT-1`; an unreadable key returned `1` where the ADR's three-answer contract says `2`; and a record declaring the `attestation` class could never be signed, because `CON-6` required the member the command was about to write — `sign` now validates a copy carrying a placeholder entry, which `ATT-6` excludes from the signed bytes anyway.
- **A fourth defect found while wiring the command:** `file_digest` opened a path without checking it, so `validate --artifact /nope` ended in a traceback where `load_record` already produced a sentence. It now raises the same `<path>: not a file`.
- **A private-key scratch directory was sitting untracked in the tree.** `.attest-check.gskFLG/` held eight files from a manual exercise, including two private JWKs. It was removed before the commit, and `.attest-check.*` is now ignored so a future run cannot commit key material by accident. Manual exercises belong in the scratch directory, not in the checkout.
- **Counts are deltas or derived, not remembered.** Suite 229 → 230; tests 217 → 276 (56 new in `test_attestation.py`, three in `test_validate.py`); coverage unchanged at 109/152 referenced, 43 exempt, 0 uncovered, because `ATT-1` was already cited; tool 0.14.0.

**Verified:** 276 unit tests OK with `jsonschema` 4.26 (no skips) and OK without it (5 skipped, 271 run); `conform --coverage --verbose` 230/230 PASS with the profile reconciling (178 + 12 + 29 + 11 = 230; 68 run + 162 skipped under `core`-and-no-bridge); all seven examples validate; the real flow by CLI — declare class → sign → second signer → `validate` OK → `verify` 0 with two keys, 1 with one, 2 with none and 2 unsigned, 1 after a one-byte change; `keygen` writes `0600`/`0644`, refuses overwrite and leaves no private key when `--public-out` is taken.

**Left open:**
- Owner review of the whole draft and the transfer to `cazucito`. Unchanged, still the only blocker on a public announcement.
- **The null audit the `ATT-1` fix exposed, measured today:** `lineage`, `recipe`, `state`, `producer` and `extensions` all accept an explicit `null` with no error and no warning, while `LIN-1`, `REC-1`, `STA-1`, `ID-10` and `CORE-9` say "when present, MUST be an object". It is the same defect class as `ATT-1`, but it touches five sections, their vectors, the schema's conditionals and every count — its own session, not an addition to this one.
- **`ATT-8`/`ATT-9` remain exempt from the suite** by design: a vector describes one record and carries no key. `variorum verify` is where the comparison is performed, and the exemption says so. A vector kind that carries a test key and a verdict would be a suite revision (`CON-19`…`CON-23`), not a cleanup.
- **Phase 3's case studies and normative questions are complete; the site is what remains**, and it cannot start without a domain. Owner decision.
- One documented deferral left: `extensions["variorum:semver"].tag` holds one tag per record.
- Domain for the public site, `u-onoma`/`_index` registration: owner decisions, nothing in the repository invents a URL.

## Previous session — 2026-11-30 (the schema, measured against the suite)

**Did:** committed the work the previous run left uncommitted — the published JSON Schema had never been run against a record — after correcting two numbers in the ADR that the previous run had written from memory, and closing the README bullet the CHANGELOG already claimed.

- **What the previous run found, now shipped.** `CON-30` in §7.4 (the schema MUST accept every conformant record), ADR-0021, `tests/test_schema_vectors.py` (five tests, `SCHEMA_ENFORCED`), `SchemaPatternTests` (three tests), the `schema` CI job, and the schema assertions the measurement demanded: the timestamp pattern at all three timestamp members (`CORE-5`, `CORE-6`, `STA-5` — `format` is an annotation in 2020-12), `tool` required for a `build` recipe (`REC-3`), a visible character in `promptField` (`REC-24`), the tool's two `REC-15` patterns on `recipe.inputs[].ref`, `none` excluded from the versioned scheme branch (`SCH-3`), and `if`/`then` blocks for `CON-6`, `SEM-2` and `SEM-4`. `REC-4` was sharpened: `ref` is the URI and `commit` its sibling; the `prov` vector that had invented a third shape was corrected.
- **Two numbers in ADR-0021 were wrong, and were measured rather than kept.** The ADR said "four of the 152 record rules are decided halfway … and thirteen are not decided at all" — the two sets are right, the denominator is not: the coverage contract's 152 includes rules no reject vector cites. Measured over the 226 record vectors: 85 record rules are cited by a reject vector, of which 68 are complete, four halfway (`ID-4`, `REC-6`, `REC-19`, `SWH-2`) and thirteen not at all. `CON-5` and `CON-6` constrain records but live in §7.3, outside `spec_rule_ids`' record families, so the schema asserts them and they stay outside the 152; the ADR now says so.
- **`SCHEMA_ENFORCED` stayed at 68 deliberately.** Adding `CON-5`/`CON-6` was tried, failed `test_every_declared_rule_exists_in_the_spec` (they are not record-family rules), and was reverted: widening `spec_rule_ids` to include §7.3 would change the coverage contract and every count in the repository, which is a normative change, not a cleanup.
- **The README bullet the CHANGELOG claimed** ("the Conformance list says the schema is part of the contract and is tested against the same suite in CI") now exists; the claim was true of the CHANGELOG and false of the README until this session.
- **Four schema mutations were applied by hand and each failed the tests:** `tool` dropped from a `build` recipe, `created`'s offset pattern removed, `recipe.inputs[].ref` unconstrained, and the `SEM-2` block deleted. The file was restored byte for byte and the unmutated run passed.

**Verified:** 217 unit tests OK with `jsonschema` (no skips) and OK without it (5 skipped, 212 run); `conform --coverage` 229/229 PASS (109/152 referenced, 43 exempt, 0 uncovered); all seven examples validate; the four schema mutations each failed and the restored schema passed.

**Left open:**
- Owner review of the whole draft and the transfer to `cazucito`. Unchanged, still the only blocker on a public announcement.
- **Phase 3's case studies and normative questions are complete; the site is what remains**, and it cannot start without a domain. Owner decision.
- **Every bridge this repository planned is written.** The only documented deferral left is `extensions["variorum:semver"].tag`, which holds one tag per record; adding an array later is a compatible bridge revision but needs an ADR.
- **`CON-5`/`CON-6` live in §7.3 but constrain records.** They are outside the coverage contract's 152 because `spec_rule_ids` scans the record families only. If a future session wants them counted, that is an ADR and a re-derivation of every coverage number — not a quiet edit.
- Domain for the public site, `u-onoma`/`_index` registration: owner decisions, nothing in the repository invents a URL.

## Previous session — 2026-11-29 (third run: the counts the documents state about the suite)

**Did:** measured every sentence in this repository that describes how many vectors a group holds, found eleven written from memory, and moved the absolute size into one table a test recomputes.

- **The defect.** Six changelog entries and five ADR consequences described a bridge group's vectors. `spec/vectors/c2pa.json` was recorded as 19 in the changelog entry and in ADR-0011, at a commit that created the file with 17 — and that file has one commit, so 19 was never true. Five changelog entries and five ADR bullets said every vector of a bridge group carried `"bridge": "<key>"`, while each of the six groups carries one unclaimed control: "18, each marked, plus one accept without the claim" is arithmetically impossible, so the sentence contradicted itself and nothing read either number.
- **Measured, not remembered.** `git show <creating commit>:spec/vectors/<group>.json` for the six bridge groups: c2pa 17 (16 marked + 1 control), semver 18 at introduction (17 + 1; a second commit added the nineteenth), spdx 18 (17 + 1), swhid 32 (31 + 1), prov 12 (11 + 1), cyclonedx 18 (17 + 1). `ast` over `tests/test_validate.py` for the class counts: `CheckCyclonedxTests` has 23 methods, and the class in commit `366a1ed` already had 23 — the changelog's "22" was wrong at birth.
- **The rule, now written where a contributor will read it** (`spec/vectors/README.md`): prose may state how many vectors a decision *added*, because a delta never goes stale; a group's present size is written in the Layout table's new `Vectors` column, which `tests/test_docs.py::VectorCountClaimTests` recomputes from the files and reconciles with the total `README.md` states. "Adding a vector" gained the step that keeps the column and the total in step.
- **Eleven sentences rewritten** to "adds N vectors, M of them carrying `"bridge": "…"` (`CON-28`) and the last the unclaimed control", each naming what the file proves. Semver's says 18 when the bridge landed and 19 today, attributing the nineteenth to the `SEM-1` vector recorded under Fixed. ADR-0011's 19 is gone; ADR-0013's contradictory "each marked … plus an accept with no `element`" became "among them the document-only claim".
- **`VectorCountClaimTests`, four tests:** the table lists every group file and no file it lacks; every row equals its file's count; the table adds up to `README.md`'s 229 in fourteen groups; every bridge group carries exactly one unclaimed accept control. The first three were mutated by hand — a wrong row, a wrong total, a dropped row — and each failed with the number named.
- **No vector, rule, schema or tool changed.** The suite is still 229 in fourteen groups; coverage 109/152; tool 0.13.0.

**Verified:** 209 unit tests OK (was 205); `conform --coverage` 229/229 PASS (109/152 referenced, 43 exempt, 0 uncovered); the seven examples validate; `check-cyclonedx` unchanged.

**Left open:**
- Owner review of the whole draft and the transfer to `cazucito`. Unchanged, still the only blocker on a public announcement.
- **Phase 3's case studies and normative questions are complete; the site is what remains**, and it cannot start without a domain. Owner decision.
- **Every bridge this repository planned is written.** The only documented deferral left is `extensions["variorum:semver"].tag`, which holds one tag per record; adding an array later is a compatible bridge revision but needs an ADR.
- Domain for the public site, `u-onoma`/`_index` registration: owner decisions, nothing in the repository invents a URL.

## Previous session — 2026-11-29 (second run: the bridge committed, and the edition list measured)

**Did:** committed and pushed the CycloneDX bridge the previous run left green but uncommitted, after re-verifying it, and replaced §90.7's enumeration of the 1.6/1.7 differences with the inventory a mechanical walk of both schemas produced.

- **Verified before touching anything:** 205 tests, 229/229 vectors, the seven examples, `check-cyclonedx` → `0`, and the fixture against the published 1.7 schema (0 errors, in a throwaway venv). Nothing in the tree needed repair; the previous run's numbers held.
- **The list was incomplete for the second time.** §90.7 had already been widened once; that correction had added the members under discussion rather than the contents of the documents. Walking every `definitions` entry, every nested `properties` and every `enum` in both published schemas measured 91 definitions in 1.6 and 108 in 1.7, none removed, no property removed or retyped; 17 new definitions (a patent structure, the IKEv2 transform model, `citation`, `tlpClassification`, a shared `licensing` block, `relatedCryptographicAsset(s)`); 25 new properties (nine on existing definitions plus the root `citations`, sixteen inside the cryptography block); two extended enumerations (`hash-alg`, `externalReference.type`); 16 newly deprecated nodes; and 46 changed property objects that are otherwise descriptions, a title and one `meta:enum`.
- **§90.7 now states that inventory:** a lead paragraph with the method and the counts, four grouped bullets, and a closing paragraph naming the members this bridge reads. The opening of `cyclonedx.md` and the `specVersion` bullet of ADR-0020 were scoped to the members read and point at §90.7 instead of carrying partial lists of their own.
- **No rule moved.** `CYC-2` still names the two editions; no schema, vector, rule or test changed. CHANGELOG `Fixed` and MEMORY record the defect and the method.

**Verified:** 205 unit tests OK; `conform --coverage` 229/229 PASS (109/152 referenced, 43 exempt, 0 uncovered); seven examples validate; `check-cyclonedx` → `0` with the artifact recomputed. The bridge and this correction are `366a1ed`; HEAD equals the remote after the push.

**Left open:**
- Owner review of the whole draft and the transfer to `cazucito`. Unchanged, still the only blocker on a public announcement.
- **Phase 3's case studies and normative questions are complete; the site is what remains**, and it cannot start without a domain. Owner decision.
- **Every bridge this repository planned is written.** The only documented deferral left is `extensions["variorum:semver"].tag`, which holds one tag per record; adding an array later is a compatible bridge revision but needs an ADR.
- Domain for the public site, `u-onoma`/`_index` registration: owner decisions, nothing in the repository invents a URL.

## Previous session — 2026-11-29 (the last planned bridge: CycloneDX)

**Did:** finished the work the previous run left wired but uncommitted — `spec/90-extensions/cyclonedx.md` was written and the tool half-implemented; this session connected it end to end, verified it, and closed the sixth and last planned bridge.

- **What the bridge decides.** A claim is a pointer at *one revision* of a CycloneDX BOM: `extensions["variorum:cyclonedx"]` with `specVersion` (`"1.6"`/`"1.7"`), `serialNumber` (lowercase `urn:uuid:` UUID), `revision` (the document's integer `version`, default `1`) and an optional `component` (a `bom-ref`, not a BOM-Link). Two identity values rather than one because ECMA-424 §5.3 defines BOM identity as `serialNumber` + `version` and §6.4 increments the counter; unlike SPDX, whose reissue takes a new namespace. The member is `revision` because `version` already means the edition in the SPDX claim.
- **The equality, and its limits (§90.3).** A component of type `file` hashes the artifact's bytes, so its `SHA-256` can equal the digest. Any other type has no defined pre-image — §6.6.1.16 says only "the hashes of the component" — so no comparison exists; and the shared `content` pattern admits 32/40/64/96/128 hex digits for every algorithm, so a `SHA-256` entry must be 64 digits to be a value. An uppercase value names the same bytes and still compares (§6.6.1.16.3); an SPDX `checksumValue` must be lowercase, this one need not.
- **The claim carries no hash** (ADR-0020, ADR-0013's argument sharper): the value would often be numerically right, and for a non-`file` component it would be a statement about bytes nobody named. Identity stays the digest (`CYC-7`).
- **`variorum check-cyclonedx <record> <document> [--artifact <file>]`** (tool 0.13.0) performs `CYC-8` and `CYC-9`: validates the record, compares `bomFormat`/`specVersion`/`serialNumber`/effective `version` with the claim, resolves the named `bom-ref` through `metadata.component`, `components` and nested `components`, and compares the file component's `SHA-256` with the digest, recomputing the artifact's when given. Exit `0` agreement, `1` disagreement, `2` no comparison defined — a component the document lacks, or defines twice, is `1`, not `2`. The command never prints `OK` for a comparison it did not make.
- **Vectors:** 18 in `spec/vectors/cyclonedx.json` (17 bridge-marked plus one unclaimed accept); `CYC-8`..`CYC-10` exempted with consumer reasons. Suite 211 → 229 in fourteen groups; coverage 102/142 → 109/152 rules referenced, 40 → 43 exempt, 0 uncovered.
- **Tests:** `CyclonedxBridgeTests` (10) recomputes the fixture's `SHA-256`/`SHA-1` from `hello.txt` and asserts the claim against `hello.cdx.json`; `CheckCyclonedxTests` (23) covers every exit path including a nested component, a duplicate `bom-ref` and a missing `version` defaulting to `1`. `tests/test_schema.py` and `tests/test_vectors.py` know the sixth bridge and the fourteenth group.
- **Fixture:** `hello.cdx.json` was validated against the published CycloneDX 1.7 schema (fetched fresh, checked with `jsonschema` in a throwaway venv, 0 errors). The schema is not vendored; the check is a recorded measurement, not a test of this repository.
- **Docs:** README, `spec/00-overview.md` §8, `spec/90-extensions/README.md` (Planned is now empty), `spec/vectors/README.md`, CONTEXT, PLAN, CHANGELOG, STATE.

**Verified in the working tree:** 205 unit tests OK (was 172); `conform --coverage --verbose` 229/229 PASS (109/152 referenced, 43 exempt, 0 uncovered); seven examples validate; `check-cyclonedx` run by hand on the fixture → `0` with the artefact recomputed from the bytes. **The run ended before `git add`:** the bridge sat uncommitted until the session above, which re-ran every check and committed it. The `HEAD equals the remote` sentence this entry originally carried described a push that had not happened, and was corrected here.

**Left open:**
- Owner review of the whole draft and the transfer to `cazucito`. Unchanged, still the only blocker on a public announcement.
- **Phase 3's case studies and normative questions are complete; the site is what remains**, and it cannot start without a domain. Owner decision.
- **Every bridge this repository planned is written.** The only documented deferral left is `extensions["variorum:semver"].tag`, which holds one tag per record; adding an array later is a compatible bridge revision but needs an ADR.
- Domain for the public site, `u-onoma`/`_index` registration: owner decisions, nothing in the repository invents a URL.

## Previous session — 2026-11-28 (evening: `SPDX-7` performed instead of stated)

**Did:** closed the deferral that was a broken promise rather than a missing feature — the specification told a consumer to compare a record's digest with an SPDX file element's `SHA256`, and the reference tool had no command that took an SPDX document.

- **The defect.** `SPDX-7` is exempted from the vector suite with a reason that is correct about vectors (a vector holds one record) and was read as though it excused the implementation. But the tool is a consumer too and can be handed all three things a comparison needs. So a record could point at a bill of materials whose file element describes *different bytes*, pass `validate` with `OK`, and nobody would notice: both documents are well-formed and the disagreement is exactly the point of the bridge. §90.10 said the bridge "parses no document and performs none itself" — true of record validation, false of the tool, which is the kind of sentence that survives review until someone tries to run the rule.
- **`variorum check-spdx <record> <document> [--artifact <file>]`** (tool 0.12.0). It validates the record first, then compares the document's `documentNamespace` with the claim's `document`, its `SPDXVersion` with the claim's `version`, resolves the element the claim names among `files`/`packages`, and compares the file element's `SHA256` with `artifact.digest`, recomputing the artifact's hash when `--artifact` is given. Exit `0` agreement, `1` disagreement, `2` no comparison defined.
- **`2` is a separate answer.** No `element`, a package element, a file element without `SHA256`, a value that is not 64 hex digits, or a file that is not a JSON object all return `2`; the command never prints `OK` for a comparison it did not make — the accounting `CON-29` demanded of a conformance report, one level down. A package checksum that *equals* the digest is still `2`: §90.3 says the value can coincide and `SPDX-7` says no comparison exists, and calling it agreement would be the copy ADR-0013 refuses.
- **A prose defect in §90.5 fixed.** The paragraph promised a local check "on a package that is a single blob" while `SPDX-7` says no comparison is defined for a package; the two sentences had coexisted since the bridge landed. The prose now says what the rule says, and the command behaves like the rule. §90.10's three "does not" bullets (parse, look up, recompute) are scoped to record validation and name the consumer command as the exception that is not one.
- **ADR-0019** records the four options — `validate --spdx-document` (refused: a record's verdict would depend on which second file a reader passed), leaving the rule unperformed (refused: an exemption about vectors is not permission for the tool to have no implementation), a generic `check` (refused: only SPDX has a foreign document to open), a named consumer command (chosen) — plus why package equality is not evidence and why an uppercase checksum still compares (the command judges values, not documents).
- **`CheckSpdxTests`** (18 tests) in `tests/test_validate.py`: the fixture pair agrees, every disagreement cites its rule (`SPDX-2`, `SPDX-3`, `SPDX-4`, `SPDX-7`, `ID-3`), every "no comparison" shape returns `2`, the artifact is recomputed when given, a JSON array / broken JSON / missing path is refused with a sentence, and the command's streams and exit codes are exercised end to end.
- **Docs:** README and `spec/90-extensions/README.md` point at the command; `spec/vectors/exemptions.json`'s `SPDX-7` reason names it; CHANGELOG records the command, the prose fix and the test class.

**Verified:** 172 unit tests OK (was 154); `conform --coverage` 211/211 PASS, 102/142 rules referenced, 40 exempt, 0 uncovered; seven examples validate; `check-spdx` run by hand on the shipped fixture (`0`), a package element (`2`, `[SPDX-7]`) and a document with another namespace (`1`, `[SPDX-3]`); HEAD equals the remote.

**Left open:**
- Owner review of the whole draft and the transfer to `cazucito`. Unchanged, still the only blocker on a public announcement.
- **Phase 3's case studies and normative questions are complete; the site is what remains**, and it cannot start without a domain. Owner decision.
- **Two documented deferrals remain:** `extensions["variorum:semver"].tag` holds one tag per record, and CycloneDX is the one planned bridge. Neither could be closed today without an owner decision (a claim-shape change) or a whole new bridge.
- Domain for the public site, `u-onoma`/`_index` registration: owner decisions, nothing in the repository invents a URL.

## Previous session — 2026-11-28 (midday: the report accounts for what it skipped)

**Did:** closed the oldest documented deferral — `conform --verbose` had no "skipped bridge vector" report — by making a conformance report account for every vector, and printing the profile that makes the accounting checkable. The morning's lifecycle work (ADR-0017) was still uncommitted when this session started; it was re-verified and committed first as `368c950`.

- **The defect.** `CON-9` lets an implementation skip the bridge vectors it does not claim, and the skip had no accounting at all: a runner that skipped the vectors it failed produced the same report as one that skipped exactly the five bridges. The suite makes the difference large — of 211 vectors, 93 are bridge-only and all of those are class `core`, so a `core`-and-no-bridge implementation runs 67 and one claiming everything runs 211; both could print `PASS`. This is the argument `CON-10` settles for rejections (cite a rule, or the verdict is untraceable), one level up.
- **`CON-29` is new (§7.5).** A conformance report MUST account for every vector — passed, failed or skipped — and a skipped vector MUST name whether its class or its bridge was not claimed (`CON-9`). An implementation MAY produce the accounting on request rather than by default, but MUST NOT state a pass total without the vectors it did not run. It is an implementation rule, like `CON-10`..`CON-13`, so it needs no vector and no exemption — `spec_rule_ids` scans the record families only.
- **`conform --verbose` prints the suite's profile,** computed from the loaded vectors: one line per class (total, without a bridge claim, bridge-only), one line per bridge (total and classes spanned, marked "only with the bridge claimed (CON-9)"), and one reconciling line — today `core and no bridge claim: 67 of 211 vectors run, 144 skipped (93 bridge-only, 51 in other classes)`. It prints on a green run too; the profile describes the suite and a claim, not the run.
- **`CONFORMANCE_CLASS_ORDER`** was added beside `CONFORMANCE_CLASSES`, which is now derived from it: the four names have one ordered source, and the profile's row order is deterministic rather than set order.
- **Six tests** in `ProfileTests` (`tests/test_vectors.py`): class lines sum to the suite total and follow the declared order, each class's split matches the vectors, every bridge has exactly one line whose count matches, the reconciling line adds up, `--verbose` prints the block, and the default report does not.
- **ADR-0018** records the four options — leave it (refused: the `CON-10` argument would make rejections untraceable too), a JSON report with its own schema (refused: a second contract for tool output, with no consumer), one line per skipped vector (refused: 144 lines restating public data), a derived profile plus a rule (chosen) — and why the counts must be computed rather than documented.
- **Docs:** §7.5 defines the profile; `spec/vectors/README.md` and `README.md` point at it; CHANGELOG records `CON-29` and tool 0.11.0.

**Verified:** 154 unit tests OK (was 148); `conform --coverage --verbose` 211/211 PASS, 102/142 rules referenced, 40 exempt, 0 uncovered; seven examples validate; HEAD equals the remote.

**Left open:**
- Owner review of the whole draft and the transfer to `cazucito`. Unchanged, still the only blocker on a public announcement.
- **Phase 3's case studies and normative questions are complete; the site is what remains**, and it cannot start without a domain. Owner decision.
- Three documented deferrals remain: `extensions["variorum:semver"].tag` holds one tag per record; `SPDX-7`'s comparison is stated, not performed; CycloneDX stays the one planned bridge.
- Domain for the public site, `u-onoma`/`_index` registration: owner decisions, nothing in the repository invents a URL.

## Previous session — 2026-11-28 (the lifecycle question, answered without a new state)

**Did:** closed the last normative question the Phase 3 case studies produced. It did not need a `generated` state; it needed `candidate` to be reachable without a fabricated transition.

- **The defect.** `STA-7` and `STA-9` made `draft` the only way into a lifecycle: with no transitions, `current` MUST be `draft`, and the first transition MUST start at `draft`. §5.2 defines `draft` as "In progress; not yet proposed for review". A take a model produces arrives complete, so the vocabulary offered it two falsehoods — `draft` (in progress) or `candidate` reached through a `draft → candidate` transition with an `actor` and an `at` that nobody made — and `echo-language` chose silence instead (`STA-15`), giving up the one thing the section exists to record.
- **The answer, and why it is not a new state.** `draft` and `candidate` are the only two states that assert no decision: "may still change" and "complete, nothing decided". They are now the two **premises** a record may hold with an empty transition list, and the first transition may start at either. A generated batch is born a `candidate`, and the human's choice is the first transition, landing directly on `candidate → approved` or `candidate → rejected`. A `generated` state was refused as a category error: that a model made the bytes is `producer.kind` and `recipe.kind` (with tool, model, prompt and determinism), and `state` records decisions, not provenance (ADR-0017, four options recorded, including the rejected redefinition of `draft` as "undecided").
- **One edge added.** `candidate → archived` (§5.4). Shelving a batch nobody judged is a decision about activity, not a judgement of the work; without the edge the record would have to record a rework it never did.
- **`STA-7` and `STA-9` were extended, not duplicated.** The five decision states — `approved`, `published`, `superseded`, `rejected`, `archived` — remain unreachable without an actor and a timestamp, and `"current": "approved"` with no transitions is still invalid. The change is a relaxation: every record valid under 0.1 remains valid, and the shipped `la-enpenso-shot-01` records keep their `draft → candidate` transition, which now says something more specific.
- **Schema:** a `description` on the `state` object naming the two premises; no `enum`, `const` or conditional. `STA-7`/`STA-9` compare `current` with the transition list and were never expressible in JSON Schema. Tool 0.10.0 (`INITIAL_STATES`; `LEGAL_TRANSITIONS`).
- **Vectors:** the two that encoded the old clause were replaced, not deleted — `state/empty-transitions-mean-draft` ("the only honest current state is draft") became a reject for `approved` with no transitions, and `state/first-transition-starts-at-draft` a reject for a first transition from `approved`. Three accepts pin the new shapes: born a `candidate`, rejected without a draft step, archived without a judgement. Suite 208 → 211.
- **A test that was already wrong.** `test_first_transition_must_start_at_draft` exercised `STA-9` with a `candidate → candidate` transition — rejected by `STA-10` on its own — so it would have stayed green for the wrong reason once the first-transition rule changed. Replaced by `test_first_transition_must_start_at_a_premise`, plus four tests for the premises and the new edges.
- **A third rendering now has a test.** `tests/test_docs.py::StateVocabularyTests` parses §5.2's table and compares it with `variorum.STATES`; `tests/test_schema.py` already compared the schema with the tool, so the spec's vocabulary, the schema's `enum` and the tool's set cannot drift apart.
- **The three case studies that reasoned from the old clause were brought forward:** `echo-language` (which omitted `state` and can now carry `candidate` with no transitions), `software-tools` and `3d-printerator` (which cited `STA-7` as forcing `draft`; it offers two premises, and neither is true of a file that already served its purpose).

**Verified:** 148 unit tests OK; `conform --coverage` 211/211 PASS (102/142 referenced, 40 exempt, 0 uncovered); all seven examples validate.

**Left open:**
- Owner review of the whole draft and the transfer to `cazucito`. Unchanged, still the only blocker on a public announcement.
- **Phase 3's case studies and normative questions are complete; the site is what remains**, and it cannot start without a domain. Owner decision.
- The documented deferrals, unchanged: `conform --verbose` has no "skipped bridge vector" report; `extensions["variorum:semver"].tag` holds one tag per record; `SPDX-7`'s comparison is stated, not performed; CycloneDX stays the one planned bridge.
- Domain for the public site, `u-onoma`/`_index` registration: owner decisions, nothing in the repository invents a URL.

## Previous session — 2026-11-28 (early: `recipe.promptField`, committed without the state files)

**Did:** closed the second normative question the case studies produced — `REC-9` assumed a generator with one prompt field where Suno's Custom mode has six. Committed as `363cfba`; the tree was clean and HEAD equalled the remote when the lifecycle session began.

- `REC-9` now says `recipe.prompt` holds the verbatim value of **one** field, never a concatenation; `REC-23` (SHOULD) names it in `recipe.promptField` using the provider's vocabulary; `REC-24` (MUST) fixes the member's shape and forbids it without `prompt`. ADR-0016 records the four options.
- Schema types `promptField` and binds it with `dependentRequired`; tool 0.9.0 checks both clauses for a recipe and for every hybrid stage; four vectors and four tests.
- **This session did not update `STATE.md`, `HANDOFF.md` or `SESSION.md` before it ended.** The lifecycle session re-ran the whole suite as its first act (143 tests, 208/208, seven examples) and backfilled the three files with these numbers.

**Verified at the start of the next session:** 143 unit tests OK; `conform --coverage` 208/208 PASS (102/142 referenced, 40 exempt, 0 uncovered); seven examples validate.

**Left open:** the lifecycle question (closed later the same day by ADR-0017); owner review and transfer; the site's domain; the documented deferrals.

## Last session — 2026-11-27 (evening: determinism, and a SHOULD the schema called a MUST)

**Did:** closed the determinism gap the `3d-printerator` case study had left open, and fixed the schema defect that reading the member exposed.

- **`REC-12` listed three grades and defined none.** The measurement fits none of them: one source, one toolchain, three builds with the same 7,492 triangles and three different digests. `full` is forbidden by `REC-13` (no verified identical digest), `none` denies a determinism that is real, so the record omitted the member — and an absence cannot be told apart from a producer who never considered the question. `REC-12` now carries a fourth grade, `content`, and the four are defined in a table rather than listed: `none` (nothing), `seeded` (the inputs are recorded, nothing verified), `content` (the same values under a stated normalization, not necessarily the same bytes), `full` (the identical digest, verified). `REC-13` is extended, not duplicated: a `content` claim needs a verified re-execution exactly as `full` does.
- **`REC-22` is new and is a SHOULD.** A record claiming `content` SHOULD state the normalization in `parameters.normalization` (on the recipe, or on the hybrid stage that carries the claim); the reference tool warns when it is missing. A dedicated member (`determinismBasis`) was considered and rejected: `parameters` already holds producer facts no rule can verify, and a member would add surface without adding a check. ADR-0015 records the four options and why `content` beats `geometry` (domain-specific) and a split member (breaks every existing record's shape).
- **The schema was spelling `REC-12` as a MUST.** `recipe.determinism` was `{"enum": ["none", "seeded", "full"]}`, so a record with `"determinism": "maybe"` — conformant by `CON-8` — was rejected by any standard JSON Schema validator while the reference tool only warned. The property now carries a description and no assertion. This is the same defect class as the extension-name pattern (deliberately looser than `CORE-10` so "a warning is not turned into a schema rejection"), and the first time the schema had been read by a test at all: `tests/test_schema.py` compares every closed vocabulary the schema and the tool share and fails if `determinism` grows a `type` or an `enum`.
- **Three vectors, all accepts**, because the point is over-strictness: `content` with its normalization, `content` without (a warning, not an invalidation), and an unrecognised grade (the guard against a validator that turns the SHOULD into a MUST). Suite 201 → 204; coverage 100/140.
- **`docs/case-studies/3d-printerator.md` was brought forward without rewriting its history:** the record's absence is now dated to its stamping (the grade did not exist), and the closing bullet says the gap it found is closed by ADR-0015. The record in the adopter's repository could add `determinism: "content"` and `parameters.normalization` in one edit — its two rebuilds already satisfy `REC-13` — but that commit belongs there, not here.

**Verified:** 139 unit tests OK; `conform --coverage` 204/204 PASS (100/140 referenced, 40 exempt, 0 uncovered); all seven examples validate.

**Left open:**
- Owner review of the whole draft and the transfer to `cazucito`. Unchanged, still the only blocker on a public announcement.
- **Phase 3's case studies are complete; the site is what remains**, and it cannot start without a domain. Owner decision.
- **Two normative questions remain** from the case studies, each needing an ADR before 0.2, now tracked in PLAN: `REC-9` assumes one prompt field where Suno's Custom mode has six (the `echo-language` record puts the lyric field in `recipe.prompt` and the rest in `parameters` — a defensible reading, not a defined one); and the lifecycle vocabulary has no answer for a take that was produced but never judged (`STA-15` makes silence legal, which was enough for the batch, but says nothing about a generator recording its own output).
- `conform --verbose` still has no "skipped bridge vector" report; `extensions["variorum:semver"].tag` still holds one tag per record; `SPDX-7`'s comparison is stated, not performed; CycloneDX stays the one planned bridge.
- Domain for the public site, `u-onoma`/`_index` registration: owner decisions, nothing in the repository invents a URL.

## Previous session — 2026-11-27 (afternoon: PROV pushed, and the null that was not a claim)

**Did:** committed and pushed the PROV bridge the previous run left in the tree, then closed the consistency item that had been open since the C2PA bridge.

- **The PROV commit is `25bac33`.** The work was already green when this session started (128 tests, 200/200, seven examples); re-running the suite and reading the diff confirmed it before committing. The commit carries `spec/90-extensions/prov.md`, `spec/vectors/prov.json` (12 vectors), ADR-0014, the schema claim, tool 0.7.0, `prov` in `RULE_FAMILIES`, the `load_record` fix for a path that is not a file, and every document the bridge touches. Pushed to `main`; HEAD equals remote.
- **`SEM-1` treated an explicit JSON `null` claim as no claim.** `validate_semver_bridge` fetched the extension with `extensions.get(SEMVER_BRIDGE)` and returned early on `None` — the same value a missing key returns — so a record carrying `"variorum:semver": null` skipped every SemVer rule, while `C2P-1`, `SWH-1`, `SPDX-1` and `PROV-1` all test key membership and reject `null`. The rule already said "When present, its value MUST be an object" and the schema already typed the claim as an object; only the implementation disagreed. It now checks membership before reading, so all five bridges behave alike.
- **`semver/claim-must-not-be-null`** is the vector (a reject, `SEM-1`), and `SemverBridgeTests.test_claim_must_be_an_object` now covers five non-object claims — string, `null`, empty array, one-element array, boolean — in subTests. The suite grows to 201 vectors; the test count stays 128 because the existing method was extended, not duplicated.

**Verified:** 128 unit tests OK; `conform --coverage` 201/201 PASS (99/139 referenced, 40 exempt, 0 uncovered); all seven examples validate.

**Left open:**
- Owner review of the whole draft and the transfer to `cazucito`. Unchanged, still the only blocker on a public announcement.
- **Phase 3's case studies are complete; the site is what remains**, and it cannot start without a domain. Owner decision.
- **Three normative questions the case studies produced**, each needing an ADR before 0.2: `REC-12` has no value for a build that fixes every vertex and no byte (from `3d-printerator`); `REC-9` assumes one prompt field where Suno's Custom mode has six (from `echo-language`, which puts the lyric field in `recipe.prompt` and the rest in `parameters`); and the lifecycle vocabulary has no `generated` state — a take that was produced but never judged fits neither `draft` nor `candidate`, and `STA-15` makes silence legal but says nothing about a generator recording its own output.
- ~~Consistency item: SEM `null` vs the other four bridges.~~ **Closed this session**: the tool now rejects a present non-object claim in all five bridges (`semver/claim-must-not-be-null`).
- `conform --verbose` still has no "skipped bridge vector" report; `extensions["variorum:semver"].tag` still holds one tag per record; `SPDX-7`'s comparison is stated, not performed; CycloneDX stays the one planned bridge.
- Domain for the public site, `u-onoma`/`_index` registration: owner decisions, nothing in the repository invents a URL.

## Previous session — 2026-11-27 (morning: the PROV bridge, closed)

**Did:** closed the PROV bridge the previous run left written, uncommitted and red — one failing unit test, no documentation or changelog, nothing pushed.

- **The red was a defect in the test, not in the rule.** `ProvBridgeTests.test_the_claim_requires_no_section_and_forbids_none` built its "full" record with `claimed(**sections)`, which put `producer`, `lineage`, `recipe` and `state` *inside* the claim object, so `PROV-3` rejected it exactly as written. The test now builds the same record with `record_with(extensions=..., producer=..., lineage=..., recipe=..., state=...)`, sections at the top level where the projection names them. Nothing in `tools/variorum.py` changed for this: `prov/claim-survives-a-full-projection` already proved the rule accepts the valid shape, which is why the failure pointed at the helper.
- **Every citation was opened before merging** — the lesson the C2PA bridge cost. Checked against PROV-DM (§5.1.1, §5.1.2, §5.3.1 definitions; §2.1.2 derivations determined "by unspecified means"; §5.2.2–§5.2.4 revision, quotation, primary source; §5.7.1 identifier equality; §5.7.2 the five reserved attributes; §5.7.2.5 `prov:value` at most once and Example 53's two entities with one value; §5.7.3 "interpretation is outside the scope of PROV"; §5.7.5 qualified name mapped to an IRI; §5.4 bundle; §5.5.1 specialization is not an influence; §6 sub-relations via `prov:type`, with Example 56's translation), PROV-CONSTRAINTS (§1.2 anonymous toplevel instance, "PROV instances need not be valid"; §2.4 a cycle is a violation only when it includes a strictly-precedes edge; §7.2 "the names of its bundles are distinct") and PROV-O (`generatedAtTime` "completely created and is available for use"; `invalidatedAtTime` "no longer usable").
- **One quotation was wrong and is fixed.** The draft attributed to §5.5.2 the words "fix some aspects of some common thing"; §5.5.2 actually says "Two alternate entities present aspects of the same thing". The sentence now quotes that. It was a quotation with a section number next to it — the exact shape that survives review until someone follows it.
- **Documentation:** `README.md` (bridge list, vector count 188→200, Status), `spec/00-overview.md` §8 (PROV now points at the bridge instead of calling it planned), `spec/90-extensions/README.md` (`prov.md` moved to Written; "all five bridges"; ADR-0014 sentence), `spec/vectors/README.md` (`prov` group row), CHANGELOG (`Added`: the bridge, 12 vectors, ADR-0014, `PROV-1`…`PROV-3` and tool 0.7.0; `Changed`: the schema claim, the three exemptions, the four docs), CONTEXT and PLAN.

**Verified:** 128 unit tests OK; `conform --coverage` 200/200 PASS (99/139 referenced, 40 exempt, 0 uncovered); all seven examples validate.

**Left open:**
- Owner review of the whole draft and the transfer to `cazucito`. Unchanged, still the only blocker on a public announcement.
- **Phase 3's case studies are complete; the site is what remains**, and it cannot start without a domain. Owner decision.
- **Three normative questions the case studies produced**, each needing an ADR before 0.2: `REC-12` has no value for a build that fixes every vertex and no byte (from `3d-printerator`); `REC-9` assumes one prompt field where Suno's Custom mode has six (from `echo-language`, which puts the lyric field in `recipe.prompt` and the rest in `parameters`); and the lifecycle vocabulary has no `generated` state — a take that was produced but never judged fits neither `draft` nor `candidate`, and `STA-15` makes silence legal but says nothing about a generator recording its own output.
- Consistency item (open since the C2PA bridge): `C2P-1`, `SWH-1`, `SPDX-1` and now `PROV-1` reject an explicit JSON `null` claim; `SEM-1` treats `null` as absent and returns early. Aligning SEM is a behaviour change to a shipped bridge — needs its own vector and a CHANGELOG line.
- `conform --verbose` still has no "skipped bridge vector" report; `extensions["variorum:semver"].tag` still holds one tag per record; `SPDX-7`'s comparison is stated, not performed; CycloneDX stays the one planned bridge.
- Domain for the public site, `u-onoma`/`_index` registration: owner decisions, nothing in the repository invents a URL.

## Previous session — 2026-11-26 (Phase 3: the third case study, in `echo-language`)

**Did:** closed Phase 3's case studies. The previous run had written `docs/case-studies/echo-language.md` and left it uncommitted; this session checked every claim in it against the files, corrected two, and shipped it.

- **The case study is real, and every number was re-derived.** Four Suno takes of *Liora* (`Liora-take-01..04.mp3`), SHA-256 and size recomputed from the bytes (3,650,777 / 3,548,907 / 4,286,810 / 4,097,358 B), `ffprobe` durations (158.280 / 152.880 / 186.648 / 178.128 s), the quoted JSON block parses to exactly the committed take-04 record, and the adopter's `check` returns `0` on all four records and `1` on a mismatched take. The C2PA hard binding recomputes for every take (`709d7fe7…` for take 04, over the file minus the 13,659-byte exclusion starting at byte 18,915) while the Variorum digest is `ba774da9…` — `C2P-6` measured, not argued.
- **Two statements corrected.** The sentence about *three takes of one prompt being siblings* is the paragraph under `LIN-6`, not `LIN-6` itself, and the case study now says so. The claim that the prompt block and the `USLT` frame are equal "667 characters both ways" holds for takes 02–04; take 01's frame is 709 characters because the provider repeats the final `[Outro]` section, so the text now says the tag is a transcription that can drift, not a copy of the prompt.
- **Two defects in the adopter's stamper, found by reading its output.** `frame_language_text` returned the USLT content descriptor instead of the text — every UTF-8 frame (Suno writes encoding 3 with an empty descriptor) decoded as `""` — and `reject_derived` exited 1 where the module docstring, the tool README and the adopter's `docs/variorum.md` all promised exit 2. Both fixed in `echo-language` commit `2232272`, with `tests/test_variorum_record.py` (13 tests: four encodings, empty and non-empty descriptors, no terminator, truncated payload, three refusal paths, two end-to-end `check` runs that skip when the audio is absent). That repository's suite went from 78 to 91 tests, all green.
- **One documentation defect across all three case studies.** Each "What a consumer can check" block showed `python3 tools/variorum.py …` with paths relative to the adopter's repository, as if both trees were one directory. The comment now says the reference command runs in a checkout of this repository.
- **On this side:** the case study, its row in `docs/case-studies/README.md`, the PLAN box, CHANGELOG, STATE and this file.

**Verified:** 120 unit tests OK; `conform --coverage` 188/188 PASS (96/133 referenced, 37 exempt, 0 uncovered); seven examples validate; `echo-language` `2232272` pushed and clean; `software-tools` (`e0a739f`) and `3d-printerator` (`faa987c`) unchanged, pushed and clean.

**Left open:**
- Owner review of the whole draft and the transfer to `cazucito`. Unchanged, still the only blocker on a public announcement.
- **Phase 3's case studies are complete; the site is what remains**, and it cannot start without a domain. Owner decision.
- **Three normative questions the case studies produced**, each needing an ADR before 0.2: `REC-12` has no value for a build that fixes every vertex and no byte (from `3d-printerator`); `REC-9` assumes one prompt field where Suno's Custom mode has six (from `echo-language`, which puts the lyric field in `recipe.prompt` and the rest in `parameters`); and the lifecycle vocabulary has no `generated` state — a take that was produced but never judged fits neither `draft` nor `candidate`, and `STA-15` makes silence legal but says nothing about a generator recording its own output.
- Consistency item (open since the C2PA bridge): `C2P-1`, `SWH-1` and `SPDX-1` reject an explicit JSON `null` claim; `SEM-1` treats `null` as absent and returns early. Aligning SEM is a behaviour change to a shipped bridge — needs its own vector and a CHANGELOG line.
- `conform --verbose` still has no "skipped bridge vector" report; `extensions["variorum:semver"].tag` still holds one tag per record; `SPDX-7`'s comparison is stated, not performed; CycloneDX stays a separate planned bridge; `spec/90-extensions/prov.md` is still unwritten.
- Domain for the public site, `u-onoma`/`_index` registration: owner decisions, nothing in the repository invents a URL.

## Previous session — 2026-11-25 (Phase 3: the second case study, in `3d-printerator`)

**Did:** shipped the case study the previous run had written but not committed, then adopted the format in a second real repository — one that builds what it records.

- **First, the previous run's work.** Re-verified (`conform --coverage` 188/188, seven examples, the adopter's record still matching its artifact) and committed as `8dbb6dd`: `docs/case-studies/` (index and `software-tools.md`), `docs/adoption.md` §12, the README pointer and `CaseStudyIndexTests`.
- **`3d-printerator`** (public repository, two designs, parametric OpenSCAD 2021.01, ANYCUBIC Photon Mono 4K) now has `tools/variorum_record.py` (290 lines, stdlib: `stamp` computes the artifact digest and size and the `--source` digest, writing both into `recipe.source` and `lineage.parents`; `check` recomputes all three; a claims file that states a `digest` or an `id` is refused with exit 2), `designs/aw9-d2strap-case/v2/cf3a7707ccdb.variorum.json`, its `.claims.json`, `docs/variorum.md` (Spanish) and a README pointer. Commit `faa987c`, pushed; tree clean, HEAD equals remote.
- **The record** describes the complete v2 two-watch separator (`aw9-d2strap-case-v2-holder.stl`, 374,684 B, `model/stl`) with `core`, `lineage` (`render` of the `.scad`, 28,155 B, `916c01f5…`), `recipe` (build, `openscad 2021.01`, `part=holder`, `export_format=binstl`) and `state` `candidate → rejected`: the design was committed as the version to print, and two days later the owner bought a TPU bumper instead. `at` uses commit timestamps because the project has no decision log; the first transition names `claude-code` and the case study says plainly that the commit carries the owner's git identity — that gap is what `attestation` is for.
- **The measurement that matters:** re-running the declared toolchain reproduces the geometry exactly (same 7,492 triangles, normals, attribute words, header and bounding box) but not the bytes — the facet order varies between consecutive runs, so three files with one geometry have three digests. `determinism: "full"` is therefore forbidden by `REC-13`, `"none"` would misstate the geometry, and the member is absent.
- **Two defects adoption found on this side:** `show` printed `recipe build via ?` for a legal `recipe.tool` array (fixed in 0.6.1 with `ShowTests`, five new tests); `docs/adoption.md` §1 and §9 called `state` a separate conformance class when `CON-3` puts it inside `core` (fixed in both places).
- **On this side:** `docs/case-studies/3d-printerator.md`, the index row, the PLAN box, CHANGELOG and STATE.

**Verified:** 120 unit tests OK; `conform --coverage` 188/188 PASS (96/133 referenced, 37 exempt, 0 uncovered); seven examples validate; the adopter's record validates with `--artifact` and no warnings; its `check` returns `0` on the STL and the `.scad`, and `1` on a different STL and a different `.scad`; both repositories pushed and clean.

**Left open:**
- Owner review of the whole draft and the transfer to `cazucito`. Unchanged, still the only blocker on a public announcement.
- **Third case study.** Open ground: a content project with a generative `recipe` (`determinism: "none"`), or one willing to sign (`attestation`). Not `la-enpenso`, `du-vortoj` or `instruisto` — all three are already in `examples/`.
- **The `determinism` gap is a spec question for the owner.** `REC-12` allows `none`, `seeded`, `full`; a CAD build can determine every vertex and none of the bytes. A fourth value (e.g. `geometry`) would be a normative change — ADR, schema enum, vectors, CHANGELOG — and one measurement is not enough to patch a shipped enum. Decide before 0.2 whether the gap gets a value or a rationale sentence in `REC-12`.
- **`CLAUDE.md` in `3d-printerator` was not updated:** it is an approval-protected agent-instruction file and this run had no approver. `tools/` and the record convention are documented in `docs/variorum.md` and the README; the owner can add one Structure line and one rule if the agent contract should list them.
- The `.scad` has no record of its own. Its digest is verifiable from the repository and `LIN-8` allows an unresolvable parent, but a consumer must not claim the lineage complete (`LIN-9`). Recording the source is that project's decision.
- Consistency item (open since the C2PA bridge): `C2P-1`, `SWH-1` and `SPDX-1` reject an explicit JSON `null` claim; `SEM-1` treats `null` as absent and returns early. Aligning SEM is a behaviour change to a shipped bridge — needs its own vector and a CHANGELOG line.
- `conform --verbose` still has no "skipped bridge vector" report; `extensions["variorum:semver"].tag` still holds one tag per record; `SPDX-7`'s comparison is stated, not performed; CycloneDX stays a separate planned bridge.
- Domain for the public site, `u-onoma`/`_index` registration: owner decisions, nothing in the repository invents a URL.

## Previous session — 2026-11-25 (Phase 3: the first case study, in `software-tools`)

**Did:** adopted Variorum in a second repository — a real one, not another record under `examples/` — and wrote the case study from that side.

- **`software-tools`** (public repo, PHP 8.1 + SQLite archive of 58 fichas, 91 download rows in its exported inventory) now has `ops/tools/variorum_record.py` (218 lines, stdlib; `stamp` writes a record, `check` recomputes digest and size; there is no option that accepts a digest), `ops/records/fc0cadf23dc1.variorum.json`, `docs/variorum.md`, and index lines in `ops/README.md`, `ops/tools/README.md`, `docs/README.md` and `.agents/`. Commit `e0a739f`, pushed; that tree is clean and its HEAD equals its remote.
- **The record describes `Gel86a.zip`** (2,520,484 B, the final GEL 8.6a installer, 2002). The digest was computed from the bytes the site serves: the file was downloaded back from production (general downloads password from BWS, session cookie `st_dl_all`), `unzip -t` reported no errors, and SHA-256 `fc0cadf23dc1…` matched — character for character — the value the admin panel had stored for that row. The record therefore confirms a claim the archive had only asserted.
- **The other ninety artifacts were deliberately left unrecorded.** Their hashes exist only in the panel; copying them would produce records that are numerically right and evidentially empty (ADR-0013's refusal, seen from the producer's side). The adoption plan, written in the adopter's own docs, is to stamp each one when it is re-hashed from the served copy — not before.
- **Four decisions the format left to the adopter**, documented in both repositories: `scheme.version` is `8.6` and not `8.6a` (the archive's ADR-011 splits version from variant, and `SCH-7` says the label is the project's, opaque); `scheme.authority` points at ADR-011 rather than at the site (`SCH-4` would otherwise have turned a marketing URL into a definition); `producer` is the archive, not GExperts (00-overview §4: the actor that created the record, not the vendor of the binary); and `state`, `recipe` and `lineage` are omitted for reasons stated in the case study — an empty-transition `state` would have forced `"draft"` on a file served for years.
- **On this side:** `docs/case-studies/README.md` (the bar every case study must meet), `docs/case-studies/software-tools.md`, `docs/adoption.md` §12 ("When the artifact is not yours"), a README pointer and layout row, `CaseStudyIndexTests` in `tests/test_docs.py` (a case study with no row in the index fails), PLAN split into three case-study boxes, CHANGELOG and STATE.

**Verified:** 115 unit tests OK; `conform --coverage` 188/188 PASS, 96/133 referenced, 37 exempt, 0 uncovered; all seven example records validate. The case study's record validates with `--artifact` against the downloaded file (reference CLI) and the adopter's `check` returns `0` on the real file and `1` on a different one.

**Left open:**
- Owner review of the whole draft and the transfer to `cazucito`. Unchanged, still the only blocker on a public announcement.
- **Case studies two and three.** The archive covered the hard direction — publishing what you did not produce. The next should exercise `recipe` or `state` on artifacts the project *does* produce, in a project that has not adopted the format yet (`la-enpenso` and `du-vortoj` are already in `examples/`, so neither qualifies).
- **Serving the record beside the download in `software-tools`** (`downloads/<slug>/<file>.variorum.json`) needs the streamer and the admin panel to accept a new extension on a production site — an owner decision, recorded in that repository's HANDOFF.
- `spec/90-extensions/prov.md` (W3C PROV) is still planned and unwritten — outside Phase 2's four boxes, still worth doing before 1.0.
- Consistency item (open since the C2PA bridge): `C2P-1`, `SWH-1` and `SPDX-1` reject an explicit JSON `null` claim; `SEM-1` treats `null` as absent and returns early. Aligning SEM is a behaviour change to a shipped bridge — needs its own vector and a CHANGELOG line.
- `conform --verbose` still has no "skipped bridge vector" report; `extensions["variorum:semver"].tag` still holds one tag per record; `SPDX-7`'s comparison is stated, not performed (`check-spdx` is the honest place when adoption asks); CycloneDX stays a separate planned bridge.
- Domain for the public site, `u-onoma`/`_index` registration: owner decisions, nothing in the repository invents a URL.

## Previous session — 2026-11-25 (Phase 3: the adoption guide, and the README's front door)

**Did:** closed Phase 3's first task. `docs/adoption.md` and `examples/instruisto-release-copilot/` had been written the previous run but left uncommitted and unaudited; this session verified them against reality, fixed a real defect in the README, and shipped all three.

- **The guide was re-walked, not re-read.** `gh release download github-copilot-agents/v1.1.0 -R cazucito/instruisto -p '*.pdf'` fetched both assets (73,506 B and 148,743 B; the release API reports the same sizes), and their SHA-256 values — `2605defcf2a7aafb…` and `60d62fe0bbe732bc…` — are exactly the digests the two records carry. `stamp syllabus.pdf --scheme semver 1.1.0 --media-type application/pdf --producer cazucito` reproduces `60d62fe0bbe7.variorum.json` member for member except `created`. The public asset URL still answers `404` with a nine-byte body, so pitfall 2 in the guide is a lived fact, not advice.
- **`docs/adoption.md` tightened in two places.** Only `artifact.digest` is required inside `artifact` (`ID-2`); the table previously implied `size`, `mediaType` and `name` were part of the requirement, and now says which is which. §3 no longer claims `stamp` writes "the five required members and nothing else" — it also fills `artifact`'s descriptive members and writes `producer` when given one; what it never writes is a conformance declaration or an invented section.
- **The README's Quick example was teaching a format the validator rejects.** It showed `lineage.parents` as an array of strings, `state.transitions[].actor` as a string, and truncated digests, so every reader who copied it got an invalid record in the most visible place in the repository. It is now the record shipped in `examples/la-enpenso-shot-01/`, copied verbatim: real digests, a real generative recipe with `determinism: "none"`, a real two-step lifecycle, and an unregistered scheme (`x-la-enpenso-shot`) wrapped untouched. Correction to the previous run's note: `recipe.tool` as an object was *not* a defect — `$defs/tool` allows `{name, model, snapshot}`; two of the three reported shapes were wrong and one was already legal.
- **`tests/test_docs.py` — `ReadmeExampleTests`.** The README must carry exactly one ```json block, and it must equal, member for member, a record under `examples/`. Validity is not re-checked there because `ExamplesTests` validates the same bytes; the new test guards the copy, which is what drifted.
- The field table's first row said `identity`, which is a section title and not a member; it now says `artifact` and the `id` derived from it.
- `examples/README.md` gained the missing `instruisto-release-copilot` row (the directory existed; the index did not list it). CHANGELOG `Unreleased` gained three `Added` entries and one `Changed`; PLAN's Phase 3 first box is checked; STATE marked Phase 3.

**Verified:** 114 unit tests OK; `conform --coverage` 188/188 PASS, 96/133 referenced, 37 exempt, 0 uncovered; all seven example records validate (the `software-tools-inventory` record still emits its pre-existing `REC-5` warning about tool version, which is a warning by `ADR-0005`).

**Left open:**
- Owner review of the whole draft and the transfer to `cazucito`. Unchanged, and still the only blocker on a public announcement.
- Phase 3's remaining work: **three case studies**, then the site, then the announcement. A case study is a project adopting the format in *its own* repository, not another record under `examples/`; `software-tools` is the natural first candidate because `ops/tools/downloads_inventory.py` already hashes release files, so the record can come out of the pipeline instead of from an editor.
- `spec/90-extensions/prov.md` (W3C PROV) is still planned and unwritten — outside Phase 2's four boxes, still worth doing before 1.0.
- Consistency item (open since the C2PA bridge, now three bridges disagree with SemVer): `C2P-1`, `SWH-1` and `SPDX-1` reject an explicit JSON `null` claim; `SEM-1` treats `null` as absent and returns early. The schema types all four claims as objects. Aligning SEM is a behaviour change to a shipped bridge — needs its own vector and a CHANGELOG line.
- `conform --verbose` still has no "skipped bridge vector" report (it never had; the reference runner implements every bridge).
- `extensions["variorum:semver"].tag` still holds one tag per record.
- `SPDX-7`'s comparison is stated, not performed: no tool command takes an SPDX document yet. If adoption asks for it, `variorum check-spdx <record> <document>` would be the honest place, and it must not become a second validator.
- CycloneDX stays a separate bridge (`spec/90-extensions/README.md`, Planned).
- Domain for the public site, `u-onoma`/`_index` registration: owner decisions, nothing in the repository invents a URL.

## Previous session — 2026-11-24 (Phase 2: SPDX bridge, and Phase 2 closed)

**Did:** wrote the fourth bridge and answered its handoff question with arithmetic: **an SPDX checksum can equal the digest, but only one kind of it can, and equality is never a licence to copy.**

- `spec/90-extensions/spdx.md` (`SPDX-1`…`SPDX-8`). The claim is `extensions["variorum:spdx"]` with exactly `version`, `document` and an optional `element`. `version` is a closed list holding `"2.3"` — the `SPDXVersion` without its prefix — because SPDX 3.0 replaced the document model (`spdxId` as an IRI, `namespaceMap`, checksums behind `verifiedUsing`) and a 3.0 document cited under 2.3 rules would be a claim nobody specified. `document` is the `documentNamespace` (§6.5: unique absolute URI, scheme required, no `#`, because SPDX reserves the fragment for element URIs). `element` is an `SPDXRef-[A-Za-z0-9.-]+` identifier (§7.2, §8.2) and is refused when it is `SPDXRef-DOCUMENT`, a well-formed identifier and a category error as a subject. `DocumentRef-x:SPDXRef-y` is refused by shape: the claim names one document and has no member for a second.
- 90.3 is the load-bearing section: five checksums, three subjects. File `SHA256` (the bytes) **can** equal the digest; file `SHA1` cannot; a package checksum can when the package is one blob and the artifact is that blob (Annex K.2.2.3); the package verification code **never** can, because §7.9 hashes the sorted concatenation of the files' SHA-1 *hex strings* — for `hello.txt`, `SHA1("affa1e6d…5215286c") = 41b0f52089ef07…f7d5ae78`, a third value over text; an `ExternalDocumentRef` checksum covers the *document's* bytes. 90.3 also states the self-reference argument SPDX itself makes in Annex K.2.2.1 and pairs it with `CORE-15`.
- `spec/vectors/fixtures/hello.spdx.json` — a real SPDX 2.3.1 document for the existing 111-byte fixture, with `SPDXRef-Package-hello` (`filesAnalyzed: true`, verification code) containing `SPDXRef-File-hello` (`SHA1` + `SHA256`), and the two relationships. Its namespace is the claim's `document` in `spec/vectors/spdx.json`'s base record.
- `spec/vectors/spdx.json` — 18 vectors marked `"bridge": "variorum:spdx"`: claim shape, `null`, version missing and `"3.0.1"`, document missing / schemeless / fragment-bearing, element `DocumentRef-…`, `SPDXRef-`, underscore, `+`, `SPDXRef-DOCUMENT`, a copied `checksum` member, `id` as the namespace and as an element URI, plus four accepts (document-only claim, package element, dots-and-uppercase idstring, unclaimed record). `SPDX-7`/`SPDX-8` exempted with consumer-obligation reasons.
- `docs/adr/ADR-0013-spdx-bridge-points-at-the-sbom.md` — why a copy that would often be *numerically right* is the most dangerous kind.
- Schema: `extensions["variorum:spdx"]` typed (`const` version, namespace pattern, element pattern with a `not` guard); tool 0.6.0 (`validate_spdx_bridge`, `SPDX` family); `SpdxBridgeTests` (10 tests), one of which parses the fixture document, recomputes both checksums and rebuilds the §7.9 code; `spdx` added to the expected groups. README, CHANGELOG, PLAN, extensions README and vectors README updated; STATE rewritten.

**Citations verified against SPDX 2.3.1 before merging,** not recalled: §6.1 (`SPDX-M.N`), §6.3 (`SPDXRef-DOCUMENT`), §6.5 (namespace, no `#`, scheme), §6.6 (`DocumentRef-`, `+` allowed there), §7.2/§8.2 (idstring charset), §7.8/§7.9/§7.10 (verification code, package checksum), §8.4 (file checksum, SHA1 obligatory), Annex K.2.1–K.2.2.3. Two corrections to what was assumed: ISO/IEC 5962:2021 standardises SPDX **2.2.1**, not 2.3, and in 2.3.1 the verification code is §7.9 while the package checksum is §7.10. The published schema pins the element pattern `^SPDXRef-[a-zA-Z0-9.-]+$`, so here — unlike C2PA's hex case — prose and schema agree and strictness is faithful.

**Verified:** 113 unit tests OK; `conform --coverage` 188/188 PASS, 96/133 referenced, 37 exempt, 0 uncovered; five examples validate.

**Left open:**
- Owner review of the whole draft and the transfer to `cazucito`. Unchanged, and still the only blocker on a public announcement.
- **Phase 2 is closed.** Phase 3 begins with `docs/adoption.md`: the core-only path, written by actually recording one real release from a project already in `examples/`. Then the three case studies, then the site (owner decision on the domain).
- SPDX 3.0 is deliberately not covered. A 3.0 bridge is a revision with its own claim shape (`namespaceMap`, `spdxId` as an IRI, `IntegrityMethod`) and its own ADR; `SPDX-2` refuses `"3.0"` until then.
- CycloneDX stays a separate bridge (`spec/90-extensions/README.md`, Planned): its document identity is `serialNumber` and its hash model differs, so folding it into `spdx.md` would blur which document owns which rule.
- Consistency item (still open, three bridges now disagree with SemVer): `C2P-1`, `SWH-1` and `SPDX-1` reject an explicit JSON `null` claim; `SEM-1` treats `null` as absent and returns early. The schema types all four claims as objects. Aligning SEM is a behaviour change to a shipped bridge — needs its own vector and a CHANGELOG line.
- `conform --verbose` still has no "skipped bridge vector" report (it never had; the reference runner implements every bridge).
- `extensions["variorum:semver"].tag` still holds one tag per record.
- `SPDX-7`'s comparison is stated, not performed: no tool command takes an SPDX document yet. If adoption asks for it, a `variorum check-spdx <record> <document>` would be the honest place, and it must not become a second validator.
- Domain for the public site, `u-onoma`/`_index` registration: owner decisions, nothing in the repository invents a URL.

## Previous session — 2026-11-24 (Phase 2: SWHID bridge)

**Did:** closed the SWHID bridge the previous run had left written but uncommitted and red.

- `spec/90-extensions/swhid.md` (`SWH-1`…`SWH-8`): a record claims the bridge with `extensions["variorum:swhid"]`, an object with exactly one member, `swhid`, holding one SWHID of scheme version 1. The identifier is shape-checked only — `swh:1:`, one of the five object types, 40 lowercase hex digits, optional `;name=value` qualifiers from the closed list of §6.2/§6.3. Context qualifiers are held to SWHID's *producer* constraints (§6.1–§6.3: `visit` requires `origin` and names a snapshot, `path` only on `cnt`/`dir` and absolute, `anchor` requires `path` and names a root object, each qualifier at most once, `origin` a URI); fragment qualifiers (`lines`, `bytes`) are refused because a fragment is not an artifact (`ID-9`); identity stays the digest (`SWH-6`).
- The load-bearing answer to the handoff's question — **can a SWHID be the digest?** No, and the document proves it with the same 111 bytes hashed three ways: `a370e4f1…` (SHA-256, the digest), `affa1e6d…` (raw SHA-1, used by nothing), `bad480af…` (SHA-1 over `blob 111\0` + bytes, the `cnt` SWHID; `git hash-object` prints the same digits). Even the friendliest object type hashes a different pre-image; `dir`, `rev`, `rel` and `snp` are not about the artifact's bytes at all, and the tarball/`dir` distinction is written down as the case where the two identifiers earn their keep side by side.
- `spec/vectors/swhid.json` — 32 vectors, each marked `"bridge": "variorum:swhid"`, including accept vectors for the four non-`cnt` object types, a full four-qualifier claim in canonical order, a `%3B` escape that must survive untouched, a path whose case must not be normalised, and the unmarked accept vector proving a record without the claim says nothing about the archive. `SWH-7`/`SWH-8` exempted with reasons (consumer obligations).
- `docs/adr/ADR-0012-swhid-bridge-is-a-sibling-identifier.md` — why a content hash from another model stays a sibling identifier, and why absorbing qualifiers into `producer`/`created`/`lineage` would state things that verify wrong.
- Schema: `extensions["variorum:swhid"]` typed (`additionalProperties: false`, pattern kept byte-for-byte in step with the tool's regex, a `not` guard against fragment qualifiers); the `SWH-4` combination checks are declared as tool-enforced, because JSON Schema cannot express a constraint that depends on another member's value.
- Tool 0.5.0 (`validate_swhid_bridge`, `SWH` rule family); `tests/test_validate.py` gains `SwhidBridgeTests` (15 tests), one of which recomputes the fixture's `cnt` SWHID from `blob 111\0` + bytes and asserts that `spec/vectors/swhid.json`'s base claim is that value — the vector suite cannot recompute a SWHID itself, so a unit test pins it. `tests/test_vectors.py` expects the `swhid` group; README, CHANGELOG, PLAN, extension and vector READMEs updated.

**Verified:** 103 unit tests OK; `conform --coverage` 170/170 PASS, 90/125 referenced, 35 exempt, 0 uncovered; five examples validate.

**Left open:**
- Owner review of the whole draft and the transfer to `cazucito`. Unchanged, and still the only blocker on a public announcement.
- SPDX next. Worth reading before designing: SPDX carries `checksum` values in the same algorithms Variorum uses, so unlike SWHID a checksum *can* equal `artifact.digest`. The decision is what a checksum of a *package* means when the record describes one artifact, and what the bridge should point at (the SBOM document, by `documentNamespace`) rather than copy.
- One SWHID per record. A project that wants both the `rel` and a locally checkable `cnt` of the same release needs two records or a namespaced extension key until a bridge revision adds a multi-object form (ADR-0012).
- Consistency item: `C2P-1` and `SWH-1` reject an explicit JSON `null` under the claim key, because the record wrote the key; the SemVer bridge still treats `null` as absent and returns early. The schema types all three claims as objects, so the tool is now stricter than the SemVer check. Aligning SEM is a behaviour change to a shipped bridge — needs its own vector and a CHANGELOG line, so it was not done here.
- `conform --verbose` still has no "skipped bridge vector" report (it never had; the reference runner implements every bridge).
- `extensions["variorum:semver"].tag` still holds one tag per record.
- Domain for the public site, `u-onoma`/`_index` registration: owner decisions, nothing in the repository invents a URL.

## Previous session — 2026-11-24 (Phase 2: C2PA bridge)

**Did:** closed the C2PA bridge the previous run had left uncommitted and red.

- `spec/90-extensions/c2pa.md` (`C2P-1`…`C2P-8`): a record claims the bridge with `extensions["variorum:c2pa"]`, an object with exactly `manifest` (the `urn:c2pa:` URN of the active manifest), `location` (`embedded`/`external`) and `uri` (required iff external, forbidden otherwise). Nothing is copied out of the manifest. Identity stays the digest (`C2P-6`); the hard binding, ingredients and claim signature are written down as non-mappings (90.3, 90.6, 90.7).
- Verified every C2PA citation against the 2.2 specification before merging. Two statements inherited from the draft were wrong and are fixed: the active manifest is the **last manifest in the store** (§15.5.1), not "the last one whose bindings validate"; and the manifest store is **normally** an excluded range, not a mandated one (§9.1 allows a manifest with no hard binding at all, and exclusions are the mechanism, not a requirement).
- Removed an untestable MUST: `C2P-2` no longer says the URN is "recorded verbatim" as a rule — that is prose in 90.1, because no vector can know what C2PA emitted. What remains normative is the shape: namespace, UUID, and an opaque optional tail.
- The URN shape check accepts both hexadecimal cases and a claim-generator containing colons. C2PA's ABNF allows colons in that component and its HEXDIG is uppercase-only, but real libraries emit lowercase UUIDs (Java's `UUID.toString()`), so the bridge is lenient on input and never re-cases the stored value. Two accept vectors pin this.
- `spec/vectors/c2pa.json` — 19 vectors, marked `"bridge": "variorum:c2pa"`, including the over-strictness guards above and a rejected JSON `null` claim. `C2P-7`/`C2P-8` exempted with reasons (consumer obligations).
- `docs/adr/ADR-0011-c2pa-bridge-references-the-manifest.md` — why the bridge points instead of absorbing signed content into an unsigned sidecar.
- Schema: `extensions["variorum:c2pa"]` typed (`additionalProperties: false`, `location` enum, conditional `uri`); the `manifest` pattern kept byte-for-byte in step with the tool's regex.
- Tool 0.4.0 (`validate_c2pa_bridge`, `C2P` rule family); `tests/test_validate.py` gains `C2paBridgeTests` (9 tests); `tests/test_vectors.py` expects the `c2pa` group; README, CHANGELOG, PLAN, extension and vector READMEs updated.

**Verified:** 88 unit tests OK; `conform --coverage` 138/138 PASS, 84/117 referenced, 33 exempt, 0 uncovered; five examples validate.

**Left open:**
- Owner review of the whole draft and the transfer to `cazucito`. Unchanged, and still the only blocker on a public announcement.
- SWHID next. It is the opposite case to C2PA: a SWHID is itself a content hash with its own object-type prefixes (`swh:1:cnt:…`), so the decision to make is whether it may ever stand in for `artifact.digest` (probably not: different algorithm family, different preimage rules) and what the bridge therefore records.
- Consistency item: `C2P-1` rejects an explicit JSON `null` under the claim key, because the record wrote the key; the SemVer bridge still treats `null` as absent and returns early. The schema types both claims as objects, so the tool is now stricter than the SemVer check. Aligning SEM is a behaviour change to a shipped bridge — needs its own vector and a CHANGELOG line, so it was not done here.
- `conform --verbose` still has no "skipped bridge vector" report (it never had; the reference runner implements every bridge).
- `extensions["variorum:semver"].tag` still holds one tag per record.
- Domain for the public site, `u-onoma`/`_index` registration: owner decisions, nothing in the repository invents a URL.

## Previous session — 2026-11-23 (evening, close-out)

**Did:** made the SemVer bridge durable. The tree had been left uncommitted by the previous run.

- Fixed the citation defect recorded in the previous handoff: the SemVer grammar is normative in the *Backus–Naur Form Grammar for Valid SemVer Versions* appendix, and the regular expression is the pattern published in the SemVer FAQ — not "§9" (item 9 is the pre-release rule). Corrected in `spec/90-extensions/semver.md` and in the comment above `SEMVER_PATTERN`.
- Re-hashed the example artifact from the release itself (`c40d573a…`, 637,290 B): the record is still a digest of the real bytes.
- Fixed five dead relative links (three in `spec/90-extensions/`, two in ADR-0010) and added `tests/test_docs.py`, which fails on any relative markdown link that does not resolve.
- Added a lead paragraph to `CON-28` so the out-of-order number explains itself.

**Verified:** 79 unit tests OK; `conform --coverage` 121/121 PASS, 78/109 referenced, 31 exempt, 0 uncovered; five examples validate.

**Left open (unchanged):** C2PA bridge next; owner review and transfer to `cazucito` are owner decisions.

## Previous session — 2026-11-23 (Phase 2: SemVer bridge)

**Did:** wrote `spec/90-extensions/semver.md` (`SEM-1`…`SEM-7`) and made the whole bridge testable end to end:

- The bridge is an opt-in claim: a record joins it by carrying `extensions["variorum:semver"]`. Rules: the claim is an object (SEM-1), requires `scheme.name = "semver"` (SEM-2) and a SemVer 2.0.0 version string (SEM-3), forbids `scheme.sequence` (SEM-4), constrains the optional `tag` to end with the version's precedence part (SEM-5), leaves ordering to SemVer with no tiebreaker and no identity from version equality (SEM-6), recommends the authority URI (SEM-7).
- `spec/vectors/semver.json` — 18 vectors (7 accept, 11 reject) marked `"bridge": "variorum:semver"`, plus one unmarked accept vector proving an unclaimed `semver` label stays opaque.
- Conformance section: new `CON-28` (`bridge` member on vectors), revised `CON-9` (bridge vectors are opt-in for implementations) and `CON-24` (coverage includes `spec/90-extensions/`).
- ADR-0009 (opt-in claim) and ADR-0010 (bridge rules are conformance rules).
- Reference tool 0.3.0: `validate_semver_bridge` with the official SemVer grammar compiled under `re.ASCII` and applied with `fullmatch`; coverage scans extension bridges.
- Schema types `extensions["variorum:semver"]` as an object with an optional string `tag`.
- `examples/instruisto-guide-owasp/` — a real released artifact (49-page `guide.pdf`, 637,290 B, tag `owasp-api-security/v1.3.1`, digest `c40d573a…` computed from the release asset, not written by hand), with a build recipe whose toolchain and timestamp come from the PDF's own metadata.

**Verified:** unit tests 77/77 OK; `conform --coverage` 121/121 PASS, 78/109 rules referenced, 31 exempt, 0 uncovered; all five example records validate; the grammar reproduces semver.org's own valid/invalid lists.

**Decisions taken (recorded in ADRs, no owner input needed):**
- A bridge is an extension claim, never a conformance class, and binds only records that carry the claim (ADR-0009). This keeps `SCH-7` opacity and invariant 3 intact: no project is forced to strict-label its past releases.
- Bridge rules are part of the coverage contract, and bridge vectors are opt-in for implementations (ADR-0010).

**Left open:**
- Owner review of the whole draft (Phase 0 checkbox) and, after it, the transfer to `cazucito`. Unchanged.
- Extension bridges still to write: C2PA, SWHID, SPDX, PROV. C2PA next; it must not absorb the SemVer bridge's shape blindly — a C2PA manifest is embedded and signed, so "who wins" needs an explicit answer.
- `extensions["variorum:semver"].tag` holds one tag. A project that publishes several equivalent tags for one release (`v1.3.1` and `course/v1.3.1`) can record only one. Deferred until a project needs both; adding an array later would be a compatible extension of the bridge, but it needs an ADR.
- `conform --verbose` does not yet report which vectors were skipped for lack of a bridge claim, because the reference runner implements every bridge. A third-party runner needs that report to satisfy `CON-9` honestly.
- The public site domain and the `u-onoma`/`_index` registration remain owner decisions; nothing in the repository invents a URL.

## Next session should

*(Fulfilled on 2026-11-24: `spec/90-extensions/spdx.md` was written as `SPDX-1`…`SPDX-8`, with 18 vectors, the fixture document and ADR-0013. Phase 2 is closed; the next task is `docs/adoption.md`, in the section at the top of this file.)*

## Previous session — 2026-11-23 (Phase 1: testability)

**Did:** closed Phase 1 (testability) end to end. Wrote `spec/07-conformance.md` (`CON-1`…`CON-27`), the 103-vector suite in `spec/vectors/` with real fixtures and an exemptions list, the `conform` command with `--coverage`, `tests/test_vectors.py`, four ADRs (0005–0008) and the CI workflow (Python 3.11 and 3.13, no packages). Fixed the drift the suite exposed: SHOULD violations are now warnings, not errors; `scheme.name` accepts any lowercase name (SCH-2, new SCH-10 recommendation); the two examples that declared `lineage` without carrying it were corrected.

**Verified:** unit tests 67/67 OK; `conform --coverage` 103/103 PASS, 72/102 rules referenced, 30 exempt with reasons, 0 uncovered; the four real examples validate; `conform` exits 2 on a malformed suite and works from any working directory.

**Left open (now closed):** the SemVer bridge and its place in the conformance contract.

## Previous session — 2026-11-22

**Did:** created the repository, chose the name (`variorum`, validated against u-onoma with live collision checks), fixed the scope (a wrapper standard, not a replacement), wrote the v0.1 draft of the specification, the JSON Schema, the reference CLI and three real examples.

**Left open (closed on 2026-11-23):** conformance suite and test vectors; the extension bridges and the adoption guide remain open.
