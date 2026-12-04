# ADR-0028 — `SWH-7` is performed by `validate --artifact`

**Status:** accepted
**Date:** 2026-12-03

## Context

`SWH-7` is a consumer rule:

> A consumer that holds both the artifact and a claim whose SWHID has object type `cnt` MUST recompute the SWHID from the bytes — the SHA-1 of `blob <size>`, a NUL byte and the bytes (§5.2) — and MUST report a mismatch between the record and the artifact rather than silently preferring one of them.

Its exemption said: "A consumer obligation that needs the artifact's bytes: the record validator never sees them, so it cannot recompute a content's SWHID or detect a claim that disagrees with the file." Both clauses were false, and had been for as long as the tool has had `--artifact`:

- **"the record validator never sees them."** `validate --artifact <file>` opens the artifact and recomputes its SHA-256 to decide `ID-3`, and its size to decide `ID-4`. That is the same file, in the same command, in the same run.
- **"it cannot recompute a content's SWHID."** A `cnt` SWHID is `SHA-1("blob <size>" + NUL + bytes)` — one streaming pass, standard library, the pre-image the bridge's own §90.3 already writes out. `git hash-object` prints the same digits.

Measured before anything was edited: a record whose digest and size match `spec/vectors/fixtures/hello.txt` and whose SWHID claim is `swh:1:cnt:` + forty zeroes printed:

```
OK — record conforms to Variorum 0.1 (core)
```

Exit `0`. The tool held the bytes and a false claim about them, and said the record conformed.

This is the defect class of [ADR-0019](ADR-0019-the-consumer-check-is-a-command-not-a-validator.md) one bridge over: an exemption whose reason is about what a *vector* cannot carry was read as permission for the *tool* to have no implementation (the lesson recorded in `.agents/MEMORY.md` on 2026-11-28). `SPDX-7` and `CYC-8`/`CYC-9` were the same shape and were closed with consumer commands. `SWH-7` was left.

## Options

1. **Leave the rule unperformed and keep the exemption.** Rejected. The exemption is about what a vector can carry; the tool is a consumer too, and it can be handed both things the comparison needs. A reader who trusts a green `validate --artifact` over a `cnt` claim is trusting a check that never ran.
2. **Add `variorum check-swhid <record> <artifact>` with ADR-0019's three-answer contract.** Rejected. `validate --spdx-document` was refused because the SPDX document is a *different* artifact, and a record's verdict must not depend on which second file a reader passed. The artifact is not a second document: it is the file the record is about, and `validate --artifact` already fails the record on a digest or size disagreement with it. A second command would break one artifact across two entry points.
3. **Perform the comparison inside `validate --artifact`, as an error citing `SWH-7`.** Chosen. Same file, same failure mode as `ID-3` and `ID-4`, no new command surface, and a vector that carries the artifact now decides the rule.
4. **Make it a warning.** Rejected. `SWH-7` says the mismatch must be reported "rather than silently preferring one of them". A record that names the right digest and the wrong `cnt` identifier states two things about one file that cannot both be true; `ID-3`'s disagreement with the artifact is a rejection, and this is the same disagreement one member over.

## Decision

- **`validate --artifact` performs `SWH-7`** when the record claims the bridge and the SWHID's object type is `cnt`. A mismatch is an error citing `SWH-7`, naming both values.
- **The comparison is over the core identifier.** A qualifier names context the bytes cannot (an origin, a path, a visit); the recomputation produces the core, so a claim carrying qualifiers is compared by its core and a qualifier is neither evidence nor a mismatch. `SWH-7` states this in its own paragraph, and an accept vector pins it.
- **The comparison is defined only where the rule defines it.** No comparison for `dir`, `rev`, `rel` or `snp` (an accept vector pins that too), and none when no artifact is passed — a validator that is not given the bytes recomputes nothing, which is what `swhid/a-shape-valid-swhid-need-not-match-the-digest` has always asserted and its description now says.
- **The artifact's two identifiers are computed in one pass.** `artifact_identifiers` streams the file once and returns the SHA-256 digest and the `cnt` hash together; the digest decides whether this file is the artifact the record names, so a file that is not the artifact gets `ID-3` alone rather than a second, misleading `SWH-7`.
- **`SWH-7` leaves the exemption list, and vectors decide it.** Three vectors join `spec/vectors/swhid.json`: a reject (`swhid/cnt-claim-must-match-the-bytes`), an accept for a qualified claim compared by its core, and an accept for a `dir` claim with the artifact held and no comparison defined. The suite moves from 267 vectors to 270; coverage from `110/152 referenced, 42 exempt` to `111/152 referenced, 41 exempt`, 0 uncovered in both.
- **`TOOL_VERSION` 0.17.0.** `SWH-8` stays exempt: no record can show what a reader inferred from a `dir` identifier, and that is a genuine consumer obligation. `SWH-6`'s message says "a reader cannot recompute it from the bytes" about a *SWHID used as identity*, which remains true — this ADR does not touch it.

## Consequences

- `validate --artifact` is now the single command that checks a record against its own bytes, for identity (`ID-3`, `ID-4`) and for the one SWHID object type the bytes determine (`SWH-7`).
- The `swhid` vector group carries artifacts for the first time, so an implementation that claims the bridge must implement `SWH-7` to pass the group — a suite obligation that did not exist before.
- A cross-check made cheap by the change: a producer can confirm its `cnt` claim against the file it just published, without the archive.
- The remaining "consumer holding a second document" exemptions (`C2P-7`, `SPDX-7`, `CYC-8`, `CYC-9`) are unchanged: three name a command that performs them, and `C2P-7` needs a C2PA manifest the tool does not parse. The audit that found this one is [ADR-0027](ADR-0027-an-exemption-names-the-ground-it-rests-on.md)'s.
