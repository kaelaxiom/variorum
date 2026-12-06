# ADR-0032 — A reader names the member it cannot read

**Status:** accepted
**Date:** 2026-12-05

## Context

The reference tool has two commands whose job is to read a record that already exists: `show` prints a human summary, and `graph` prints the lineage edges among several records. Both read members directly — `record.get("artifact", {}).get("name")`, `lineage.get("parents")`, `state.get("transitions")` — and the shape each expects is the one the rules require: an object at `artifact`, `scheme`, `state`, `lineage` and `recipe`, an array at `state.transitions` and `lineage.parents`, objects in the parents.

`validate` is the command that judges a record, and it is robust: a file that is not a JSON object gets `[CORE-1] the record must be a JSON object`, and every member read by the validator is guarded by key membership and `isinstance`. The readers had no such guard, because the members they read are exactly the ones a conformant record must carry. That argument holds for a conformant record and for nothing else: a person debugging a record — which is when `show` is most useful — is looking at one that may be malformed.

Measured before the repair: every member of every record in the 270-vector suite was overwritten with one value of each JSON type (thirteen values, including `null`, an empty array, an empty object and a nested object), and both commands were run over each result. **104,728 calls, 7,179 crashes at ten distinct sites**: `artifact` (2,926 twice — once when the artifact line is printed and once for `scheme`), `recipe` (391), `state` (289 plus 175 `TypeError`s from `len(None)`), a parent (206), `lineage.parents` (78 plus 70) and `lineage` in `graph` (78 plus 40). None of the 6,736 calls whose record `validate_record` accepts crashed: the defect is confined to records the tool rejects, but it turns "this record is invalid" into an `AttributeError` and a stack trace. Separately, a file whose JSON is not an object at all — `[]`, `null`, `"x"`, `7` — crashed both commands at `record.get`.

`AGENTS.md` already says a run must not leave a traceback where a sentence belongs; `RecordLoadingTests` holds `load_record` to it for a path that is not a file or not valid JSON. The readers were the same class of defect one level down.

## Options

1. **Leave it.** Rejected. A traceback is not an answer, and it is worse than a refusal: the command exits through an exception, prints a stack trace over a record a person is already trying to repair, and says nothing about which member is wrong.
2. **Validate first and refuse a record with any error.** Rejected. `show` is not a second `validate`; the records a person runs it on are often ones with a wrong digest, a bad timestamp or an unknown state transition — errors that have nothing to do with whether the summary can be printed. Refusing those would hide the fields the person is looking at, and would make `show` useless exactly where it is useful.
3. **Refuse only when a member the command reads is unreadable, and name that member.** Chosen, with the marker printed in place of the value. A record with one unreadable member can still be summarised in every other respect, and the marker says what the shape is not, rather than pretending the member is absent.
4. **Print nothing for an unreadable member.** Rejected. Silence reads as absence, and presence is the key (§4, ADR-0024); a member written as `{}` or `[]` must not print the same as a missing one. The marker is the difference.

## Decision

- **Two helpers, `object_member` and `array_member`, in the tool.** Each returns the member when it is the shape the reader needs and `None` otherwise; `None` covers both "absent" and "present but not that shape", and a caller that must tell them apart tests key membership, as `§4` defines presence. Both readers use them, so a future member a reader touches has one place to be guarded.
- **`show` names the member.** `artifact`, `scheme`, `state`, `lineage` and `recipe` print `(not an object)` when they are present and not objects; `state.transitions` prints `(transitions unreadable)` and `lineage.parents` prints `(parents unreadable)` when present and not arrays; a parent that is not an object prints `from      (not an object)`. A missing `artifact` keeps its old `(unnamed)  ? bytes  ?`, because absence and malformation are different facts. A file whose JSON is not an object gets `<path>: the record is not a JSON object`, the sentence `load_record` already uses for "not a file" and "not valid JSON".
- **`graph` names the record.** A record that is not an object gets the same sentence and exit `1`. A record whose `lineage` is not an object, or whose `lineage.parents` is not an array, contributes no edges and draws `warning: <path>: lineage is not an object` (or `lineage.parents is not an array`) on stderr, so the printed graph is not silently incomplete. `build_graph` skips those records rather than raising, because the graph runner also receives records from vectors; the unused `known` dictionary it built and never read is removed.
- **`ReaderRobustnessTests` measures the property, not the cases.** The sweep that found the defect runs as a permanent test: every member of every vector record, thirteen values, both commands, no exception. It asserts the sweep visited at least 100,000 calls so an empty suite cannot pass, and it was proved to bite by restoring `record.get("artifact", {})`, which failed naming `attestation/empty-array: artifact = empty (show)` and the rest. Seven smaller tests pin the markers, the zero-transition count, the parent shapes, the graph warnings, the non-object sentence and an unchanged summary for a valid record.

## Consequences

- **No crash survives the sweep.** 0 of 104,728 calls end in an exception, down from 7,179 at ten sites. The test is cheap — under a second — because it `load_record`s in memory and the commands are pure formatting.
- **`show` remains a reader and not a validator.** It prints a summary of a record the tool may reject for a reason other than shape; that is deliberate, and option 2 records why. It does not claim the record conforms: `validate` is the command that judges, and the summary is not a verdict.
- **The markers are a contract.** `(not an object)`, `(transitions unreadable)` and `(parents unreadable)` are pinned by tests, like `?` for an unknown tool shape (ADR-0016's `render_tool_chain`). A future member the readers touch must use the helpers; a future reader must decide what to print when the helper returns `None`, and the answer cannot be "nothing" for a present member.
- **The limitation is stated.** The sweep mutates members the vector suite carries. A member no vector record has cannot be covered by it; the same is true of `SchemaMutationTests`, and both tests say so by construction — their bases are the suite's accept records.
- **No rule, vector, schema assertion, example, conformance class or coverage number changes.** This is a tool and test change: `TOOL_VERSION` 0.17.1 → 0.17.2, tests 313 → 321. `CON-11` is unaffected — `show` and `graph` produce no verdict — and `CON-30` is untouched, since the schema is not involved.
