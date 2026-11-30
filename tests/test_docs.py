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

import json
import re
import sys
import unittest
from pathlib import Path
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


class StateVocabularyTests(unittest.TestCase):
    """The seven states are defined once, in prose, and rendered twice in code.

    `tests/test_schema.py` compares the schema with the tool. Nothing compared
    either with `spec/05-state.md`, where the table *defines* the vocabulary —
    so the spec could gain or lose a value and both machine renderings would
    keep agreeing with each other. This closes the third side of the triangle.
    """

    TABLE_ROW = re.compile(r"^\| `([a-z]+)` \|", re.MULTILINE)

    def test_the_state_table_matches_the_reference_tool(self) -> None:
        text = (ROOT / "spec" / "05-state.md").read_text(encoding="utf-8")
        section = text.split("## 5.2 States", 1)[1].split("## 5.3", 1)[0]
        table = self.TABLE_ROW.findall(section)
        self.assertEqual(len(table), len(set(table)), "a state appears twice in §5.2")
        self.assertEqual(
            sorted(variorum.STATES),
            sorted(table),
            "spec/05-state.md §5.2 and tools/variorum.py define different state vocabularies",
        )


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


if __name__ == "__main__":
    unittest.main()
