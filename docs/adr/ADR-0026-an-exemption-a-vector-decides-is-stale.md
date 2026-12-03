# ADR-0026 — An exemption a vector decides is stale

**Status:** accepted
**Date:** 2026-12-03

## Context

`CON-25` says what an exemption *is*: a rule listed in [`spec/vectors/exemptions.json`](../../spec/vectors/exemptions.json) with a reason that describes **why no record can decide it**. `CON-24` makes the list one of two ways a defined rule may be accounted for, and §7.6 states the expectation that keeps the list honest — it is "expected to shrink as the tooling grows".

The list had stopped shrinking without saying so. `ID-6` — `artifact.name` is informational, never an identifier — was exempted with the reason "an obligation on consumers, which no record can demonstrate". That was true until [ADR-0025](ADR-0025-a-schema-assertion-needs-a-rule-behind-it.md) added `identity/artifact-name-is-informational`, an **accept** vector that cites `ID-6` and pins the freedom the rule grants: a name that is not text is unusual and still conformant. The vector decides the rule. The exemption stayed.

Nothing failed, because the three numbers were three independent answers:

```python
covered = len(defined & referenced)
exempt  = len(set(exemptions) & defined)
uncovered = sorted(defined - referenced - set(exemptions))
```

An element in `referenced` **and** in `exemptions` was counted in both, and `uncovered` is a subtraction that cannot notice an overlap. The report read:

```
coverage   110/152 rules referenced, 43 exempt, 0 uncovered
```

110 + 43 + 0 = 153, for a denominator of 152. Every individual count was correct; the sentence they formed was arithmetically impossible, and the only reader who could have found it is one doing arithmetic the tool should do. The false claim is not the number — it is the reason: a reader who trusts the exemption list concludes that no test decides `ID-6`, when one does (`identity/artifact-name-is-informational`). §7.6 says the list must never grow silently; this is the same defect from the other side, an entry that should have left silently.

## Options

1. **Allow the overlap and print the counts as they are.** Rejected. The reason `CON-25` requires would be false for every overlapped rule, and the line would still not add up. A conformance report that states three counts over one denominator must reconcile with it — `CON-29`'s argument for vectors, applied one level up to the coverage contract.
2. **Delete the vector and keep the exemption.** Rejected. The `ID-6` accept is the record that proves the schema no longer rejects a conformant `artifact.name`, the defect [ADR-0025](ADR-0025-a-schema-assertion-needs-a-rule-behind-it.md) measured in 1,535 mutations. Removing the evidence to preserve the exemption would re-open the defect and invert the purpose of the list.
3. **Make the three counts a partition, and report a listed-and-cited rule as a `CON-25` failure.** Chosen. An exemption is only an exemption for a rule no vector cites; a rule that is both cited and listed is a contradiction the runner names, so the list cannot stay stale through an edit — the next `conform --coverage` fails on the entry's own identifier.
4. **Require the exemption file to be edited by hand without a check.** Rejected. That is the state that produced the defect: a convention about what an entry means, enforced by nobody, where the edit that falsified an entry (adding a vector) is a different file from the one that carries it.

## Decision

- **`ID-6`'s exemption is removed.** The rule is referenced by `identity/artifact-name-is-informational`; the exemption list goes from 43 entries to 42. The coverage line reads `110/152 rules referenced, 42 exempt, 0 uncovered` and now adds up: 110 + 42 + 0 = 152.
- **The counts are computed as a partition.** `exempted = listed - referenced`; `contradicted = listed & referenced`; `uncovered = defined - referenced - listed`. Each defined rule falls into exactly one of referenced, exempt or uncovered, so `covered + exempt + uncovered == len(defined)` by construction rather than by coincidence.
- **A contradicted exemption is a `CON-25` failure naming the rule.** The run exits `1` and prints `[CON-25] exemptions a vector already decides: ID-6 — retire the exemption instead of claiming no record can decide the rule`. `CON-25` already says the reason must describe why no record can decide the rule; a vector citing it is the direct falsification, so no new rule identifier is added and the coverage contract's 152 does not move.
- **An accept vector decides a rule as much as a reject does.** The `ID-6` vector is an accept: it demonstrates the freedom the rule grants (a conformant record the schema must not reject), which is the shape ADR-0025 argued for and `CON-30` requires. Coverage counted it as a reference the day it landed; only the exemption was not retired.
- **Two tests pin the invariant, and the report was proved to bite.** `CoverageTests.test_the_coverage_line_accounts_for_every_rule` parses the summary line and asserts the three counts sum to the denominator `spec_rule_ids` reports. `CoverageTests.test_an_exemption_a_vector_decides_fails_under_con_25` adds a cited rule to a copy of the shipped exemptions and asserts exactly one `CON-25` issue naming it, and that the exempt count does not grow. Before the entry was removed, the real run failed exactly this way with `ID-6` named.
- **`TOOL_VERSION` 0.16.1.** No rule, vector, schema, example or vector count changes: 267 vectors in fourteen groups, 152 defined rules, 0 uncovered.

## Consequences

- **The coverage line can no longer hide an overlap.** Any future session that adds a vector citing an exempted rule gets a failing run on that rule's identifier, in the same run that adds the vector, instead of a report that reconciles only if nobody adds the numbers.
- **The exemption list shrinks when the suite grows, as §7.6 says it should.** The `ID-6` entry was the first case of a rule that moved from "no record can decide it" to "a record decides it"; the mechanism that retires it is now the same mechanism that reports coverage, not a person remembering.
- **`spec/07-conformance.md` §7.5 and §7.6 say what the runner does and what the counts mean.** §7.5 names the second failure mode; §7.6 states that the three counts partition the defined rules and that an accept vector references a rule exactly as a reject does. No new rule identifier: both sentences describe a report the specification already required (`CON-24`, `CON-25`) and the reading of "decide" those rules already assume.
- **`spec/vectors/README.md`'s "Adding a vector" step 4 names the retirement duty**, so a contributor meets the rule where the mistake is made rather than in this ADR.
- **The tests move 300 → 302**, and the eight schema tests still skip when `jsonschema` is absent.

## What this ADR does not do

- **It does not re-derive the coverage numbers of earlier documents.** Entries in the changelog and in ADRs 0021–0025 that state "43 exempt" describe the list at their commit; the `ID-6` overlap existed from the commit that added the accept vector and is annotated where it was stated as a present-tense count. The historical claims are left as history, corrected only where they would now be read as the current state.
- **It does not make an exemption a weaker statement.** `CON-25`'s bar is unchanged and `test_exemptions_state_a_reason` still requires every reason to explain itself; this ADR adds the check that the reason is still true when a vector contradicts it.
- **It does not judge the other 42 entries.** Each was measured against the suite and none is cited by a vector; whether any of them could now be decided by a machine is the question an exemption audit would ask rule by rule, and it is not this decision.
