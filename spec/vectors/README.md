# Conformance vectors

The machine-readable half of [section 07](../07-conformance.md). Any implementation, in any language, can run these files; `tools/variorum.py conform` is only the reference runner.

```
python3 tools/variorum.py conform --coverage
```

`--verbose` prints the suite's profile (`CON-29`): vectors per class, bridge-only vectors per bridge, and the count a `core`-and-no-bridge claim runs — the accounting a report needs to say what it skipped and why.

## Layout

| File | Group | Rules | Vectors |
|---|---|---|---|
| `core.json` | record shape, version, timestamps, extensions | CORE-1…CORE-10 | 11 |
| `identity.json` | digest, identifier, producer | ID-1…ID-12 | 19 |
| `scheme.json` | scheme name, version, authority, sequence | SCH-1…SCH-10 | 17 |
| `lineage.json` | parents, relations, acyclicity | LIN-1…LIN-8 | 13 |
| `recipe.json` | manual, build, generative, hybrid | REC-1…REC-19, REC-22…REC-24 | 42 |
| `state.json` | lifecycle values and transitions | STA-1…STA-12 | 27 |
| `attestation.json` | signature shape, canonical bytes | ATT-1…ATT-7 | 11 |
| `conformance.json` | the declaration itself | CON-5, CON-6, CORE-7 | 8 |
| `semver.json` | the SemVer bridge, opt-in per record | SEM-1…SEM-5, SEM-7 | 20 |
| `c2pa.json` | the C2PA bridge, opt-in per record | C2P-1…C2P-6 | 17 |
| `swhid.json` | the SWHID bridge, opt-in per record | SWH-1…SWH-7 | 35 |
| `spdx.json` | the SPDX bridge, opt-in per record | SPDX-1…SPDX-6 | 19 |
| `prov.json` | the PROV bridge, opt-in per record | PROV-1…PROV-3 | 12 |
| `cyclonedx.json` | the CycloneDX bridge, opt-in per record | CYC-1…CYC-7 | 19 |
| `exemptions.json` | rules no record can decide, with reasons | — | — |
| `fixtures/` | real bytes for the digest rules | — | — |

**The `Vectors` column is the only place this repository writes a group's current size.** It is recomputed from the files by `tests/test_docs.py::VectorCountClaimTests`, which fails when a row and its file disagree, and it must add up to the suite total [`README.md`](../../README.md) states. A changelog entry or an ADR may say how many vectors a decision *added*, because a delta never goes stale; a present-tense count of a file that keeps growing is either this table or a claim nothing checks — and this repository has now written that claim wrong in six changelog entries and five ADRs.

## Anatomy of a vector

```json
{
  "name": "identity/digest-mismatch",
  "class": "core",
  "description": "The record claims hello.txt but is checked against other.txt.",
  "rules": ["ID-3"],
  "artifact": "fixtures/other.txt",
  "patch": {},
  "expect": { "valid": false, "rules": ["ID-3"] }
}
```

- `class` — which conformance level the vector exercises (CON-9).
- `bridge` — when present, the extension key of the bridge the vector belongs to (CON-28). Implementations that do not claim that bridge skip these vectors.
- `rules` — the rules the vector demonstrates; `conform --coverage` counts these.
- `record` or `patch` — a complete record, or a shallow patch over the file's `base` (CON-16).
- `artifact` — validate against these bytes; add `"fixture": true` when the record's digest must equal the file's (CON-19).
- `expect.rules` — a rejection must cite at least one of these identifiers (CON-10).

`kind` selects the vector type: `record` (default), `graph` (several records, `expect.acyclic`) or `jcs` (exact canonical bytes, `expect.jcs`).

## Adding a vector

1. Pick the rule from `spec/00`–`spec/06` or from a bridge under `spec/90-extensions/`. If it is a MUST, add a reject vector; if it is a SHOULD, add an accept vector proving a violation does not invalidate the record. A bridge rule also needs `"bridge": "<extension key>"` on the vector (CON-28).
2. Name it `<group>/<what-it-proves>`, in the present tense.
3. Run `python3 tools/variorum.py conform --coverage`. A new rule with no vector and no exemption fails the run.
4. If the rule genuinely cannot be decided from a record, add it to `exemptions.json` with a reason that opens with the ground it rests on — `producer`, `consumer`, `storage`, `signing key`, `construction` or `definition` — an em dash and the explanation (CON-25). The exemption is retired the moment a vector cites the rule: the run fails when both name it, because a reason claiming no record can decide the rule would be false ([ADR-0026](../../docs/adr/ADR-0026-an-exemption-a-vector-decides-is-stale.md)).
5. Update the file's `Vectors` count in the Layout table, and the suite total in [`README.md`](../../README.md) when the group count or the total changes. `VectorCountClaimTests` fails until the table, the files and the total agree.

Never write a digest by hand: create the fixture, run `python3 tools/variorum.py digest <file>`, and paste the output. The `fixture: true` check recomputes it on every run, so a stale digest fails as a suite error instead of quietly passing.
