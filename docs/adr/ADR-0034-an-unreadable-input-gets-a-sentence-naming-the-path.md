# ADR-0034 — A file the tool cannot read is a sentence naming the path

**Status:** accepted
**Date:** 2026-12-06

## Context

The reference tool's readers have refused a path that is not a file (`{path}: not a file`) and a file that is not JSON (`{path}: not valid JSON — …`) since the first commit, and ADR-0032 extended the same discipline to a member a reader cannot read. Two refusals were left outside it, and they are the two a person most often meets when a file is damaged rather than wrong: bytes that are not UTF-8, and a mode that denies the open.

Measured at `93cbe5f` with fifteen shapes across the command line — a record, a key, an SPDX/CycloneDX document, an artifact, a suite file and the specification prose under `--vectors`, each in the shape it can fail in:

| shape | at `93cbe5f` |
|---|---|
| `validate`, `show`, `graph`, `check-spdx`, `check-cyclonedx` on a record that is not UTF-8 | `UnicodeDecodeError` traceback |
| `validate` on a record whose mode is `000` | `PermissionError` traceback |
| `validate --artifact` on an artifact whose mode is `000` | `PermissionError` traceback, after the `ID-3` finding it could compute |
| `digest` on an artifact whose mode is `000` | `PermissionError` traceback |
| `check-spdx`, `check-cyclonedx` on a document that is not UTF-8 | `UnicodeDecodeError` traceback |
| `sign` with a key whose mode is `000` | `PermissionError` traceback |
| `sign`, `verify` with a key that is not UTF-8 | exit `2` with the codec's message and **no path** |
| `conform --vectors` over a suite file that is not UTF-8 | `UnicodeDecodeError` traceback |
| `conform --coverage` over a specification `.md` that is not UTF-8 | `UnicodeDecodeError` traceback |

Thirteen of the fifteen ended in a traceback; the other two printed a codec message a person cannot tie to a file. `verify`'s row was measured over a record carrying an attestation, because the command answers `no attestation to verify` before it reads any key — a key fixture alone never reaches the decode. Every one of these is the same defect class ADR-0032 closed for a malformed member: the tool is most useful over a record somebody is repairing, and a stack trace is not a diagnosis. The exit codes also disagreed — a traceback leaves `1` by accident, while the two `sign`/`verify` shapes answered `2` because those commands already catch `ValueError` — so the same "cannot read the key" produced three different behaviours depending on which exception escaped first.

## Options

1. **Leave it.** Rejected. A traceback names the error but not the file for the decode case, mixes the two error contracts, and makes the reference implementation fail in a way that says nothing about the record. The standard's claim is that a validator is a thing you can run; a command that dumps a stack over a truncated download weakens it.
2. **Catch the exceptions at every call site.** Rejected. There are eleven readers across nine functions, two of them already have a different contract (`ValueError` → exit `2`), and the next reader added would forget the pattern — which is how the two shapes survived ADR-0032.
3. **One text reader, raising `ValueError` with one sentence; each caller maps it to its own contract.** Chosen. `read_text_file(path)` is the only place `Path.read_text` is called for an input; the sentence is built once; the record loaders turn it into `SystemExit` (exit `1`), the key loader lets it out as `ValueError` (exit `2`), and the suite and coverage loaders turn it into an issue under the rule whose evaluation failed.
4. **Read bytes and decode with `errors="replace"`.** Rejected. Substituting U+FFFD would move the failure to a JSON error at a position that describes the substitution rather than the damage, and a record whose corrupted bytes fall outside the asserted members could be accepted. A decoder must not guess what the bytes were.

## Decision

- **`read_text_file(path)`** reads UTF-8 and raises `ValueError` with `{path}: not valid UTF-8 — {error}` for a decode failure and `{path}: cannot be read — {strerror}` for an OS refusal. `unreadable_sentence` is the shared builder, so the binary readers say the same sentence.
- **`load_record` and `load_json_object`** catch it and raise `SystemExit(str(error))`: the command exits `1` with one line, as it already did for "not a file" and "not valid JSON". Everything that reads a record or a foreign document — `validate`, `show`, `graph`, `check-spdx`, `check-cyclonedx`, `sign`, `verify` — goes through them and inherits the behaviour.
- **`load_jwk`** lets the `ValueError` out: `sign` and `verify` already answer `2` for a key they could not use, which is the contract the two commands state in their own docstrings. The message now names the path.
- **`load_vectors`** turns it into a `CON-14` suite error and `conform` prints it under `SUITE` and exits `2`, the answer it gives for every other unusable suite file. **`load_exemptions`** and the specification scan behind `coverage_report` turn it into a `CON-24` coverage issue, the family the missing-exemption-file case already uses; `conform` prints it under `COVERAGE` and exits `1`.
- **`file_digest` and `artifact_identifiers`** catch `OSError` around the open and the streaming read and raise `SystemExit(unreadable_sentence(...))`, so `digest`, `validate --artifact` and the two bridge checks report the artifact rather than a stack.
- **The sentence's shape is fixed:** the path first, then what failed, then an em dash and the reason — the shape `not a file` and `not valid JSON` already had. No sentence begins with the exception class, and none leaves the path out.

## Consequences

- **Fifteen shapes, thirteen tracebacks and two pathless messages at `93cbe5f`; fifteen sentences naming the path after.** Measured with the same script, the same fixtures and both tool versions in the same session; the two shapes that exited `2` before still exit `2`, now with the path in the message.
- **`UnreadableInputTests` (nine tests).** A record that is not UTF-8 and one whose mode denies the open; both artifact readers; a document; a key in both shapes; a suite file; an exemptions file; and a specification `.md`, each asserting the path and the sentence. The permission shapes are skipped where the process can read anything (`root`) or the platform has no mode bits (`nt`), and the restores are registered so a failure cannot leave an unreadable file behind.
- **Proved to bite twice.** Replacing `read_text_file`'s body with a bare `path.read_text` failed eight of the nine tests (`failures=6, errors=2`; the artifact test stayed green because its readers have their own `OSError` branch); restoring `coverage_report` without its `try` failed `test_a_specification_file_that_is_not_utf8_is_a_coverage_error` with the `ValueError` escaping. Both files were restored from a scratch copy and compared byte for byte; the suite went green again.
- **The `CON-24` citation on an unreadable specification names the contract that could not be evaluated, not a rule the file violated.** That is the same use `load_exemptions` makes of it for a missing file; the message states the path and the reason, so a reader is not told the specification broke a rule about coverage.
- **The limitation, stated rather than hidden.** `read_text_file` covers text inputs only: an artifact is bytes and is refused by the `OSError` branch of the two readers that stream it, not by the text path; `Path.is_file()` swallows some `OSError`s and answers `False`, so a directory whose mode denies traversal still reads as `not a file` — accurate enough to act on, and not a decode failure.
- **No rule, vector, schema assertion, example, conformance class or coverage number changes.** This is a tool, test and documentation change: `TOOL_VERSION` 0.18.0 → 0.18.1, tests 334 → 343.
