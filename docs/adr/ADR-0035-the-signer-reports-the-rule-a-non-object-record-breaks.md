# ADR-0035 — The signer reports the rule a non-object record breaks

**Status:** accepted
**Date:** 2026-12-06

## Context

`sign` is the one command that edits the record it reads. It validates first — signing a record the specification rejects would attest to a claim no validator accepts — and, because a record declaring the `attestation` class cannot satisfy `CON-6` before the member exists, it re-validates a copy carrying the placeholder signature the command is about to write. That probe deep-copies the record and rewrites a member.

A file whose JSON is not an object is the textbook case of a record a person runs the tool over while repairing it. `validate_record` answers it with `[CORE-1] the record must be a JSON object` — `CORE-1` says "A record MUST be a JSON object encoded in UTF-8" — and the probe then edited a list, a string, a number, `null` or a boolean.

Measured at `9b4fd69` with a sweep of nine commands against eight shapes (`[]`, `"hello"`, `42`, `null`, `true`, an empty file, whitespace, `{}`), 72 calls in all: **five tracebacks, every one in `sign`, one per non-object shape** (`TypeError: list indices must be integers or slices, not str`, `'str' object does not support item assignment`, `argument of type 'int' is not iterable`, and the same for `NoneType` and `bool`). `validate`, `show`, `graph`, `digest`, `verify`, `check-spdx` and `check-cyclonedx` answered every shape: the first four through the sentences ADR-0032 and ADR-0034 established, `verify` because it returns on the validator's errors before any probe.

## Options

1. **Leave it.** Rejected. A traceback in the command that writes a file, for the input class the tool exists to help repair, is the defect ADR-0032 and ADR-0034 closed everywhere else; the sweep that found it is the reason it is worth closing here too.
2. **Raise the sentence `show` and `graph` raise** (`<path>: the record is not a JSON object`). Rejected. Those commands' whole answer is a rendering, and a file they cannot render has no rule-shaped answer to give; `sign` has one, and giving `sign` a different answer from `validate` for the same file would leave the reader to reconcile two messages.
3. **Refuse the way the command refuses every other non-conforming record:** print the validator's findings, print `refusing to sign a record that does not conform`, exit `1`, write nothing. Chosen. `[CORE-1]` is precisely the rule the file breaks, and it is what `validate` prints for the same bytes.
4. **Move the object check into `load_record`, so every command refuses a non-object before validating.** Rejected. `validate` must be able to judge a malformed document — `CORE-1` is a rule, not a usage error — and the suite pins `[CORE-1]` as its answer; a loader that refused first would take the rule away from the only command whose job is to report rules.

## Decision

- **The placeholder probe runs only for an object:** `probe_ok = isinstance(record, dict) and validate_record(record_with_a_placeholder_signature(record), artifact).ok`. When the record is not an object, `probe_ok` is `False`, the ordinary refusal branch runs, and the validator's `[CORE-1]` is printed with the refusal sentence.
- **A refusal leaves the bytes untouched.** `sign` writes in place by default, so the property that matters is that nothing reaches the disk: the sweep and the test compare the file before and after.
- **No new rule and no new sentence.** `CORE-1` already states the requirement, and the command already had a refusal path whose shape is "name the rule, decline, exit `1`".

## Consequences

- **Five tracebacks in five of 72 calls at `9b4fd69`; zero after.** Each of the five shapes now exits `1` with `[CORE-1]` and `refusing to sign a record that does not conform`, and the file is byte-identical afterwards; `{}` — an object, but not a record — still takes the ordinary refusal with the rules it breaks.
- **`SignCommandTests` gains one test with five subtests,** one per non-object shape, asserting the exit code, the rule, the sentence and that the bytes did not change. It was proved to bite: restoring the unguarded probe failed all five subtests, each naming its `TypeError`; the file was restored from a scratch copy and compared byte for byte.
- **The limitation, stated rather than hidden.** The guard is in the command that probes, not in the probe: `record_with_a_placeholder_signature` still requires a mapping, and a future command that deep-copies a record and edits a member must ask the same question before it calls one. The 72-call sweep found no other site today, and the sweep itself is not a test — it is the measurement behind this ADR, while the five subtests pin the one site that failed.
- **No rule, vector, schema assertion, example, conformance class or coverage number changes.** `TOOL_VERSION` 0.18.1 → 0.18.2; tests 343 → 344.
