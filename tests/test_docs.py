"""Documentation integrity: every relative markdown link must resolve, and the
record the README shows must be a record this repository actually ships.

The specification is consumed by reading it. A dead relative link is a broken
citation in the one document a reader is asked to trust, and it is invisible to
every other check in this repository: `validate` reads JSON, `conform` reads
vectors, and neither looks at prose.

Links inside fenced code blocks and inline code spans are ignored: those are
examples of text, not citations. External URLs are not fetched — CI must not
depend on the network — but an empty or anchor-only target is skipped.
"""

from __future__ import annotations

import argparse
import contextlib
import io
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Collection
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import variorum  # noqa: E402

FENCE = re.compile(r"^```.*?^```", re.MULTILINE | re.DOTALL)
INLINE_CODE = re.compile(r"`[^`\n]*`")
LINK = re.compile(r"\]\(([^)\s]+)")
CASE_LINK = re.compile(r"\]\(([a-z0-9-]+\.md)\)")
README_JSON = re.compile(r"^```json\n(.*?)^```", re.MULTILINE | re.DOTALL)
SKIP_DIRS = {".git", "__pycache__", ".mypy_cache", ".pytest_cache"}
#: The first cell of a table row that names a value of a closed vocabulary.
RULE_TABLE_ROW = re.compile(r"^\|\s*`([^`]+)`\s*\|", re.MULTILINE)
BRIDGE_HEADING = re.compile(r"^##\s+(90\.\d+)\b", re.MULTILINE)
BRIDGE_REFERENCE = re.compile(r"§(90\.\d+)")
#: A paragraph that opens with a rule identifier: where a rule is stated.
RULE_PARAGRAPH = re.compile(r"^\*\*[A-Z][A-Z0-9]{1,4}-\d+\.\*\*")
#: A citation of any rule this repository defines, which licenses a restatement.
RULE_REFERENCE = re.compile(r"\b(?:CORE|ID|SCH|LIN|REC|STA|ATT|CON|SEM|C2P|SWH|SPDX|PROV|CYC)-\d+\b")
#: The keywords §4 defines, in the capitals it defines them in.
NORMATIVE_KEYWORD = re.compile(r"\b(?:MUST NOT|MUST|SHOULD NOT|SHOULD|MAY)\b")
#: The paragraph that defines those keywords is the one place they name themselves.
RFC2119_PARAGRAPH = "The key words **MUST**"
#: A markdown list item, numbered or bulleted.
LIST_ITEM = re.compile(r"^(?:[-*]|\d+\.)\s+")
#: A blockquote marks a quotation of another document, not this one's prose.
QUOTATION_MARK = ">"


def prose_units(text: str) -> list[tuple[int, str]]:
    """Return (line, text) for every paragraph and list item, fenced code excluded.

    A list item is joined with its continuation lines, because one obligation
    often wraps; a paragraph is joined the same way. Fenced blocks are skipped:
    a JSON example is not a normative sentence.
    """
    units: list[tuple[int, str]] = []
    block: list[tuple[int, str]] = []
    fence = False

    def flush() -> None:
        nonlocal block
        if not block:
            return
        if LIST_ITEM.match(block[0][1].lstrip()):
            current: list[tuple[int, str]] = []
            for number, raw in block:
                if LIST_ITEM.match(raw.lstrip()):
                    if current:
                        units.append((current[0][0], " ".join(line.strip() for _, line in current)))
                    current = [(number, raw)]
                else:
                    current.append((number, raw))
            if current:
                units.append((current[0][0], " ".join(line.strip() for _, line in current)))
        else:
            units.append((block[0][0], " ".join(raw.strip() for _, raw in block)))
        block = []

    for number, raw in enumerate(text.splitlines(), 1):
        if raw.strip().startswith("```"):
            flush()
            fence = not fence
            continue
        if fence:
            continue
        if not raw.strip():
            flush()
            continue
        block.append((number, raw))
    flush()
    return units


def section_of(text: str, heading: str, stop: str, label: str) -> str:
    """The text between two anchors, or a failure that names the anchor that moved."""
    if heading not in text:
        raise AssertionError(f"{label}: the specification no longer holds the heading {heading!r}")
    body = text.split(heading, 1)[1]
    if stop not in body:
        raise AssertionError(f"{label}: {heading!r} no longer ends before {stop!r}")
    return body.split(stop, 1)[0]


def markdown_files() -> list[Path]:
    return sorted(path for path in ROOT.rglob("*.md") if not SKIP_DIRS & set(path.parts))


def broken_links() -> list[str]:
    failures: list[str] = []
    for path in markdown_files():
        text = FENCE.sub("", path.read_text(encoding="utf-8"))
        text = INLINE_CODE.sub("", text)
        for match in LINK.finditer(text):
            target = match.group(1).split("#", 1)[0]
            if not target or target.startswith(("http://", "https://", "mailto:")):
                continue
            resolved = (path.parent / unquote(target)).resolve()
            if not resolved.exists():
                line = text[: match.start()].count("\n") + 1
                failures.append(f"{path.relative_to(ROOT)}:{line} -> {target}")
    return failures


class LinkIntegrityTests(unittest.TestCase):
    def test_every_relative_link_resolves(self) -> None:
        failures = broken_links()
        self.assertEqual([], failures, "dead relative links:\n" + "\n".join(failures))

    def test_the_checker_finds_links_to_check(self) -> None:
        """Guard against a regex that silently matches nothing."""
        text = FENCE.sub("", (ROOT / "README.md").read_text(encoding="utf-8"))
        self.assertGreater(len(LINK.findall(text)), 5)


class ReadmeExampleTests(unittest.TestCase):
    """The quick example is the one record most readers will copy.

    It used to be an invented skeleton, and it showed shapes the validator
    rejects — `lineage.parents` as an array of strings, `state.transitions[].actor`
    as a string — so the most visible page in the repository taught the wrong
    format. It is now a verbatim copy of a record under `examples/`, and this
    test refuses any future edit that quietly stops being one. Validity is not
    re-checked here: `ExamplesTests` validates the same bytes.
    """

    def test_quick_example_is_a_shipped_record(self) -> None:
        blocks = README_JSON.findall((ROOT / "README.md").read_text(encoding="utf-8"))
        self.assertEqual(1, len(blocks), "README must carry exactly one ```json block")
        record = json.loads(blocks[0])
        matches = [
            path
            for path in sorted((ROOT / "examples").rglob("*.variorum.json"))
            if json.loads(path.read_text(encoding="utf-8")).get("id") == record.get("id")
        ]
        self.assertTrue(matches, "the README quick example is not a record shipped under examples/")
        shipped = json.loads(matches[0].read_text(encoding="utf-8"))
        self.assertEqual(
            shipped,
            record,
            f"README quick example drifted from {matches[0].relative_to(ROOT)}",
        )


class CaseStudyIndexTests(unittest.TestCase):
    """Every case study must be reachable from the index.

    A case study nobody links to is a document nobody reads, and the index is a
    hand-maintained table — `examples/README.md` already shipped one directory it
    did not list. Link integrity would catch a table row pointing at nothing; it
    cannot catch a file with no row.
    """

    def test_every_case_study_is_listed(self) -> None:
        index = ROOT / "docs" / "case-studies" / "README.md"
        listed = set(CASE_LINK.findall(index.read_text(encoding="utf-8")))
        files = {
            path.name
            for path in (ROOT / "docs" / "case-studies").glob("*.md")
            if path.name != "README.md"
        }
        self.assertEqual(set(), files - listed, "case studies missing from the index")
        self.assertTrue(files, "no case studies found; Phase 3 has at least one")


class VocabularyTableTests(unittest.TestCase):
    """Every closed vocabulary is defined in prose and rendered again in code.

    `tests/test_schema.py` compares the schema's enums with the tool's sets, and
    `tests/test_schema_vectors.py` compares both with the records the suite
    accepts. The side nobody compared was the specification itself, where the
    tables *define* the values: the seven states had one test, and a scheme, a
    relation, a recipe kind, a determinism grade, a transition, an algorithm, a
    producer kind or a conformance level could be added to prose while both
    machine renderings kept agreeing with each other — the same defect the
    state-vocabulary test was written for, seven vocabularies over.

    Each test reads the table a rule points at and compares it with the set the
    reference tool enforces. All nine agreed the day they were first measured;
    that is the cheap outcome, not the unnecessary one. A vocabulary that agrees
    today is the one whose next edit is made in a single file.
    """

    def rows(self, path: str, heading: str, stop: str) -> list[str]:
        """The first-column values of the first table under `heading`."""
        label = f"{path} {heading}"
        body = section_of((ROOT / path).read_text(encoding="utf-8"), heading, stop, label)
        values = RULE_TABLE_ROW.findall(body)
        self.assertTrue(values, f"{label}: no vocabulary rows this test can read")
        self.assertEqual(len(values), len(set(values)), f"{label}: a value appears twice")
        return values

    def assert_vocabulary(self, values: list[str], expected: Collection[str], label: str) -> None:
        self.assertEqual(sorted(values), sorted(expected), f"{label}: the prose and tools/variorum.py disagree")

    def test_scheme_registry(self) -> None:
        """§2.2 lists the names that carry a meaning; everything else is opaque (SCH-10)."""
        values = self.rows("spec/02-scheme.md", "## 2.2 Scheme registry", "## 2.3")
        self.assert_vocabulary(values, variorum.RESERVED_SCHEMES, "§2.2 scheme names")

    def test_lineage_relations(self) -> None:
        """§3.2 is the table LIN-4 requires every parent to take its relation from."""
        values = self.rows("spec/03-lineage.md", "## 3.2 Relations", "**LIN-6.**")
        self.assert_vocabulary(values, variorum.RELATIONS, "§3.2 lineage relations")

    def test_recipe_kinds(self) -> None:
        values = self.rows("spec/04-recipe.md", "## 4.1 The recipe object", "## 4.2")
        self.assert_vocabulary(values, variorum.RECIPE_KINDS, "§4.1 recipe kinds")

    def test_determinism_grades(self) -> None:
        """REC-12's grades are a SHOULD: the tool warns, and the prose defines the scale."""
        values = self.rows("spec/04-recipe.md", "## 4.3 Generative", "## 4.4")
        self.assert_vocabulary(values, set(variorum.DETERMINISM_GRADES), "§4.3 determinism grades")

    def test_state_vocabulary(self) -> None:
        """The seven states are defined once, in prose, and rendered twice in code.

        `tests/test_schema.py` compares the schema with the tool. Nothing compared
        either with `spec/05-state.md`, where the table *defines* the vocabulary —
        so the spec could gain or lose a value and both machine renderings would
        keep agreeing with each other. This closes the third side of the triangle.
        """
        values = self.rows("spec/05-state.md", "## 5.2 States", "## 5.3")
        self.assert_vocabulary(values, variorum.STATES, "§5.2 states")

    def test_legal_transitions(self) -> None:
        """§5.4 is STA-10's definition of a legal edge, not an illustration of it.

        The state vocabulary was compared with the tool; the transition matrix,
        which is the other half of the same section, was not. A row the tool
        lacks would make STA-10 reject a transition the specification allows, and
        a row the tool has would accept one it forbids.
        """
        body = section_of(
            (ROOT / "spec" / "05-state.md").read_text(encoding="utf-8"),
            "## 5.4 Legal transitions",
            "**STA-10.**",
            "§5.4",
        )
        rows = re.findall(r"^\| `([a-z]+)` \| ([^|]+) \|$", body, re.MULTILINE)
        self.assertTrue(rows, "§5.4: no transition rows this test can read")
        edges = {name: set(re.findall(r"`([a-z]+)`", targets)) for name, targets in rows}
        self.assertEqual(sorted(edges), sorted(variorum.STATES), "§5.4 does not give every state a row")
        self.assertEqual(edges, variorum.LEGAL_TRANSITIONS, "§5.4 and LEGAL_TRANSITIONS disagree")

    def test_attestation_algorithms(self) -> None:
        """§6.2 names the algorithms ATT-5 treats as supported; anything else is a failure."""
        values = self.rows("spec/06-attestation.md", "## 6.2 Algorithms", "**ATT-5.**")
        self.assert_vocabulary(values, variorum.ALGORITHMS, "§6.2 attestation algorithms")

    def test_producer_kinds(self) -> None:
        """ID-11 names the three kinds; the list is inline, so this parses the rule."""
        text = (ROOT / "spec" / "01-identity.md").read_text(encoding="utf-8")
        match = re.search(r"\*\*ID-11\.\*\*(.+)", text)
        if match is None:
            self.fail("§1.3 no longer defines ID-11")
        values = re.findall(r"`([a-z]+)`", match.group(1))
        self.assertEqual(3, len(values), "ID-11 no longer lists three backticked kinds")
        self.assert_vocabulary(values, variorum.ACTOR_KINDS, "§1.3 producer kinds")

    def test_conformance_levels(self) -> None:
        """§7.3's four levels are CONFORMANCE_CLASSES, in the order the profile prints them."""
        values = self.rows("spec/07-conformance.md", "## 7.3 Implementation conformance", "Levels are not a ladder")
        self.assert_vocabulary(values, variorum.CONFORMANCE_CLASSES, "§7.3 implementation levels")
        self.assertEqual(values, list(variorum.CONFORMANCE_CLASS_ORDER), "§7.3's order is not the profile's order")

    def test_exemption_grounds(self) -> None:
        """CON-25's table defines the six grounds every exemption reason opens with.

        The grounds were four obligations in prose and six kinds in the file
        (ADR-0027): `construction` and `definition` had no word, so three
        entries could only have been classified by writing a false sentence.
        The table is a closed vocabulary like the nine above, and the first
        column is compared with the constant `load_exemptions` enforces.
        """
        body = section_of(
            (ROOT / "spec" / "07-conformance.md").read_text(encoding="utf-8"),
            "**CON-25.**",
            "**CON-26.**",
            "CON-25",
        )
        values = RULE_TABLE_ROW.findall(body)
        self.assert_vocabulary(values, variorum.EXEMPTION_GROUNDS, "CON-25 exemption grounds")


class BridgeSectionReferenceTests(unittest.TestCase):
    """A `§90.N` reference inside a bridge document names a section of that document.

    References to the foreign standard (`§6.6.1.16`, `§5.2.2`) are not checked:
    they are not this repository's to number, and the bridge names the document
    it cites. The internal ones are ours, and a wrong one is the defect class
    MEMORY records from the C2PA bridge — a citation precise enough to survive
    review until someone follows it.
    """

    def test_every_internal_reference_resolves(self) -> None:
        documents = sorted((ROOT / "spec" / "90-extensions").glob("*.md"))
        self.assertGreaterEqual(len(documents), 6, "the bridge documents moved")
        checked = 0
        for path in documents:
            with self.subTest(document=path.name):
                text = path.read_text(encoding="utf-8")
                headings = set(BRIDGE_HEADING.findall(text))
                references = set(BRIDGE_REFERENCE.findall(text))
                self.assertEqual(
                    sorted(references - headings),
                    [],
                    f"{path.name} cites a §90 section it does not define",
                )
                checked += len(references)
        self.assertGreater(checked, 0, "no bridge carries a §90 reference; the check matched nothing")


class VectorCountClaimTests(unittest.TestCase):
    """A count of a thing that keeps growing is a claim with a half-life.

    Six changelog entries and five ADRs described a vector group's size, and
    the sentences were written from memory: `spec/vectors/c2pa.json` was
    recorded as 19 vectors at a commit that added 17, and five documents said
    every vector of a bridge group was marked `"bridge"` when each group also
    carries an unclaimed control. None of it was checkable, so nothing failed.

    The rule this test enforces: a document may state how many vectors a
    decision *added* — a delta never goes stale — but a group's current size is
    written in exactly one place, the Layout table of `spec/vectors/README.md`,
    and that table is recomputed here from the files and reconciled against the
    suite total `README.md` states.
    """

    GROUPS = ROOT / "spec" / "vectors"
    TABLE_ROW = re.compile(r"^\| `([a-z0-9]+)\.json` \| ([^|]+) \| ([^|]+) \| (\d+) \|$", re.MULTILINE)
    README_TOTAL = re.compile(r"(\d+) accept/reject/graph/canonicalisation vectors in (\w+) groups")
    NUMBER_WORDS = {
        "eight": 8,
        "nine": 9,
        "ten": 10,
        "eleven": 11,
        "twelve": 12,
        "thirteen": 13,
        "fourteen": 14,
        "fifteen": 15,
        "sixteen": 16,
    }

    @classmethod
    def setUpClass(cls) -> None:
        cls.files = {}
        for path in sorted(cls.GROUPS.glob("*.json")):
            if path.name == "exemptions.json":
                continue
            cls.files[path.stem] = json.loads(path.read_text(encoding="utf-8"))
        rows = cls.TABLE_ROW.finditer((cls.GROUPS / "README.md").read_text(encoding="utf-8"))
        cls.table = {row.group(1): int(row.group(4)) for row in rows}

    def test_the_layout_table_lists_every_group_and_no_file_it_lacks(self) -> None:
        self.assertEqual(
            set(self.files),
            set(self.table),
            "a group file has no row in spec/vectors/README.md, or a row names a file that is not there",
        )

    def test_every_layout_row_states_the_files_size(self) -> None:
        for group, count in self.table.items():
            with self.subTest(group=group):
                self.assertEqual(
                    len(self.files[group]["vectors"]),
                    count,
                    f"spec/vectors/README.md says {count} vectors for {group}.json",
                )

    def test_the_table_adds_up_to_the_total_the_readme_states(self) -> None:
        match = self.README_TOTAL.search((ROOT / "README.md").read_text(encoding="utf-8"))
        if match is None:
            self.fail("README.md no longer states a vector total this test can read")
        total, groups = int(match.group(1)), self.NUMBER_WORDS[match.group(2).lower()]
        self.assertEqual(sum(self.table.values()), total, "the Layout table and README.md disagree")
        self.assertEqual(len(self.files), groups, "README.md states the wrong number of groups")

    def test_each_bridge_group_carries_one_unclaimed_control(self) -> None:
        """The sentence every document now writes: every bridge vector carries the key, and one does not."""
        for group, document in self.files.items():
            keys = {entry.get("bridge") for entry in document["vectors"]}
            if None not in keys or len(keys) != 2:
                continue
            with self.subTest(group=group):
                unclaimed = [entry for entry in document["vectors"] if "bridge" not in entry]
                self.assertEqual(1, len(unclaimed), f"{group}.json has more than one unclaimed vector")
                self.assertIn(
                    "claim",
                    unclaimed[0]["name"],
                    "the unclaimed vector should be the control that proves a record without the claim is unaffected",
                )
                self.assertTrue(unclaimed[0]["expect"].get("valid"), "the unclaimed control must be an accept")


def normative_units(text: str) -> list[tuple[int, str]]:
    """Every paragraph or list item that carries an RFC 2119 keyword, fenced code excluded."""
    return [(line, unit) for line, unit in prose_units(text) if NORMATIVE_KEYWORD.search(unit)]


def normative_offenders(units: list[tuple[int, str]]) -> list[tuple[int, str]]:
    """The units that are neither a rule, a citation, a quotation, nor §4's definition.

    Three allowances, and only three. A paragraph that opens with a rule
    identifier states a rule; a unit that names any rule this repository defines
    restates it; and a **blockquote** is a quotation of another document — the
    mark is how a bridge copies a foreign obligation word for word without this
    repository claiming its capitals. §4's own paragraph defines the keywords,
    which is the one place they name themselves.
    """
    offenders: list[tuple[int, str]] = []
    for line, unit in units:
        stripped = unit.lstrip()
        if stripped.startswith(QUOTATION_MARK):
            continue
        if RULE_PARAGRAPH.match(stripped):
            continue
        if RULE_REFERENCE.search(unit):
            continue
        if stripped.startswith(RFC2119_PARAGRAPH):
            continue
        offenders.append((line, unit))
    return offenders


class NormativeProseTests(unittest.TestCase):
    """Every normative sentence the specification ships is a rule, or cites one.

    `CON-24` counts rule *identifiers*; a MUST written in a paragraph that has
    none is invisible to the coverage contract — no vector can cite it and no
    exemption can retire it. Measured before
    [ADR-0029](../docs/adr/ADR-0029-a-normative-sentence-is-a-rule-or-cites-one.md):
    nine blocks in `spec/00`–`06` carried a keyword outside a rule paragraph,
    five of them an obligation no rule stated. Measured before
    [ADR-0030](../docs/adr/ADR-0030-a-bridge-reports-a-foreign-rule-or-cites-its-own.md),
    fifteen blocks in the six bridge documents did: six Status lines that used
    the word MUST as a noun, a bridge's own obligation restating a rule it did
    not name, and eight sentences that spoke C2PA's and SWHID's obligations in
    those standards' own capitals.

    The bridge documents are scanned as well, because a bridge states two kinds
    of sentence and only one of them is foreign: its own rules and their
    restatements are this repository's and carry identifiers, while a foreign
    obligation is *reported* in the reporting voice — or copied verbatim into a
    blockquote, which the scan reads as a quotation rather than as a claim.

    `spec/07-conformance.md` is scanned with `00`–`06`. It was outside the scan
    from ADR-0029 until this extension, and measured when the range grew it held
    29 normative sentences and no offender: the conformance contract has always
    been written in rule paragraphs and citations, which is exactly why nothing
    had noticed that no check read it.
    """

    def scan(self, paths: list[Path]) -> tuple[int, list[str]]:
        """Read each document once; return how many normative sentences it holds and the offenders."""
        seen = 0
        failures: list[str] = []
        for path in paths:
            units = normative_units(path.read_text(encoding="utf-8"))
            seen += len(units)
            failures += [f"{path.name}:{line}: {unit[:140]}" for line, unit in normative_offenders(units)]
        return seen, failures

    def test_every_normative_sentence_in_the_core_sections_is_a_rule_or_cites_one(self) -> None:
        paths = [next((ROOT / "spec").glob(f"{number:02d}-*.md")) for number in range(0, 8)]
        seen, failures = self.scan(paths)
        self.assertGreater(seen, 100, "the scan found too few normative sentences to be checking anything")
        self.assertEqual(
            [],
            failures,
            "a normative sentence outside a rule paragraph is invisible to CON-24 (ADR-0029); "
            "make it a rule or cite the rule it restates",
        )

    def test_every_normative_sentence_in_a_bridge_is_a_rule_or_cites_one(self) -> None:
        seen, failures = self.scan(sorted((ROOT / "spec" / "90-extensions").glob("*.md")))
        self.assertGreater(seen, 40, "the scan found too few bridge sentences to be checking anything")
        self.assertEqual(
            [],
            failures,
            "a bridge's own obligation needs a rule identifier, and a foreign one is reported "
            "in the reporting voice or quoted in a blockquote (ADR-0030)",
        )

    def test_the_scan_reads_a_rule_a_citation_a_quotation_and_a_bare_keyword(self) -> None:
        """The scan is the argument, so prove each allowance and that the defect is caught."""
        text = "\n".join(
            [
                "**CORE-9.** A record MUST be a JSON object.",
                "",
                "A restatement that says MUST and names the rule it restates (`CORE-3`).",
                "",
                "A sentence that says MUST and cites nothing.",
                "",
                "> C2PA §9.3: soft bindings MUST NOT be used as hard bindings.",
                "",
                "```",
                "A fenced example MAY say anything.",
                "```",
            ]
        )
        units = normative_units(text)
        self.assertEqual(4, len(units), "the fenced block is an example, not a normative sentence")
        offenders = normative_offenders(units)
        self.assertEqual(1, len(offenders), offenders)
        self.assertEqual(5, offenders[0][0], "the bare obligation is the only offender, on line 5")


#: A numbered section heading, at any level the specification uses.
SECTION_HEADING = re.compile(r"^(#{1,6})\s+(\d+(?:\.\d+)*)\.?\s+(.*)$")
#: A section reference in prose, whether local or foreign.
SECTION_REFERENCE = re.compile(r"§\s?(\d+(?:\.\d+)*)")
#: A document named immediately before the section it is cited from.
FOREIGN_DOCUMENT = re.compile(
    r"(?:RFC \d+|Debian Policy|semver\.org|calver\.org|PEP \d+|C2PA|SPDX|SWHID|"
    r"CycloneDX|PROV-[A-Z]+|W3C|ECMA-\d+|ISO/[\w-]+|IETF)\s+$"
)
#: The record-structure table and its rows: one per member of a record.
MEMBER_TABLE_HEADER = "| Member | Required | Conformance class | Section |"
MEMBER_ROW = re.compile(r"^\|\s*`([^`]+)`\s*\|\s*(yes|no)\s*\|\s*([^|]+?)\s*\|\s*(.+?)\s*\|$")
MEMBER_TARGET = re.compile(r"^(?:\[([^\]]+)\]\(([^)]+)\)\s*)?§(\d+(?:\.\d+)*)$")


def member_table_rows(text: str) -> list[tuple[str, str, str, str]]:
    """The rows of §5's record-structure table: member, required, class, target.

    Raises ``AssertionError`` when the table or its header is gone, so a test
    that reads it fails naming the document rather than measuring nothing.
    """
    lines = text.splitlines()
    if MEMBER_TABLE_HEADER not in lines:
        raise AssertionError("spec/00-overview.md no longer holds the record-structure table")
    rows: list[tuple[str, str, str, str]] = []
    for line in lines[lines.index(MEMBER_TABLE_HEADER) + 2:]:
        match = MEMBER_ROW.match(line)
        if match:
            rows.append((match.group(1), match.group(2), match.group(3).strip(), match.group(4)))
        elif rows:
            break
    return rows


def section_headings(text: str) -> dict[str, int]:
    """The line index of every numbered heading in a document, by its number."""
    headings: dict[str, int] = {}
    for index, line in enumerate(text.splitlines()):
        match = SECTION_HEADING.match(line)
        if match:
            headings[match.group(2)] = index
    return headings


def section_body(text: str, number: str) -> str:
    """A heading and the lines under it, up to the next heading of any level."""
    lines = text.splitlines()
    headings = section_headings(text)
    if number not in headings:
        raise AssertionError(f"§{number} is not a heading of this document")
    start = headings[number]
    body = [lines[start]]
    for line in lines[start + 1:]:
        if SECTION_HEADING.match(line):
            break
        body.append(line)
    return "\n".join(body)


def section_reference_offenders(text: str, headings: Collection[str]) -> list[tuple[int, str]]:
    """§ references that are neither local, nor inside a link, nor named by their document.

    A reference is read from the line it appears on, with inline code removed and
    fenced blocks skipped. A local number is one the file defines; a linked one
    sits inside `[…]` whose target asserts the document, or follows `](document.md)`
    as a table cell does; a named one is preceded by the document it belongs to
    (`RFC 3339 §5.6`, `Debian Policy §5.6.12`). Nothing else can say which
    document a bare `§5.6` belongs to, and this repository defines a §5.6 of its
    own.
    """
    offenders: list[tuple[int, str]] = []
    fence = False
    for number, raw in enumerate(text.splitlines(), 1):
        if raw.strip().startswith("```"):
            fence = not fence
            continue
        if fence:
            continue
        line = INLINE_CODE.sub("", raw)
        for match in SECTION_REFERENCE.finditer(line):
            reference = match.group(1)
            if reference in headings:
                continue
            before = line[: match.start()]
            if re.search(r"\[[^\]]*$", before):
                continue
            if re.search(r"\]\([^)]+\)\s+$", before):
                continue
            if FOREIGN_DOCUMENT.search(before):
                continue
            offenders.append((number, reference))
    return offenders


class SectionReferenceTests(unittest.TestCase):
    """A `§` reference in the core specification names the document it belongs to.

    Measured before
    [ADR-0039](../docs/adr/ADR-0039-a-pointer-in-the-specification-lands-on-what-it-names.md):
    six references in `spec/00`–`07` were bare, and five of them were also
    sections of this repository — the Timestamp definition's `§5.6`, `§4.3` and
    the CORE-17 rationale's `§2.3` mean sections of RFC 3339 and RFC 7493, while
    a reader who follows them finds 05-state's "What state is not", 04-recipe's
    "Generative" and 02-scheme's "Ordering is not Variorum's business". The sixth,
    `§5.7`, names nothing here at all. The three allowances are local, linked and
    named; a bare number is the shape that has no single reading.

    The bridge documents are not scanned: they cite a foreign standard's section
    under a document named once per paragraph (`C2PA §9.3`, then `§9.3`), and
    their own `§90.N` references are `BridgeSectionReferenceTests`' subject.
    """

    def test_every_reference_is_local_linked_or_names_its_document(self) -> None:
        seen = 0
        failures: list[str] = []
        for path in sorted((ROOT / "spec").glob("0*.md")):
            with self.subTest(document=path.name):
                text = path.read_text(encoding="utf-8")
                seen += len(SECTION_REFERENCE.findall(text))
                offenders = section_reference_offenders(text, set(section_headings(text)))
                failures += [
                    f"{path.name}:{line}: §{number} is not a section of this document and no document precedes it"
                    for line, number in offenders
                ]
        self.assertGreater(seen, 20, "the scan found too few section references to be checking anything")
        self.assertEqual([], failures, "a bare section reference has no single reading:\n" + "\n".join(failures))

    def test_the_scan_reads_a_local_a_linked_a_named_and_a_bare_reference(self) -> None:
        """The scan is the argument, so prove every allowance and that the defect is caught."""
        text = "\n".join(
            [
                "## 4.1 A section",
                "",
                "See §4.1 for the local case.",
                "",
                "See [§4 of the overview](00-overview.md) for the linked section.",
                "",
                "See [02-scheme](02-scheme.md) §2.1 for the linked document.",
                "",
                "See RFC 3339 §5.6 for the named case.",
                "",
                "See §5.7 for the bare case.",
            ]
        )
        self.assertEqual(5, len(SECTION_REFERENCE.findall(text)))
        offenders = section_reference_offenders(text, set(section_headings(text)))
        self.assertEqual(1, len(offenders), offenders)
        self.assertEqual(11, offenders[0][0], "the bare reference is the only offender, on line 11")


class RecordStructureTableTests(unittest.TestCase):
    """The table that lists a record's members is a pointer, not prose.

    Measured before
    [ADR-0039](../docs/adr/ADR-0039-a-pointer-in-the-specification-lands-on-what-it-names.md):
    two rows named `§6`, the section that defines the conformance classes and
    neither `variorum` nor `created`; eight named a document with no section, so
    a reader had to search the whole document for the member; and nothing
    compared the table with the schema, so a member could be added to one and not
    to the other. The table now names a document and a section for every row,
    and this class holds the two properties that make the cell a pointer: the
    section names its member, and the table is the schema's member list —
    required column included.
    """

    def setUp(self) -> None:
        self.overview = (ROOT / "spec" / "00-overview.md").read_text(encoding="utf-8")
        self.schema = json.loads((ROOT / "schema" / "variorum.schema.json").read_text(encoding="utf-8"))

    def rows(self) -> list[tuple[str, str, str, str]]:
        try:
            return member_table_rows(self.overview)
        except AssertionError as error:
            self.fail(str(error))

    def test_the_table_lists_exactly_the_members_the_schema_declares(self) -> None:
        rows = self.rows()
        self.assertEqual(11, len(rows), "the table's row count is part of what makes it the member list")
        self.assertEqual(sorted(self.schema["properties"]), sorted(row[0] for row in rows))

    def test_the_required_column_is_the_schema_required_list(self) -> None:
        rows = self.rows()
        self.assertEqual(
            sorted(self.schema["required"]),
            sorted(row[0] for row in rows if row[1] == "yes"),
        )

    def test_every_row_names_a_section_that_mentions_its_member(self) -> None:
        failures: list[str] = []
        for member, _required, _conformance, target in self.rows():
            match = MEMBER_TARGET.match(target)
            if match is None:
                failures.append(f"{member}: {target!r} is neither '§N' nor '[document](document.md) §N'")
                continue
            document = match.group(2) or "00-overview.md"
            number = match.group(3)
            path = ROOT / "spec" / document
            if not path.is_file():
                failures.append(f"{member}: {document} is not a document under spec/")
                continue
            try:
                body = section_body(path.read_text(encoding="utf-8"), number)
            except AssertionError as error:
                failures.append(f"{member}: {document}: {error}")
                continue
            if f"`{member}`" not in body:
                failures.append(f"{member}: {document} §{number} never names the member")
        self.assertEqual([], failures, "a row points at a section that does not define its member:\n" + "\n".join(failures))


#: The line `variorum show` prints for every member of §5, and a minimal value
#: the reader can render. `extensions` is absent by design: `CORE-16` tells a
#: consumer to ignore a claim it does not recognise, so the summary does not
#: interpret it (ADR-0043). Every other member must move the summary — the
#: defect ADR-0043 and ADR-0045 each found was a member no code path read.
SHOW_MEMBER_RENDERS: dict[str, tuple[object, str]] = {
    "variorum": ("0.1", "format"),
    "id": ("urn:variorum:sha256:" + "a" * 64, "id"),
    "artifact": ({"name": "artifact.bin", "size": 10, "digest": "sha256:" + "a" * 64}, "artifact"),
    "scheme": ({"name": "semver", "version": "1.4.2"}, "scheme"),
    "created": ("2026-11-22T12:00:00-06:00", "created"),
    "producer": ({"name": "cazucito", "kind": "human"}, "producer"),
    "lineage": ({"parents": [{"relation": "revision", "id": "urn:variorum:sha256:" + "b" * 64}]}, "from"),
    "recipe": ({"kind": "build", "source": {"digest": "sha256:" + "b" * 64}, "tool": {"name": "openscad"}}, "recipe"),
    "state": ({"current": "candidate"}, "state"),
    "attestation": ({"algorithm": "ed25519", "signature": "abc"}, "signed"),
}


class ShowRendersTheMemberTableTests(unittest.TestCase):
    """A summary owes a line to every member the record-structure table names.

    ADR-0032 gave `show` a sentence for a member it cannot read, and both the
    sweep behind it and the one behind ADR-0043 mutated members the reader
    already looked at: a member no code path reads cannot crash and cannot be
    seen by a mutation. `attestation` (ADR-0043) and `producer` (ADR-0045) were
    each invisible that way, one at a time. This class makes §5's table the
    list of what the summary owes: every member but `extensions` must move the
    output when present, and a row added without a rendering fails here rather
    than shipping as silence.
    """

    def setUp(self) -> None:
        self.overview = (ROOT / "spec" / "00-overview.md").read_text(encoding="utf-8")

    def base_record(self) -> dict:
        return {
            "variorum": "0.1",
            "id": "urn:variorum:sha256:" + "a" * 64,
            "artifact": {"digest": "sha256:" + "a" * 64, "size": 10},
            "scheme": {"name": "semver", "version": "1.4.2"},
            "created": "2026-11-22T12:00:00-06:00",
        }

    def summary(self, record: dict) -> list[str]:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "record.variorum.json"
            path.write_text(json.dumps(record), encoding="utf-8")
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                variorum.command_show(argparse.Namespace(record=str(path)))
        return output.getvalue().splitlines()

    def test_the_table_and_this_test_name_the_same_members(self) -> None:
        members = {row[0] for row in member_table_rows(self.overview)}
        self.assertEqual(members - {"extensions"}, set(SHOW_MEMBER_RENDERS))

    def test_show_is_not_silent_about_a_member_the_table_names(self) -> None:
        base = self.base_record()
        for member, (value, label) in SHOW_MEMBER_RENDERS.items():
            with self.subTest(member=member):
                without = dict(base)
                without.pop(member, None)
                with_member = dict(base, **{member: value})
                self.assertNotEqual(
                    self.summary(without),
                    self.summary(with_member),
                    f"{member}: the summary does not change when the member is present",
                )
                lines = self.summary(with_member)
                self.assertTrue(
                    any(line.startswith(label) for line in lines),
                    f"{member}: no line starts with {label!r}: {lines}",
                )


if __name__ == "__main__":
    unittest.main()
