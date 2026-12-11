#!/usr/bin/env python3
"""Reference command-line tool for the Variorum specification.

The tool is deliberately dependency-free: it runs on Python 3.11+ with the
standard library alone. A standard whose reference implementation requires a
package manager is a standard that nobody runs.

Commands
--------
    variorum digest <artifact>
    variorum stamp <artifact> [options]
    variorum keygen <key.jwk> [--kid <id>]
    variorum sign <record.json> --key <key.jwk> [--artifact <file>] [--keyid <id>] [-o <file>]
    variorum validate <record.json> [--artifact <artifact>]
    variorum verify <record.json> --key <key.jwk> [--key <key.jwk> ...] [--artifact <artifact>]
    variorum check-spdx <record.json> <document.json> [--artifact <artifact>]
    variorum check-cyclonedx <record.json> <document.json> [--artifact <artifact>]
    variorum conform [--vectors <dir>] [--coverage] [--verbose]
    variorum show <record.json>
    variorum graph <record.json>... [--mermaid]

Every validation failure is reported with the rule identifier from the
specification so that an implementer can look it up. A violated MUST is an
error and makes the record non-conformant; a violated SHOULD is a warning and
does not (ADR-0005).

Attestations are signed and verified here with Ed25519 written out in this
file (RFC 8032), over JCS bytes also computed here (RFC 8785), because the
tool takes no dependencies (ADR-0022, ADR-0023). Keys are supplied as JWKs
(RFC 8037) on every invocation: the format does not distribute key material
(ATT-4), and this tool does not resolve it.
"""

from __future__ import annotations

import argparse
import base64
import copy
import hashlib
import json
import os
import re
import secrets
import sys
from dataclasses import dataclass, field
from datetime import datetime
from functools import partial
from pathlib import Path
from typing import Any, Collection, Iterable, TypeGuard

SPEC_VERSION = "0.1"
# CON-31: the record format versions whose rules this implementation applies.
# A record names its version in `variorum`; when that version is not listed
# here, the rules this tool holds are not the rules the record was written
# against, and applying them could accept what that version rejects and reject
# what it accepts. The answer is that there is no verdict, not another
# version's verdict (ADR-0044).
IMPLEMENTED_FORMATS = (SPEC_VERSION,)
TOOL_VERSION = "0.25.0"

DIGEST_PATTERN = re.compile(r"^sha256:[0-9a-f]{64}$")
ID_PATTERN = re.compile(r"^urn:variorum:sha256:[0-9a-f]{64}$")
VERSION_PATTERN = re.compile(r"^[0-9]+\.[0-9]+$")
# SCH-2: any lowercase scheme name; the reserved table names carry meaning,
# everything else is opaque to a consumer. The x- prefix is a SHOULD (SCH-10).
SCHEME_NAME_PATTERN = re.compile(r"^[a-z][a-z0-9-]*$")
MEDIA_TYPE_PATTERN = re.compile(r"^[A-Za-z0-9!#$&^_.+-]+/[A-Za-z0-9!#$&^_.+-]+$")
URI_PATTERN = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:[\S]+$")
# CORE-5 / STA-5: RFC 3339 §5.6's grammar with the ranges §5.7 states. The
# pattern decides the digit layout and the numeric ranges an ABNF comment can
# only describe; the calendar (a day the month does not have) and the position
# of a leap second are decided by `timestamp_problem`, because a regular
# expression cannot count the days of February. `[Tt]`/`[Zz]`: §5.6's NOTE
# permits the lower-case letters, and this format does not narrow them. The
# text is asserted by the published schema, so it must stay valid in ECMA-262
# too (`tests/test_schema.py`); `re.ASCII` keeps `\d` to [0-9], which is what
# ECMA-262's `\d` already means.
TIMESTAMP_PATTERN = re.compile(
    r"^\d{4}-(?:0[1-9]|1[0-2])-(?:0[1-9]|[12]\d|3[01])[Tt]"
    r"(?:[01]\d|2[0-3]):[0-5]\d:(?:[0-5]\d|60)(?:\.\d+)?"
    r"([Zz]|[+-](?:[01]\d|2[0-3]):[0-5]\d)$",
    re.ASCII,
)

# RFC 3339 Appendix D: "first preference is given to the opportunities at the
# end of December and June, and second preference to those at the end of March
# and September" — the four months in which a leap second can be inserted.
# §5.7's "to date: June ... or December" reports the history, not the range of
# opportunities, so a validator that admitted only those two would refuse a
# string the RFC permits (CON-30 forbids that direction).
LEAP_SECOND_MONTHS = frozenset({3, 6, 9, 12})

RESERVED_SCHEMES = {
    "semver", "calver", "pep440", "debian", "rpm", "maven", "nuget",
    "date", "sequence", "custom", "none",
}
SCHEMES_WITHOUT_VERSION = {"none"}
CONFORMANCE_CLASS_ORDER = ("core", "lineage", "recipe", "attestation")
CONFORMANCE_CLASSES = set(CONFORMANCE_CLASS_ORDER)
VECTOR_KINDS = {"record", "graph", "jcs"}
VECTOR_SUITE = "variorum-vectors/1"
# CON-25: every exemption reason opens with the ground the rule rests on. The
# first four are obligations on someone; `construction` is a shape no conformant
# record can take (a rule that follows from another, or a file that would have
# to be a fixed point of its own digest) and `definition` is a rule about how the
# format is read. The list was widened by ADR-0027 after an audit of all 42
# exemptions found six that were neither obligations nor testable shapes, and
# seventeen that named no ground at all.
EXEMPTION_GROUNDS = ("producer", "consumer", "storage", "signing key", "construction", "definition")
EXEMPTION_REASON_PATTERN = re.compile(
    "^(?P<ground>" + "|".join(re.escape(ground) for ground in EXEMPTION_GROUNDS) + ") — \\S"
)
RELATIONS = {"generation", "revision", "edit", "render", "transcode", "fork", "restore", "derivation"}
RECIPE_KINDS = {"manual", "build", "generative", "hybrid"}
# REC-12: the determinism grades are a SHOULD-graded vocabulary, so an
# unrecognised value is a warning and never a rejection (CON-8, ADR-0005).
# `content` was added after the 3d-printerator measurement: a build can fix
# every vertex and no byte, and the record needs a way to say so (ADR-0015).
DETERMINISM_GRADES = ("none", "seeded", "content", "full")
STATES = {"draft", "candidate", "approved", "published", "superseded", "rejected", "archived"}
# STA-7/STA-9: the two states that assert no decision, and the only two a
# record may hold without a transition. `draft` says the artifact may still
# change; `candidate` says it is complete and nothing has been decided about
# it. A machine-made take is born a candidate, not a draft (ADR-0017).
INITIAL_STATES = {"draft", "candidate"}
ACTOR_KINDS = {"human", "organization", "software"}
ALGORITHMS = {"ed25519", "ecdsa-p256-sha256", "rsa-pss-sha256"}

# --------------------------------------------------------------------------- #
# Extension bridges (spec/90-extensions/)
# --------------------------------------------------------------------------- #

SEMVER_BRIDGE = "variorum:semver"
SEMVER_AUTHORITY = "https://semver.org/spec/v2.0.0.html"
# The SemVer 2.0.0 grammar as the pattern published in the semver.org FAQ
# (normative source: the BNF appendix), anchored. re.ASCII keeps
# \d to [0-9]: SemVer is ASCII, and Python would otherwise accept any Unicode
# decimal digit. Applied only to records that claim the bridge (ADR-0009);
# every other record keeps the SCH-7 opacity.
SEMVER_PATTERN = re.compile(
    r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)"
    r"(?:-((?:0|[1-9]\d*|\d*[a-zA-Z-][0-9a-zA-Z-]*)"
    r"(?:\.(?:0|[1-9]\d*|\d*[a-zA-Z-][0-9a-zA-Z-]*))*))?"
    r"(?:\+([0-9a-zA-Z-]+(?:\.[0-9a-zA-Z-]+)*))?$",
    re.ASCII,
)

C2PA_BRIDGE = "variorum:c2pa"
C2PA_MEMBERS = {"manifest", "location", "uri"}
# C2PA 2.2 §8.1: urn:c2pa:<UUID>[:<claim generator>[:<version>_<reason>]].
# The UUID is matched in either hexadecimal case: the C2PA examples are
# uppercase, but the UUID string representations that C2PA libraries produce
# (Java's UUID.toString(), for one) are lowercase. The record stores the URN
# exactly as C2PA emitted it, so no normalisation of case is performed.
# The optional claim-generator component is opaque here: C2PA allows up to 32
# visible characters other than space, colons included, so it is matched as a
# run of non-whitespace rather than parsed.
C2PA_URN_PATTERN = re.compile(
    r"^urn:c2pa:[0-9A-Fa-f]{8}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{12}"
    r"(?::[^\s]{0,32}(?::[0-9]+_[0-9]+)?)?$"
)
# RFC 3986 absolute URI: a scheme, then whatever the scheme allows.
ABSOLUTE_URI_PATTERN = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:")

SWHID_BRIDGE = "variorum:swhid"
SWHID_MEMBERS = {"swhid"}
SWHID_OBJECT_TYPES = ("cnt", "dir", "rev", "rel", "snp")
# SWHID 1.2 §6.2 and §6.3: fragment qualifiers and context qualifiers.
SWHID_QUALIFIERS = {"origin", "visit", "anchor", "path", "lines", "bytes"}
SWHID_FRAGMENT_QUALIFIERS = {"lines", "bytes"}
SWHID_ROOT_TYPES = ("dir", "rev", "rel", "snp")
# SWHID 1.2 §4, §5.1: swh:1:<type>:<40 lowercase hex digits>[;qualifier...].
# The grammar admits only 'a'-'f' in the intrinsic identifier, and the
# reference implementation (swh.model) emits lowercase, so the bridge is
# strict about case here. It is not strict about the rest of a value: §4
# takes an RFC 3987 IRI, so non-ASCII characters are legal.
SWHID_HEX = r"[0-9a-f]{40}"
SWHID_TYPE_ALTERNATION = "|".join(SWHID_OBJECT_TYPES)
SWHID_PATTERN = re.compile(
    rf"^swh:1:(?P<type>{SWHID_TYPE_ALTERNATION}):{SWHID_HEX}(?P<tail>(?:;[^;\s]+)*)$"
)
SWHID_SNAPSHOT_PATTERN = re.compile(rf"^swh:1:snp:{SWHID_HEX}$")
SWHID_ANCHOR_PATTERN = re.compile(rf"^swh:1:(?:{'|'.join(SWHID_ROOT_TYPES)}):{SWHID_HEX}$")

SPDX_BRIDGE = "variorum:spdx"
SPDX_MEMBERS = {"version", "document", "element"}
# SPDX 2.3.1 §6.1: SPDXVersion is 'SPDX-M.N'. The bridge covers the 2.3 line,
# which 2.3 and 2.3.1 share. SPDX 3.0 replaced the document model (spdxId as an
# IRI, namespaceMap, checksums behind verifiedUsing), so it is a bridge
# revision, not a lenient reading of this claim.
SPDX_VERSIONS = ("2.3",)
# §6.5: a unique absolute URI, a scheme required, and no '#' — SPDX reserves the
# fragment to build element URIs, so a namespace that carries one cannot be read
# unambiguously (§7.2, §8.2).
SPDX_DOCUMENT_PATTERN = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:[^\s#]+$")
# §7.2 and §8.2: 'SPDXRef-' plus an idstring of letters, digits, '.' and '-'.
# The published SPDX 2.3.1 JSON schema pins the same pattern, so prose and
# schema agree here; a '+' (allowed in DocumentRef idstrings, §6.6) is not an
# element identifier.
SPDX_ELEMENT_PATTERN = re.compile(r"^SPDXRef-[A-Za-z0-9.-]+$")
SPDX_RESERVED_ELEMENT = "SPDXRef-DOCUMENT"
# §8.4: a checksumValue is hexadecimal. The bridge compares values, not
# documents: an uppercase document is not conformant SPDX and the comparison
# does not become a validator on that account, but it does refuse to compare a
# value that is not a SHA-256 at all.
SPDX_SHA256_VALUE = re.compile(r"^[0-9a-fA-F]{64}$")

PROV_BRIDGE = "variorum:prov"
PROV_MEMBERS = {"version"}
# PROV is not versioned: the family was published once, on 30 April 2013, with
# PROV-DM, PROV-O, PROV-N and PROV-CONSTRAINTS as Recommendations of that date
# and PROV-XML and PROV-AQ as Notes. A date is the only stable identifier the
# family offers, so the claim names one.
PROV_VERSIONS = ("2013",)

CYCLONEDX_BRIDGE = "variorum:cyclonedx"
CYCLONEDX_MEMBERS = {"specVersion", "serialNumber", "revision", "component"}
# ECMA-424 2nd edition (December 2025) standardises CycloneDX 1.7; the 1st
# edition (June 2024) standardises 1.6. The two published JSON schemas agree on
# the shape of every member this bridge reads — 1.7 only adds values — so both
# are named and 1.5 is not: no one verified the older schema, and a closed list
# says what was checked rather than what looks similar.
CYCLONEDX_VERSIONS = ("1.6", "1.7")
# §6.3 states the pattern: urn:uuid: and an RFC 4122 UUID, lowercase hex only.
# Unlike C2PA's URN there is no ecosystem emitting the other case that the
# published pattern would reject.
CYCLONEDX_SERIAL_PATTERN = re.compile(
    r"^urn:uuid:[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$"
)
# §5.3 and §6.6.1.3: a BOM-Link references a BOM or an element inside one. The
# claim already names one document and has no member for a second, so a
# BOM-Link is refused the way SPDX-4 refuses a DocumentRef element.
CYCLONEDX_BOMLINK_PREFIX = "urn:cdx:"
# §6.6.1.16.3: the content pattern is shared by every algorithm, so a SHA-256
# entry of 40 hex digits is schema-valid and is not a SHA-256 value; the length
# has to be checked by hand. Both cases are conformant and name the same bytes.
CYCLONEDX_SHA256_VALUE = re.compile(r"^[0-9a-fA-F]{64}$")


# STA-10: legal lifecycle transitions.
LEGAL_TRANSITIONS: dict[str, set[str]] = {
    "draft": {"candidate", "archived"},
    "candidate": {"approved", "rejected", "draft", "archived"},
    "approved": {"published", "superseded", "archived"},
    "published": {"superseded", "archived"},
    "superseded": {"archived"},
    "rejected": set(),
    "archived": {"draft"},
}


@dataclass
class Issue:
    """One conformance finding, always tied to a rule identifier.

    ``severity`` is ``error`` for a violated MUST and ``warning`` for a
    violated SHOULD; only errors make a record non-conformant (ADR-0005).
    """

    rule: str
    message: str
    severity: str = "error"

    def __str__(self) -> str:
        return f"[{self.rule}] {self.message}"


@dataclass
class Report:
    issues: list[Issue] = field(default_factory=list)

    def add(self, rule: str, message: str) -> None:
        self.issues.append(Issue(rule, message))

    def warn(self, rule: str, message: str) -> None:
        """Record a violated SHOULD. Warnings never invalidate a record."""
        self.issues.append(Issue(rule, message, severity="warning"))

    @property
    def errors(self) -> list[Issue]:
        return [issue for issue in self.issues if issue.severity == "error"]

    @property
    def warnings(self) -> list[Issue]:
        return [issue for issue in self.issues if issue.severity == "warning"]

    @property
    def ok(self) -> bool:
        return not self.errors


def file_digest(path: Path) -> str:
    """Return the sha256 digest of a file in Variorum form."""
    if not path.is_file():
        raise SystemExit(f"{path}: not a file")
    hasher = hashlib.sha256()
    try:
        with path.open("rb") as handle:
            for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                hasher.update(chunk)
    except OSError as error:
        raise SystemExit(unreadable_sentence(path, error)) from error
    return "sha256:" + hasher.hexdigest()


def artifact_identifiers(path: Path) -> tuple[str, str]:
    """The SHA-256 digest and the core of a content SWHID, in one pass.

    SWH-7 makes a consumer holding both the artifact and a ``cnt`` claim
    recompute the identifier from the bytes. The pre-image is ``blob <size>``,
    a NUL byte, then the bytes (SWHID 1.2 §5.2) — the same one
    ``git hash-object`` uses, and not a hash of the bytes alone (ADR-0012).

    Returns ``(sha256:<hex>, <40 hex digits>)``.
    """
    if not path.is_file():
        raise SystemExit(f"{path}: not a file")
    try:
        size = path.stat().st_size
        digest = hashlib.sha256()
        content = hashlib.sha1(b"blob %d\0" % size)
        with path.open("rb") as handle:
            for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(chunk)
                content.update(chunk)
    except OSError as error:
        raise SystemExit(unreadable_sentence(path, error)) from error
    return "sha256:" + digest.hexdigest(), content.hexdigest()


def unreadable_sentence(path: Path, error: OSError) -> str:
    """One sentence for a file the operating system will not open (ADR-0034)."""
    return f"{path}: cannot be read — {error.strerror or error}"


def read_text_file(path: Path) -> str:
    """Read a UTF-8 text file, refusing in the tool's own voice (ADR-0034).

    ``Path.read_text`` leaks two tracebacks a person cannot act on: a file the
    process may not open, and bytes that are not UTF-8. Every reader goes
    through this function, so either refusal becomes one sentence naming the
    path. Raises ``ValueError`` on purpose: the caller keeps its own error
    contract — a record or a document exits ``1``, a key file answers ``2``.
    """
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError as error:
        raise ValueError(f"{path}: not valid UTF-8 — {error}") from error
    except OSError as error:
        raise ValueError(unreadable_sentence(path, error)) from error


def unwritable_sentence(path: Path, error: OSError) -> str:
    """One sentence for a file the operating system will not create or write (ADR-0041)."""
    return f"{path}: cannot be written — {error.strerror or error}"


def write_text_file(path: Path, text: str) -> None:
    """Write a UTF-8 text file, refusing in the tool's own voice (ADR-0041).

    ``Path.write_text`` leaks the tracebacks ``read_text_file`` closes on the
    reading side: a parent directory that does not exist, a parent that is not
    a directory, a mode that denies the create, a target that is a directory,
    a record file made read-only. The three commands that write a file go
    through this function, so the failure is one sentence naming the path.
    Raises ``ValueError`` on purpose: each caller keeps its own error
    contract, and the three answer ``2`` — the exit they already use for a
    refusal that is not a rule violation.
    """
    try:
        path.write_text(text, encoding="utf-8")
    except OSError as error:
        raise ValueError(unwritable_sentence(path, error)) from error


def create_key_file(path: Path, mode: int) -> int:
    """Create a key file that must not already exist, or refuse in the tool's voice.

    ``keygen`` needs ``O_EXCL`` and a mode the JWK writer chooses, so it cannot
    go through ``write_text_file``. ``FileExistsError`` propagates untouched:
    each call site answers it with the sentence that fits — a private key that
    will not be overwritten, a public half that leaves nothing behind. Every
    other ``OSError`` — a missing parent, a parent that is not a directory, a
    mode that denies the create — becomes ADR-0041's one sentence naming the
    path.
    """
    try:
        return os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, mode)
    except FileExistsError:
        raise
    except OSError as error:
        raise ValueError(unwritable_sentence(path, error)) from error


def discard_key_file(descriptor: int, path: Path) -> None:
    """Close an empty key file that will not be written and remove it (ADR-0041).

    Used when the private half was created but the public half cannot be:
    the command then says nothing was written, so the empty file must not
    remain. Both operations are best-effort — the caller is already refusing.
    """
    try:
        os.close(descriptor)
    except OSError:
        pass
    try:
        path.unlink()
    except OSError:
        pass



class JsonDocumentError(ValueError):
    """A file that parses as JSON but is not one document with one reading.

    ``rule`` names the Variorum rule the shape breaks when a record reader is
    the caller (`CORE-17`), and is None for a token RFC 8259's grammar has no
    production for — every caller phrases that one as "not valid JSON", as it
    does for a syntax error.
    """

    def __init__(self, message: str, rule: str | None = None) -> None:
        super().__init__(message)
        self.rule = rule


def _reject_non_finite(path: Path, token: str) -> Any:
    """Refuse NaN, Infinity and -Infinity, which RFC 8259's grammar has no production for."""
    raise JsonDocumentError(f"{path}: not valid JSON — {token} is not a JSON value (RFC 8259)")


def _object_without_repeated_names(path: Path, pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    """Build an object, refusing a repeated member name (CORE-17)."""
    names = [name for name, _ in pairs]
    for name in names:
        if names.count(name) > 1:
            raise JsonDocumentError(f"{path}: duplicate member name {name!r}", rule="CORE-17")
    return dict(pairs)


def _string_problem(value: str) -> str | None:
    """The reason a string is not I-JSON (RFC 7493 §2.1), or None."""
    for character in value:
        code = ord(character)
        if 0xD800 <= code <= 0xDFFF:
            return f"the unpaired surrogate U+{code:04X}"
        if 0xFDD0 <= code <= 0xFDEF or code & 0xFFFE == 0xFFFE:
            return f"the noncharacter U+{code:04X}"
    return None


def _first_string_problem(value: Any) -> str | None:
    """The first I-JSON string problem in a parsed value, or None."""
    if isinstance(value, str):
        return _string_problem(value)
    if isinstance(value, dict):
        for name, item in value.items():
            problem = _string_problem(name) or _first_string_problem(item)
            if problem is not None:
                return problem
    elif isinstance(value, list):
        for item in value:
            problem = _first_string_problem(item)
            if problem is not None:
                return problem
    return None


def parse_json_document(text: str, path: Path) -> Any:
    """Parse the one JSON document ``text`` holds, refusing the shapes with no single reading.

    Three documents parse with `json.loads` and have no defined value. A
    non-finite number — ``NaN``, ``Infinity``, ``-Infinity`` — is Python's
    extension: RFC 8259's grammar has no production for it, so the file is not
    JSON and not a record (`CORE-1`). A member name repeated in one object and
    a string holding a surrogate or a noncharacter are JSON, but I-JSON forbids
    both (RFC 7493 §2.1, §2.3) and RFC 8785 §3.1 requires the data it
    canonicalises to be I-JSON — and `ATT-6` signs exactly those bytes, so
    either shape would leave the signature over a document with two readings
    (`CORE-17`).

    Raises `JsonDocumentError`, a ``ValueError``; each caller maps it to its
    own contract, as with `read_text_file` (ADR-0034). The message names the
    path and, for a repetition or a string, the member or the code point.
    """
    try:
        document = json.loads(
            text,
            object_pairs_hook=partial(_object_without_repeated_names, path),
            parse_constant=partial(_reject_non_finite, path),
        )
    except json.JSONDecodeError as error:
        raise JsonDocumentError(f"{path}: not valid JSON — {error}") from error
    problem = _first_string_problem(document)
    if problem is not None:
        raise JsonDocumentError(
            f"{path}: {problem} is not an I-JSON string (RFC 7493 §2.1)", rule="CORE-17"
        )
    return document


def record_id_for(digest: str) -> str:
    """Derive the record identifier from an artifact digest (ID-7, ID-8)."""
    return "urn:variorum:" + digest


def _days_in_month(year: int, month: int) -> int:
    """How many days ``month`` has in ``year``, Gregorian (RFC 3339 Appendix C)."""
    if month == 2:
        leap = year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)
        return 29 if leap else 28
    return 30 if month in (4, 6, 9, 11) else 31


def _shift_date(year: int, month: int, day: int, delta: int) -> tuple[int, int, int]:
    """Move a valid date by -1, 0 or +1 days; the offsets are smaller than that."""
    day += delta
    if day < 1:
        month -= 1
        if month < 1:
            month, year = 12, year - 1
        day = _days_in_month(year, month)
    elif day > _days_in_month(year, month):
        day, month = 1, month + 1
        if month > 12:
            month, year = 1, year + 1
    return year, month, day


def _offset_minutes(offset: str) -> int:
    """Minutes east of UTC that an RFC 3339 offset names."""
    if offset in ("Z", "z"):
        return 0
    sign = 1 if offset[0] == "+" else -1
    return sign * (int(offset[1:3]) * 60 + int(offset[4:6]))


def timestamp_problem(value: Any) -> str | None:
    """Why ``value`` is not a timestamp as §4 defines the term, or None when it is.

    ``TIMESTAMP_PATTERN`` decides the layout and the numeric ranges §5.6 and
    §5.7 state. Two properties need a calendar rather than a regular
    expression: the month must have the day the string names, and a second of
    60 is a leap second only at 23:59:60 UTC at the end of a month RFC 3339
    Appendix D names — June or December by first preference, March or
    September by second. §5.7 shifts that instant by the offset, so
    ``1990-12-31T15:59:60-08:00`` is the 1990 leap second and
    ``2026-12-31T23:59:60+01:00`` names no instant at all. ``-00:00`` is an
    offset (§4.3's unknown-local-offset convention), not the absence of one,
    which is why the pattern accepts it.
    """
    if not isinstance(value, str):
        return "not a string"
    match = TIMESTAMP_PATTERN.match(value)
    if not match:
        return "not an RFC 3339 date-time (the digits, a range of §5.6–§5.7 or the offset do not match)"
    year, month, day = int(value[0:4]), int(value[5:7]), int(value[8:10])
    hour, minute, second = int(value[11:13]), int(value[14:16]), int(value[17:19])
    if day > _days_in_month(year, month):
        return f"{value[:10]} is not a day that month has in the Gregorian calendar"
    if second == 60:
        days, remainder = divmod(hour * 60 + minute - _offset_minutes(match.group(1)), 24 * 60)
        if remainder != 23 * 60 + 59:
            return "a second of 60 is a leap second only at 23:59:60 UTC"
        utc_year, utc_month, utc_day = _shift_date(year, month, day, days)
        if utc_year < 0:
            return "the shifted instant falls before the year 0000 the profile covers (RFC 3339 §1)"
        if utc_month not in LEAP_SECOND_MONTHS or utc_day != _days_in_month(utc_year, utc_month):
            return "a leap second falls at the end of March, June, September or December (RFC 3339 §5.7, Appendix D)"
    return None


def is_timestamp(value: Any) -> bool:
    """True when the value is a timestamp as §4 defines the term."""
    return timestamp_problem(value) is None


def in_vocabulary(value: Any, vocabulary: Collection[str]) -> TypeGuard[str]:
    """True when ``value`` is a string the vocabulary contains.

    The type test is not decoration. A record is arbitrary JSON, and a
    membership test against a set raises ``TypeError`` for an array or an
    object; a validator answers a malformed value with a finding about the
    value, never with a traceback (MEMORY, 2026-12-01).
    """
    return isinstance(value, str) and value in vocabulary


def now_timestamp() -> str:
    """Current local time as an RFC 3339 timestamp with offset."""
    return datetime.now().astimezone().isoformat(timespec="seconds")


# --------------------------------------------------------------------------- #
# Validation
# --------------------------------------------------------------------------- #


def validate_core(record: dict[str, Any], report: Report) -> None:
    """CORE-1..CORE-6."""
    if not isinstance(record, dict):
        report.add("CORE-1", "the record must be a JSON object")
        return

    version = record.get("variorum")
    if not isinstance(version, str) or not VERSION_PATTERN.match(version):
        report.add("CORE-2", "'variorum' must be present and formatted <major>.<minor>")

    created = record.get("created")
    if (problem := timestamp_problem(created)) is not None:
        report.add("CORE-5", f"'created' must be an RFC 3339 timestamp with an explicit offset: {problem}")


def validate_identity(record: dict[str, Any], report: Report, artifact: Path | None) -> None:
    """ID-2..ID-12 plus the id/digest equality rule (ID-8)."""
    artifact_member = record.get("artifact")
    if not isinstance(artifact_member, dict):
        report.add("ID-1", "'artifact' must be present and must be an object")
        return

    digest = artifact_member.get("digest")
    if not isinstance(digest, str) or not DIGEST_PATTERN.match(digest):
        report.add("ID-2", "'artifact.digest' must match sha256:<64 lowercase hex>")
        digest = None

    # "when present" rules are triggered by the key, not by a value that
    # happens to be non-null: an explicit null is a member with no value, and
    # every one of these rules says what the member MUST be when it is written
    # (ID-4, ID-5, ID-10). `.get()` answers the same for "absent" and "null".
    size = artifact_member.get("size")
    if "size" in artifact_member and (not isinstance(size, int) or isinstance(size, bool) or size < 0):
        report.add("ID-4", "'artifact.size' must be a non-negative integer")
        size = None  # an unusable size cannot be compared with the bytes below

    media_type = artifact_member.get("mediaType")
    if "mediaType" in artifact_member and (
        not isinstance(media_type, str) or not MEDIA_TYPE_PATTERN.match(media_type)
    ):
        report.add("ID-5", "'artifact.mediaType' must follow the type/subtype syntax of RFC 2046")

    record_id = record.get("id")
    if not isinstance(record_id, str) or not ID_PATTERN.match(record_id):
        report.add("ID-7", "'id' must match urn:variorum:sha256:<64 lowercase hex>")
    elif digest and record_id != record_id_for(digest):
        report.add("ID-8", f"'id' must equal urn:variorum:<digest> (expected {record_id_for(digest)})")

    if "producer" in record:
        validate_actor(record["producer"], report, "producer")

    if artifact is not None and digest:
        actual = file_digest(artifact)
        if actual != digest:
            report.add("ID-3", f"artifact digest mismatch: record says {digest}, file is {actual}")
        elif size is not None and artifact.stat().st_size != size:
            report.add("ID-4", f"artifact size mismatch: record says {size}, file is {artifact.stat().st_size}")


def validate_actor(
    actor: Any,
    report: Report,
    member: str,
    shape_rule: str = "ID-10",
    kind_rule: str = "ID-11",
) -> None:
    """The actor shape shared by producer (ID-10..ID-12) and transitions (STA-6)."""
    if not isinstance(actor, dict):
        report.add(shape_rule, f"'{member}' must be an object")
        return
    if not isinstance(actor.get("name"), str) or not actor["name"]:
        report.add(shape_rule, f"'{member}.name' must be a non-empty string")
    if "kind" in actor and not in_vocabulary(actor["kind"], ACTOR_KINDS):
        report.add(kind_rule, f"'{member}.kind' must be one of {sorted(ACTOR_KINDS)}")
    if actor.get("kind") == "software":
        software = actor.get("software")
        if not isinstance(software, dict) or not isinstance(software.get("name"), str):
            report.warn("ID-12", f"'{member}.software' should identify the software by name")


def validate_scheme(record: dict[str, Any], report: Report) -> None:
    """SCH-1..SCH-4, SCH-8 and the SCH-10 recommendation."""
    scheme = record.get("scheme")
    if not isinstance(scheme, dict):
        report.add("SCH-1", "'scheme' must be present and must be an object")
        return

    name = scheme.get("name")
    if not isinstance(name, str) or not SCHEME_NAME_PATTERN.match(name):
        report.add("SCH-2", "'scheme.name' must be a lowercase string matching ^[a-z][a-z0-9-]*$")
        return

    if name in SCHEMES_WITHOUT_VERSION:
        # SCH-3 forbids the member, not a non-null value: `"version": null` is
        # the member written with no value, and the schema's `not: required`
        # reads it the same way.
        if "version" in scheme:
            report.add("SCH-3", "'scheme.version' must be absent when scheme.name is 'none'")
    elif "version" not in scheme:
        # The same reading on the other branch. SCH-3 asks the member to be
        # present, and §4 defines a present member as one whose key appears;
        # a written null is present. The type of the value is not a rule here,
        # which is why the schema does not assert one (ADR-0025).
        report.add("SCH-3", "'scheme.version' must be present unless scheme.name is 'none'")

    if "authority" in scheme:
        authority = scheme["authority"]
        if not isinstance(authority, str) or not URI_PATTERN.match(authority):
            report.add("SCH-4", "'scheme.authority' must be an absolute URI")

    if "sequence" in scheme:
        sequence = scheme["sequence"]
        if not isinstance(sequence, int) or isinstance(sequence, bool) or sequence < 0:
            report.add("SCH-8", "'scheme.sequence' must be a non-negative integer")

    if name not in RESERVED_SCHEMES and not name.startswith("x-"):
        report.warn("SCH-10", f"scheme name '{name}' is project-specific and should carry the 'x-' prefix")


def validate_lineage(record: dict[str, Any], report: Report) -> None:
    """LIN-1..LIN-5."""
    # LIN-1 constrains `lineage` when present; a key written as null is present
    # and is not an object. `if "lineage" not in record` is the only silence.
    if "lineage" not in record:
        return
    lineage = record["lineage"]
    if not isinstance(lineage, dict):
        report.add("LIN-1", "'lineage' must be an object")
        return

    parents = lineage.get("parents")
    if not isinstance(parents, list) or not parents:
        report.add("LIN-2", "'lineage.parents' must be a non-empty array")
        return

    own_id = record.get("id")
    for index, parent in enumerate(parents):
        if not isinstance(parent, dict):
            report.add("LIN-3", f"parents[{index}] must be an object")
            continue
        parent_id = parent.get("id")
        if not isinstance(parent_id, str) or not ID_PATTERN.match(parent_id):
            report.add("LIN-3", f"parents[{index}].id must be a Variorum identifier")
        elif own_id and parent_id == own_id:
            report.add("LIN-5", f"parents[{index}].id must not equal the record's own id")
        if not in_vocabulary(parent.get("relation"), RELATIONS):
            report.add("LIN-4", f"parents[{index}].relation must be one of {sorted(RELATIONS)}")


def validate_recipe(record: dict[str, Any], report: Report) -> None:
    """REC-1..REC-24 (the structural subset that can be checked statically)."""
    # REC-1 constrains the member when present; a key written as null is a
    # recipe that is not an object, not the silence of a record without one.
    if "recipe" not in record:
        return
    recipe = record["recipe"]
    if not isinstance(recipe, dict):
        report.add("REC-1", "'recipe' must be an object")
        return

    validate_recipe_body(recipe, report, "recipe")


def validate_source(source: Any, report: Report, path: str) -> None:
    """REC-4: a source object carrying a repository URI or a source identifier.

    The rule names what each member *is* — `ref` a repository URI, `digest` a
    Variorum id or a `sha256:` digest — so a member that is present with
    another shape is a finding, not a value the truthiness of which decides
    whether the source exists (ADR-0025).
    """
    if not isinstance(source, dict):
        report.add("REC-4", f"'{path}' must be an object carrying a 'ref' or a 'digest'")
        return
    if "ref" not in source and "digest" not in source:
        report.add("REC-4", f"'{path}' must carry a 'ref' (a repository URI) or a 'digest'")
        return
    if "ref" in source:
        ref = source["ref"]
        if not isinstance(ref, str) or not URI_PATTERN.match(ref):
            report.add("REC-4", f"'{path}.ref' must be a repository URI: an absolute URI")
    if "digest" in source:
        digest = source["digest"]
        if not isinstance(digest, str) or not (ID_PATTERN.match(digest) or DIGEST_PATTERN.match(digest)):
            report.add("REC-4", f"'{path}.digest' must be a Variorum id or a sha256: digest")


def validate_recipe_body(recipe: dict[str, Any], report: Report, path: str) -> None:
    """Rules shared by a recipe and by each stage of a hybrid recipe (REC-19)."""
    kind = recipe.get("kind")
    if not in_vocabulary(kind, RECIPE_KINDS):
        report.add("REC-2", f"'{path}.kind' must be one of {sorted(RECIPE_KINDS)}")
        return

    if kind == "build":
        if "source" not in recipe:
            report.add("REC-4", f"a build recipe must declare '{path}.source' with a ref or a digest")
        else:
            validate_source(recipe["source"], report, f"{path}.source")
        tools = recipe.get("tool")
        if tools is None:
            report.add("REC-3", f"a build recipe must declare '{path}.tool' (the toolchain)")
        else:
            tool_list = tools if isinstance(tools, list) else [tools]
            if not tool_list:
                report.add("REC-3", f"'{path}.tool' must identify at least one tool")
            for index, tool in enumerate(tool_list):
                if not isinstance(tool, dict) or not isinstance(tool.get("name"), str) or not tool.get("name"):
                    report.add("REC-3", f"'{path}.tool[{index}]' must identify the tool by name")
                elif not tool.get("version"):
                    report.warn("REC-5", f"'{path}.tool[{index}]' should identify the tool version")
    elif "source" in recipe:
        # REC-4 shapes `source` wherever it appears; only a build recipe is
        # required to carry one (REC-3). A null source in a manual recipe is a
        # member that carries neither ref nor digest, not an absent member.
        validate_source(recipe["source"], report, f"{path}.source")

    if kind == "generative":
        tool = recipe.get("tool")
        # REC-7: `name` and `model` are what identifies the model; an empty
        # string, a number or a container names nothing. Both implementations
        # read the member as text, which is why $defs/tool types `name` and the
        # schema requires both members (ADR-0025).
        has_tool = (
            isinstance(tool, dict)
            and isinstance(tool.get("name"), str)
            and bool(tool["name"])
            and isinstance(tool.get("model"), str)
            and bool(tool["model"])
        )
        if not has_tool:
            report.add("REC-7", f"a generative recipe must declare '{path}.tool' with name and model")
        has_snapshot = isinstance(tool, dict) and tool.get("snapshot") is not None
        if not has_snapshot and recipe.get("generatedAt") is None:
            report.add("REC-8", f"a generative recipe must record '{path}.tool.snapshot' or 'generatedAt'")
        if not isinstance(recipe.get("prompt"), str):
            report.add("REC-6", f"a generative recipe must record the prompt verbatim in '{path}.prompt'")

    if kind == "hybrid":
        stages = recipe.get("stages")
        if not isinstance(stages, list) or not stages:
            report.add("REC-19", f"a hybrid recipe must declare '{path}.stages'")
        else:
            for index, stage in enumerate(stages):
                stage_path = f"{path}.stages[{index}]"
                if not isinstance(stage, dict) or not in_vocabulary(stage.get("kind"), ("build", "generative")):
                    report.add("REC-19", f"'{stage_path}.kind' must be 'build' or 'generative'")
                    continue
                validate_recipe_body(stage, report, stage_path)

    # REC-9: `prompt` holds the value of one generator field, never a
    # concatenation. A generative recipe is checked by REC-6, the rule that
    # requires the member there; a prompt written anywhere else is still a
    # field's value, and that value is text.
    if kind != "generative" and "prompt" in recipe and not isinstance(recipe["prompt"], str):
        report.add("REC-9", f"'{path}.prompt' must hold the value of one field as a string, never a concatenation")

    # REC-24: promptField connects `prompt` to the generator's own vocabulary
    # (REC-23). Its shape is checkable; whether the provider has a field by that
    # name is not, which is why REC-23 is a SHOULD and draws no warning here.
    if "promptField" in recipe:
        prompt_field = recipe.get("promptField")
        if not isinstance(prompt_field, str) or not prompt_field.strip():
            report.add("REC-24", f"'{path}.promptField' must be a non-empty string naming the generator's field")
        if not isinstance(recipe.get("prompt"), str):
            report.add("REC-24", f"'{path}.promptField' must not appear without '{path}.prompt'")

    inputs = recipe.get("inputs")
    if "inputs" in recipe:
        if not isinstance(inputs, list):
            report.add("REC-14", f"'{path}.inputs' must be an array")
        else:
            for index, item in enumerate(inputs):
                if (
                    not isinstance(item, dict)
                    or not isinstance(item.get("ref"), str)
                    or not isinstance(item.get("role"), str)
                    or not item["ref"]
                    or not item["role"]
                ):
                    report.add(
                        "REC-14",
                        f"'{path}.inputs[{index}]' must carry a 'ref' and a 'role', both non-empty strings "
                        "(REC-14, REC-16: a role is a token naming the input's function)",
                    )
                elif not (ID_PATTERN.match(item["ref"]) or URI_PATTERN.match(item["ref"])):
                    report.add("REC-15", f"'{path}.inputs[{index}].ref' must be a Variorum id or an absolute URI")

    determinism = recipe.get("determinism")
    if "determinism" in recipe and determinism not in DETERMINISM_GRADES:
        grades = ", ".join(DETERMINISM_GRADES[:-1]) + " or " + DETERMINISM_GRADES[-1]
        report.warn("REC-12", f"'{path}.determinism' should be one of {grades}")
    if determinism == "content":
        parameters = recipe.get("parameters")
        normalization = parameters.get("normalization") if isinstance(parameters, dict) else None
        if not isinstance(normalization, str) or not normalization.strip():
            report.warn(
                "REC-22",
                f"'{path}.parameters.normalization' should state how two executions of a content-deterministic recipe are compared",
            )

    if "generatedAt" in recipe and (problem := timestamp_problem(recipe["generatedAt"])) is not None:
        report.add("CORE-6", f"'{path}.generatedAt' must be an RFC 3339 timestamp with an explicit offset: {problem}")


def validate_state(record: dict[str, Any], report: Report) -> None:
    """STA-2..STA-12."""
    # STA-1 constrains the member when present; `"state": null` is a lifecycle
    # that is not an object, not a record without one (STA-15 is the silence).
    if "state" not in record:
        return
    state = record["state"]
    if not isinstance(state, dict):
        report.add("STA-1", "'state' must be an object")
        return

    current = state.get("current")
    if not in_vocabulary(current, STATES):
        report.add("STA-2", f"'state.current' must be one of {sorted(STATES)}")
        current = None  # nothing below can compare a value that is not a state

    transitions = state.get("transitions")
    if not isinstance(transitions, list):
        report.add("STA-3", "'state.transitions' must be an array (it may be empty)")
        transitions = []

    previous_to: Any = None
    seen_transition = False
    for index, transition in enumerate(transitions):
        if not isinstance(transition, dict):
            report.add("STA-4", f"transitions[{index}] must be an object")
            continue
        for member in ("from", "to", "actor", "at"):
            if member not in transition:
                report.add("STA-4", f"transitions[{index}] is missing '{member}'")
        if (problem := timestamp_problem(transition.get("at"))) is not None:
            report.add("STA-5", f"transitions[{index}].at must be an RFC 3339 timestamp with offset: {problem}")
        if isinstance(transition.get("actor"), dict):
            validate_actor(transition["actor"], report, f"transitions[{index}].actor", shape_rule="STA-6")
        elif "actor" in transition:
            report.add("STA-6", f"transitions[{index}].actor must identify the decision-maker")

        source_state = transition.get("from")
        target_state = transition.get("to")
        if not seen_transition and not in_vocabulary(source_state, INITIAL_STATES):
            report.add("STA-9", "the first transition must start from 'draft' or 'candidate'")
        # The sentinel is a flag, not `None`: a transition whose `to` is null
        # or another non-state leaves `previous_to` as that value, and the next
        # transition must still be judged against it (STA-8).
        if seen_transition and source_state != previous_to:
            report.add("STA-8", f"transitions[{index}] starts from '{source_state}' but the previous one ended in '{previous_to}'")
        if not (in_vocabulary(source_state, STATES) and in_vocabulary(target_state, STATES)):
            # STA-10: a transition not listed in §5.4 is invalid. A value that
            # is not a state cannot be found in that table either, so it is a
            # finding rather than a comparison the check skips.
            report.add(
                "STA-10",
                f"transitions[{index}] must name two states of §5.2; found {source_state!r} -> {target_state!r}",
            )
        elif target_state not in LEGAL_TRANSITIONS[source_state]:
            report.add("STA-10", f"illegal transition {source_state} -> {target_state}")
        previous_to = target_state
        seen_transition = True

    if current is not None:
        if transitions:
            last_to = transitions[-1].get("to") if isinstance(transitions[-1], dict) else None
            if last_to != current:
                report.add("STA-7", f"'state.current' is '{current}' but the last transition ends in '{last_to}'")
        elif current not in INITIAL_STATES:
            report.add("STA-7", "'state.current' must be 'draft' or 'candidate' when there are no transitions")

    if current == "superseded":
        successor = state.get("supersededBy")
        if not isinstance(successor, str) or not ID_PATTERN.match(successor):
            report.add("STA-12", "'state.supersededBy' must be a Variorum identifier when the state is 'superseded'")


def validate_attestation(record: dict[str, Any], report: Report) -> None:
    """ATT-1..ATT-5."""
    # ATT-1 constrains the member when present: ``"attestation": null`` is a
    # claim that is not an object, not the silence a missing key means. Using
    # ``.get()`` here would read the two as the same value (MEMORY, 2026-11-27).
    if "attestation" not in record:
        return
    attestation = record["attestation"]
    if not isinstance(attestation, (dict, list)):
        report.add("ATT-1", "'attestation' must be an object or an array of objects")
        return
    entries = attestation if isinstance(attestation, list) else [attestation]
    if isinstance(attestation, list) and not entries:
        report.add("ATT-1", "'attestation' must not be an empty array")
        return
    # ATT-6 signs the JCS form of the record. A number the canonical form
    # cannot write leaves no bytes to sign, so an attestation beside one cannot
    # hold however it was produced (ADR-0040). The number alone is not the
    # defect: RFC 7493 §2.2 states the range as a recommendation, and CON-8
    # forbids rejecting a record for that reason alone.
    problem = canonical_form_problem(record)
    if problem is not None:
        report.add("ATT-6", f"the record carries 'attestation' but {problem}")
    for index, entry in enumerate(entries):
        if not isinstance(entry, dict):
            report.add("ATT-1", f"attestation[{index}] must be an object")
            continue
        if "algorithm" not in entry or "signature" not in entry:
            report.add("ATT-2", f"attestation[{index}] must carry 'algorithm' and 'signature'")
        if "algorithm" in entry and not in_vocabulary(entry["algorithm"], ALGORITHMS):
            report.add("ATT-5", f"attestation[{index}].algorithm must be one of {sorted(ALGORITHMS)}")
        signature = entry.get("signature")
        if "signature" in entry and (not isinstance(signature, str) or not re.match(r"^[A-Za-z0-9_-]+$", signature)):
            report.add("ATT-3", f"attestation[{index}].signature must be base64url without padding")
        keyid = entry.get("keyid")
        if "keyid" in entry and not isinstance(keyid, str):
            report.add("ATT-4", f"attestation[{index}].keyid must be a string")


def validate_declaration(record: dict[str, Any], report: Report) -> None:
    """CON-5, CON-6 and the CORE-7 recommendation about extensions["variorum:conformance"]."""
    # CON-5 says "when present": a key written as null is a declaration that is
    # not an array, not the silence of an undeclared record. Membership, not a
    # defaulted lookup, is what tells the two apart (MEMORY, 2026-11-27).
    extensions = record.get("extensions")
    declared: list[str] | None = None
    if isinstance(extensions, dict) and "variorum:conformance" in extensions:
        declared = extensions["variorum:conformance"]
        if not isinstance(declared, list) or not all(isinstance(item, str) for item in declared):
            report.add("CON-5", "'variorum:conformance' must be an array of class names")
            declared = None
        else:
            unknown = [item for item in declared if item not in CONFORMANCE_CLASSES]
            if unknown:
                report.add("CON-5", f"unknown conformance class {unknown}; expected a subset of {sorted(CONFORMANCE_CLASSES)}")
            for class_name in declared:
                # CON-6 is about a member that is not there at all. A member that
                # is there and is not an object is the rule for that member's
                # business (LIN-1, REC-1, ATT-1), and reporting both would name
                # one defect twice.
                if class_name in CONFORMANCE_CLASSES and class_name != "core" and class_name not in record:
                    report.add("CON-6", f"the record declares '{class_name}' but carries no '{class_name}' member")

    declared_names = set(declared) if declared is not None else set()
    for class_name in ("lineage", "recipe", "attestation"):
        if class_name in record and class_name not in declared_names:
            report.warn("CORE-7", f"the record carries '{class_name}' but does not declare the '{class_name}' class")


def validate_extensions(record: dict[str, Any], report: Report) -> None:
    """CORE-9..CORE-11."""
    # CORE-9 constrains the member when present; `"extensions": null` is a
    # member that is not an object, not a record without extensions.
    if "extensions" not in record:
        return
    extensions = record["extensions"]
    if not isinstance(extensions, dict):
        report.add("CORE-9", "'extensions' must be an object")
        return
    for key in extensions:
        if ":" not in key:
            report.warn("CORE-10", f"extension key '{key}' should be namespaced with a '<prefix>:<name>' form")


def validate_semver_bridge(record: dict[str, Any], report: Report) -> None:
    """SEM-1..SEM-5 and SEM-7 (spec/90-extensions/semver.md).

    The bridge is opt-in: only a record carrying ``extensions["variorum:semver"]``
    is held to these rules. Every other record keeps the SCH-7 opacity, so a
    core implementation that does not implement this bridge is not affected.
    """
    extensions = record.get("extensions")
    if not isinstance(extensions, dict):
        return
    if SEMVER_BRIDGE not in extensions:
        return
    claim = extensions[SEMVER_BRIDGE]
    if not isinstance(claim, dict):
        report.add("SEM-1", "'variorum:semver' must be an object")
        return

    scheme = record.get("scheme")
    scheme = scheme if isinstance(scheme, dict) else {}
    name = scheme.get("name")
    version = scheme.get("version")

    if name != "semver":
        report.add("SEM-2", f"a SemVer bridge claim requires scheme.name 'semver', found {name!r}")

    if name == "semver":
        if not isinstance(version, str):
            report.add("SEM-3", "'scheme.version' must be present and carry a SemVer 2.0.0 version")
        elif not SEMVER_PATTERN.fullmatch(version):
            report.add(
                "SEM-3",
                f"'{version}' is not a SemVer 2.0.0 version: a range, a tag prefix, a partial version "
                "and surrounding whitespace are not versions",
            )
        if scheme.get("authority") != SEMVER_AUTHORITY:
            report.warn("SEM-7", f"a SemVer bridge record should name its authority: {SEMVER_AUTHORITY}")

    if "sequence" in scheme:
        report.add("SEM-4", "a SemVer bridge record must not carry 'scheme.sequence': SemVer defines the order")

    if "tag" in claim:
        # SEM-5 constrains the member when present, and §4 defines present as
        # the key. `.get()` answered the same for a missing key and for a
        # written null, so `"tag": null` skipped the rule the schema enforces.
        tag = claim["tag"]
        if not isinstance(tag, str) or not tag or any(character.isspace() for character in tag):
            report.add("SEM-5", "'tag' must be a non-empty string without whitespace")
        elif isinstance(version, str):
            precedence = version.split("+", 1)[0]
            if not tag.endswith(precedence):
                report.add("SEM-5", f"tag {tag!r} does not end with the release version {precedence!r}")


def validate_c2pa_bridge(record: dict[str, Any], report: Report) -> None:
    """C2P-1..C2P-6 (spec/90-extensions/c2pa.md).

    The claim is a pointer to a C2PA manifest, never a copy of it. Only records
    carrying ``extensions["variorum:c2pa"]`` are held to these rules; a record
    for an artifact that happens to carry a manifest, without the claim, says
    nothing about it (ADR-0011).
    """
    extensions = record.get("extensions")
    if not isinstance(extensions, dict):
        return
    if C2PA_BRIDGE not in extensions:
        return
    claim = extensions[C2PA_BRIDGE]
    if not isinstance(claim, dict):
        report.add("C2P-1", "'variorum:c2pa' must be an object")
        return

    manifest = claim.get("manifest")
    if not isinstance(manifest, str) or not manifest:
        report.add("C2P-2", "'manifest' must carry the urn:c2pa: URN of the active manifest")
    elif not C2PA_URN_PATTERN.fullmatch(manifest):
        report.add(
            "C2P-2",
            f"{manifest!r} is not a urn:c2pa: URN: expected 'urn:c2pa:' followed by a UUID, "
            "with the optional claim-generator and version-reason components C2PA defines",
        )

    location = claim.get("location")
    if location not in ("embedded", "external"):
        report.add("C2P-3", "'location' must be 'embedded' or 'external'")

    uri = claim.get("uri")
    if location == "external":
        if uri is None:
            report.add("C2P-4", "an external manifest requires 'uri': without it the manifest cannot be located")
        elif not isinstance(uri, str) or not ABSOLUTE_URI_PATTERN.match(uri):
            report.add("C2P-4", f"{uri!r} is not an absolute URI reference")
    elif location == "embedded" and "uri" in claim:
        report.add("C2P-4", "an embedded manifest must not carry 'uri': the bytes carry the manifest")

    unknown = sorted(set(claim) - C2PA_MEMBERS)
    if unknown:
        report.add("C2P-5", f"the C2PA claim defines 'manifest', 'location' and 'uri' only; found {unknown}")

    record_id = record.get("id")
    if isinstance(record_id, str) and record_id.startswith("urn:c2pa:"):
        report.add(
            "C2P-6",
            "'id' must stay the urn:variorum: identifier derived from artifact.digest; "
            "the C2PA URN belongs in extensions['variorum:c2pa'].manifest",
        )


def validate_swhid_bridge(record: dict[str, Any], report: Report, artifact: Path | None = None) -> None:
    """SWH-1..SWH-7 (spec/90-extensions/swhid.md).

    The bridge cites a Software Heritage identifier as a sibling claim, never
    as the artifact's identity. Only records carrying
    ``extensions["variorum:swhid"]`` are held to these rules; a record for an
    archived artifact without the claim says nothing about the archive
    (ADR-0012).

    When the caller holds the artifact, SWH-7 is performed too: a ``cnt``
    identifier is the one object type the bytes determine, so it is recomputed
    and a disagreement is reported (ADR-0028).
    """
    extensions = record.get("extensions")
    if not isinstance(extensions, dict):
        return
    if SWHID_BRIDGE not in extensions:
        return
    claim = extensions[SWHID_BRIDGE]
    if not isinstance(claim, dict):
        report.add("SWH-1", "'variorum:swhid' must be an object")
        return

    unknown = sorted(set(claim) - SWHID_MEMBERS)
    if unknown:
        report.add("SWH-3", f"the SWHID claim defines 'swhid' only; found {unknown}")

    # SWH-6 before the claim's own shape, so that a record which promoted an
    # identifier to its identity is told why even when the claim is malformed.
    record_id = record.get("id")
    if isinstance(record_id, str) and record_id.startswith("swh:"):
        report.add(
            "SWH-6",
            "'id' must stay the urn:variorum: identifier derived from artifact.digest; "
            "a SWHID is a sibling identifier, and a reader cannot recompute it from the bytes",
        )
    artifact_member = record.get("artifact")
    digest = artifact_member.get("digest") if isinstance(artifact_member, dict) else None
    if isinstance(digest, str) and digest.startswith("swh:"):
        report.add(
            "SWH-6",
            "'artifact.digest' must be 'sha256:' over the artifact's bytes; a SWHID hashes "
            "a different pre-image, header and algorithm included",
        )

    value = claim.get("swhid")
    if not isinstance(value, str) or not value:
        report.add("SWH-2", "'swhid' must carry one SWHID of scheme version 1")
        return
    if any(character.isspace() for character in value):
        report.add("SWH-2", f"{value!r} contains whitespace: a SWHID is a token, not prose")
        return
    match = SWHID_PATTERN.fullmatch(value)
    if match is None:
        report.add(
            "SWH-2",
            f"{value!r} is not a SWHID of scheme version 1: expected 'swh:1:', an object type "
            "('cnt', 'dir', 'rev', 'rel' or 'snp'), 40 lowercase hexadecimal digits, and "
            "optional ';name=value' qualifiers",
        )
        return

    object_type = match.group("type")
    qualifiers: dict[str, str] = {}
    for part in match.group("tail").split(";"):
        if not part:
            continue
        name, separator, qualifier_value = part.partition("=")
        if not separator or name not in SWHID_QUALIFIERS or not qualifier_value:
            report.add(
                "SWH-2",
                f"{part!r} is not a SWHID qualifier: expected 'name=value' with a non-empty "
                "value and a name among origin, visit, anchor, path, lines, bytes",
            )
            continue
        if name in qualifiers:
            report.add("SWH-4", f"qualifier {name!r} appears more than once; SWHID allows each at most once")
            continue
        qualifiers[name] = qualifier_value

    fragments = sorted(set(qualifiers) & SWHID_FRAGMENT_QUALIFIERS)
    if fragments:
        report.add(
            "SWH-5",
            f"fragment qualifier {fragments[0]!r} narrows the SWHID to part of a content; a record "
            "identifies one whole artifact, and a fragment belongs in a namespaced extension",
        )

    visit = qualifiers.get("visit")
    if visit is not None:
        if "origin" not in qualifiers:
            report.add("SWH-4", "'visit' requires 'origin': a snapshot of branches has no meaning without its repository")
        if not SWHID_SNAPSHOT_PATTERN.fullmatch(visit):
            report.add("SWH-4", f"visit {visit!r} must be the core SWHID of a snapshot ('swh:1:snp:...')")

    path = qualifiers.get("path")
    if path is not None:
        if object_type not in ("cnt", "dir"):
            report.add("SWH-4", f"'path' is only valid for content and directory objects, not for a {object_type!r} object")
        elif not path.startswith("/"):
            report.add("SWH-4", f"path {path!r} must be absolute: a SWHID path names a location below a root directory")

    anchor = qualifiers.get("anchor")
    if anchor is not None:
        if "path" not in qualifiers:
            report.add("SWH-4", "'anchor' requires 'path': the anchor is the node the path is read from")
        if not SWHID_ANCHOR_PATTERN.fullmatch(anchor):
            report.add("SWH-4", f"anchor {anchor!r} must be the core SWHID of a directory, revision, release or snapshot")

    origin = qualifiers.get("origin")
    if origin is not None and not ABSOLUTE_URI_PATTERN.match(origin):
        report.add("SWH-4", f"origin {origin!r} is not a URI: it must begin with a scheme such as 'https:'")

    # SWH-7: a content identifier is the one object type the bytes determine, so
    # a consumer holding both can recompute it. `validate --artifact` is that
    # consumer; it already opens the file for the digest and the size. The
    # comparison is over the core identifier: a qualifier names context the
    # bytes cannot (an origin, a path, a visit), so it forms no part of what the
    # recomputation produces.
    if object_type == "cnt" and artifact is not None:
        file_digest_value, content_hash = artifact_identifiers(artifact)
        if file_digest_value == digest:
            core = value.split(";", 1)[0]
            expected = "swh:1:cnt:" + content_hash
            if core != expected:
                report.add(
                    "SWH-7",
                    f"SWHID mismatch: the record claims {core}, and the bytes hash to {expected}",
                )


def validate_spdx_bridge(record: dict[str, Any], report: Report) -> None:
    """SPDX-1..SPDX-6 (spec/90-extensions/spdx.md).

    The claim is a pointer at a bill of materials, never a copy of one of its
    checksums: SPDX carries checksums in the same algorithms Variorum uses, so a
    copy would often be numerically right while being a statement the record is
    not entitled to make. Only records carrying
    ``extensions["variorum:spdx"]`` are held to these rules; a record for an
    artifact that happens to be listed in an SBOM, without the claim, says
    nothing about the SBOM (ADR-0013).
    """
    extensions = record.get("extensions")
    if not isinstance(extensions, dict):
        return
    if SPDX_BRIDGE not in extensions:
        return
    claim = extensions[SPDX_BRIDGE]
    if not isinstance(claim, dict):
        report.add("SPDX-1", "'variorum:spdx' must be an object")
        return

    unknown = sorted(set(claim) - SPDX_MEMBERS)
    if unknown:
        report.add(
            "SPDX-5",
            f"the SPDX claim defines 'version', 'document' and 'element' only; found {unknown}",
        )

    version = claim.get("version")
    if version not in SPDX_VERSIONS:
        report.add(
            "SPDX-2",
            "'version' must be '2.3', the SPDXVersion this bridge is written against: "
            "SPDX 3.0 replaced the document model and needs its own bridge",
        )

    document = claim.get("document")
    if not isinstance(document, str) or not document:
        report.add("SPDX-3", "'document' must carry the SPDX document namespace")
        document = None
    elif not SPDX_DOCUMENT_PATTERN.fullmatch(document):
        report.add(
            "SPDX-3",
            f"{document!r} is not a document namespace: expected an absolute URI with a scheme "
            "and no '#', which SPDX reserves for element URIs",
        )

    if "element" in claim:
        # SPDX-4 shapes the member when present; a written null is present and
        # is not an SPDX identifier, so `.get(...) is not None` read it as the
        # silence the rule does not describe (ADR-0024, ADR-0025).
        element = claim["element"]
        if not isinstance(element, str) or not SPDX_ELEMENT_PATTERN.fullmatch(element):
            report.add(
                "SPDX-4",
                f"{element!r} is not an SPDX element identifier: expected 'SPDXRef-' followed by "
                "letters, digits, '.' or '-'",
            )
        elif element == SPDX_RESERVED_ELEMENT:
            report.add(
                "SPDX-4",
                "'SPDXRef-DOCUMENT' names the document itself, which is not one of the things it "
                "describes; omit 'element' to point at the document without naming an element",
            )

    record_id = record.get("id")
    if isinstance(record_id, str) and isinstance(document, str):
        if record_id == document or record_id.startswith(document + "#"):
            report.add(
                "SPDX-6",
                "'id' must stay the urn:variorum: identifier derived from artifact.digest; "
                "a namespace or an element URI changes when the document is reissued and no "
                "reader can recompute it from the artifact's bytes",
            )


@dataclass
class SpdxComparison:
    """The outcome of comparing a record's SPDX claim with the document it names.

    ``status`` is the exit status the command returns: ``0`` when every
    comparison the claim defines agreed, ``1`` when one disagreed, and ``2``
    when the claim defines no comparison at all (SPDX-7, SPDX-8). ``lines`` is
    what was read, in print order, and ``failures`` holds the sentences that
    explain a non-zero status, each prefixed with the rule being executed.
    """

    status: int
    lines: list[str] = field(default_factory=list)
    failures: list[str] = field(default_factory=list)


def spdx_checksums(element: dict[str, Any]) -> dict[str, str]:
    """The algorithm → value pairs an SPDX element carries, ignoring malformed entries."""
    checksums = element.get("checksums")
    if not isinstance(checksums, list):
        return {}
    pairs: dict[str, str] = {}
    for entry in checksums:
        if not isinstance(entry, dict):
            continue
        algorithm = entry.get("algorithm")
        value = entry.get("checksumValue")
        if isinstance(algorithm, str) and isinstance(value, str):
            pairs[algorithm] = value
    return pairs


def spdx_element(document: dict[str, Any], identifier: str) -> tuple[str, dict[str, Any]] | None:
    """Find the file or package element an SPDXID names, and say which it is.

    SPDX-4 lets a claim name a package or a file element; no other member of a
    document describes one whole artifact. The lookup happens in the document
    the reader supplied and never fetches one by its namespace (90.10).
    """
    for member, kind in (("files", "file"), ("packages", "package")):
        entries = document.get(member)
        if not isinstance(entries, list):
            continue
        for entry in entries:
            if isinstance(entry, dict) and entry.get("SPDXID") == identifier:
                return kind, entry
    return None


def compare_spdx(
    record: dict[str, Any],
    document: dict[str, Any],
    artifact: Path | None = None,
) -> SpdxComparison:
    """Perform the consumer's comparison of SPDX-7 against the document a claim names.

    ``validate`` never opens a foreign document (90.10): a record's conformance
    must not depend on which file a reader happens to hold. This function is
    the other half — what SPDX-7 asks a consumer holding the artifact, the
    document and the claim to do. It reads only the facts the claim names: the
    document namespace and edition, the element, and that element's checksums.
    It does not decide whether the document is conformant SPDX, and it refuses
    to compare a value the claim gives it no standing to compare (SPDX-8).
    """
    extensions = record.get("extensions")
    claim = extensions.get(SPDX_BRIDGE) if isinstance(extensions, dict) else None
    if not isinstance(claim, dict):
        return SpdxComparison(2, ["claim     (none)"], [
            "[SPDX-1] the record carries no 'variorum:spdx' claim: there is no document to check",
        ])

    element = claim.get("element")
    claim_line = f"claim     SPDX {claim.get('version')}  {claim.get('document')}"
    if isinstance(element, str):
        claim_line += f"  element {element}"
    lines = [claim_line]

    namespace = document.get("documentNamespace")
    declared_version = document.get("spdxVersion")
    lines.append(
        "document  "
        + (declared_version if isinstance(declared_version, str) else "(no SPDXVersion)")
        + "  "
        + (namespace if isinstance(namespace, str) else "(no documentNamespace)")
    )

    if not isinstance(namespace, str) or not namespace:
        return SpdxComparison(2, lines, [
            "[SPDX-3] the document states no 'documentNamespace', so it cannot be read as the document the claim names",
        ])
    if claim.get("document") != namespace:
        return SpdxComparison(1, lines, [
            f"[SPDX-3] the claim names {claim.get('document')}; this document's namespace is {namespace}",
        ])

    if not isinstance(declared_version, str) or not declared_version.startswith("SPDX-"):
        return SpdxComparison(2, lines, [
            "[SPDX-2] the document states no 'SPDXVersion' of the form SPDX-<major>.<minor>, "
            f"so the edition the claim names ({claim.get('version')}) cannot be confirmed",
        ])
    edition = declared_version.removeprefix("SPDX-")
    if edition != claim.get("version"):
        return SpdxComparison(1, lines, [
            f"[SPDX-2] the claim is written against {claim.get('version')}; this document declares {declared_version}",
        ])

    if not isinstance(element, str):
        return SpdxComparison(2, lines, [
            "[SPDX-8] the claim names no element: it says only that the artifact is in the document's scope, "
            "and no checksum can be compared",
        ])

    found = spdx_element(document, element)
    if found is None:
        return SpdxComparison(1, lines, [
            f"[SPDX-4] this document defines no element with SPDXID {element}: the claim names an element the "
            "document does not contain",
        ])
    kind, target = found

    checksums = spdx_checksums(target)
    if kind == "package":
        detail = ", ".join(f"{algorithm} {value}" for algorithm, value in sorted(checksums.items())) or "none"
        lines.append(f"element   {element}  package (checksums: {detail})")
        return SpdxComparison(2, lines, [
            "[SPDX-7] a package checksum is over the package's blob, which may be an archive that contains the "
            "artifact, so no comparison is defined for a package element",
        ])

    lines.append(f"element   {element}  file {target.get('fileName', '(unnamed)')}")
    sha256 = checksums.get("SHA256")
    if sha256 is None:
        detail = ", ".join(sorted(checksums)) or "none"
        return SpdxComparison(2, lines, [
            f"[SPDX-7] {element} carries no SHA256 checksum (algorithms present: {detail}); SPDX-8 forbids reading "
            "another algorithm's value as the digest, so there is nothing to compare",
        ])
    if not SPDX_SHA256_VALUE.fullmatch(sha256):
        return SpdxComparison(2, lines, [
            f"[SPDX-7] {element}'s SHA256 value {sha256!r} is not 64 hexadecimal digits: there is nothing to compare",
        ])

    artifact_member = record.get("artifact")
    digest = artifact_member.get("digest") if isinstance(artifact_member, dict) else None
    if not isinstance(digest, str) or not DIGEST_PATTERN.fullmatch(digest):
        return SpdxComparison(2, lines, [
            "[ID-2] the record states no valid 'artifact.digest': there is nothing to compare",
        ])

    lines.append(f"digest    {digest}")
    lines.append(f"sha256    {sha256}")
    if digest.removeprefix("sha256:") != sha256.lower():
        return SpdxComparison(1, lines, [
            f"[SPDX-7] the record identifies the artifact as {digest}; the document's file element says "
            f"sha256:{sha256.lower()} — the two statements are about different bytes",
        ])

    if artifact is not None:
        recomputed = file_digest(artifact)
        lines.append(f"artifact  {recomputed}  recomputed from {artifact}")
        if recomputed != digest:
            return SpdxComparison(1, lines, [
                f"[ID-3] the artifact at {artifact} is {recomputed}, not the {digest} the record states",
            ])
        lines.append("OK — the record, the document and the artifact agree about the same bytes (SPDX-7)")
        return SpdxComparison(0, lines)

    lines.append("artifact  (not given: two statements were compared, not a recomputation from the bytes)")
    lines.append(
        "OK — the record's digest is the file element's SHA256 (SPDX-7); pass --artifact to recompute it from the bytes"
    )
    return SpdxComparison(0, lines)


def validate_prov_bridge(record: dict[str, Any], report: Report) -> None:
    """PROV-1..PROV-3 (spec/90-extensions/prov.md).

    A projection, not a pointer: PROV gives a document no required identity
    (PROV-CONSTRAINTS §1.2) and reserves no attribute that hashes bytes (§5.7.2),
    so the claim carries one member — the edition the projection follows — and
    nothing that could be copied or resolved. Only records carrying
    ``extensions["variorum:prov"]`` are held to these rules; a record for an
    artifact that appears in a PROV graph, without the claim, says nothing about
    the graph (ADR-0014).
    """
    extensions = record.get("extensions")
    if not isinstance(extensions, dict):
        return
    if PROV_BRIDGE not in extensions:
        return
    claim = extensions[PROV_BRIDGE]
    if not isinstance(claim, dict):
        report.add("PROV-1", "'variorum:prov' must be an object carrying 'version'")
        return

    unknown = sorted(set(claim) - PROV_MEMBERS)
    if unknown:
        report.add(
            "PROV-3",
            f"the PROV claim defines 'version' only; found {unknown}. PROV names no document and "
            "hashes no bytes, so a 'document' or 'checksum' member would point at something no "
            "reader can resolve (spec/90-extensions/prov.md 90.8)",
        )

    version = claim.get("version")
    if version not in PROV_VERSIONS:
        report.add(
            "PROV-2",
            "'version' must be '2013', the PROV family recommended on 30 April 2013: the family "
            "was published once, so a date is the only edition there is",
        )


def validate_cyclonedx_bridge(record: dict[str, Any], report: Report) -> None:
    """CYC-1..CYC-7 (spec/90-extensions/cyclonedx.md).

    The claim is a pointer at one revision of a bill of materials. CycloneDX's
    BOM identity is a pair (ECMA-424 §5.3: serialNumber and version together
    form the identity), which is why this claim carries 'revision' where the
    SPDX claim carries only a namespace. It carries no hash: a component's
    SHA-256 can equal the digest, and the equality is a reader's comparison,
    never a copy (CYC-9, ADR-0013, ADR-0020). Only records carrying
    ``extensions["variorum:cyclonedx"]`` are held to these rules.
    """
    extensions = record.get("extensions")
    if not isinstance(extensions, dict):
        return
    if CYCLONEDX_BRIDGE not in extensions:
        return
    claim = extensions[CYCLONEDX_BRIDGE]
    if not isinstance(claim, dict):
        report.add("CYC-1", "'variorum:cyclonedx' must be an object")
        return

    unknown = sorted(set(claim) - CYCLONEDX_MEMBERS)
    if unknown:
        report.add(
            "CYC-6",
            f"the CycloneDX claim defines 'specVersion', 'serialNumber', 'revision' and 'component' only; found {unknown}",
        )

    spec_version = claim.get("specVersion")
    if spec_version not in CYCLONEDX_VERSIONS:
        report.add(
            "CYC-2",
            "'specVersion' must be '1.6' or '1.7', the editions this bridge was written and verified against: "
            "an edition that reshapes a member it reads needs a bridge revision",
        )

    serial_number = claim.get("serialNumber")
    if not isinstance(serial_number, str) or not CYCLONEDX_SERIAL_PATTERN.fullmatch(serial_number):
        report.add(
            "CYC-3",
            "'serialNumber' must be the BOM's serial number: 'urn:uuid:' followed by an RFC 4122 UUID in "
            "lowercase hexadecimal, the pattern ECMA-424 §6.3 states",
        )
        serial_number = None

    revision = claim.get("revision")
    if isinstance(revision, bool) or not isinstance(revision, int) or revision < 1:
        report.add(
            "CYC-4",
            "'revision' must be the BOM's integer 'version' of at least 1: serialNumber and version together "
            "form the identity of a BOM (ECMA-424 §5.3), and a document without one has revision 1",
        )

    component = claim.get("component")
    if "component" in claim:
        # CYC-5 shapes the member when present; §4 defines present as the key,
        # so a written null is a bom-ref that is not a non-empty string, not
        # the silence of a claim without one (ADR-0024, ADR-0025).
        if not isinstance(component, str) or not component:
            report.add("CYC-5", "'component' must be a non-empty bom-ref string")
        elif component.startswith(CYCLONEDX_BOMLINK_PREFIX):
            report.add(
                "CYC-5",
                f"{component!r} is a BOM-Link: it names a BOM or an element inside one (ECMA-424 §5.3), "
                "not a component of the document the claim already names",
            )

    record_id = record.get("id")
    if isinstance(record_id, str):
        names_the_document = isinstance(serial_number, str) and record_id == serial_number
        names_another_bom = record_id.startswith(CYCLONEDX_BOMLINK_PREFIX)
        names_the_component = isinstance(component, str) and bool(component) and record_id == component
        if names_the_document or names_another_bom or names_the_component:
            report.add(
                "CYC-7",
                "'id' must stay the urn:variorum: identifier derived from artifact.digest; a serial number "
                "names a BOM, a BOM-Link names a place in one, and a bom-ref is unique only within one document — "
                "no reader can recompute any of them from the artifact's bytes",
            )


@dataclass
class CyclonedxComparison:
    """The outcome of comparing a record's CycloneDX claim with the BOM it names.

    ``status`` is the exit status the command returns: ``0`` when every
    comparison the claim defines agreed, ``1`` when one disagreed, and ``2``
    when the claim defines no comparison at all (CYC-8..CYC-10). ``lines`` is
    what was read, in print order, and ``failures`` holds the sentences that
    explain a non-zero status, each prefixed with the rule being executed.
    """

    status: int
    lines: list[str] = field(default_factory=list)
    failures: list[str] = field(default_factory=list)


def cyclonedx_components(document: dict[str, Any]) -> list[dict[str, Any]]:
    """Every component a CycloneDX document defines, in document order.

    Components nest as assemblies (ECMA-424 §6.6.1.28), and the BOM's subject
    is ``metadata.component`` (§6.5.11), which may carry a bom-ref of its own.
    A resolver that reads only the top-level ``components`` array misses the
    subject and every subcomponent of an assembly, so all three are walked.
    """
    roots: list[dict[str, Any]] = []
    metadata = document.get("metadata")
    if isinstance(metadata, dict) and isinstance(metadata.get("component"), dict):
        roots.append(metadata["component"])
    components = document.get("components")
    if isinstance(components, list):
        roots.extend(entry for entry in components if isinstance(entry, dict))

    found: list[dict[str, Any]] = []
    pending = list(roots)
    while pending:
        component = pending.pop(0)
        found.append(component)
        nested = component.get("components")
        if isinstance(nested, list):
            pending.extend(entry for entry in nested if isinstance(entry, dict))
    return found


def cyclonedx_component(document: dict[str, Any], reference: str) -> list[dict[str, Any]]:
    """Every component whose ``bom-ref`` is *reference*; more than one is a defect.

    ECMA-424 §6.6.1.3 requires every bom-ref to be unique within the BOM. The
    caller decides what a duplicate means; returning all matches keeps the
    resolver from picking whichever component came first.
    """
    return [
        component
        for component in cyclonedx_components(document)
        if component.get("bom-ref") == reference
    ]


def cyclonedx_hashes(component: dict[str, Any]) -> list[dict[str, Any]]:
    """The hash objects a component carries, ignoring malformed entries."""
    hashes = component.get("hashes")
    if not isinstance(hashes, list):
        return []
    return [entry for entry in hashes if isinstance(entry, dict)]


def compare_cyclonedx(
    record: dict[str, Any],
    document: dict[str, Any],
    artifact: Path | None = None,
) -> CyclonedxComparison:
    """Perform the consumer's comparisons of CYC-8 and CYC-9 against the named BOM.

    ``validate`` never opens a foreign document (90.10): a record's conformance
    must not depend on which file a reader happens to hold. This function is
    the other half — what CYC-8 and CYC-9 ask a consumer holding the artifact,
    the document and the claim to do. It reads the four identity facts, the
    component the claim names and that component's hashes. It does not decide
    whether the document is conformant CycloneDX, and it refuses to compare a
    hash the claim gives it no standing to compare (CYC-10).
    """
    extensions = record.get("extensions")
    claim = extensions.get(CYCLONEDX_BRIDGE) if isinstance(extensions, dict) else None
    if not isinstance(claim, dict):
        return CyclonedxComparison(2, ["claim     (none)"], [
            "[CYC-1] the record carries no 'variorum:cyclonedx' claim: there is no document to check",
        ])

    component_ref = claim.get("component")
    claim_line = (
        f"claim     CycloneDX {claim.get('specVersion')}  {claim.get('serialNumber')}"
        f"  revision {claim.get('revision')}"
    )
    if isinstance(component_ref, str):
        claim_line += f"  component {component_ref}"
    lines = [claim_line]

    declared_format = document.get("bomFormat")
    declared_version = document.get("specVersion")
    serial_number = document.get("serialNumber")
    revision = document.get("version", 1)
    revision_label = (
        str(revision) if isinstance(revision, int) and not isinstance(revision, bool) else "?"
    )
    lines.append(
        "document  "
        + (declared_format if isinstance(declared_format, str) else "(no bomFormat)")
        + "  "
        + (declared_version if isinstance(declared_version, str) else "(no specVersion)")
        + "  "
        + (serial_number if isinstance(serial_number, str) else "(no serialNumber)")
        + "  revision "
        + revision_label
    )

    if not isinstance(declared_format, str):
        return CyclonedxComparison(2, lines, [
            "[CYC-8] the document states no 'bomFormat', so it cannot be read as a CycloneDX BOM",
        ])
    if declared_format != "CycloneDX":
        return CyclonedxComparison(1, lines, [
            f"[CYC-8] the document declares bomFormat {declared_format!r}; the claim names a CycloneDX BOM",
        ])

    if not isinstance(declared_version, str) or not declared_version:
        return CyclonedxComparison(2, lines, [
            "[CYC-2] the document states no 'specVersion', so the edition the claim names cannot be confirmed",
        ])
    if declared_version != claim.get("specVersion"):
        return CyclonedxComparison(1, lines, [
            f"[CYC-2] the claim is written against {claim.get('specVersion')}; this document declares {declared_version}",
        ])

    if not isinstance(serial_number, str) or not serial_number:
        return CyclonedxComparison(2, lines, [
            "[CYC-3] the document states no 'serialNumber', so it cannot be read as the document the claim names",
        ])
    if serial_number != claim.get("serialNumber"):
        return CyclonedxComparison(1, lines, [
            f"[CYC-3] the claim names {claim.get('serialNumber')}; this document's serialNumber is {serial_number}",
        ])

    if not isinstance(revision, int) or isinstance(revision, bool) or revision < 1:
        return CyclonedxComparison(2, lines, [
            "[CYC-4] the document's 'version' is not an integer of at least 1, so the revision cannot be compared",
        ])
    if revision != claim.get("revision"):
        return CyclonedxComparison(1, lines, [
            f"[CYC-4] the claim pins revision {claim.get('revision')}; this document is revision {revision}",
        ])

    if not isinstance(component_ref, str):
        return CyclonedxComparison(2, lines, [
            "[CYC-10] the claim names no component: it says only that the artifact is within the document's scope, "
            "and no hash can be compared",
        ])

    matches = cyclonedx_component(document, component_ref)
    if not matches:
        return CyclonedxComparison(1, lines, [
            f"[CYC-5] this document defines no component with bom-ref {component_ref!r}: the claim names a component "
            "the document does not contain",
        ])
    if len(matches) > 1:
        return CyclonedxComparison(1, lines, [
            f"[CYC-5] {len(matches)} components carry the bom-ref {component_ref!r}: the claim does not identify one "
            "component, and §6.6.1.3 requires every bom-ref to be unique within the BOM",
        ])
    target = matches[0]
    kind = target.get("type")
    name = target.get("name")
    lines.append(
        f"component {component_ref}  {kind if isinstance(kind, str) else '(no type)'}  "
        f"{name if isinstance(name, str) else '(unnamed)'}"
    )

    entries = cyclonedx_hashes(target)
    algorithms = ", ".join(
        sorted({entry.get("alg") for entry in entries if isinstance(entry.get("alg"), str)})
    ) or "none"
    kind_label = kind if isinstance(kind, str) else "(no type)"
    if kind != "file":
        return CyclonedxComparison(2, lines, [
            f"[CYC-9] the component is of type {kind_label!r}, not 'file': the standard does not define which bytes "
            f"such a component's hash covers (algorithms present: {algorithms}), so no comparison is defined",
        ])

    sha256 = [entry for entry in entries if entry.get("alg") == "SHA-256"]
    if not sha256:
        return CyclonedxComparison(2, lines, [
            f"[CYC-9] {component_ref} carries no SHA-256 hash (algorithms present: {algorithms}); CYC-10 forbids "
            "reading another algorithm's value as the digest, so there is nothing to compare",
        ])
    if len(sha256) > 1:
        return CyclonedxComparison(2, lines, [
            f"[CYC-9] {component_ref} carries {len(sha256)} SHA-256 hashes: the document states more than one value "
            "for one component, so no single comparison exists",
        ])
    value = sha256[0].get("content")
    if not isinstance(value, str) or not CYCLONEDX_SHA256_VALUE.fullmatch(value):
        return CyclonedxComparison(2, lines, [
            f"[CYC-9] {component_ref}'s SHA-256 value {value!r} is not 64 hexadecimal digits: the shared content "
            "pattern admits this length, but it is not a SHA-256 value",
        ])

    artifact_member = record.get("artifact")
    digest = artifact_member.get("digest") if isinstance(artifact_member, dict) else None
    if not isinstance(digest, str) or not DIGEST_PATTERN.fullmatch(digest):
        return CyclonedxComparison(2, lines, [
            "[ID-2] the record states no valid 'artifact.digest': there is nothing to compare",
        ])

    lines.append(f"digest    {digest}")
    lines.append(f"sha256    {value}")
    if digest.removeprefix("sha256:") != value.lower():
        return CyclonedxComparison(1, lines, [
            f"[CYC-9] the record identifies the artifact as {digest}; the document's file component says "
            f"sha256:{value.lower()} — the two statements are about different bytes",
        ])

    if artifact is not None:
        recomputed = file_digest(artifact)
        lines.append(f"artifact  {recomputed}  recomputed from {artifact}")
        if recomputed != digest:
            return CyclonedxComparison(1, lines, [
                f"[ID-3] the artifact at {artifact} is {recomputed}, not the {digest} the record states",
            ])
        lines.append("OK — the record, the document and the artifact agree about the same bytes (CYC-8, CYC-9)")
        return CyclonedxComparison(0, lines)

    lines.append("artifact  (not given: two statements were compared, not a recomputation from the bytes)")
    lines.append(
        "OK — the record's digest is the file component's SHA-256 (CYC-9); pass --artifact to recompute it from the bytes"
    )
    return CyclonedxComparison(0, lines)


def validate_record(record: Any, artifact: Path | None = None) -> Report:
    """Run every applicable rule and collect the findings."""
    report = Report()
    if not isinstance(record, dict):
        report.add("CORE-1", "the record must be a JSON object")
        return report

    validate_core(record, report)
    validate_identity(record, report, artifact)
    validate_scheme(record, report)
    validate_lineage(record, report)
    validate_recipe(record, report)
    validate_state(record, report)
    validate_attestation(record, report)
    validate_extensions(record, report)
    validate_declaration(record, report)
    validate_semver_bridge(record, report)
    validate_c2pa_bridge(record, report)
    validate_swhid_bridge(record, report, artifact)
    validate_spdx_bridge(record, report)
    validate_prov_bridge(record, report)
    validate_cyclonedx_bridge(record, report)
    return report


# --------------------------------------------------------------------------- #
# JSON Canonicalization Scheme (RFC 8785)
# --------------------------------------------------------------------------- #


def _jcs_number(value: int | float) -> str:
    """Render a number as RFC 8785 §3.2.2.3 requires (ECMAScript §7.1.12.1).

    ``json.dumps`` is close and not equal. It writes ``1e-07`` where
    ECMAScript writes ``1e-7``, and it prints an integer exactly where
    ECMAScript prints the double that the text parses to. Two implementations
    that serialise one record differently sign two different byte strings, so
    this is computed rather than delegated.
    """
    if isinstance(value, bool):
        raise ValueError("true and false are not numbers")
    if isinstance(value, int):
        if -(2**53 - 1) <= value <= 2**53 - 1:
            return str(value)
        try:
            number = float(value)
        except OverflowError as error:
            raise ValueError(f"{value} is outside the range ECMAScript can represent") from error
    else:
        number = float(value)

    if number != number or number in (float("inf"), float("-inf")):
        raise ValueError("NaN and Infinity are not permitted in JSON (RFC 8785 §3.2.2.3)")
    if number == 0:
        return "0"  # ECMAScript prints negative zero as 0

    sign = "-" if number < 0 else ""
    mantissa, _, exponent = repr(abs(number)).partition("e")
    whole, _, fraction = mantissa.partition(".")
    digits = (whole + fraction).lstrip("0")
    power = (int(exponent) if exponent else 0) - len(fraction)
    trimmed = digits.rstrip("0")
    power += len(digits) - len(trimmed)
    digits = trimmed
    length = len(digits)
    point = power + length  # value = 0.<digits> × 10**point

    if length <= point <= 21:
        return sign + digits + "0" * (point - length)
    if 0 < point <= 21:
        return sign + digits[:point] + "." + digits[point:]
    if -6 < point <= 0:
        return sign + "0." + "0" * (-point) + digits
    marker = "+" if point - 1 >= 0 else "-"
    if length == 1:
        return f"{sign}{digits}e{marker}{abs(point - 1)}"
    return f"{sign}{digits[0]}.{digits[1:]}e{marker}{abs(point - 1)}"


def _jcs_string(value: str) -> str:
    """Serialise a string as RFC 8785 §3.2.2.2 requires.

    Python's ``json.dumps`` with ``ensure_ascii=False`` applies the same
    escaping ECMAScript's ``JSON.stringify`` applies: the two-character forms
    for 0x08, 0x09, 0x0a, 0x0c, 0x0d, quote and backslash, ``\\u00xx`` for the
    other C0 controls, and every other character as itself.
    """
    return json.dumps(value, ensure_ascii=False)


def _jcs(value: Any) -> str:
    """Serialise one JSON value canonically, recursively."""
    if value is None:
        return "null"
    if value is True:
        return "true"
    if value is False:
        return "false"
    if isinstance(value, str):
        return _jcs_string(value)
    if isinstance(value, (int, float)):
        return _jcs_number(value)
    if isinstance(value, list):
        return "[" + ",".join(_jcs(item) for item in value) + "]"
    if isinstance(value, dict):
        if not all(isinstance(key, str) for key in value):
            raise ValueError("a JSON object member name must be a string")
        # RFC 8785 §3.2.3: property names sort as arrays of UTF-16 code units.
        # Sorting by code point is not the same order once a name holds a
        # character above U+FFFF, so the key is the UTF-16BE encoding.
        names = sorted(value, key=lambda name: name.encode("utf-16-be"))
        return "{" + ",".join(_jcs_string(name) + ":" + _jcs(value[name]) for name in names) + "}"
    raise ValueError(f"{type(value).__name__} is not a JSON value")


def unrepresentable_number(value: Any, path: str = "") -> str | None:
    """The path of the first number JCS cannot write, or None.

    A JSON number token can name a value no IEEE 754 double holds: ``1e400``
    parses to infinity, and an integer longer than the double's range
    overflows ``float``. RFC 8785 §3.1 requires the data JCS serialises to
    hold only numbers expressible as doubles, and §3.2.2.3 refuses a
    non-finite value, so a record carrying one has no canonical bytes — and
    `ATT-6` signs exactly those bytes. `None` is returned both for a value
    that is not a number and for a number the canonical form can write,
    including one that only loses precision: JCS defines that double, while
    an overflow has no value to serialise.

    The path is dotted for members and indexed for arrays (`extensions.x`,
    `recipe.parameters[0]`), so a report can name the number that has no
    canonical form.
    """
    if isinstance(value, bool):
        return None
    if isinstance(value, float):
        if value != value or value in (float("inf"), float("-inf")):
            return path or "the record"
        return None
    if isinstance(value, int):
        try:
            float(value)
        except OverflowError:
            return path or "the record"
        return None
    if isinstance(value, dict):
        for name, item in value.items():
            found = unrepresentable_number(item, f"{path}.{name}" if path else str(name))
            if found is not None:
                return found
    elif isinstance(value, list):
        for index, item in enumerate(value):
            found = unrepresentable_number(item, f"{path}[{index}]")
            if found is not None:
                return found
    return None


def canonical_form_problem(record: Any) -> str | None:
    """Why the record has no JCS bytes for a signature to cover (`ATT-6`), or None.

    `ATT-6` removes the whole ``attestation`` member before signing, so a
    number inside it cannot make the signed bytes disappear and is not this
    function's subject.
    """
    payload = record
    if isinstance(record, dict):
        payload = {key: value for key, value in record.items() if key != "attestation"}
    path = unrepresentable_number(payload)
    if path is None:
        return None
    return (
        f"the number at {path} is not expressible as an IEEE 754 double, so there are no "
        f"JCS bytes for a signature to cover (RFC 8785 §3.1)"
    )


def canonicalise(record: dict[str, Any]) -> bytes:
    """Return the bytes a signature covers (ATT-6, ATT-7).

    JCS (RFC 8785) of the record with ``attestation`` removed. Removing the
    whole member, rather than emptying it, is what lets a second signature be
    added beside the first without invalidating it (§6.5).

    A number the canonical form cannot write is refused before the serialiser
    runs, naming the member, because ``_jcs_number`` sees a value but not the
    path a reader can act on (ADR-0040).
    """
    payload = {key: value for key, value in record.items() if key != "attestation"}
    problem = canonical_form_problem(record)
    if problem is not None:
        raise ValueError(problem)
    try:
        return _jcs(payload).encode("utf-8")
    except UnicodeEncodeError as error:
        raise ValueError("the record holds a string that is not valid Unicode") from error


# --------------------------------------------------------------------------- #
# Ed25519 (RFC 8032 §5.1)
# --------------------------------------------------------------------------- #
#
# The arithmetic is written out because the tool takes no dependencies. It
# follows RFC 8032 §5.1 step by step (extended coordinates, the unified
# addition formula for a = -1) and is checked against that RFC's own §7.1
# test vectors. It is a reference implementation, not a hardened one: Python's
# big integers are not constant-time, so a producer whose signing key is
# valuable should sign with a reviewed library and use this tool to verify.
# Verification handles only public data.

ED25519_FIELD = 2**255 - 19
ED25519_ORDER = 2**252 + 27742317777372353535851937790883648493
ED25519_D = (-121665 * pow(121666, ED25519_FIELD - 2, ED25519_FIELD)) % ED25519_FIELD
ED25519_SQRT_M1 = pow(2, (ED25519_FIELD - 1) // 4, ED25519_FIELD)

Point = tuple[int, int, int, int]  # (X, Y, Z, T) in extended coordinates


def _ed25519_recover_x(y: int, sign: int) -> int | None:
    """Recover x from y and the encoded sign bit (RFC 8032 §5.1.3)."""
    field = ED25519_FIELD
    if y >= field:
        return None
    x2 = (y * y - 1) * pow(ED25519_D * y * y + 1, field - 2, field) % field
    x = pow(x2, (field + 3) // 8, field)
    if (x * x - x2) % field != 0:
        x = x * ED25519_SQRT_M1 % field
    if (x * x - x2) % field != 0:
        return None
    if x == 0 and sign:
        return None
    if x % 2 != sign:
        x = field - x
    return x


def _ed25519_add(left: Point, right: Point) -> Point:
    """The unified addition formula for a = -1 (RFC 8032 §5.1.4)."""
    field = ED25519_FIELD
    x1, y1, z1, t1 = left
    x2, y2, z2, t2 = right
    a = (y1 - x1) * (y2 - x2) % field
    b = (y1 + x1) * (y2 + x2) % field
    c = t1 * 2 * ED25519_D * t2 % field
    d = z1 * 2 * z2 % field
    e, f, g, h = b - a, d - c, d + c, b + a
    return (e * f % field, g * h % field, f * g % field, e * h % field)


def _ed25519_multiply(scalar: int, point: Point) -> Point:
    """Scalar multiplication, double and add."""
    result: Point = (0, 1, 1, 0)  # the neutral element
    addend = point
    while scalar:
        if scalar & 1:
            result = _ed25519_add(result, addend)
        addend = _ed25519_add(addend, addend)
        scalar >>= 1
    return result


def _ed25519_encode(point: Point) -> bytes:
    """Encode a point as 32 bytes: y little-endian, sign of x in the top bit."""
    field = ED25519_FIELD
    x, y, z, _t = point
    inverse = pow(z, field - 2, field)
    x, y = x * inverse % field, y * inverse % field
    return int.to_bytes(y | ((x & 1) << 255), 32, "little")


#: The identity point in its canonical encoding: y = 1, x = 0.
ED25519_IDENTITY = b"\x01" + bytes(31)


def _ed25519_has_small_order(point: Point) -> bool:
    """True when [8]P is the identity, that is, when P's order divides the cofactor.

    Such a point is not a public key key generation can produce (RFC 8032
    §5.1.5 returns a multiple of the base point, whose order is the prime `L`),
    and the identity in particular accepts `(identity, 0)` as a signature over
    every message. `ed25519_verify` refuses every one of them (ATT-15).
    """
    return _ed25519_encode(_ed25519_multiply(8, point)) == ED25519_IDENTITY


def _ed25519_decode(data: bytes) -> Point | None:
    """Decode 32 bytes into a point, rejecting every non-canonical form."""
    if len(data) != 32:
        return None
    value = int.from_bytes(data, "little")
    sign = value >> 255
    y = value & ((1 << 255) - 1)
    x = _ed25519_recover_x(y, sign)
    if x is None:
        return None
    return (x, y, 1, x * y % ED25519_FIELD)


ED25519_BASE_Y = 4 * pow(5, ED25519_FIELD - 2, ED25519_FIELD) % ED25519_FIELD
ED25519_BASE_X = _ed25519_recover_x(ED25519_BASE_Y, 0)
assert ED25519_BASE_X is not None
ED25519_BASE: Point = (ED25519_BASE_X, ED25519_BASE_Y, 1, ED25519_BASE_X * ED25519_BASE_Y % ED25519_FIELD)


def _ed25519_expand(seed: bytes) -> tuple[int, bytes]:
    """The secret scalar and the nonce prefix (RFC 8032 §5.1.5)."""
    if len(seed) != 32:
        raise ValueError("an Ed25519 private key is 32 bytes")
    digest = hashlib.sha512(seed).digest()
    scalar = int.from_bytes(digest[:32], "little")
    scalar &= (1 << 254) - 8
    scalar |= 1 << 254
    return scalar, digest[32:]


def ed25519_public_key(seed: bytes) -> bytes:
    """Derive the 32-byte public key from a 32-byte seed."""
    scalar, _prefix = _ed25519_expand(seed)
    return _ed25519_encode(_ed25519_multiply(scalar, ED25519_BASE))


def ed25519_sign(seed: bytes, message: bytes) -> bytes:
    """Sign a message, returning 64 bytes. Deterministic by construction."""
    scalar, prefix = _ed25519_expand(seed)
    public = _ed25519_encode(_ed25519_multiply(scalar, ED25519_BASE))
    nonce = int.from_bytes(hashlib.sha512(prefix + message).digest(), "little") % ED25519_ORDER
    commitment = _ed25519_encode(_ed25519_multiply(nonce, ED25519_BASE))
    challenge = int.from_bytes(hashlib.sha512(commitment + public + message).digest(), "little") % ED25519_ORDER
    s = (nonce + challenge * scalar) % ED25519_ORDER
    return commitment + int.to_bytes(s, 32, "little")


def ed25519_verify(public: bytes, message: bytes, signature: bytes) -> bool:
    """Check a signature over a message (RFC 8032 §5.1.7), without the cofactor.

    A public key of small order is refused before the equation is checked
    (ATT-15): no signer produces one, and the identity accepts `(identity, 0)`
    over every message, so a verifier that used such a key would report a
    signature nobody made.
    """
    if len(public) != 32 or len(signature) != 64:
        return False
    a = _ed25519_decode(public)
    if a is None or _ed25519_has_small_order(a):
        return False
    commitment = _ed25519_decode(signature[:32])
    if commitment is None:
        return False
    s = int.from_bytes(signature[32:], "little")
    if s >= ED25519_ORDER:
        return False
    challenge = int.from_bytes(
        hashlib.sha512(signature[:32] + public + message).digest(), "little"
    ) % ED25519_ORDER
    return _ed25519_encode(_ed25519_multiply(s, ED25519_BASE)) == _ed25519_encode(
        _ed25519_add(commitment, _ed25519_multiply(challenge, a))
    )


# --------------------------------------------------------------------------- #
# Key material: JWK (RFC 8037), supplied by the caller (ATT-4)
# --------------------------------------------------------------------------- #


@dataclass(frozen=True)
class VerificationKey:
    """One Ed25519 public key, with the identifier the record may name."""

    public: bytes
    keyid: str | None = None


@dataclass(frozen=True)
class SigningKey:
    """One Ed25519 private key: the seed and its derived public key."""

    seed: bytes
    public: bytes
    keyid: str | None = None


def _b64url_encode(data: bytes) -> str:
    """base64url without padding, as ATT-3 requires."""
    return base64.urlsafe_b64encode(data).decode("ascii").rstrip("=")


def _b64url_decode(text: str) -> bytes:
    """Strict base64url without padding."""
    return base64.b64decode(text + "=" * (-len(text) % 4), altchars=b"-_", validate=True)


def _ed25519_member(document: dict[str, Any], name: str, source: Path) -> bytes:
    """Read a 32-byte base64url member of an Ed25519 JWK, naming the file it came from.

    ``load_jwk`` refuses a file that is not one Ed25519 key with a sentence that
    names the path (ADR-0034); a member that is missing, not text, not
    base64url or not thirty-two bytes is the other way a key file is unusable,
    and its refusals used to name no file at all. ``source`` is the path the
    document was read from, so the sentence says which ``--key`` failed when a
    command holds several (ADR-0042).
    """
    value = document.get(name)
    if not isinstance(value, str):
        raise ValueError(f"{source}: a JWK for Ed25519 needs '{name}' as a base64url string")
    try:
        raw = _b64url_decode(value)
    except ValueError as error:
        raise ValueError(f"{source}: '{name}' is not base64url: {error}") from error
    if len(raw) != 32:
        raise ValueError(f"{source}: '{name}' must decode to 32 bytes, not {len(raw)}")
    return raw


def load_jwk(path: Path) -> dict[str, Any]:
    """Read a JWK key file and check that it describes an Ed25519 key.

    Raises ``ValueError`` rather than ``SystemExit``: a key the caller could not
    read is a usage error, and the two commands that take one answer ``2`` for
    that, not the ``1`` a record that failed verification gets.
    """
    if not path.is_file():
        raise ValueError(f"{path}: not a file")
    document = parse_json_document(read_text_file(path), path)
    if not isinstance(document, dict):
        raise ValueError(f"{path}: a JWK is a JSON object")
    if document.get("kty") != "OKP" or document.get("crv") != "Ed25519":
        raise ValueError(f"{path}: a key for this tool must be an Ed25519 JWK (kty 'OKP', crv 'Ed25519')")
    kid = document.get("kid")
    if kid is not None and not isinstance(kid, str):
        raise ValueError(f"{path}: 'kid' must be a string")
    return document


def load_verification_key(path: Path) -> VerificationKey:
    """Load a public key from a JWK file."""
    document = load_jwk(path)
    return VerificationKey(public=_ed25519_member(document, "x", path), keyid=document.get("kid"))


def load_signing_key(path: Path) -> SigningKey:
    """Load a private key from a JWK file, checking that 'd' and 'x' agree."""
    document = load_jwk(path)
    seed = _ed25519_member(document, "d", path)
    public = ed25519_public_key(seed)
    if "x" in document and _ed25519_member(document, "x", path) != public:
        raise ValueError(f"{path}: 'x' is not the public key of 'd'")
    return SigningKey(seed=seed, public=public, keyid=document.get("kid"))


# --------------------------------------------------------------------------- #
# Attestation verification (§6.4, ATT-4..ATT-9)
# --------------------------------------------------------------------------- #

ATTESTATION_ALGORITHM = "ed25519"


def verify_attestation(record: dict[str, Any], keys: Iterable[VerificationKey]) -> Report:
    """Perform §6.4 steps 3 to 5 over every declared attestation.

    The caller has already validated the record and, when it holds the
    artifact, recomputed the digest (§6.4 steps 1 and 2). What is left is the
    cryptographic one: the record minus ``attestation``, JCS-serialised, and
    each signature checked against the supplied keys.

    An algorithm in §6.2's table that this implementation does not perform is
    a failure (ATT-8), never a skip: a verifier that cannot verify a claim must
    not report the record as verified. ``keyid`` selects among the supplied
    keys when both sides name one; a key without an identifier is a candidate
    for every signature.
    """
    report = Report()
    attestation = record.get("attestation")
    if attestation is None:
        return report

    problem = canonical_form_problem(record)
    if problem is not None:
        # No JCS bytes exist, so there is nothing a signature could have
        # covered; the answer is a failure, never a skip (ATT-8) and never a
        # traceback out of the serialiser (ADR-0040).
        report.add("ATT-6", problem)
        return report

    entries = attestation if isinstance(attestation, list) else [attestation]
    payload = canonicalise(record)
    supplied = list(keys)
    for index, entry in enumerate(entries):
        if not isinstance(entry, dict):
            continue  # ATT-1, reported by validate_attestation
        algorithm = entry.get("algorithm")
        signature = entry.get("signature")
        if not isinstance(signature, str) or not isinstance(algorithm, str):
            continue  # ATT-2 and ATT-3, reported by validate_attestation
        if algorithm != ATTESTATION_ALGORITHM:
            report.add(
                "ATT-8",
                f"attestation[{index}] declares '{algorithm}', which this implementation does not perform; "
                f"it performs '{ATTESTATION_ALGORITHM}' (ADR-0022)",
            )
            continue
        try:
            raw = _b64url_decode(signature)
        except ValueError:
            report.add("ATT-8", f"attestation[{index}].signature is not base64url")
            continue
        if len(raw) != 64:
            report.add("ATT-8", f"attestation[{index}].signature is not a 64-byte Ed25519 signature")
            continue
        keyid = entry.get("keyid")
        candidates = [
            key for key in supplied
            if key.keyid is None or not isinstance(keyid, str) or key.keyid == keyid
        ]
        if not candidates:
            report.add("ATT-8", f"attestation[{index}] names key '{keyid}', which was not supplied")
            continue
        if not any(ed25519_verify(key.public, payload, raw) for key in candidates):
            report.add(
                "ATT-8",
                f"attestation[{index}] does not verify: the signature was not made over these bytes by a supplied key",
            )
    return report


# --------------------------------------------------------------------------- #
# Graph
# --------------------------------------------------------------------------- #


def object_member(container: dict[str, Any], key: str) -> dict[str, Any] | None:
    """The object at `key`, or None when the member is absent or is not one.

    A reader that cannot read a member names it instead of ending in a
    traceback (ADR-0032). None covers both "absent" and "present but not an
    object"; a caller that must tell them apart tests key membership, because
    presence is the key (§4).
    """
    value = container.get(key)
    return value if isinstance(value, dict) else None


def array_member(container: dict[str, Any], key: str) -> list[Any] | None:
    """The array at `key`, or None when the member is absent or is not one."""
    value = container.get(key)
    return value if isinstance(value, list) else None


def build_graph(records: Iterable[dict[str, Any]]) -> tuple[list[tuple[str, str, str]], list[str]]:
    """Return edges (parent, child, relation) and any cycle detected.

    A record that is not an object, a lineage that is not an object and a
    parents list that is not an array contribute no edges instead of ending the
    command in a traceback (ADR-0032). `command_graph` names each such record
    on stderr, so the graph is never silently incomplete.
    """
    edges: list[tuple[str, str, str]] = []
    for record in records:
        if not isinstance(record, dict):
            continue
        child = record.get("id")
        if not isinstance(child, str):
            continue
        lineage = object_member(record, "lineage")
        if not lineage:
            continue
        parents = array_member(lineage, "parents")
        if parents is None:
            continue
        for parent in parents:
            if isinstance(parent, dict) and isinstance(parent.get("id"), str):
                relation = str(parent.get("relation") or "derivation")
                edges.append((parent["id"], child, relation))

    cycles: list[str] = []
    adjacency: dict[str, list[str]] = {}
    for parent, child, _relation in edges:
        adjacency.setdefault(parent, []).append(child)

    def walk(node: str, path: list[str], seen: set[str]) -> None:
        for neighbour in adjacency.get(node, []):
            if neighbour in path:
                cycles.append(" -> ".join(path + [neighbour]))
                return
            if neighbour in seen:
                continue
            seen.add(neighbour)
            walk(neighbour, path + [neighbour], seen)

    for node in adjacency:
        walk(node, [node], set())
    return edges, cycles


# --------------------------------------------------------------------------- #
# Conformance suite (spec/07-conformance.md)
# --------------------------------------------------------------------------- #

RULE_FAMILIES = ("CORE", "ID", "SCH", "LIN", "REC", "STA", "ATT", "SEM", "C2P", "SWH", "SPDX", "PROV", "CYC")
RULE_PATTERN = re.compile(r"\b(" + "|".join(RULE_FAMILIES) + r")-[0-9]+\b")

#: A rule paragraph opens with its identifier: `**ID-7.** …` (CON-24).
RULE_DEFINITION_PATTERN = re.compile(
    r"\*\*((?:" + "|".join(RULE_FAMILIES + ("CON",)) + r")-[0-9]+)\.\*\*"
)
#: The two rules of §7.2 that constrain a record rather than an implementation
#: or a claim; every other CON rule is outside the coverage contract (ADR-0031).
RECORD_RULES_IN_CONFORMANCE = ("CON-5", "CON-6")
#: Rule-shaped text, including the CON family, used to tell a citation from a
#: typo when a vector names a rule the specification does not define (CON-26).
ANY_RULE_PATTERN = re.compile(r"\b(" + "|".join(RULE_FAMILIES + ("CON",)) + r")-[0-9]+\b")


@dataclass
class Vector:
    """One conformance case, resolved from a vector file."""

    name: str
    group: str
    class_name: str
    kind: str
    source: Path
    rules: list[str] = field(default_factory=list)
    record: Any = None
    records: list[Any] = field(default_factory=list)
    expect: dict[str, Any] = field(default_factory=dict)
    artifact: Path | None = None
    bridge: str | None = None


def default_vectors_dir() -> Path:
    """The suite that ships with this repository, independent of the cwd."""
    return Path(__file__).resolve().parent.parent / "spec" / "vectors"


def load_vectors(directory: Path) -> tuple[list[Vector], list[Issue]]:
    """Read every vector file, applying CON-14..CON-22. Returns (vectors, suite errors)."""
    vectors: list[Vector] = []
    suite_errors: list[Issue] = []
    seen_names: set[str] = set()

    for path in sorted(directory.glob("*.json")):
        if path.name == "exemptions.json":
            continue
        try:
            document = parse_json_document(read_text_file(path), path)
        except ValueError as error:
            suite_errors.append(Issue("CON-14", str(error)))
            continue
        if not isinstance(document, dict) or document.get("suite") != VECTOR_SUITE:
            suite_errors.append(Issue("CON-14", f"{path.name}: 'suite' must be '{VECTOR_SUITE}'"))
            continue
        group = document.get("group")
        entries = document.get("vectors")
        if not isinstance(group, str) or not group or not isinstance(entries, list) or not entries:
            suite_errors.append(Issue("CON-14", f"{path.name}: 'group' and a non-empty 'vectors' array are required"))
            continue
        base = document.get("base")

        for position, entry in enumerate(entries):
            label = f"{path.name}: vectors[{position}]"
            if not isinstance(entry, dict):
                suite_errors.append(Issue("CON-15", f"{label} must be an object"))
                continue

            name = entry.get("name")
            if not isinstance(name, str) or not name:
                suite_errors.append(Issue("CON-15", f"{label} needs a non-empty 'name'"))
                continue
            if name in seen_names:
                suite_errors.append(Issue("CON-18", f"{path.name}: duplicate vector name '{name}'"))
                continue
            seen_names.add(name)

            class_name = entry.get("class")
            if not in_vocabulary(class_name, CONFORMANCE_CLASSES):
                suite_errors.append(Issue("CON-15", f"{name}: 'class' must be one of {sorted(CONFORMANCE_CLASSES)}"))
                continue

            kind = entry.get("kind", "record")
            if not in_vocabulary(kind, VECTOR_KINDS):
                suite_errors.append(Issue("CON-22", f"{name}: 'kind' must be one of {sorted(VECTOR_KINDS)}"))
                continue

            expect = entry.get("expect")
            if not isinstance(expect, dict):
                suite_errors.append(Issue("CON-15", f"{name}: 'expect' must be an object"))
                continue

            rules = entry.get("rules", [])
            if not isinstance(rules, list) or not all(isinstance(rule, str) for rule in rules):
                suite_errors.append(Issue("CON-15", f"{name}: 'rules' must be an array of rule identifiers"))
                continue

            vector = Vector(name=name, group=group, class_name=class_name, kind=kind, source=path, rules=list(rules), expect=expect)

            bridge = entry.get("bridge")
            if bridge is not None:
                if not isinstance(bridge, str) or ":" not in bridge:
                    suite_errors.append(
                        Issue("CON-28", f"{name}: 'bridge' must be the extension key the bridge defines, such as 'variorum:semver'")
                    )
                    continue
                vector.bridge = bridge

            if kind == "graph":
                records = entry.get("records")
                if not isinstance(records, list) or not records or not all(isinstance(item, dict) for item in records):
                    suite_errors.append(Issue("CON-20", f"{name}: a graph vector needs a non-empty 'records' array"))
                    continue
                if not isinstance(expect.get("acyclic"), bool):
                    suite_errors.append(Issue("CON-20", f"{name}: a graph vector needs 'expect.acyclic' as a boolean"))
                    continue
                vector.records = records
            elif kind == "jcs":
                if "record" not in entry or not isinstance(entry["record"], dict):
                    suite_errors.append(Issue("CON-21", f"{name}: a jcs vector needs a complete 'record' object"))
                    continue
                if not isinstance(expect.get("jcs"), str):
                    suite_errors.append(Issue("CON-21", f"{name}: a jcs vector needs 'expect.jcs' as a string"))
                    continue
                problem = canonical_form_problem(entry["record"])
                if problem is not None:
                    # A jcs vector pins the exact bytes ATT-6 signs. A record
                    # with no canonical form has no bytes to compare, so the
                    # vector is malformed rather than failing (CON-21, CON-23).
                    suite_errors.append(Issue("CON-21", f"{name}: a jcs vector's record has no canonical form — {problem}"))
                    continue
                vector.record = entry["record"]
            else:
                if "record" in entry:
                    vector.record = entry["record"]
                elif "patch" in entry and isinstance(base, dict) and isinstance(entry["patch"], dict):
                    vector.record = {**base, **entry["patch"]}
                else:
                    suite_errors.append(Issue("CON-16", f"{name}: needs 'record', or 'patch' in a file with 'base'"))
                    continue
                if not isinstance(expect.get("valid"), bool):
                    suite_errors.append(Issue("CON-17", f"{name}: 'expect.valid' must be a boolean"))
                    continue
                if expect["valid"] is False and not (
                    isinstance(expect.get("rules"), list) and expect["rules"]
                ):
                    suite_errors.append(Issue("CON-17", f"{name}: a reject vector needs a non-empty 'expect.rules'"))
                    continue

            artifact = entry.get("artifact")
            if artifact is not None:
                if not isinstance(artifact, str):
                    suite_errors.append(Issue("CON-19", f"{name}: 'artifact' must be a path string"))
                    continue
                resolved = (path.parent / artifact).resolve()
                if not resolved.is_file():
                    suite_errors.append(Issue("CON-19", f"{name}: artifact fixture not found at {resolved}"))
                    continue
                if entry.get("fixture") is True:
                    declared = vector.record.get("artifact") if isinstance(vector.record, dict) else None
                    if not isinstance(declared, dict) or not isinstance(declared.get("digest"), str):
                        suite_errors.append(Issue("CON-19", f"{name}: a fixture vector needs record.artifact.digest"))
                        continue
                    actual = file_digest(resolved)
                    if actual != declared["digest"]:
                        suite_errors.append(
                            Issue("CON-19", f"{name}: stale fixture — record says {declared['digest']}, {resolved.name} is {actual}")
                        )
                        continue
                    size = declared.get("size")
                    if isinstance(size, int) and not isinstance(size, bool) and size != resolved.stat().st_size:
                        suite_errors.append(
                            Issue("CON-19", f"{name}: stale fixture — record says {size} bytes, {resolved.name} is {resolved.stat().st_size}")
                        )
                        continue
                elif "fixture" in entry:
                    suite_errors.append(Issue("CON-19", f"{name}: 'fixture' must be a boolean"))
                    continue
                vector.artifact = resolved

            vectors.append(vector)

    return vectors, suite_errors


def run_vector(vector: Vector) -> list[Issue]:
    """Return the findings that make a vector fail; an empty list means it passed."""
    if vector.kind == "graph":
        _edges, cycles = build_graph(vector.records)
        expected_acyclic = bool(vector.expect["acyclic"])
        if expected_acyclic and cycles:
            return [Issue("LIN-7", f"expected an acyclic graph, found a cycle: {cycles[0]}")]
        if not expected_acyclic and not cycles:
            return [Issue("LIN-7", "expected a cycle, found an acyclic graph")]
        return []

    if vector.kind == "jcs":
        payload = canonicalise(vector.record).decode("utf-8")
        if payload != vector.expect["jcs"]:
            return [Issue("ATT-6", f"canonical form is {payload!r}, expected {vector.expect['jcs']!r}")]
        return []

    report = validate_record(vector.record, vector.artifact)
    if vector.expect["valid"] is True:
        return list(report.errors)

    cited = {issue.rule for issue in report.errors}
    if not cited:
        return [Issue("CON-9", "expected a rejection, the record was accepted")]
    expected_rules = set(vector.expect.get("rules") or [])
    if not cited & expected_rules:
        return [Issue("CON-10", f"rejected citing {sorted(cited)}, expected at least one of {sorted(expected_rules)}")]
    return []


def load_exemptions(path: Path) -> tuple[dict[str, str], list[Issue]]:
    """Read spec/vectors/exemptions.json (CON-24, CON-25)."""
    if not path.is_file():
        return {}, [Issue("CON-24", f"coverage requires an exemption file at {path}")]
    try:
        document = parse_json_document(read_text_file(path), path)
    except ValueError as error:
        return {}, [Issue("CON-24", str(error))]
    if not isinstance(document, dict) or document.get("suite") != VECTOR_SUITE:
        return {}, [Issue("CON-24", f"{path.name}: 'suite' must be '{VECTOR_SUITE}'")]
    rules = document.get("rules")
    if not isinstance(rules, dict):
        return {}, [Issue("CON-24", f"{path.name}: 'rules' must be an object mapping rule to reason")]

    exemptions: dict[str, str] = {}
    issues: list[Issue] = []
    for rule, reason in rules.items():
        if not isinstance(reason, str) or len(reason.strip()) < 20:
            issues.append(Issue("CON-25", f"{rule}: an exemption needs a reason explaining why no record can decide it"))
            continue
        match = EXEMPTION_REASON_PATTERN.match(reason)
        if match is None:
            issues.append(
                Issue(
                    "CON-25",
                    f"{rule}: the reason must open with the ground the rule rests on and an em dash — "
                    f"one of {', '.join(EXEMPTION_GROUNDS)} — followed by the explanation (ADR-0027)",
                )
            )
            continue
        exemptions[rule] = reason
    return exemptions, issues


def rule_definitions(spec_dir: Path) -> dict[str, list[str]]:
    """Every rule paragraph under `spec/`, mapped to the files that state it.

    A definition is a paragraph that opens with its identifier (`**CORE-1.**`);
    a citation elsewhere is not a rule. The value is a list because a duplicate
    identifier would make every citation ambiguous while collapsing to one
    element of a set — `coverage_report` fails it rather than counting it once.
    """
    documents = sorted(spec_dir.glob("*.md")) + sorted((spec_dir / "90-extensions").glob("*.md"))
    definitions: dict[str, list[str]] = {}
    for path in documents:
        for match in RULE_DEFINITION_PATTERN.finditer(read_text_file(path)):
            definitions.setdefault(match.group(1), []).append(path.name)
    return definitions


def spec_rule_ids(spec_dir: Path) -> set[str]:
    """Every rule identifier that constrains a record (CON-24).

    Definitions, not mentions: a rule is the paragraph that opens with its
    identifier, and a citation elsewhere does not create one. The set is the
    record families of `spec/00`–`06` and the bridge documents, plus the two
    declaration rules of §7.2 (`CON-5`, `CON-6`); the rest of the conformance
    section binds an implementation, a claim or the suite (ADR-0031).
    """
    definitions = rule_definitions(spec_dir)
    record_rules = {rule for rule in definitions if RULE_PATTERN.fullmatch(rule)}
    declaration_rules = {rule for rule in RECORD_RULES_IN_CONFORMANCE if rule in definitions}
    return record_rules | declaration_rules


def coverage_report(vectors: list[Vector], spec_dir: Path, exemptions: dict[str, str]) -> tuple[list[str], list[Issue]]:
    """Return (summary lines, failures) for CON-24..CON-26.

    Only the rules that constrain a record count — the definitions in
    `spec/00`–`06` and the bridge documents, plus `CON-5` and `CON-6` of §7.2.
    The rest of the conformance section binds an implementation, a claim or the
    suite, so `conform` verifies those directly rather than through a vector
    (ADR-0031).

    The three counts are a partition of the defined rules — each one is
    referenced, exempt and not referenced, or neither — so they always add up
    to the denominator. An exemption for a rule a vector cites is not one of
    the three: its reason says no record can decide the rule while a record
    does, which is what CON-25 forbids (ADR-0026).
    """
    try:
        definitions = rule_definitions(spec_dir)
        defined = spec_rule_ids(spec_dir)
    except ValueError as error:
        # The specification under the suite cannot be read; CON-24 cannot be
        # evaluated, so the report names the file instead of a verdict.
        return [], [Issue("CON-24", str(error))]
    cited = {rule for vector in vectors for rule in vector.rules}
    referenced = cited & defined
    listed = set(exemptions) & defined
    exempted = listed - referenced
    contradicted = sorted(listed & referenced)
    uncovered = sorted(defined - referenced - listed)
    duplicates = sorted(rule for rule, places in definitions.items() if len(places) > 1)
    stale_exemptions = sorted(set(exemptions) - set(definitions))
    undefined_references = sorted(
        rule for rule in cited if ANY_RULE_PATTERN.fullmatch(rule) and rule not in definitions
    )

    issues: list[Issue] = []
    if duplicates:
        issues.append(Issue("CON-24", f"rule identifiers defined more than once: {', '.join(duplicates)}"))
    if uncovered:
        issues.append(Issue("CON-24", f"rules with no vector and no exemption: {', '.join(uncovered)}"))
    if contradicted:
        issues.append(
            Issue(
                "CON-25",
                f"exemptions a vector already decides: {', '.join(contradicted)} — retire the exemption instead of claiming no record can decide the rule",
            )
        )
    if stale_exemptions:
        issues.append(Issue("CON-26", f"exemptions for rules that do not exist: {', '.join(stale_exemptions)}"))
    if undefined_references:
        issues.append(Issue("CON-26", f"vectors cite rules that the specification does not define: {', '.join(undefined_references)}"))

    covered = len(defined & referenced)
    summary = [
        f"coverage   {covered}/{len(defined)} rules referenced, {len(exempted)} exempt, {len(uncovered)} uncovered"
    ]
    return summary, issues


def conformance_profile(vectors: list[Vector]) -> list[str]:
    """Return the suite's obligations per class and per bridge (CON-29).

    A bridge vector is required only of an implementation that claims its
    bridge (CON-9), so a class line separates the vectors every implementation
    at that level runs from those that also need a bridge claim. Every count
    is derived from the loaded suite — no document stores them — so a vector
    added anywhere moves this profile with it.
    """
    lines: list[str] = []
    for class_name in CONFORMANCE_CLASS_ORDER:
        in_class = [vector for vector in vectors if vector.class_name == class_name]
        bridge_only = sum(1 for vector in in_class if vector.bridge)
        lines.append(
            f"profile    {class_name:<11}{len(in_class):>4} vectors "
            f"({len(in_class) - bridge_only} without a bridge claim, {bridge_only} bridge-only)"
        )

    per_bridge: dict[str, dict[str, int]] = {}
    for vector in vectors:
        if vector.bridge:
            counts = per_bridge.setdefault(vector.bridge, {})
            counts[vector.class_name] = counts.get(vector.class_name, 0) + 1
    for bridge in sorted(per_bridge):
        counts = per_bridge[bridge]
        spanned = ", ".join(f"{name} {counts[name]}" for name in CONFORMANCE_CLASS_ORDER if name in counts)
        lines.append(
            f"bridge     {bridge:<18}{sum(counts.values()):>4} vectors ({spanned}) "
            "— only with the bridge claimed (CON-9)"
        )

    core_vectors = [vector for vector in vectors if vector.class_name == "core"]
    core_bridge = sum(1 for vector in core_vectors if vector.bridge)
    core_alone = len(core_vectors) - core_bridge
    outside_core = len(vectors) - len(core_vectors)
    lines.append(
        f"profile    core and no bridge claim: {core_alone} of {len(vectors)} vectors run, "
        f"{len(vectors) - core_alone} skipped ({core_bridge} bridge-only, {outside_core} in other classes)"
    )
    return lines


def command_conform(arguments: argparse.Namespace) -> int:
    directory = Path(arguments.vectors).resolve() if arguments.vectors else default_vectors_dir()
    vectors, suite_errors = load_vectors(directory)

    if not suite_errors and not vectors:
        suite_errors.append(Issue("CON-14", f"no vectors found in {directory}"))

    if suite_errors:
        print(f"suite      {directory}", file=sys.stderr)
        for issue in suite_errors:
            print(f"SUITE      {issue}", file=sys.stderr)
        return 2

    failures: list[tuple[Vector, list[Issue]]] = []
    for vector in vectors:
        findings = run_vector(vector)
        if findings:
            failures.append((vector, findings))

    accepts = sum(1 for vector in vectors if vector.kind == "record" and vector.expect.get("valid") is True)
    rejections = sum(1 for vector in vectors if vector.kind == "record" and vector.expect.get("valid") is False)
    others = len(vectors) - accepts - rejections

    print(f"suite      {VECTOR_SUITE} from {directory}")
    print(f"vectors    {len(vectors)} total ({accepts} accept, {rejections} reject, {others} graph/jcs)")
    if arguments.verbose:
        for line in conformance_profile(vectors):
            print(line)
    print(f"result     {'PASS' if not failures else 'FAIL'} {len(vectors) - len(failures)}/{len(vectors)}")
    for vector, findings in failures:
        for finding in findings:
            print(f"FAIL       {vector.name}: {finding}")
    if arguments.verbose and failures:
        for vector, _findings in failures:
            print(f"           {vector.name} ({vector.group}, class {vector.class_name}, {vector.source.name})")

    status = 1 if failures else 0

    if arguments.coverage:
        exemptions, exemption_issues = load_exemptions(directory / "exemptions.json")
        summary, coverage_issues = coverage_report(vectors, directory.parent, exemptions)
        print("\n".join(summary))
        for issue in exemption_issues + coverage_issues:
            print(f"COVERAGE   {issue}", file=sys.stderr)
        if exemption_issues or coverage_issues:
            status = 1

    return status


# --------------------------------------------------------------------------- #
# Commands
# --------------------------------------------------------------------------- #


def load_record(path: Path) -> dict[str, Any]:
    """Read a record from disk, raising a readable error when it is not one JSON document.

    A repeated member name and a string that is not I-JSON are `CORE-17`'s
    and are reported with the rule; a shape RFC 8259's grammar has no
    production for is "not valid JSON", as a syntax error is (ADR-0037).
    """
    if not path.is_file():
        raise SystemExit(f"{path}: not a file")
    try:
        document = parse_json_document(read_text_file(path), path)
    except JsonDocumentError as error:
        prefix = f"[{error.rule}] " if error.rule else ""
        raise SystemExit(f"{prefix}{error}") from error
    except ValueError as error:
        raise SystemExit(str(error)) from error
    return document


def unsupported_format(record: object) -> str | None:
    """The format version a record names when this implementation does not read it.

    `CORE-2` decides whether `variorum` is a `<major>.<minor>` string; this
    answers the different question of whether the rules that string names are
    the rules this implementation applies. A member that is absent, malformed
    or not a string is `CORE-2`'s finding and names no version at all, so it
    is not a refusal here (CON-31, ADR-0044).
    """
    if not isinstance(record, dict):
        return None
    version = record.get("variorum")
    if not isinstance(version, str) or not VERSION_PATTERN.match(version):
        return None
    return None if version in IMPLEMENTED_FORMATS else version


def unsupported_format_sentence(path: Path, version: str) -> str:
    """One sentence for a record written against a format this tool does not read (CON-31)."""
    reads = ", ".join(IMPLEMENTED_FORMATS)
    return (
        f"{path}: the record is written against format version {version}, "
        f"and this implementation reads {reads}"
    )


def load_json_object(path: Path) -> dict[str, Any]:
    """Read a JSON object from disk — an SPDX document — with a readable error.

    A document with a repeated member name is refused like any other that this
    tool cannot read unambiguously; the rule it breaks is not a record rule, so
    the sentence cites none (ADR-0037).
    """
    if not path.is_file():
        raise SystemExit(f"{path}: not a file")
    try:
        loaded = parse_json_document(read_text_file(path), path)
    except ValueError as error:
        raise SystemExit(str(error)) from error
    if not isinstance(loaded, dict):
        raise SystemExit(f"{path}: an SPDX document must be a JSON object")
    return loaded


def command_digest(arguments: argparse.Namespace) -> int:
    artifact = Path(arguments.artifact)
    if not artifact.is_file():
        raise SystemExit(f"{artifact}: not a file")
    print(file_digest(artifact))
    return 0


def shortest_transition_path(target: str) -> list[str] | None:
    """The shortest run of states that ends at ``target`` and starts at a premise.

    A record with no transitions may hold only `draft` or `candidate` (§5.3,
    `STA-7`), and its first transition must start at one of the two (`STA-9`),
    so a lifecycle the tool writes has to begin there. Every following edge
    must be one §5.4 lists (`STA-10`). Breadth-first over that matrix, with the
    premises and the neighbours taken in a fixed order, so the same target
    always yields the same run and the run can never be a history the matrix
    forbids. Returns ``None`` when no legal run reaches the target.
    """
    if target in INITIAL_STATES:
        return [target]
    frontier: list[list[str]] = [[premise] for premise in sorted(INITIAL_STATES)]
    seen = set(INITIAL_STATES)
    while frontier:
        following: list[list[str]] = []
        for path in frontier:
            for state in sorted(LEGAL_TRANSITIONS.get(path[-1], ())):
                if state in seen:
                    continue
                if state == target:
                    return path + [state]
                seen.add(state)
                following.append(path + [state])
        frontier = following
    return None


def command_stamp(arguments: argparse.Namespace) -> int:
    """Write a record for an artifact — and never one this tool would reject.

    The digest and the size come from the bytes, never from a person. What the
    command cannot know it refuses to invent: a state from `approved` onward
    asserts that someone decided, so `--producer` is required to name the
    actor (`STA-6`), and `superseded` additionally needs `--superseded-by`
    (`STA-12`), an identifier the command has no way to observe. The state
    member is the shortest legal run from a premise (§5.4), so a stamped
    lifecycle cannot contain a transition the matrix forbids (ADR-0033). The
    composed record is validated before anything is written: a warning is
    printed and the record is written, an error is printed with its rule and
    nothing is written.
    """
    artifact = Path(arguments.artifact)
    if not artifact.is_file():
        raise SystemExit(f"{artifact}: not a file")
    if arguments.superseded_by and arguments.state != "superseded":
        print(
            "--superseded-by is only meaningful with --state superseded; nothing was written",
            file=sys.stderr,
        )
        return 2

    digest = file_digest(artifact)
    record: dict[str, Any] = {
        "variorum": SPEC_VERSION,
        "id": record_id_for(digest),
        "artifact": {
            "digest": digest,
            "size": artifact.stat().st_size,
            "mediaType": arguments.media_type or "application/octet-stream",
            "name": artifact.name,
        },
        "scheme": {"name": "none"} if arguments.scheme is None else {
            "name": arguments.scheme[0],
            "version": arguments.scheme[1],
        },
        "created": now_timestamp(),
    }

    if arguments.producer:
        record["producer"] = {"name": arguments.producer, "kind": "human"}
    if arguments.parent:
        record["lineage"] = {"parents": [{"id": arguments.parent, "relation": arguments.relation}]}
    if arguments.state:
        path = shortest_transition_path(arguments.state)
        if path is None:
            print(
                f"--state {arguments.state}: no legal run of transitions reaches it (§5.4); "
                "nothing was written",
                file=sys.stderr,
            )
            return 2
        if len(path) == 1:
            # A premise: nobody decided anything, so the record states the
            # premise and carries no transition (ADR-0017).
            record["state"] = {"current": arguments.state, "transitions": []}
        else:
            if not arguments.producer:
                print(
                    f"--state {arguments.state} records a decision, and a transition names who "
                    "decided (STA-6); pass --producer; nothing was written",
                    file=sys.stderr,
                )
                return 2
            at = now_timestamp()
            actor = {"name": arguments.producer, "kind": "human"}
            record["state"] = {
                "current": arguments.state,
                "transitions": [
                    {"from": source, "to": target, "actor": dict(actor), "at": at}
                    for source, target in zip(path, path[1:])
                ],
            }
        if arguments.state == "superseded":
            if not arguments.superseded_by:
                print(
                    "--state superseded needs --superseded-by: STA-12 requires the identifier of "
                    "the artifact that replaced this one, and this command cannot observe it; "
                    "nothing was written",
                    file=sys.stderr,
                )
                return 2
            record["state"]["supersededBy"] = arguments.superseded_by

    report = validate_record(record)
    for issue in report.warnings:
        print(f"warning {issue}", file=sys.stderr)
    if not report.ok:
        for issue in report.errors:
            print(issue, file=sys.stderr)
        print("the record that would have been written does not conform; nothing was written", file=sys.stderr)
        return 1

    target = Path(arguments.output) if arguments.output else artifact.parent / "variorum.json"
    try:
        write_text_file(target, json.dumps(record, indent=2, ensure_ascii=False) + "\n")
    except ValueError as error:
        # An output the process cannot create is a usage failure, not a rule
        # violation: the composed record already passed the validator above
        # and the exit is `2`, the one every other refusal of this kind uses
        # (ADR-0033, ADR-0041).
        print(error, file=sys.stderr)
        return 2
    print(target)
    return 0


def satisfied_classes(record: dict[str, Any]) -> list[str]:
    """The classes a validated record satisfies, derived from its members (CON-7)."""
    classes = ["core"]
    for class_name in ("lineage", "recipe", "attestation"):
        if record.get(class_name) is not None:
            classes.append(class_name)
    return classes


def command_validate(arguments: argparse.Namespace) -> int:
    path = Path(arguments.record)
    record = load_record(path)
    version = unsupported_format(record)
    if version is not None:
        # The record names rules this implementation does not hold. Applying
        # its own version's rules would make the verdict about a document the
        # record did not claim to be, so there is no verdict (CON-31,
        # ADR-0044) — exit 2, a refusal to judge, not a rule violation.
        print(unsupported_format_sentence(path, version), file=sys.stderr)
        return 2
    artifact = Path(arguments.artifact) if arguments.artifact else None
    report = validate_record(record, artifact)
    for issue in report.warnings:
        print(f"warning {issue}", file=sys.stderr)
    for issue in report.errors:
        print(issue, file=sys.stderr)
    if report.ok:
        classes = ", ".join(satisfied_classes(record)) if isinstance(record, dict) else "core"
        print(f"OK — record conforms to Variorum {record.get('variorum')} ({classes})")
        return 0
    return 1


def command_check_spdx(arguments: argparse.Namespace) -> int:
    """SPDX-7 as a command: the record's digest against the document's file element.

    The record is validated first, because the check compares two statements
    that must each be well formed: an invalid record is refused rather than
    partly checked. Nothing here decides whether the SPDX document is
    conformant — that stays its own tools' question (90.10).
    """
    record = load_record(Path(arguments.record))
    version = unsupported_format(record)
    if version is not None:
        print(unsupported_format_sentence(Path(arguments.record), version), file=sys.stderr)
        return 2
    artifact = Path(arguments.artifact) if arguments.artifact else None
    if artifact is not None and not artifact.is_file():
        raise SystemExit(f"{artifact}: not a file")

    validation = validate_record(record, artifact)
    for issue in validation.warnings:
        print(f"warning {issue}", file=sys.stderr)
    if not validation.ok:
        for issue in validation.errors:
            print(issue, file=sys.stderr)
        return 1

    comparison = compare_spdx(record, load_json_object(Path(arguments.document)), artifact)
    for line in comparison.lines:
        print(line)
    if comparison.failures:
        sys.stdout.flush()  # keep the facts ahead of the failures when output is piped
    for failure in comparison.failures:
        print(failure, file=sys.stderr)
    return comparison.status


def command_check_cyclonedx(arguments: argparse.Namespace) -> int:
    """CYC-8 and CYC-9 as a command: the claim against the BOM revision it names.

    The record is validated first, for the reason `check-spdx` validates it:
    the comparison is between two statements, and a statement that is not well
    formed cannot be one side of an agreement. Nothing here decides whether
    the document is conformant CycloneDX — that stays its own tools' question
    (90.10); this command reads the four identity facts and the one component
    the claim names.
    """
    record = load_record(Path(arguments.record))
    version = unsupported_format(record)
    if version is not None:
        print(unsupported_format_sentence(Path(arguments.record), version), file=sys.stderr)
        return 2
    artifact = Path(arguments.artifact) if arguments.artifact else None
    if artifact is not None and not artifact.is_file():
        raise SystemExit(f"{artifact}: not a file")

    validation = validate_record(record, artifact)
    for issue in validation.warnings:
        print(f"warning {issue}", file=sys.stderr)
    if not validation.ok:
        for issue in validation.errors:
            print(issue, file=sys.stderr)
        return 1

    comparison = compare_cyclonedx(record, load_json_object(Path(arguments.document)), artifact)
    for line in comparison.lines:
        print(line)
    if comparison.failures:
        sys.stdout.flush()  # keep the facts ahead of the failures when output is piped
    for failure in comparison.failures:
        print(failure, file=sys.stderr)
    return comparison.status


def render_tool_chain(tool: object) -> str:
    """One tool or an array of them, as `show` prints it.

    REC-5 lets `recipe.tool` be a single object or a chain; printing "?" for a
    legal shape is a defect in the reader, not in the record.
    """
    if isinstance(tool, dict):
        name = tool.get("name")
        if not isinstance(name, str) or not name:
            return "?"
        model = tool.get("model")
        version = tool.get("version")
        label = f"{name}/{model}" if isinstance(model, str) and model else name
        if isinstance(version, str) and version:
            label += f" {version}"
        return label
    if isinstance(tool, list):
        rendered = [render_tool_chain(entry) for entry in tool]
        return ", ".join(label for label in rendered if label) or "?"
    return "?"


def render_producer(producer: object) -> str:
    """One line for the actor a `producer` member names, or the shape it cannot read.

    `ID-10` requires an object with at least a `name`, `ID-11` closes the
    `kind` vocabulary and `ID-12` recommends the software that made the bytes.
    `show` renders what it can read and names what it cannot: the member was
    never read at all until ADR-0045, so a record `validate` refuses with
    `[ID-10]` printed the same summary as one with no producer.
    """
    if not isinstance(producer, dict):
        return "(not an object)"
    name = producer.get("name")
    line = name if isinstance(name, str) and name else "(unnamed)"
    kind = producer.get("kind")
    if isinstance(kind, str) and kind:
        line += f" ({kind})"
    elif "kind" in producer:
        line += " (kind unreadable)"
    software = producer.get("software")
    if isinstance(software, dict):
        software_name = software.get("name")
        if isinstance(software_name, str) and software_name:
            line += f" via {software_name}"
            version = software.get("version")
            if isinstance(version, str) and version:
                line += f" {version}"
    elif "software" in producer:
        line += " (software unreadable)"
    return line


def render_attestation(attestation: object) -> list[str]:
    """One line per signature an `attestation` member carries, or the shape it cannot read.

    `ATT-1` lets the member be an object or a non-empty array of objects, and
    each entry names its algorithm and, optionally, a keyid. `show` is a reader,
    so a shape it cannot read is named rather than raising (ADR-0032); the
    member itself went unrendered until ADR-0043, which left both a signature
    and a defect in it invisible in the summary.
    """
    if not isinstance(attestation, (dict, list)):
        return ["(not an object or an array)"]
    entries = attestation if isinstance(attestation, list) else [attestation]
    if not entries:
        return ["(empty array)"]
    lines: list[str] = []
    for entry in entries:
        if not isinstance(entry, dict):
            lines.append("(not an object)")
            continue
        algorithm = entry.get("algorithm")
        line = algorithm if isinstance(algorithm, str) and algorithm else "?"
        keyid = entry.get("keyid")
        if isinstance(keyid, str) and keyid:
            line += f" (keyid {keyid})"
        lines.append(line)
    return lines


def command_show(arguments: argparse.Namespace) -> int:
    """Print what this reader can read of a record, and name what it cannot.

    `show` is a reader, not a validator: a record with a wrong digest or a bad
    timestamp is still worth a summary, so the command does not refuse a record
    it disagrees with. A member of the wrong shape, though, is reported as
    `(not an object)` rather than read through and crashing with an
    `AttributeError` (ADR-0032), `attestation` is rendered rather than omitted
    so a signed record does not read as an unsigned one (ADR-0043), `producer`
    is rendered for the same reason — the summary said nothing about who
    produced the bytes (ADR-0045) — and the first line names the record format
    version the record claims — the rules that decide every line after it
    (ADR-0044).
    """
    path = Path(arguments.record)
    record = load_record(path)
    if not isinstance(record, dict):
        raise SystemExit(f"{path}: the record is not a JSON object")
    artifact = object_member(record, "artifact")
    scheme = object_member(record, "scheme")
    state = object_member(record, "state")
    lineage = object_member(record, "lineage")

    # The version comes first because it names the rules every following line
    # is read under; `show` renders the claim and leaves the verdict to
    # `validate` (CON-31). Like `id` and `created`, an absent member prints
    # the value the record holds, which is none (ADR-0044).
    print(f"format    {record.get('variorum')}")
    print(f"id        {record.get('id')}")
    if artifact is None:
        if "artifact" in record:
            print("artifact  (not an object)")
        else:
            print("artifact  (unnamed)  ? bytes  ?")
    else:
        print(f"artifact  {artifact.get('name', '(unnamed)')}  {artifact.get('size', '?')} bytes  {artifact.get('mediaType', '?')}")
    if scheme is None:
        print("scheme    (not an object)")
    else:
        print(f"scheme    {scheme.get('name')} {scheme.get('version', '')}".rstrip())
    print(f"created   {record.get('created')}")
    if "producer" in record:
        print(f"producer  {render_producer(record['producer'])}")
    if state:
        transitions = array_member(state, "transitions")
        if transitions is None:
            counted = "transitions unreadable" if "transitions" in state else "0 transitions"
        else:
            counted = f"{len(transitions)} transitions"
        print(f"state     {state.get('current')} ({counted})")
    elif "state" in record and not isinstance(record["state"], dict):
        print("state     (not an object)")
    if lineage:
        parents = array_member(lineage, "parents")
        if parents is None:
            if "parents" in lineage:
                print("from      (parents unreadable)")
        else:
            for parent in parents:
                if not isinstance(parent, dict):
                    print("from      (not an object)")
                    continue
                print(f"from      {parent.get('relation')} of {parent.get('id')}")
    elif "lineage" in record and not isinstance(record["lineage"], dict):
        print("from      (not an object)")
    recipe = object_member(record, "recipe")
    if recipe:
        print(f"recipe    {recipe.get('kind')} via {render_tool_chain(recipe.get('tool'))}")
    elif "recipe" in record and not isinstance(record["recipe"], dict):
        print("recipe    (not an object)")
    if "attestation" in record:
        for line in render_attestation(record["attestation"]):
            print(f"signed    {line}")
    return 0


def command_graph(arguments: argparse.Namespace) -> int:
    paths = [Path(path) for path in arguments.records]
    records = []
    for path in paths:
        record = load_record(path)
        if not isinstance(record, dict):
            raise SystemExit(f"{path}: the record is not a JSON object")
        records.append(record)
    for path, record in zip(paths, records):
        lineage = record.get("lineage")
        if "lineage" in record and not isinstance(lineage, dict):
            print(f"warning: {path}: lineage is not an object", file=sys.stderr)
        elif isinstance(lineage, dict) and "parents" in lineage and not isinstance(lineage["parents"], list):
            print(f"warning: {path}: lineage.parents is not an array", file=sys.stderr)
    edges, cycles = build_graph(records)
    if arguments.mermaid:
        print("graph LR")
        for index, (parent, child, relation) in enumerate(edges):
            parent_node = f"p{index}"
            child_node = f"c{index}"
            print(f'  {parent_node}["{parent[-8:]}"] -->|{relation}| {child_node}["{child[-8:]}"]')
    else:
        for parent, child, relation in edges:
            print(f"{parent}  --{relation}-->  {child}")
    for cycle in cycles:
        print(f"CYCLE {cycle}", file=sys.stderr)
    return 1 if cycles else 0


def command_verify(arguments: argparse.Namespace) -> int:
    """§6.4 in order: the digest, the identifier, and every signature.

    Three answers, like the two bridge checks: ``0`` the record is valid and
    every declared attestation verified; ``1`` it is not (an invalid record,
    an unusable signature, or an algorithm this implementation cannot
    perform); ``2`` there is nothing to verify — no attestation, or no key
    supplied to try.
    """
    record = load_record(Path(arguments.record))
    version = unsupported_format(record)
    if version is not None:
        # A record written against another format is not verified here: the
        # rules that decide what `attestation` means are that version's, and
        # this implementation has not read them (CON-31, ADR-0044).
        print(unsupported_format_sentence(Path(arguments.record), version), file=sys.stderr)
        return 2
    artifact = Path(arguments.artifact) if arguments.artifact else None
    report = validate_record(record, artifact)
    for issue in report.warnings:
        print(f"warning {issue}", file=sys.stderr)

    # A record the specification rejects is not verifiable, whether or not it
    # carries an attestation: that answer is ``1`` before any key is involved.
    if report.errors:
        for issue in report.errors:
            print(issue, file=sys.stderr)
        return 1

    if "attestation" not in record:
        print("no attestation to verify", file=sys.stderr)
        return 2

    if not arguments.key:
        print("verification needs at least one public key: --key <key.jwk>", file=sys.stderr)
        return 2

    keys: list[VerificationKey] = []
    for path in arguments.key:
        try:
            keys.append(load_verification_key(Path(path)))
        except ValueError as error:
            print(error, file=sys.stderr)
            return 2

    report.issues.extend(verify_attestation(record, keys).issues)
    for issue in report.errors:
        print(issue, file=sys.stderr)
    if not report.ok:
        return 1

    entries = record["attestation"] if isinstance(record["attestation"], list) else [record["attestation"]]
    print(f"OK — {len(entries)} attestation(s) verified over the JCS bytes of the record with {len(keys)} key(s)")
    return 0


def record_with_a_placeholder_signature(record: dict[str, Any]) -> dict[str, Any]:
    """Return a copy of the record carrying a shape-valid stand-in attestation.

    ``sign`` validates before it writes, and a record that declares the
    ``attestation`` conformance class cannot satisfy `CON-6` until the member
    exists — which is the very thing this command is about to add. The
    placeholder lets every *other* rule be checked, and `ATT-6` removes the
    whole ``attestation`` member from the bytes being signed, so the stand-in
    never reaches a signature. A record whose ``attestation`` is neither absent
    nor an object nor an array is left alone: the probe must not repair a
    record that the validator rejects for a reason of its own.
    """
    probe = copy.deepcopy(record)
    placeholder = {
        "algorithm": ATTESTATION_ALGORITHM,
        "signature": _b64url_encode(bytes(64)),
    }
    if "attestation" not in record:
        probe["attestation"] = placeholder
    elif isinstance(record["attestation"], list):
        probe["attestation"] = record["attestation"] + [placeholder]
    elif isinstance(record["attestation"], dict):
        probe["attestation"] = [record["attestation"], placeholder]
    return probe


def command_sign(arguments: argparse.Namespace) -> int:
    """Add one Ed25519 signature over the record (ATT-6, ATT-9).

    The record is validated first: signing a record the specification rejects
    would attest to a claim no validator accepts. The one error this command
    is allowed to precede is `CON-6` for the class it is about to satisfy, and
    only when every other rule holds on a copy carrying a placeholder entry.
    An existing attestation is kept, not replaced — every signature covers the
    same bytes, so a second signer appends an entry to the array instead of
    invalidating the first.
    """
    path = Path(arguments.record)
    record = load_record(path)
    version = unsupported_format(record)
    if version is not None:
        # Signing is vouching: the signature would be over bytes of a record
        # whose rules this implementation has not read, so nothing is written
        # (CON-31, ADR-0044).
        print(unsupported_format_sentence(path, version), file=sys.stderr)
        return 2
    artifact = Path(arguments.artifact) if arguments.artifact else None
    report = validate_record(record, artifact)
    for issue in report.warnings:
        print(f"warning {issue}", file=sys.stderr)
    # A record that is not a JSON object breaks `CORE-1`, and the placeholder
    # probe deep-copies the record and rewrites a member, so it is meaningful
    # only for an object: asked of a list it would raise instead of reporting
    # the rule the file breaks (ADR-0035).
    probe_ok = isinstance(record, dict) and validate_record(
        record_with_a_placeholder_signature(record), artifact
    ).ok
    if not report.ok and not probe_ok:
        for issue in report.errors:
            print(issue, file=sys.stderr)
        print("refusing to sign a record that does not conform", file=sys.stderr)
        return 1

    try:
        key = load_signing_key(Path(arguments.key))
    except ValueError as error:
        print(error, file=sys.stderr)
        return 2

    try:
        signature = ed25519_sign(key.seed, canonicalise(record))
    except ValueError as error:
        # The record is not refused: it may be conformant, and a `core` record
        # with a number JCS cannot write is (CON-8). What cannot exist is the
        # attestation, so the answer is the refusal exit `2` and nothing is
        # written (ADR-0040).
        print(f"{path}: {error}", file=sys.stderr)
        return 2

    entry: dict[str, Any] = {
        "algorithm": ATTESTATION_ALGORITHM,
        "signature": _b64url_encode(signature),
        "keyid": arguments.keyid or key.keyid or _b64url_encode(key.public),
    }
    existing = record.get("attestation")
    if existing is None:
        record["attestation"] = entry
    elif isinstance(existing, list):
        record["attestation"] = existing + [entry]
    else:
        record["attestation"] = [existing, entry]

    target = Path(arguments.output) if arguments.output else path
    try:
        write_text_file(target, json.dumps(record, indent=2, ensure_ascii=False) + "\n")
    except ValueError as error:
        # The record is signed in memory and the file cannot be written: a
        # usage failure, answered `2` like every other refusal in this
        # command, and never a traceback out of `Path.write_text` (ADR-0041).
        print(error, file=sys.stderr)
        return 2
    print(f"{target}: signed with {ATTESTATION_ALGORITHM}, keyid {entry['keyid']}")
    return 0


def command_keygen(arguments: argparse.Namespace) -> int:
    """Write a fresh Ed25519 key as a JWK (RFC 8037).

    The private key is never printed: a key written to a terminal or a log is
    a key disclosed. The file is created with mode 0600 and an existing file is
    not overwritten. `--public-out` writes the half a verifier needs, which is
    the only half that should leave the signer.
    """
    path = Path(arguments.output)
    published = Path(arguments.public_out) if arguments.public_out else None
    if published is not None and published.exists():
        # Checked before anything is written: a keygen that leaves a private
        # key behind while refusing the public half has done half a job.
        print(f"{published}: already exists; nothing was written", file=sys.stderr)
        return 2
    seed = secrets.token_bytes(32)
    public = ed25519_public_key(seed)
    document: dict[str, Any] = {
        "kty": "OKP",
        "crv": "Ed25519",
        "d": _b64url_encode(seed),
        "x": _b64url_encode(public),
    }
    if arguments.kid:
        document["kid"] = arguments.kid
    try:
        descriptor = create_key_file(path, 0o600)
    except FileExistsError:
        print(f"{path}: already exists; refusing to overwrite a key", file=sys.stderr)
        return 2
    except ValueError as error:
        print(error, file=sys.stderr)
        return 2
    # Both halves are created before either is written. A public half the
    # process cannot create must not leave the private key behind — the
    # half-a-job the existence check above exists to prevent, which an
    # existence check alone cannot catch when the parent is missing or a
    # file (ADR-0041).
    public_descriptor: int | None = None
    if published is not None:
        try:
            public_descriptor = create_key_file(published, 0o644)
        except FileExistsError:
            discard_key_file(descriptor, path)
            print(f"{published}: already exists; nothing was written", file=sys.stderr)
            return 2
        except ValueError as error:
            discard_key_file(descriptor, path)
            print(f"{error}; nothing was written", file=sys.stderr)
            return 2
    with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
        handle.write(json.dumps(document, indent=2) + "\n")
    print(f"{path}: {ATTESTATION_ALGORITHM} key written (0600); public key {_b64url_encode(public)}")

    if public_descriptor is not None:
        public_document = {key: value for key, value in document.items() if key != "d"}
        with os.fdopen(public_descriptor, "w", encoding="utf-8") as handle:
            handle.write(json.dumps(public_document, indent=2) + "\n")
        print(f"{published}: public key written (no private member)")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="variorum", description="Reference tool for the Variorum specification")
    parser.add_argument("--version", action="version", version=f"variorum {TOOL_VERSION} (spec {SPEC_VERSION})")
    subparsers = parser.add_subparsers(dest="command", required=True)

    digest_parser = subparsers.add_parser("digest", help="compute the sha256 digest of an artifact")
    digest_parser.add_argument("artifact")
    digest_parser.set_defaults(handler=command_digest)

    stamp_parser = subparsers.add_parser("stamp", help="create a record for an artifact")
    stamp_parser.add_argument("artifact")
    stamp_parser.add_argument("-o", "--output", help="where to write the record")
    stamp_parser.add_argument("--scheme", nargs=2, metavar=("NAME", "VERSION"), help="version scheme and label")
    stamp_parser.add_argument("--media-type", help="media type of the artifact")
    stamp_parser.add_argument("--producer", help="name of the producer")
    stamp_parser.add_argument("--parent", help="Variorum id of the parent artifact")
    stamp_parser.add_argument("--relation", default="derivation", choices=sorted(RELATIONS))
    stamp_parser.add_argument("--state", choices=sorted(STATES))
    stamp_parser.add_argument(
        "--superseded-by",
        metavar="ID",
        help="Variorum id of the artifact that replaced this one (required with --state superseded)",
    )
    stamp_parser.set_defaults(handler=command_stamp)

    validate_parser = subparsers.add_parser("validate", help="check a record against the specification")
    validate_parser.add_argument("record")
    validate_parser.add_argument("--artifact", help="also verify the digest against this file")
    validate_parser.set_defaults(handler=command_validate)

    check_spdx_parser = subparsers.add_parser(
        "check-spdx",
        help="compare a record's SPDX claim with the document it names (SPDX-7)",
    )
    check_spdx_parser.add_argument("record")
    check_spdx_parser.add_argument("document", help="the SPDX 2.3 JSON document the claim names")
    check_spdx_parser.add_argument("--artifact", help="also recompute the artifact's SHA-256 and compare it with both")
    check_spdx_parser.set_defaults(handler=command_check_spdx)

    check_cyclonedx_parser = subparsers.add_parser(
        "check-cyclonedx",
        help="compare a record's CycloneDX claim with the BOM it names (CYC-8, CYC-9)",
    )
    check_cyclonedx_parser.add_argument("record")
    check_cyclonedx_parser.add_argument("document", help="the CycloneDX JSON BOM the claim names")
    check_cyclonedx_parser.add_argument("--artifact", help="also recompute the artifact's SHA-256 and compare it with both")
    check_cyclonedx_parser.set_defaults(handler=command_check_cyclonedx)

    conform_parser = subparsers.add_parser("conform", help="run the conformance vector suite")
    conform_parser.add_argument("--vectors", help="directory holding the vector files (default: spec/vectors)")
    conform_parser.add_argument("--coverage", action="store_true", help="report which rules the suite exercises or exempts")
    conform_parser.add_argument("--verbose", action="store_true", help="print the suite profile (CON-29) and the provenance of each failing vector")
    conform_parser.set_defaults(handler=command_conform)

    show_parser = subparsers.add_parser("show", help="print a human summary of a record")
    show_parser.add_argument("record")
    show_parser.set_defaults(handler=command_show)

    graph_parser = subparsers.add_parser("graph", help="print the lineage graph of several records")
    graph_parser.add_argument("records", nargs="+")
    graph_parser.add_argument("--mermaid", action="store_true", help="emit a Mermaid diagram")
    graph_parser.set_defaults(handler=command_graph)

    verify_parser = subparsers.add_parser("verify", help="validate a record and verify its attestations (§6.4)")
    verify_parser.add_argument("record")
    verify_parser.add_argument("--artifact", help="also verify the digest against this file")
    verify_parser.add_argument("--key", action="append", metavar="KEY", help="a public key as an Ed25519 JWK; repeat for several")
    verify_parser.set_defaults(handler=command_verify)

    sign_parser = subparsers.add_parser("sign", help="add an Ed25519 attestation to a record")
    sign_parser.add_argument("record")
    sign_parser.add_argument("--key", required=True, metavar="KEY", help="a private key as an Ed25519 JWK")
    sign_parser.add_argument("--artifact", help="also verify the digest against this file before signing")
    sign_parser.add_argument("--keyid", help="key identifier to record (default: the key's 'kid', else its public key)")
    sign_parser.add_argument("-o", "--output", help="where to write the signed record (default: in place)")
    sign_parser.set_defaults(handler=command_sign)

    keygen_parser = subparsers.add_parser("keygen", help="write a fresh Ed25519 key as a JWK")
    keygen_parser.add_argument("output", metavar="KEY", help="path to create (mode 0600; never overwritten)")
    keygen_parser.add_argument("--kid", help="key identifier to write into the JWK")
    keygen_parser.add_argument(
        "--public-out",
        metavar="FILE",
        help="also write the public half (kty, crv, x, kid — no 'd') to this path, mode 0644",
    )
    keygen_parser.set_defaults(handler=command_keygen)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    arguments = parser.parse_args(argv)
    return arguments.handler(arguments)


if __name__ == "__main__":
    sys.exit(main())
