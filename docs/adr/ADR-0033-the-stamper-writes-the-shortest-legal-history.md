# ADR-0033 — The stamper writes the shortest legal history, and refuses what it cannot know

**Status:** accepted
**Date:** 2026-12-06

## Context

`stamp` is the one command in the reference tool that composes a record from nothing: it computes the digest and the size from the bytes and writes a record a project then extends. It is the first command an adopter runs (`docs/adoption.md` opens with it) and, measured today, it had no test at all — `grep stamp tests/` matched only `timestamp`.

Because of a change to the lifecycle that landed after the command was written, four of its seven `--state` values produced records the same tool rejects. `stamp --state X` wrote one transition, `draft → X`, and §5.4 allows `draft` to reach only `candidate` and `archived`. Measured through the CLI before anything was edited:

| `--state` | Record the command wrote | `validate` |
|---|---|---|
| `draft` | premise, no transitions | `0` |
| `candidate` | `draft → candidate` | `0` |
| `approved` | `draft → approved` | `1`, `[STA-10]` |
| `published` | `draft → published` | `1`, `[STA-10]` |
| `rejected` | `draft → rejected` | `1`, `[STA-10]` |
| `archived` | `draft → archived` | `0` |
| `superseded` | `draft → superseded` | `1`, `[STA-10]` and `[STA-12]` |

Two further inputs were written verbatim and produced records the rules reject: `--scheme 'Bad Name' 1.0` violated `SCH-2`, and `--parent not-an-id` violated `LIN-3` (with a `CORE-7` warning beside it). The command composed, wrote and printed a path in every case.

This is the defect class ADR-0032 closed for the readers, one level up. A reader that ends in a traceback over a malformed record is a command that cannot answer; a writer that emits a record no reader should accept is worse, because the file looks like an answer and the invalid record is the input to everything downstream.

## Options

1. **Leave it and let the user validate afterwards.** Rejected. Four of the seven advertised values are unusable as shipped, and the failure surfaces one command later, in `validate`, after the user has already named and kept the file. A command whose whole job is to produce a conformant record cannot delegate conformance to the next command.
2. **Refuse every decision state; keep only the two premises.** Rejected. `--state` would accept seven values and honour two, and a user recording `published` or `rejected` would hand-write the chain the flag exists to write. The vocabulary is legal and the matrix says how to reach each state; the tool's job is to state it, not to send the user back to an editor.
3. **Write the shortest legal run from a premise, credit it to `--producer`, and validate the composed record before writing.** Chosen. The run is derived from §5.4 itself, so it cannot drift from the matrix; the decisions the run asserts are the ones the user asserted by asking for the end state; and a record that fails the validator is never written.
4. **Take the whole `state` member from an input file that `stamp` merges.** Rejected. That is a second input format for the one command whose point is that the user does not type the record, and it moves the composition problem into the user's hands instead of solving it once.

## Decision

- **`shortest_transition_path(target)`** breadth-first over `LEGAL_TRANSITIONS`, starting from the two premises (`INITIAL_STATES`), neighbours and premises visited in a fixed order so the same target always yields the same run. It returns the states the record passes through, premise included; a premise returns itself and needs no hop. The path is *computed from the matrix*, not written beside it: a future edit to §5.4 changes the chain the same commit.
- **A premise is written with no transition and needs no actor.** `--state draft` and `--state candidate` write `{"current": …, "transitions": []}` — `STA-7`/`STA-9` and ADR-0017: neither asserts that anyone decided anything.
- **A decision state requires `--producer`.** Every state from `approved` onward asserts that someone decided, and a transition names the actor (`STA-6`). The command wrote `"name": "unknown"` when the flag was absent, which is a name for nobody; it now exits `2` and says which flag names the decision-maker.
- **`superseded` requires `--superseded-by`.** `STA-12` requires the Variorum `id` of the artifact that replaced this one, and no computation over the bytes can produce it. The run is `candidate → approved → superseded`; the successor is the one value the record states that the command was told. `--superseded-by` without `--state superseded` is refused rather than ignored: an option that silently does nothing is the defect class this repository keeps closing.
- **The composed record is validated before anything is written.** `validate_record` runs on the record in memory; a warning is printed and the record is written (a SHOULD does not invalidate, ADR-0005), an error is printed with its rule and nothing is written, exit `1`. The refusals that are not rule violations — no producer for a decision, no successor for supersession, a misplaced `--superseded-by` — exit `2`, the same answer `keygen` gives for an existing file.
- **`StampTests` (thirteen tests).** Every state is stamped and the result validated; the two premises carry no transition and need no producer; no `state` member without the flag; a decision state without `--producer` is refused with `STA-6` named; `published` carries `candidate → approved → published` with the actor and a timestamp at each edge; `superseded` is refused without the successor and carries it with one; a misplaced `--superseded-by` is refused; a scheme name `SCH-2` forbids and a parent that is not a Variorum identifier are refused with the rule named and no file written; a warning (`CORE-7`) is printed and the record is still written; the digest, the id and the size come from the bytes; the default output is `variorum.json` next to the artifact, and the command prints that path.

## Consequences

- **Every state is reachable and every stamped record conforms.** `published` is two hops (`candidate → approved → published`) and `superseded` is two (`candidate → approved → superseded`); `approved`, `rejected` and `archived` are one. The run starts at `candidate`, not `draft`: a stamped artifact exists and is complete, which is what `candidate` says, and ADR-0017 makes it a premise precisely so that reaching it does not require a decision nobody made.
- **The path is a claim about shape, not about history.** The command cannot know when the artifact was approved, by whom, or whether it ever was a draft. What it writes is the *shortest* history consistent with the state the user asserted, every decision attributed to the `--producer` the user supplied at the moment of stamping. A project with a real decision log edits the transitions or writes its own record; the ADR states the limitation instead of pretending the chain is a reconstruction.
- **A future state or edge needs no change here.** Adding a value to `STATES` and an edge to §5.4 is enough for `--state` to reach it, or for the command to refuse it when no legal run exists. The tests iterate `STATES`, so a new state is exercised the day it is added.
- **`docs/adoption.md`'s sentence about what `stamp` writes was widened to what the command does.** It said the command "never writes a conformance declaration, and it never invents a `lineage`, `recipe` or `state`"; the first clause is true and absolute, the second describes the flags correctly but read as though the members never appear. It now says the command writes `lineage` and `state` only when `--parent` or `--state` asks for them, and that the transitions are the shortest legal run.
- **No rule, vector, schema assertion, example, conformance class or coverage number changes.** This is a tool, test and documentation change: `TOOL_VERSION` 0.17.2 → 0.18.0, tests 321 → 334. `STA-10` and `STA-12` are unchanged; the command now obeys them.
