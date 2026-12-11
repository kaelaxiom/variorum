# MEMORY

Lessons learned while working on this repository. Append only; never delete an entry because it became inconvenient.

## 2026-11-22 — Naming

The first naming batch died almost entirely on live collision checks: `stemma`, `spuro`, `editio`, `recensio`, `provenio`, `colophon`, `exemplar`. All were reasonable Latin/Greek roots and all were occupied — several by products in adjacent niches (`colophon.fyi` is literally "publishing infrastructure for AI agents").

**Lesson:** for a public standard, run the collision search *before* getting attached to a name. A root that is semantically perfect and commercially occupied is worth less than a plainer root that is free.

## 2026-11-22 — Scope

The tempting design was "a better version scheme". It would have been unadoptable: nobody renumbers their releases for a new standard.

**Lesson:** standards spread by adding a layer, not by demanding a migration. Wrap, then earn the right to influence.

## 2026-11-22 — Prior art is dense

An *AI Provenance Protocol* with its own versioning section already exists, and SWHID already covers content-addressed identifiers for software. The differentiation has to be explicit in `spec/00-overview.md`, not left implicit.

**Lesson:** in a crowded adjacent space, the overview document is a positioning document. Say what you are not, early.

## 2026-11-23 — Accept vectors find the real bugs

The reject vectors were easy: take a rule, break it, assert a rejection. The accept vectors are what exposed the drift — the validator was rejecting records the specification allowed (`scheme.name` outside a closed list, an extension key without a namespace), because every implemented check had been treated as fatal. No reject vector can ever catch a validator that is too strict.

**Lesson:** for every MUST, write both a reject vector and an accept vector that is one deliberate step away from the boundary. The accept side is where over-strictness hides.

## 2026-11-23 — A fixture digest is code, not prose

A vector that asserts a digest against a stored string can pass forever while the file it describes has changed. Marking digest vectors `fixture: true` and recomputing the hash on every run (CON-19) turns staleness into a suite error (exit 2) instead of a silent pass.

**Lesson:** never let a conformance suite trust a stored hash it can recompute. A stale fixture is a broken test, not a failing record.

## 2026-11-23 — Testability closes the spec, not the code

`conform --coverage` counts every rule identifier in `spec/00`–`spec/06` and fails when one is neither exercised nor exempted with a reason. The exemption list (30 rules) is the first honest map of what this format cannot verify from a file: producer honesty, consumer caution, storage retention, key material.

**Lesson:** the exemptions are part of the standard's honesty, not a to-do list. Whenever a rule is exempted, the reason must say who the obligation falls on; "hard to test" is an admission that the rule is a preference and belongs in a SHOULD.

## 2026-11-23 — A bridge that applies by name is a trap

Applying the SemVer grammar whenever `scheme.name` is `semver` would have made `core` conformance stricter than `SCH-7` allows and retroactively invalidated labels a project already published. The fix was to make the bridge a claim — an extension key the record carries — so the rules bind only the records that asked for them.

**Lesson:** when an extension sharpens a core member, the sharpening must be opt-in and visible in the record. A rule that fires on a name rather than on a claim silently changes what an existing record means.

## 2026-11-23 — Adopting a foreign grammar costs two traps, not one

Implementing SemVer's grammar from the published pattern exposed two host-language traps: Python's `\d` accepts any Unicode decimal digit (matching `١.٢.٣`), and `$` matches before a trailing newline, so `"1.4.2\n"` passed an anchored `match`. Both were caught by testing against the official valid/invalid example list, not by reading the pattern.

**Lesson:** when a specification imports an external grammar, copy that standard's own conformance examples into the tests and run them before trusting the pattern. `re.ASCII` and `fullmatch` (or `\Z`) are the minimum defences in Python.

## 2026-11-24 — A citation is a claim like any other

The C2PA draft carried two confident, well-formatted section references that were simply wrong: "the active manifest is the last one whose content bindings validate" (§15.5.1 says the last manifest in the store) and "the manifest store is one of the exclusions" (exclusions are a mechanism the claim generator may use, and a manifest may carry no hard binding at all). Neither error would have been caught by any test in this repository — both were prose about a document we do not own.

**Lesson:** when a normative sentence summarises a foreign specification, open that specification and check the section before merging. A citation that looks precise is indistinguishable from a correct one until someone follows it.

## 2026-11-24 — ABNF and ecosystem disagree; the bridge must accept both

C2PA's ABNF for its URN allows only uppercase hex digits, yet the UUID string representations its own libraries produce (Java's `UUID.toString()`) are lowercase. A strict copy of the ABNF would reject pointers that real manifests carry. The same ABNF also allows colons inside the claim-generator component, so a regex that excludes them is silently over-strict.

**Lesson:** for a foreign identifier, the accept side is defined by what the foreign ecosystem emits, not only by its grammar. Read the ABNF, then look at what an implementation actually writes — and put both cases in accept vectors.

## 2026-11-24 — "Verbatim" is an untestable MUST

`C2P-2` originally required the URN to be "recorded verbatim". No vector can check that: verification needs the manifest, which the record validator never sees. The requirement is real, but it is a producer obligation, so it belongs in prose, not in a rule the coverage report counts as tested.

**Lesson:** any MUST whose truth depends on a document outside the record is a preference wearing a normative keyword. Keep the checkable shape as the rule; state the fidelity expectation as prose.

## 2026-11-24 — Three hashes, one byte sequence

The 111-byte `hello.txt` fixture hashes to `a370e4f1…` under SHA-256 (the digest), `affa1e6d…` under raw SHA-1 (used by nothing here) and `bad480af…` under SHA-1 of `blob 111\0` + bytes (the `cnt` SWHID, and what `git hash-object` prints). An identifier that looks like a hash can still be a hash of something else.

**Lesson:** before deciding whether two identifiers can ever substitute for each other, hash the same fixture every way the candidates allow and compare pre-images, not just algorithms. "Both are hashes of the content" is the sentence that produces records that verify wrong.

## 2026-11-24 — CON-19 recomputes digests, not every hash a vector carries

A vector's `fixture: true` check guards `artifact.digest`; it cannot recompute a SWHID, because that needs a different pre-image that the suite does not model. The base claim in `spec/vectors/swhid.json` is therefore a stored string, and only a unit test can keep it honest.

**Lesson:** when a bridge vector carries a foreign hash, add a test that rebuilds that hash from the fixture in the foreign standard's own way and asserts the vector's value. Otherwise the same staleness CON-19 exists to prevent simply moves one file over.

## 2026-11-24 — The right value for the wrong reason

The SPDX bridge is the first place where copying a foreign checksum into `artifact.digest` would produce the *correct* value in the ordinary case: a file element's `SHA256` is the same bytes under the same algorithm. Every other bridge refused the copy because it was obviously wrong (a SWHID hashes a different pre-image, a C2PA manifest is a different subject). Refusing a copy that would be numerically right is the harder discipline, because no test of the resulting record can tell it apart from a computed digest.

**Lesson:** the question is never "does this value match?" but "is this document entitled to state it?". When a foreign field happens to coincide with a local one, keep the local one computed from the bytes and make the coincidence a consumer's comparison — otherwise the record inherits a staleness it cannot detect.

## 2026-11-24 — A hash over hex text is not a hash over bytes

SPDX's package verification code (§7.9) is SHA-1 over the sorted concatenation of the files' SHA-1 *hex strings*. For the 111-byte fixture that is `SHA1("affa1e6d…5215286c") = 41b0f520…`, a value no algorithm applied to the bytes can produce. It looks like a content hash and is a hash of a set rendered as text.

**Lesson:** before treating any "checksum" as comparable to a digest, read what its pre-image is built from. Equal-length hex is not equal subject, and a set hashed as text is the case where the two diverge most quietly.


## 2026-11-25 — The storefront is the most-copied document, and no test reads prose

The README's Quick example showed `lineage.parents` as an array of strings and `state.transitions[].actor` as a string — two shapes the validator rejects — so the first record many readers would write was invalid by construction. `validate` reads JSON, `conform` reads vectors, and link checking reads only links: nothing was ever going to notice.

**Lesson:** the example on the front page is not prose, it is a template. Make it a record the repository already validates, and pin the copy with a test that fails on drift. A hand-written skeleton needs a second implementation of the format to stay true, and it never gets one.

## 2026-11-25 — Verify a defect report before acting on it

The previous run listed three broken shapes in the README. Two were real; the third — `recipe.tool` as an object — is exactly what `$defs/tool` allows, and "fixing" it would have broken a correct example. Reported defects are claims from a run that may have stopped early, not measurements.

**Lesson:** check each claimed defect against the schema or the tool before editing. An audit finding that is wrong is more expensive than one that is missing, because acting on it damages working text.

## 2026-11-25 — An uncommitted example is a claim, not a fact

`docs/adoption.md` and `examples/instruisto-release-copilot/` sat in the tree from the previous run with plausible digests. Re-downloading both release assets and recomputing their SHA-256 cost two minutes and turned "the guide says so" into "the bytes say so"; the digests happened to match, which is exactly why the habit is cheap and the alternative is not.

**Lesson:** before committing an example produced by an earlier run, re-derive its identity from the source. The expensive failure is not a wrong digest that gets caught — it is a wrong digest that gets published.

## 2026-11-26 — A tag the provider writes back is evidence, not a copy

The lyric block in the project's prompt file and the `USLT` frame Suno writes into the MP3 agree character for character in three of four takes, and the fourth carries the final `[Outro]` section twice. "The prompt is checkable against the artifact" was true enough to write and wrong as stated for one file in four.

**Lesson:** when a document compares a generator's output tag with the input that produced it, measure every artifact before claiming equality for a batch. State the comparison as evidence that can drift, not as a checksum that must match.

## 2026-11-26 — A command block is read from the directory it names

All three case studies ran `python3 tools/variorum.py` over paths relative to the adopter's repository — a directory that does not contain that tool. The block is correct only for a reader who happens to be standing in a second checkout, which is the one thing the prose never said.

**Lesson:** every shell block in a document must state the directory it assumes. When two repositories meet in one command, say which side the tool comes from; the paths already say which side the data is on.

## 2026-11-27 — A failing test and a passing vector can both be right

`ProvBridgeTests` failed because its helper put a record's sections inside the bridge's claim object, and `PROV-3` rejects exactly that. The vector exercising the same rule (`prov/claim-survives-a-full-projection`) had the correct shape and passed. The test was the defect; the rule was doing its job.

**Lesson:** when a unit test and a vector disagree about one rule, read both before editing either. The vector is the conformance contract; the test is a convenience built around it. Editing the validator to satisfy a badly built fixture turns a correct rule into a wrong one, and the suite would still be green.

## 2026-11-27 — `dict.get()` erases the difference between missing and null

`validate_semver_bridge` read `claim = extensions.get("variorum:semver")` and returned early on `None`, so a record carrying `"variorum:semver": null` skipped every SemVer rule — while `SEM-1` says "When present, its value MUST be an object" and the schema had always typed it as one. The four later bridges used `if KEY not in extensions` and were right for a reason nobody had written down.

**Lesson:** when a rule's trigger is presence, test membership, not a defaulted lookup. `.get()` returns `None` both for "the author never wrote the key" and for "the author wrote the key empty", and those are different claims; only one of them is silence.

## 2026-11-27 — An absence is not a claim

`REC-12` had no value for a build that fixes every vertex and no byte, so the adopter left the member out — and the record then said exactly as much as one whose producer never considered determinism. The measurement was real; the vocabulary had no room for it.

**Lesson:** a graded member with no value for the case the field exists for is not cautious, it is silent. When a measurement falls between the values, the missing value is the defect: add it, define the whole scale (the old values had never been defined either), and give the new grade its own basis — "the same content" is a different kind of claim from "the same bytes" and needs the normalization that makes it testable.

## 2026-11-27 — A SHOULD in prose is not a SHOULD in the schema

`schema/variorum.schema.json` enumerated `determinism` while `REC-12` said SHOULD. The reference tool warned; a standard JSON Schema validator rejected the same record. `CON-8` already said which behaviour was right, and nothing had ever loaded the schema to notice.

**Lesson:** a machine-readable contract that expresses a recommendation as an `enum` silently promotes it to a rule. Either the schema documents the vocabulary without asserting it, or the specification promotes the rule to a MUST — the middle is two implementations that disagree about a record neither of them has seen. And if the schema is part of the contract, a test must read it: a file no test loads drifts at the speed of its own edits.

## 2026-11-28 — A premise is not a decision

`STA-7` and `STA-9` made `draft` the only entry into a lifecycle: an empty transition list had to say `draft`, and the first transition had to start there. For a take a model returns complete, both routes were false — `draft` called finished work "in progress", and `candidate` could only be reached through a `draft → candidate` transition with an actor and a timestamp nobody made. The adopter chose silence, which was honest and gave up the section entirely.

**Lesson:** when a state machine has a single initial value, check whether it asserts the *absence of a decision* or a *fact about the work*. The first is a premise and needs no attestation; the second does, and forcing it into the initial slot makes every producer invent evidence. When the missing word names a production method (`generated`), the likely answer is not a new state but the section that already describes production (`recipe`, `producer`): a state named for how the bytes were made duplicates a fact in the one place whose subject is decisions.

## 2026-11-28 — A fixture that breaks two rules tests neither

`test_first_transition_must_start_at_draft` exercised `STA-9` with a `candidate → candidate` transition. `STA-10` rejects that edge on its own, so the test would have stayed green after the first-transition rule changed; it was asserting a coincidence. It now uses `approved → published`, an edge §5.4 allows, so only `STA-9` can fail it.

**Lesson:** a reject fixture must violate exactly the rule under test. When it breaks two, the test cannot say which one the implementation still enforces, and relaxing one leaves it green for the other — the same class of green as a vector that passes for the wrong reason.

## 2026-11-28 — An opt-out needs a denominator

`CON-9` let an implementation skip the bridge vectors it does not claim, and nothing required the report to say how many it skipped. A runner that skipped the vectors it failed produced the same `PASS` as one that skipped exactly the five bridges — the difference lived in a flag, not in the artifact anyone reads. The fix was not a line per skipped vector (144 lines restating public data) but a profile derived from the suite: per class, per bridge, plus one line reconciling the smallest claim with the total.

**Lesson:** when a rule lets an implementation skip something, the report must name what the skip excluded and under which rule. A green count over an unstated subset is not a weaker result — it is an untraceable one, and the argument that makes a rejection cite its rule applies to every number a report prints. Derive such counts from the artifact that defines them, never from a document that will be stale at the next edit.

## 2026-11-28 — An exemption about vectors is not an exemption from implementing the rule

`SPDX-7` was exempted from the suite because a vector describes one record and the comparison needs a record, a document and an artifact. The reason was true and was read as a description of the implementation: the reference tool also never opened an SPDX document, so a record could point at a bill of materials about different bytes and `validate` printed `OK`. The exemption is about what a *test* can decide, not about what the tool can do — the tool can hold three files even when a vector holds one.

**Lesson:** when a rule is exempted for "needs something a record does not carry", check whether the reference implementation has that something available anyway. If it does, the exemption is honest about the suite and a gap in the tool, and the gap is invisible precisely because the rule is normative and exempt. An exemption list is an inventory of what cannot be tested, never a list of what need not be implemented.

## 2026-11-28 — A section's prose can contradict its own rules, and no test reads prose

The SPDX bridge promised a local check "on a file element, and on a package that is a single blob" in §90.5, twenty lines below `SPDX-7`'s "When `element` names a package, no such comparison is defined". Both sentences were shipped for days. `tests/test_docs.py` checks links; nothing compares a section's summary with the rules it summarises, because the summary is prose and the rules are prose.

**Lesson:** when implementing a rule, read the surrounding rationale against the rule text. A summary that promises more than the rule licenses is where an implementation chooses the friendly reading — and the discrepancy is found by writing the code, not by reviewing the document. Fix the prose in the same commit, because the next reader will trust the paragraph they read first.

## 2026-11-29 — A partial list of differences reads as an exhaustive one

The CycloneDX bridge named `"1.6"` and `"1.7"` because the two published schemas agree on every member it reads, and §90.7 listed the differences it knew: `metadata.distributionConstraints`, two Streebog algorithms, and prose or a `deprecated` marker. Comparing the two schemas member by member found more — 1.7 also adds `component.isExternal`, `component.patentAssertions`, `component.versionRange` and root `citations`, and `refType` gained a `title` without being deprecated. The claim that mattered was true; the enumeration around it was not, and a reader would have taken it as complete.

**Lesson:** when a document says two standard editions are compatible and lists what changed, produce that list by comparing the schemas (or the normative text) programmatically, not from memory of the release notes. An incomplete list of differences is worse than no list, because it reads as the measurement it is not — and the same rule applies to the reason a closed value list exists: say what was checked, and check all of it.

## 2026-11-29 — A list corrected from memory is still a list from memory

The entry above was written when §90.7's enumeration of the 1.6/1.7 differences was widened once. It was still wrong: the correction had added the members under discussion, not the contents of the two documents. A mechanical walk of both published schemas found seventeen new definitions (patents, IKEv2, `citation`, `tlpClassification`, a shared `licensing` block, two cryptographic-asset references), twenty-five new properties and sixteen newly deprecated nodes — none of which the "corrected" list mentioned. The defect had survived its own repair, in the same section, under a paragraph that claimed a member-by-member comparison.

**Lesson:** widening a list without widening the method reproduces the defect the widening was meant to fix. When a sentence enumerates the differences between two versions of a foreign artifact, generate the list from the whole artifact — every definition, every property, every enumeration — and count the groups so a reader can check them. If the rule only needs a subset, scope the sentence ("among the members this bridge reads") and say where the full inventory lives; never let a partial list stand next to a claim of completeness.

## 2026-11-29 — A count of a growing file is a claim with a half-life

Eleven sentences described how many vectors a bridge group holds or how many carry its key: six changelog entries and five ADR consequences. Every one was wrong in at least one number. `spec/vectors/c2pa.json` was recorded as 19 at a commit that created the file with 17 — it has had one commit, so 19 was never true — and ten of the sentences said "each marked" beside a total, while each of the six groups carries one unclaimed control. The contradiction was in the same sentence: "18, each marked, plus one accept without the claim" cannot describe 18 vectors, and nobody noticed because no test reads prose.

**Lesson:** in prose, state a *delta* ("adds 18 vectors", "the suite moves to 229") or the *shape* ("every bridge vector carries the key, and one does not"), never a present-tense size of a file that keeps growing — a delta never goes stale. Keep the absolute size in exactly one table, derive it in a test, and reconcile it with the total another document states. And read the quantifier against the arithmetic you just wrote: "N, each X, plus one that is not X" is impossible, which makes the contradiction the cheapest detector available for a number nobody measured.

## 2026-11-29 — A count of a test class drifts the same way a count of vectors does

`CheckCyclonedxTests` was recorded as 22 tests in the same entry that added it, and the commit holds 23. The number was written by hand beside the class name, so nothing could fail; the suite total (205) happened to be right, which made the local error harder to see, not easier.

**Lesson:** a count written beside an artifact is only cheap when the artifact is frozen. A test class is not: it grows every time a refusal path is exercised. Describe the paths a class covers, not how many methods it has, unless the number is the point being measured — and when it is, derive it.

## 2026-11-30 — A declaration's denominator is what the vectors cite, not what the spec defines

ADR-0021 said "four of the 152 record rules are decided halfway by the schema and thirteen are not decided at all". The two sets were right; the denominator was not. The 152 is every rule the coverage contract counts, and 67 of them are never cited by a reject vector (21 only by accept vectors, 3 only by graph/JCS vectors, 43 not cited at all). Dividing 4 + 13 by it was arithmetic that could never reconcile. Measured per rule — for each rule a reject vector cites, does the schema reject every such vector? — the split is 85 = 68 complete + 4 halfway + 13 not at all, and 68 is exactly `SCHEMA_ENFORCED`.

**Lesson:** when a sentence divides one group by a total, name the group the denominator actually counts and check that the parts add up to it before shipping the sentence. "N of M rules" invites M = every rule in the spec; what a measurement covers is usually "every rule a reject vector cites". A split that does not sum to its stated denominator is the cheapest detectable defect in prose, the same way "N, each X, plus one that is not X" is — and here it survived because the two sets were individually correct. Derive the denominator in the same script that derives the parts.

## 2026-12-01 — A reference command that can never succeed is worse than a missing one

`variorum verify` was documented as a gap and behaved like misinformation: it imported `cryptography` when the package happened to be installed, then reported `ATT-0` — an identifier the specification has never defined — and returned early; without the package it reported `ATT-0` again; and for a record with no `attestation` it reported `ATT-1`, which constrains the member "when present" and says nothing about silence. There was no input for which the command could exit `0`, and its output cited a rule that does not exist.

**Lesson:** when a command is documented as "specified but not implemented", run it. If it invents a rule identifier or reports a violation the rule does not state, the gap has become a lie with a rule number attached, which is worse than an empty stub — a reader trusts a citation. Either implement the behaviour or make the command exit `2` saying it is not implemented, with no rule cited. And an optional dependency makes the answer depend on the machine, which is the one thing a reference implementation exists to prevent.

## 2026-12-01 — A command that writes the member a rule requires must validate a probe

`sign` refused every record that declared the `attestation` class, because `CON-6` requires a declared class to be backed by its member and the member was exactly what the command was about to add. The fix is not to relax `CON-6`: validate a copy carrying a shape-valid placeholder, and let every *other* rule decide. `ATT-6` removes the whole `attestation` member from the bytes being signed, so the placeholder cannot reach a signature.

**Lesson:** a command whose output satisfies a rule must check the record it will produce, not only the record it received — but the probe must differ from the input in exactly the one member the command writes, or it stops testing the record the user has. State that the stand-in is excluded from the signed bytes, because otherwise the next reader will assume the placeholder is being attested.

## 2026-12-01 — `json.dumps` is not JCS, and a comment cannot make it so

`canonicalise` was one line — `json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)` — with a comment claiming it matched RFC 8785 for the value types the format permits. It diverged exactly where a generative recipe puts data: `1e-07` where ECMAScript writes `1e-7`, an integer printed exactly where ECMAScript prints the double it parses to, and property names ordered by code point where §3.2.3 orders them as UTF-16 code units (the two disagree above U+FFFF). No fixture in the repository held a float or an astral name, so nothing failed until a second implementation signed the same record.

**Lesson:** a canonicalisation that signatures depend on is pinned to the RFC's own test table — RFC 8785 Appendix B's twenty-four rows — not to a stdlib call plus an argument in a comment. "Close enough for our data" is a rule the specification does not state and another implementation cannot see; the first record that meets a second implementation is where the divergence becomes a signature that verifies nowhere.

## 2026-12-01 — Fixing one member's `null` exposes the family

`ATT-1` read an explicit `null` as absence because `validate_attestation` used `.get()` and returned on `None`. The fix was a membership test. Measured immediately afterwards, `lineage`, `recipe`, `state`, `producer` and `extensions` all accept `null` with no error and no warning, while `LIN-1`, `REC-1`, `STA-1`, `ID-10` and `CORE-9` say "when present, MUST be an object" — the same defect, five sections over, found only because the first one was measured rather than patched in place.

**Lesson:** when a rule is about presence, audit every sibling member before declaring the class closed. The defect is in the shape of the check (`get()` returns `None` for missing and for null), not in the one section where it was noticed; a session that fixes only the reported member ships a repository that still has five of them, and the next report will look like a regression.

## 2026-12-01 — A manual exercise that mints keys in the checkout leaves secrets in the tree

A verification run created `.attest-check.gskFLG/` inside the repository with two private JWKs and several signed records. It was untracked, so `git status` showed it; a `git add -A` would have published the keys. The tool's own `keygen` writes `0600` and refuses to overwrite, and none of that helps if the directory holding the key is committed.

**Lesson:** any exercise that generates key material runs in the scratch directory, never in the checkout. If a tool's manual flow may leave an in-repo path, add the pattern to `.gitignore` in the same commit that introduces the flow, and read `git status` for untracked directories before staging — "untracked" is not "harmless".

## 2026-12-01 — A failure count is not a set of defects

A run ended with "7 failures with `jsonschema`, probably in `tests/test_schema_vectors.py`" and no diagnosis. Measured, all seven were `subTest` failures of one method — `VectorCountClaimTests.test_every_layout_row_states_the_files_size` — one per vector group that had grown; the schema module was green. `unittest` reports a subtest failure as its own `FAIL:` block and its own line in the final count, so "7 failures" said nothing about how many things were wrong.

**Lesson:** read the failing test's name before forming a theory about which module is at fault, and treat a bare failure count as a count of assertions, not of defects — `subTest` multiplies it. When a repository derives a count from the artifact that defines it, the first red after growing the artifact is *that* test, by design; the defect is the document nobody updated, not the code the theory points at. And a hypothesis written into a handoff ("probably in X") is a claim the next run must measure, exactly like a defect report.

## 2026-12-02 — A schema assertion with no rule behind it is invisible to the vectors

The published schema typed `artifact.name` as a non-empty string while `ID-6` calls the name informational, and `producer.software` as an object while `ID-12` is a SHOULD. Every accept vector uses an ordinary value in both members, so the suite was green while the schema rejected conformant records: mutating every member of every accept vector with one value of each JSON type measured 1,535 records the tool accepted and the schema rejected, and rejected outright the twelve new accept vectors — the ones pinning the freedoms it had taken away, every one a record the specification calls conformant.

**Lesson:** a second machine rendering of a contract is tested by mutating records the contract already accepts, not by re-running the vectors that agree with it. Ordinary values in accept vectors can only find under-strictness; over-strictness in a published schema hides exactly where the values are dull. And when the sweep finds an assertion the schema makes that a rule *does* state, correct the tool to enforce it — deleting every assertion the tool lacks also deletes the ones the specification needs, because the two kinds sit in one file. The distinction is not "does the tool check it?" but "does the rule say it?".

## 2026-12-02 — A count can be arithmetically right and still name the wrong set

ADR-0025 said the `HEAD` schema "rejected twelve accept vectors outright". Twelve was right; the set was not. `HEAD`'s own suite holds 69 accept vectors and its schema accepts every one of them (0 rejected). The twelve are the accept vectors added with the correction, each pinning a freedom the old schema had taken away; running the `HEAD` schema against the working tree's 81 accepts rejects exactly those twelve and no other. The sentence sat beside "14,885 mutations over 69 bases", so "at `HEAD`" read as governing both numbers, while the before-sweep was measured over `HEAD`'s vectors and the twelve over the working tree's.

**Lesson:** when one sentence carries two counts, check that both were taken over the same artifact, and name each set in the sentence ("twelve of the suite's accept vectors — the twelve added here"). Re-running the measurement from an exported source reproduces a number and can still move its referent; `git archive HEAD` plus the sweep script is cheap enough to be the default for any before/after claim an ADR rests on. The arithmetic matching is exactly what hides the mismatch.

## 2026-12-03 — A closed vocabulary has three renderings, and the prose was the unread one

`StateVocabularyTests` compared §5.2 with `STATES`; the other eight closed vocabularies of the format — scheme registry, lineage relations, recipe kinds, determinism grades, the transition matrix, attestation algorithms, producer kinds, conformance levels — lived in a prose table or an inline rule list and in a tool constant, and nothing compared them. `tests/test_schema.py` kept the schema and the tool in step, so the pair could drift from the specification together: the validator would accept exactly what the tool believed while the tables said something else.

**Lesson:** enumerate every closed vocabulary from the rule that defines it — a table, a matrix and an inline backticked list are three shapes and need three parsers — and pin each to its constant. A vocabulary is not tested because its section has a test: each one is a separate pair, and the one test the repository had was the exception that hid the rule. The same holds for a document family's internal cross-references: `§90.N` is this repository's own numbering and can be checked mechanically, while foreign citations (`§6.6.1.16`) cannot — say which is which in the test's docstring so the next reader does not widen it into noise.

## 2026-12-03 — An implementation rule gets no vector; it gets every vector

`CON-11` forbids citing a rule the specification does not define, and `CON-12` forbids altering the record while judging it. No single record vector can decide either: both are about the tool's behaviour over all inputs, and the tool once reported `ATT-0`, an identifier nobody had defined, on every path. `ReferenceImplementationTests` runs `validate_record` over every record vector (with its fixture) and every shipped example, collects every rule reported and compares it with every rule paragraph in `spec/` — the `CON` rules included, which the coverage scanner omits by design — and deep-copies each record before validating and compares it afterwards.

**Lesson:** when a rule binds the implementation rather than a record, the unit of evidence is the whole corpus the repository ships, not a fixture. Collect the property over every record the suite owns and assert it once; a test over one crafted input proves only the crafted path, which is the path a defect is least likely to take.

## 2026-12-03 — A report whose parts can exceed its denominator is hiding an overlap

`conform --coverage` printed `110/152 rules referenced, 43 exempt, 0 uncovered` — three correct counts and an impossible sentence, because 110 + 43 = 153 for 152 defined rules. The three were computed as independent answers: `len(defined & referenced)`, `len(set(exemptions) & defined)` and a subtraction for `uncovered`. A rule cited by a vector *and* listed as exempt therefore counted twice, and the subtraction could not notice. `ID-6` was that rule: exempted with the reason that no record can demonstrate it, until ADR-0025 gave it its first vector (`identity/artifact-name-is-informational`, an **accept**) and the exemption stayed behind.

**Lesson:** when a report prints parts of a whole, compute them as a partition — each element in exactly one bucket — and let a test assert the parts against the denominator. Independent expressions can each be right while the sentence they form is arithmetically impossible, and the reader who notices is the one doing work the tool should do. The second half is the list's own semantics: an exemption is a claim that *no record can decide the rule*, so the event that falsifies it (a vector citing it, accept or reject) belongs in the same check that counts exemptions. A list expected to shrink needs a mechanism that retires entries at the moment they stop being true; a convention that someone remembers is what let a reason stay false for the whole life of the vector that refuted it.

## 2026-12-03 — An exemption goes stale when the tool grows, not only when a vector arrives

ADR-0026 made a vector that cites an exempt rule a `CON-25` failure, and every one of the remaining 42 passed it. But `SWH-7`'s reason — "the record validator never sees the artifact's bytes, so it cannot recompute a content's SWHID" — was falsified by the tool itself: `validate --artifact` had been opening that file for `ID-3` and `ID-4` for many releases, and a record with the right digest and a `cnt` claim of forty zeroes printed `OK`. No vector could fire, because the group carried no artifact until the rule was performed.

**Lesson:** an exemption is a claim about what the implementation cannot do, so the event that falsifies it can be a capability added for another rule. When a reason says "the tool holds no X", name the X and ask on every audit whether some command now holds it — and when a command already opens the file a rule needs, the exemption is a gap in the implementation wearing the suite's name.

## 2026-12-03 — A classification kept in prose cannot be audited; keep it in the entry

The audit of 42 free-text reasons produced a judgement that would be stale at the next edit. The fix was not an audit document but a token: every reason now opens with one of six grounds, the file reads as its own classification, and `load_exemptions` fails a reason that names none. CON-25 had also enumerated four obligations while the file held six kinds — three construction impossibilities and six definitions had no word, so the only way to comply was to write a false sentence.

**Lesson:** when the honesty of a list is itself a rule, put the classification in the entry's first token and give the tool something to parse. A prose audit restates facts that live in the file and drifts from them silently; and a vocabulary narrower than the population it governs turns compliance into mislabelling, which is the one defect a file about honesty cannot afford.

## 2026-12-03 — To prove an "every value is used" test bites, remove every use, not one

`test_every_ground_is_used_at_least_once` compares the set of grounds the reasons use with the six the table defines. Reclassifying one `definition` reason as `storage` left five others, and the test passed; moving all six failed it. The test was right and the first proof was mistaken.

**Lesson:** a bite proof for a set-equality test must empty the population, not move one member of it. When a mutation "passes", check whether it changed the property the test asserts before concluding the test is weak — and prefer the mutation that removes the whole class, because that is the change a real defect would make.

## 2026-12-04 — A normative keyword outside a rule paragraph is an obligation no mechanism can see

`CON-24` counts rule *identifiers*, and the coverage contract references or exempts identifiers; neither reads a paragraph. A block-by-block scan of `spec/00`–`06` found nine blocks carrying an RFC 2119 keyword outside a rule paragraph, five of them an obligation no rule stated — including the format's only clause that verification fails when the bytes and the digest disagree, buried in a numbered step of §6.4.

**Lesson:** when the contract counts identifiers, scan the prose for the keywords themselves — fenced blocks excluded, a list item joined with its continuation lines — and treat every hit as either a rule to name or a restatement to cite. A procedure's steps are applications of rules stated elsewhere: cite `ID-3`, `ATT-6`, `ATT-8` there rather than letting a step carry a MUST of its own, because a step has no identifier and a MUST without one is invisible to every vector and every exemption. And a keyword addressed to the standard itself ("adopting must not require…") has no bearer; write it as a property, not an obligation.

## 2026-12-04 — A split re-derived correctly can still leave the total wrong

The audit's ADR, changelog and test docstring said **eight** blocks carried a keyword outside a rule paragraph. Re-measured with the test's own scanner: nine. The docstring's split (five obligations plus four other) was right and its total wrong; the ADR had both off. The total had been written from a running count of findings, and the split overlapped where §6.4 spans its lead and its first step — two blocks, one obligation.

**Lesson:** when a sentence states both a split and a total, derive both in one pass and print them together; a total written by hand beside a measured split is the number nobody re-runs. When two blocks carry one obligation, count blocks and obligations separately and say which each number is — the overlap is where an off-by-one hides, and it looks like arithmetic rather than a defect.

## 2026-12-04 — A command can perform a rule and print another rule's identifier

The changelog and the `ATT-13` exemption first said `variorum verify --artifact` "performs `ATT-13`". Measured: it exits `1` before any key is read, printing `[ID-3] artifact digest mismatch` with both digests. The comparison `ATT-13` requires is performed, and the finding cites `ID-3`, the rule that defines the digest — one rule implemented, another rule's name in the output.

**Lesson:** when a document says a command performs a rule, run the command and quote the identifier it actually prints. "Performs X" and "reports X" are different claims, and a reader who greps the output for X's identifier finds nothing — which reads as a missing implementation rather than a naming choice. State both: what was done, and which rule the finding cites.

## 2026-12-04 — An exclusion with a reason is still an exclusion

ADR-0029 left the six bridge documents out of the prose scan with a correct reason — they quote C2PA's, SPDX's and SWHID's normative text, and a lint that flagged a foreign MUST would teach authors to mangle the quotation — and the reason covered far more than quotations: measured, fifteen blocks carried a keyword no rule could cite, five of them foreign and ten of them this document's own.

**Lesson:** a blanket exclusion justified by the hardest case in the set excuses every easier case beside it. When the reason protects one shape, make the scan able to see that shape — here, a blockquote marking a quotation — and leave the rest of the document inside the check. "The lint would be wrong about X" is an argument for a marker, not for silence about Y.

## 2026-12-04 — A citation licenses the paragraph, not the sentence

`spec/90-extensions/README.md` read "it may not redefine a core member (`CORE-11`) and may not add a MUST to a core section": the first clause cites a rule, and that citation let the second pass the scan although no rule states it and the MUST there is a noun. The same weakness applies to the new bridge scan and to the one ADR-0029 shipped for `spec/00`–`06`.

**Lesson:** when the unit of a prose check is the paragraph, one citation anywhere in it covers every keyword in it. Keep such paragraphs short enough to review sentence by sentence, and read "it passes the scan" as saying nothing about the sentence in front of you — the scan finds a keyword with no rule in the paragraph, not a claim with no rule behind it.

## 2026-12-05 — A declaration that says "the rules X decides" needs a test for the converse

`SCHEMA_ENFORCED` declares the rules the schema decides completely, and two tests guarded it: every declared rule is cited by a reject vector, and every reject vector citing a declared rule is rejected. Both ask whether the declaration is *sound*; neither asks whether it is *complete*, so `REC-9` — decided by the `prompt` string the schema types, its only reject vector writing a list — was decided completely and absent from the declaration for as long as the declaration existed. Nothing failed, and the omission made every document that cites the count understate the schema by one. The converse test is a loop and a set difference: compute the complete set from the suite, and fail on what the declaration omits.

**Lesson:** a hand-maintained list that claims to be "the set of X" needs a test that recomputes the set, not only tests that each member is valid. Soundness tests pass forever while a list under-claims, and the missing direction is exactly the one nobody notices, because the result is a smaller number that reads as caution.

## 2026-12-05 — A split carried forward from an ADR is a measurement with a date

ADR-0021 measured "85 reject-cited record rules = 68 complete + 4 halfway + 13 not at all" at 226 record vectors. ADR-0031, written later over 267, said the correction "becomes 87 = 70 complete + 4 halfway + 13 not at all" — the old denominator plus the two rules the new work declared, and the old halfway set carried along. Measured, the reject-cited set was 91, the complete 71 and the halfway 7: the suite had grown, three rules had moved into halfway with ADR-0025's vectors, and the declaration had a hole (`REC-9`). Every individual edit was defensible; the sum described no version of the suite.

**Lesson:** when an ADR states a split over a population that grows, the next session re-derives the split from the artifacts before extending it. "Old total + what I added" is arithmetic over two different suites, and the parts can each be right while the whole is a claim about a repository that never existed. Derive the denominator in the same script that computes the parts, and name the date of every count that is inherited.

## 2026-12-05 — A rule's family is not its subject, and a prefix is not a definition

`spec_rule_ids` excluded the `CON` family by prefix, with a reason that was true of most of the section: implementation and suite rules, verified by the runner rather than by a vector. But `CON-5` and `CON-6` sit in §7.2 under "Record conformance", shape the declaration a record makes about itself, and were already decided by nine vectors and the published schema. The exclusion had made them invisible to the coverage contract for as long as it existed, and the same prefix filter made the scanner count *mentions* of record families rather than *definitions*, because a pattern cannot tell a rule from a citation.

**Lesson:** a filter by name is a guess about a document's structure, and a document can put a member of the excluded class in the included section. When a scanner excludes a whole family, enumerate what the family actually contains against the section that governs it — and count the unit the contract names (a rule paragraph), never a token that appears both as a definition and as a citation.

## 2026-12-05 — A reader of a broken record cannot share the validator's assumptions

`show` and `graph` read `artifact`, `scheme`, `state`, `lineage` and `recipe` directly — `record.get("artifact", {}).get("name")`, `lineage.get("parents")` — because the rules require those members to be objects, which is true of every record the tool accepts and false of every record a person actually runs `show` on. The sweep (every member of every vector record overwritten with thirteen values, both commands) measured 7,179 crashes over 104,728 calls at ten sites, every one on a record `validate` rejects and none on the 6,736 calls whose mutated record it accepts; a file whose JSON is not an object crashed both commands at `record.get`.

**Lesson:** a command whose job is to inspect a possibly-broken input cannot inherit the validator's assumption that the input is well-formed — the invalid records are the population it serves, and a stack trace says less than the sentence it replaced. Measure the property over every mutation of the corpus, as the schema sweep does, rather than over one crafted shape; keep the marker for "present but unreadable" distinct from the one for "absent", because silence reads as absence and presence is the key; and put the guard in one shared helper (`object_member`/`array_member`), since a guard written at each call site is the shape that left ten.

## 2026-12-06 — A writer with a hard-coded history is a stale copy of the state machine

`stamp` composed `state` as `draft → <state>` for every state except `draft`, which was right when `draft` was the only premise. ADR-0017 added `candidate` as a premise and the edges out of it; the matrix moved and the command did not, so `--state approved`, `published`, `rejected` and `superseded` wrote records `validate` refuses with `[STA-10]` — the command emitting input its own validator rejects. Two more inputs (`--scheme 'Bad Name' 1.0`, `--parent not-an-id`) were written verbatim into records the rules reject. The command had no test, which is why 321 passing tests never touched it.

**Lesson:** when a rule table is normative, code that walks it must read it, not restate a row of it — the run should be searched over `LEGAL_TRANSITIONS`/`INITIAL_STATES` so the next edit to §5.4 moves the command in the same commit. And a command that composes input for the validator needs the same probe its siblings have: validate the record it is about to write, print a warning and write it, or print the rule and write nothing. The writer is the first place a changed rule becomes a silent producer of invalid files, and it is exactly the code a suite of reader and validator tests never reaches; ask of every command that writes a file which rule its output must satisfy, and whether anything runs it.

## 2026-12-06 — A refusal has a shape, and a fixture can measure the wrong branch

Every reader refused a path that is not a file and a file that is not JSON in the tool's own voice, and ADR-0032 extended the discipline to a member a reader cannot read; two refusals stayed outside it — bytes that are not UTF-8, and a mode that denies the open — because each reader called `Path.read_text` itself. Measured over fifteen shapes, thirteen ended in a traceback and two in a codec message with no path, and the same "cannot read the key" answered three ways depending on which exception escaped first. The first sweep also reported `verify` as pathless for the wrong reason: the command answers `no attestation to verify` before it reads any key, so a key fixture alone never reached the decode and the row described a different code path.

**Lesson:** a reference implementation's error message is part of the format's usability — a stack trace names the exception, not the file, and the file is what the person can act on. Build the sentence once (`unreadable_sentence`: path, what failed, an em dash and the reason) and let each caller map it to the contract it already has, rather than catching at each of the eleven call sites the next reader will forget. And when a shape is measured through a command, check that the fixture reaches the branch under test: a precondition that answers earlier (`no attestation`, an empty list, a missing flag) makes the row measure the precondition, not the defect — the number looks right and describes another code path.

## 2026-12-06 — A command that edits its input inherits assumptions the validator does not

`sign` validates the record and then re-validates a copy carrying the placeholder signature it is about to write, because a record declaring the `attestation` class cannot satisfy `CON-6` before the member exists. The probe deep-copies the record and rewrites a member, so over a list, a string, a number, `null` or a boolean it raised a `TypeError` — five shapes, five tracebacks, in the one command that writes a file, over exactly the input a person runs the tool on while repairing it. Every other command answered the same shapes: readers had been through ADR-0032 and ADR-0034, `validate` reports `[CORE-1]` by design, and `digest`/`stamp` treat the file as an artifact. A sweep of nine commands against eight shapes — 72 calls — made the exception visible; reading the command alone would not have, because the crash lives in a helper the command calls after the validator has already said the record is broken.

**Lesson:** a command that edits its input is the place where a rule's precondition becomes a crash, because it acts on the record *after* the validator has reported it malformed. Measure a new command against the cross-product of every command and every malformed shape, not against the shapes the validator is expected to see — the validator's own tests never reach the branch after it returns. And when a refusal path already exists ("print the rule, decline, exit, write nothing"), extend it instead of inventing a second message: the rule identifier is the answer the rest of the tool already gives for the same bytes.

## 2026-12-07 — A decoder that rejects malformed encodings says nothing about the algebra it admits

`ed25519_verify` refused every non-canonical encoding and then checked `[S]B = R + [k]A` against whatever canonical point it had decoded. The identity has a canonical encoding, and with it as the public key the equation holds for `(R = identity, S = 0)` over every message: the tool printed `OK — 1 attestation(s) verified` and exited `0` for a signature nobody made, with no private key involved. The order-two point (`y = p − 1`) behaves the same for the messages whose challenge under that key is even, so the defect is a class of keys, not one value. Every existing test fed the decoder bytes; none fed the equation a key whose order divides the cofactor.

**Lesson:** a decoder's reject vectors test the shape of a key, not its order. For any signature scheme, enumerate the degenerate points the group admits — the neutral element and every point whose order divides the cofactor — and assert the primitive refuses them before the equation. Probe a handful of messages rather than one, because a small-order key can accept a subset (the order-two point accepted four of five, every message whose challenge under that key was even) and a single accepted case understates the class. Then measure the forged record through the command: "the primitive returns `False`" and "the CLI refuses and exits `1`" are two claims, and the second is the one a reader trusts.

## 2026-12-08 — The stdlib parser is a format nobody wrote down

`json.loads` accepts three documents that no reader can hold one value for: `NaN`/`Infinity`/`-Infinity`, which RFC 8259's grammar has no production for; a string decoded from an escape like `"\ud800"` into a lone surrogate (I-JSON forbids it, RFC 7493 §2.1, and UTF-8 cannot encode it) or a noncharacter (which UTF-8 encodes without complaint); and an object that repeats a member name, whose value RFC 8259 §4 leaves to the receiver. `validate` said `OK` to all three. `verify` tracebacked over the first two, and over the third printed `OK — 1 attestation(s) verified` and exited `0`, because the signature was computed over the JCS bytes of the record the *last-wins* parser imagined — a reader that keeps the first value holds a different record under the same signature, and no key is needed to produce the file. Only the first shape was already forbidden: a file that is not JSON is not a JSON object (`CORE-1`). The other two were valid UTF-8 and valid JSON, and no rule said otherwise.

**Lesson:** a language's default parser is an implicit format, and where a signature covers canonical bytes it is part of the contract. Every shape the canonicaliser's input language forbids (here I-JSON, required by RFC 8785 §3.1) must be refused *before* the value reaches a rule, because the validator cannot see a repetition — parsing already collapsed it. Put the refusal in one parser every reader calls, give the shape a rule id so the coverage contract can see it, and let each caller map the error to the exit code it already has. Then measure through the command, not only at the primitive: "`validate` says `OK`" and "`verify` says `OK`" are two claims, and the second was false while the first was true.

## 2026-12-08 — A rule that imports a term implements the term, or it implements a spelling

`CORE-5` said "an RFC 3339 timestamp" and no document defined the term. Both renderings carried the same pattern — fourteen digits and a separator — so `2026-13-45T99:99:99Z`, `2026-00-00T00:00:00Z`, `2026-02-30T00:00:00Z`, `24:00`, `+24:00` and a second of 60 at noon all printed `OK`, while `2026-12-08t12:00:00z` was refused although §5.6's Note permits it. The RFC keeps its numeric ranges in an ABNF *comment* and its calendar in a table, so a reader who copies the production gets the shape and not the meaning — and a shape is exactly what a regular expression is good at.

**Lesson:** when a normative rule names a foreign type ("an RFC 3339 timestamp", "an absolute URI", "a UUID"), the import is the whole definition, including the parts the foreign document puts in comments, tables and appendices. Write the term into the terminology section so the rule has a subject, let the pattern decide only what a regular expression can decide (layout and ranges), and give the rest a function with a name — `timestamp_problem` — that reports *which* field is wrong. Then measure the direction the schema forbids: a pattern that refuses an input the foreign grammar permits (lower case) is as wrong as one that accepts an impossible instant, and `CON-30` makes the first direction a rule.

## 2026-12-08 — A foreign standard's "to date" is a history, not a range

§5.7 says a leap second occurs "at the end of months in which a leap second occurs -- to date: June … or December", and the first implementation of the calendar read that as the set of months. Appendix D, four pages later, states the opportunities: "first preference is given to the opportunities at the end of December and June, and second preference to those at the end of March and September." Measured, the implementation refused `2026-03-31T23:59:60Z` and `2026-09-30T23:59:60Z` — strings RFC 3339 permits — which is the over-strict direction `CON-30` forbids, and the same class as the lower-case row found an hour earlier.

**Lesson:** when a rule's value set comes from a foreign document, read every place that document states the set, not the first sentence that looks like an enumeration: "to date", "for example" and "typically" report the history, and the appendix or the table is the rule. Pin the set by measuring the whole domain — the twelve months, every state, every relation — rather than by restating it in a test, so a set that is too small fails by naming the members it excludes. Two over-strictness defects in one change is evidence that the direction is worth a dedicated probe of the accepted inputs, not only of the rejected ones.

## 2026-12-09 — "N of the M" over a repeated token counts occurrences, not distinct values

ADR-0039 said "five of the six bare ones are also numbers this repository defines", and listed three: `§5.6`, `§4.3` and `§2.3`. Measured, the six bare occurrences are `§5.6` twice, `§5.7` twice, `§4.3` and `§2.3` — so four occurrences, three distinct numbers, and the two `§5.7` occurrences name no heading here. The ADR's own enumeration was right and its count was wrong; the sentence held both, and nobody had added them up. The same census that produced the six also produced the 27, the 14 and the 1, so the numbers came from one pass and the one that went wrong was written by hand beside its own list.

**Lesson:** when a sentence says "N of the M" about a token that can repeat, count occurrences in the same pass that prints the members, and read the enumeration against the number — three names cannot be five occurrences unless two are said to repeat. Keep "occurrences" and "distinct values" as separate counts in the sentence ("four occurrences, three distinct numbers"), because the two are both true and only one of them is what the reader will recount. The cheapest detector is the sentence itself: if its list has three items and its number is five, it is wrong before any measurement.

## 2026-12-09 — A report line that partitions a total is checked by adding it up

The 2026-12-08 handoff said `conform --coverage --verbose` closed at "core 210 (94 + 116) … 94 of 279 run and 184 skipped". The tool at that commit prints core **211 (95 + 116)** and **95 of 279 run, 184 skipped**; 94 + 184 = 278 for a suite of 279, which the line itself made visible. The two counts had been copied from a run whose profile was one vector smaller, and the total beside them was not re-added.

**Lesson:** a report line whose numbers are a partition — "N of M run, K skipped", "covered + exempt + uncovered" — can be checked with one addition, and that addition is cheaper than re-running the tool. Do it before the numbers enter a document, and when a later session re-measures them, correct the old entry with an annotation rather than a silent rewrite: the historical number is evidence of what that session believed, and the annotation is what tells the next reader which one to trust.

## 2026-12-09 — A canonical form's input constraints are rules about the bytes, not about the document

`ATT-6` signs the JCS bytes, and RFC 8785 §3.1 requires the data to be adapted for I-JSON — including "JSON number data MUST be expressible as IEEE 754 double-precision values". A record with `"probe:x": 1e400` therefore has no bytes to sign, while RFC 7493 §2.2 states the same range as a **SHOULD NOT**, so a `core` record may legally carry the number. Measured at `776475c`: `validate` printed `OK — record conforms (core, attestation)` over exactly such a record and `verify` ended in a `ValueError` out of `_jcs_number`, exit `1` as a stack trace.

**Lesson:** when a rule imports a canonicalisation, the canonicalisation's *input* constraints bind the bytes that rule produces, not the record as a whole — and the two levels can disagree on purpose (`MUST` for the signed bytes because JCS says so, `SHOULD` for the document because I-JSON says so). Read both levels of the foreign document before writing the rule: §3.1 and §3.2.2.3 of RFC 8785 carry the MUST, §2.2 of RFC 7493 carries the SHOULD, and a validator that applies the MUST to the document breaks `CON-8` while one that applies the SHOULD to the bytes reports `OK` over a signature that cannot be recomputed. The finding belongs to the rule that names the bytes, and the class without that rule stays legal.

## 2026-12-09 — A serialiser's refusal names a value; a validator that runs it must name the path

`_jcs_number` raises `ValueError("<a 400-digit integer> is outside the range ECMAScript can represent")` and, for a non-finite float, the RFC's sentence about `NaN`/`Infinity`. Both reach a person through `sign` as one line with no file, and through `verify` as a traceback. `unrepresentable_number(value, path)` walks the record — minus `attestation`, which `ATT-6` removes — before `canonicalise` runs, so the refusal reads `extensions.probe:x` or `extensions.x[1].y`.

**Lesson:** a serialiser is written to reject a value and has no idea where in the document it came from; every caller that turns its exception into a verdict for a file must therefore locate the failure first, in one function shared by the validator, the signer, the verifier and the suite loader. And the walk has to mirror the rule's own transformation (here, dropping the member `ATT-6` drops), because a check over a different document reports a number the signature never covers.

## 2026-12-09 — A guard behind another guard has no witness through the command

The same shape is refused in `validate_attestation` and again in `verify_attestation`, so `command_verify` reaches the answer through `validate_record` before the second guard runs. Removing the second guard failed only the unit-level test; the CLI test still passed, because it never reaches the branch through the command. A session measuring "does the command still refuse?" would have called the guard unnecessary.

**Lesson:** when a defect is repaired at two layers, the outer layer hides the inner one from every measurement made through the CLI, and a bite proof run only there proves the outer layer. Measure each guard at the layer that holds it — the function test for the primitive's own answer, the command test for the user-visible one — and state in the ADR which layer the command actually exercises, so the reader does not mistake a defensive duplicate for dead code.

## 2026-12-09 — A command measured on its happy path carries every failure of its output path

ADR-0034 gave every *reader* one sentence naming a file it cannot open; nothing had ever measured the *writers*, and all three commands that write a file called `Path.write_text` or `os.open` bare. Measured over thirteen shapes — a parent directory that does not exist, a parent that is a file, a directory that denies the create, a target that is a directory, a record made read-only — **twelve ended in a traceback**. A defect class closed on one side of a disk says nothing about the other: the read side was audited through every reader and the write side had never been exercised, in the same repository, for many releases.

**Lesson:** when a discipline is established for inputs, enumerate the outputs in the same pass and measure them against the same shapes. The failure modes of a write are the mirror image of a read's — a missing parent where a read meets a missing file, a parent that is not a directory, a denied mode, a target that is a directory — and each is one `OSError` that a command running only on the happy path never meets. Build the sentence once per direction (`unreadable_sentence`, `unwritable_sentence`), route every call site through one function, and let each command keep the exit code it already uses.

## 2026-12-09 — An existence check cannot answer whether a path can be created

`keygen --public-out` checked `published.exists()` before writing the private key, with a comment saying a keygen must not leave a private key behind — and then wrote the private key, printed its success line, and tracebacked on the public half whose parent directory did not exist. The pre-check was true to its question and the wrong question: "the file exists" and "the path can be created" are different properties, and only the create can answer the second.

**Lesson:** a pre-flight check on a path may only assert what it measures (`exists`, `is_file`), never the property that matters (`creatable`, `writable`); the operation that matters is the authority and the one whose failure must be reported. When a command writes two files that belong together, create both before writing either — that is the only ordering in which "nothing was written" is true when the second fails — and remove an empty file you created rather than leaving half a key on disk. A partial secret is worse than no secret.

## 2026-12-09 — A bite proof must target the sentence's own guard, and the same block can appear twice

Reverting `write_text_file`'s catch, the private half's create guard and the discard call each failed the tests it was supposed to fail; the first attempt at the `stamp` and `sign` guards mutated a block that occurs twice (both commands share the try/except skeleton) and the mutation script's uniqueness assertion caught it before a false green. With the surrounding line included — the target computation, which differs — each failed four tests. Restoring from a scratch copy and comparing hashes after every mutation kept the tool byte-identical (`a553c628…`).

**Lesson:** when two call sites share a code shape, a text mutation keyed on the shared block mutates both or neither; include the unique context (here the line that computes the path) so the proof measures one guard. And treat a bite proof that unexpectedly passes as a defect in the proof, not as evidence of a weak test: check that the mutation applied where you think it did before concluding anything about the code.

## 2026-12-10 — A message helper without the identifier it names leaves every caller's context behind

`load_jwk` refused a file that is not one Ed25519 key with a sentence beginning with the path, and `_ed25519_member` — the one reader that turns `x` or `d` into bytes — raised three sentences that named the member and never the file. It was called from `load_verification_key` and `load_signing_key`, both of which held the path and could not pass it: the helper had no parameter for it. Measured through the CLI, ten shapes printed the same three pathless messages across `verify` and `sign`, and `verify` holding a good key and a broken one could not say which had failed.

**Lesson:** a helper that formats a message needs every identifier the reader will act on as an explicit parameter, even when its immediate caller does not print it — the alternative is that two loaders with the path in hand produce a sentence about a value nobody can locate. When a file has one loader with several refusal sites, measure *every* site through the command with a distinct malformed file each: the ones that already name the path are the control that tells you the family under measure is the member shapes and not the file shapes.

## 2026-12-10 — A mutation proof can run against bytecode of the previous mutation

The bite proof for the three member messages removed `{source}: ` from each in turn — ten characters every time — so each mutated file had the same size, and the writes fell within the same second. CPython validates a `.pyc` by source size and mtime, so the second and third runs imported the first mutation's bytecode: the proof reported 5/5/5 failures, and all three failure lists named the first message, which is the tell. Clearing `tools/__pycache__` between mutations produced 5/2/5 with each list naming its own branch.

**Lesson:** a mutation proof that edits text in place must clear the bytecode cache between mutations, or vary the file's length, because a compiler cache keyed on size and a one-second mtime cannot tell two same-length edits apart. And read the failure *messages*, not only the counts: three identical counts with three identical messages is one mutation measured three times, which is the same class of green as a vector that passes for the wrong reason — the defect was in the proof, and the number that looked plausible was the thing hiding it.

## 2026-12-10 — A reader's sweep covers the members it reads, and silence about a present member is the same defect

ADR-0032 measured `show` and `graph` over every mutation of every vector record, and every crash it found was at a member the readers already looked at. The sweep could not see `attestation`: `show` never read it, so a record signed by the tool's own `sign` printed a summary with no mention of the signature, and `attestation: "signed by cazucito"` printed the same summary with no marker while every other wrong-shaped member is named `(not an object)`. The mutation sweep had replaced `attestation` with thirteen values and nothing failed, because a member no code path touches cannot crash.

**Lesson:** a command that summarises a record owes a line for every member it could render, not only for the members it already reads — a member the code never looks at is invisible both to a mutation sweep and to the reader, who takes silence for absence. When the contract is "print what can be read, name what cannot", enumerate the members from the format's own table (§5's rows) and ask of each whether the command would tell a person it is there. And mark a shape the reader cannot read in the specification's own words (`ATT-1`'s "object or array of objects"), because a marker that invents a vocabulary becomes a second definition no rule and no test owns.

## 2026-12-10 — A version member read for its shape is not a version

`CORE-2` required `variorum` to be `<major>.<minor>`, and every command then applied this repository's rules whatever version the record named. `validate` printed `OK — record conforms to Variorum 9.9` for a format nobody has defined, `sign` signed such a record and `verify` certified the signature, `check-spdx` performed its comparison, and `show` — which renders every other member — never printed the version at all. The value was read twice in the whole tool: printed back by the success line, and shape-checked by the validator.

**Lesson:** when a format makes each document carry the version of the rules that decide it, that member is a dispatch key, not an annotation. Checking its shape answers a different question (`CORE-2`'s) from checking whether the implementation holds those rules, and the gap is invisible through the CLI because the tool's own spec version sits in the output: a wrong certification reads like a correct one. Put the refusal in every command that judges a record (not in the readers that only render), state it as an implementation rule so the coverage contract — which counts the rules that constrain a record — does not move, leave a malformed value to the shape rule rather than answering "cannot judge" for it, and render the version first in a summary so the reader sees which rules produced the lines below it.

## 2026-12-11 — A summary's silences are measured by the format's own member list, not by the sweep

`show` never read `producer`: the shipped example carried `{"name": "cazucito", "kind": "human"}` and printed five lines without it, and eleven shapes of the member — including the string `"cazucito"`, which `validate` refuses with `[ID-10]` — produced a byte-identical summary. The sweep that found ADR-0032's crashes could not see it, because it mutates members the code already reads and a member no path touches cannot crash; ADR-0043 had found `attestation` the same way, one member at a time, and the lesson had been written down without being turned into a mechanism.

**Lesson:** when a command summarises a document, the list of what it owes a line to is the document's own structure table, not the members the code happens to read — so parse that table in the test and make it the denominator. Assert two directions: every member the table names (minus the ones a rule forbids interpreting, here `extensions` under `CORE-16`) has an entry, and every entry, when present, changes the output and produces its label's line. A hand-written list of "members to render" reproduces the defect the moment the format grows; the table cannot. And keep the reader a reader: an unknown value prints as written (`(robot)`), because the claim and the verdict belong to different commands.
