# ADR-0041 — A file that cannot be written gets one sentence naming it

**Status:** accepted
**Date:** 2026-12-09

## Context

ADR-0034 gave every *reader* one sentence naming the path when the operating system will not open or decode a file. The other direction was never measured. Three commands write a file — `keygen` (the private JWK and, with `--public-out`, the public half), `stamp` (the record) and `sign` (the signed record) — and each called `Path.write_text` (or `os.open`) bare.

Measured at `aaaa2c8` (tool 0.21.0) through the CLI, in a scratch directory, over the shapes each output can fail in: a parent directory that does not exist, a parent that is a file, a directory that denies the create, a target that is a directory, and a record made read-only.

- **`keygen`**: a missing parent, a parent that is a file and a directory that denies the create each ended in a traceback (`FileNotFoundError`, `NotADirectoryError`, `PermissionError`), exit `1`. A target that is an existing directory was refused (`already exists; refusing to overwrite a key`, exit `2`), because `O_EXCL` cannot create over one.
- **`keygen --public-out`**: with the public half under a missing parent, the command **wrote the private key, printed its success line, then ended in a traceback** on the public half — exit `1`, a `0600` private JWK left on disk, and no public key. The existence pre-check the command already had (`published.exists()`) is a check about a file that exists, not about a path that can be created.
- **`stamp`**: four shapes, four tracebacks — a missing parent, a parent that is a file, a directory that denies the create, and an output that is a directory (`IsADirectoryError`).
- **`sign`**: four shapes, four tracebacks — the same three through `--output`, and, in place, a record file whose mode is `0444` (`PermissionError`).

**Thirteen shapes, twelve tracebacks** (the thirteenth is `keygen` at an existing directory, which was already refused). The class is the one ADRs 0032, 0034, 0035 and 0040 closed from the other direction: a reference implementation whose error message names the exception instead of the file, in the commands a person runs while repairing or publishing something.

## Options

1. **Leave it and document that a bad output path ends in a traceback.** Rejected: the path is what the person can act on, and a stack trace names a C library call. `CRON` output, a CI log and a terminal all read better with one sentence.
2. **Pre-flight every output with `os.access(parent, os.W_OK)`.** Rejected: `os.access` answers with the process's real UID and can disagree with the `open` (a read-only mount, a sticky directory, a race between the check and the create). The open is the authority, and the sentence has to come from the operation that failed.
3. **Catch `OSError` at each of the three call sites.** Rejected: that is the shape ADR-0034 replaced — the next command that writes a file forgets, and nothing notices because no test compares the messages.
4. **One writer and one exclusive creator, each raising `ValueError` with the sentence, and each command mapping it to the exit it already uses.** Chosen.

## Decision

- **`unwritable_sentence(path, error)`** mirrors `unreadable_sentence`: `<path>: cannot be written — <strerror>`. The same shape on both sides of the disk.
- **`write_text_file(path, text)`** is the only place a record is written. It catches `OSError` and raises `ValueError` with the sentence, so the caller keeps its own contract: `stamp` and `sign` print it and return `2` — a usage failure, not a rule violation, because the record they composed already passed the validator.
- **`create_key_file(path, mode)`** is the only place a key file is created. `O_EXCL` and the mode are the command's, and `FileExistsError` propagates untouched so each call site keeps the sentence it already had (`already exists; refusing to overwrite a key`, `already exists; nothing was written`). Every other `OSError` becomes the sentence.
- **`keygen` creates both halves before either is written.** If the public half cannot be created, `discard_key_file` closes the descriptor and removes the empty private file, the command prints the sentence followed by `nothing was written`, and exits `2`. The success lines move after both writes, so the command never announces a key that is not on disk.
- **No rule identifier, vector, schema assertion or conformance class changes.** This is a property of the reference implementation, like ADR-0034's sentence and ADR-0035's probe; the coverage denominator stays `160`.

## Consequences

- **The measurement, before and after.** Before, twelve of thirteen shapes ended in a traceback and `keygen --public-out` left a private key behind. After: every shape exits `2` with one sentence naming the path and the operating system's reason — `…/a/b/key.jwk: cannot be written — No such file or directory`, `…/plain.txt/key.jwk: cannot be written — Not a directory`, `…/locked/record.json: cannot be written — Permission denied`, `…/target-dir: cannot be written — Is a directory` — and the half-job case leaves neither file behind: the private path does not exist and the public path does not exist.
- **The commands that were already right are the control.** A normal `keygen` (with and without `--public-out`), a normal `stamp` and a normal `sign` all still exit `0` and print their lines; `keygen` at an existing file or directory still refuses with `already exists`, and `sign` over a writable record still appends the entry.
- **The bite proofs, one guard at a time, each restored byte for byte (`a553c628…`).** Restoring a bare `path.write_text` in `write_text_file` failed ten tests (two primitive, three `stamp` shapes plus the permission shape, three `sign` shapes, and the read-only record). Restoring `os.open` in the private half failed three (`keygen`'s three shapes). Removing the `discard_key_file` call from the public-half branch failed one — `test_keygen_creates_both_halves_before_writing_either`, on `a refused keygen must not leave a private key behind`. Restoring `target.write_text` in `stamp` failed four, and in `sign` four.
- **`TOOL_VERSION` 0.21.0 → 0.22.0; 388 → 397 tests; nine new ones.** `UnwritableOutputTests` (nine tests) sits beside `UnreadableInputTests`: the primitive's two shapes (a missing parent and a denied mode), `keygen`'s three create shapes, the half-job control, `stamp`'s three shapes plus the denied directory, `sign`'s three shapes plus the read-only record. No vector, schema assertion, example, rule identifier or coverage number changes: `conform --coverage` stays 279/279 with `114/160` referenced, `46` exempt, `0` uncovered.
- **The limitations, stated rather than fixed.** A write that fails *after* the file is opened — a disk that fills mid-write — is not covered by these tests; it can leave a truncated record (and, for `keygen`, a partial key), and the sentence it would need is the same one. The permission shapes are skipped where the process can write anything (`root`) or the platform has no mode bits, as ADR-0034's are. `error.strerror` is the C library's text and may differ by locale and platform; the sentence's shape does not. And the write-side sentence covers the three commands that exist today: a future command that writes a file must go through `write_text_file` or `create_key_file`, and nothing fails if it does not.
