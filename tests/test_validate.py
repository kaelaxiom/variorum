#!/usr/bin/env python3
"""Tests for the Variorum reference validator.

Run with:

    python3 -m unittest discover -s tests -v

No third-party dependencies: this suite must run on a bare Python install,
for the same reason the reference tool has none.

Two kinds of test live here: conformance (a MUST was violated and the record
must be rejected) and severity (a SHOULD was violated and the record must
remain valid, ADR-0005).
"""

from __future__ import annotations

import argparse
import contextlib
import copy
import hashlib
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import variorum  # noqa: E402

BASE_RECORD = {
    "variorum": "0.1",
    "id": "urn:variorum:sha256:" + "a" * 64,
    "artifact": {"digest": "sha256:" + "a" * 64, "size": 10, "mediaType": "video/mp4"},
    "scheme": {"name": "semver", "version": "1.4.2"},
    "created": "2026-11-22T12:00:00-06:00",
}


def record_with(**overrides) -> dict:
    """Return a deep copy of the base record with top-level members replaced."""
    record = copy.deepcopy(BASE_RECORD)
    record.update(overrides)
    return record


class ValidationTests(unittest.TestCase):
    def assert_rejected(self, record: dict, expected_rule: str) -> None:
        report = variorum.validate_record(record)
        self.assertFalse(report.ok, "the record should have been rejected")
        rules = {issue.rule for issue in report.errors}
        self.assertIn(expected_rule, rules, f"expected an error {expected_rule}, got {sorted(rules)}: {report.errors}")

    def assert_accepted(self, record: dict) -> None:
        report = variorum.validate_record(record)
        self.assertTrue(report.ok, f"the record should have been accepted: {report.errors}")

    def assert_warning(self, record: dict, expected_rule: str) -> None:
        report = variorum.validate_record(record)
        self.assertTrue(report.ok, f"a warning must not invalidate the record: {report.errors}")
        rules = {issue.rule for issue in report.warnings}
        self.assertIn(expected_rule, rules, f"expected a warning {expected_rule}, got {sorted(rules)}")

    # Core -------------------------------------------------------------- #

    def test_minimal_record_is_valid(self) -> None:
        self.assert_accepted(record_with())

    def test_unknown_members_are_ignored(self) -> None:
        self.assert_accepted(record_with(**{"com.example:future": {"anything": True}}))

    def test_record_version_format(self) -> None:
        self.assert_rejected(record_with(variorum="one"), "CORE-2")

    def test_created_requires_offset(self) -> None:
        self.assert_rejected(record_with(created="2026-11-22T12:00:00"), "CORE-5")

    def test_generated_at_requires_offset(self) -> None:
        self.assert_rejected(
            record_with(recipe={
                "kind": "generative",
                "tool": {"name": "x", "model": "y", "snapshot": "s"},
                "prompt": "p",
                "generatedAt": "2026-11-22T12:00:00",
            }),
            "CORE-6",
        )

    def test_extensions_must_be_object(self) -> None:
        self.assert_rejected(record_with(extensions=["a"]), "CORE-9")

    def test_unnamespaced_extension_is_only_a_warning(self) -> None:
        self.assert_warning(record_with(extensions={"note": "un-namespaced"}), "CORE-10")

    # Identity ----------------------------------------------------------- #

    def test_id_must_match_digest(self) -> None:
        self.assert_rejected(record_with(id="urn:variorum:sha256:" + "b" * 64), "ID-8")

    def test_digest_must_be_sha256(self) -> None:
        self.assert_rejected(
            record_with(artifact={"digest": "md5:abc", "size": 1, "mediaType": "text/plain"}),
            "ID-2",
        )

    def test_media_type_syntax(self) -> None:
        self.assert_rejected(
            record_with(artifact={"digest": "sha256:" + "a" * 64, "mediaType": "video"}),
            "ID-5",
        )

    def test_software_producer_needs_name(self) -> None:
        self.assert_rejected(record_with(producer={"kind": "software"}), "ID-10")

    def test_software_producer_without_details_is_only_a_warning(self) -> None:
        self.assert_warning(record_with(producer={"name": "hermes-agent", "kind": "software"}), "ID-12")

    # Scheme ------------------------------------------------------------- #

    def test_scheme_none_is_valid(self) -> None:
        self.assert_accepted(record_with(scheme={"name": "none"}))

    def test_scheme_none_must_not_carry_version(self) -> None:
        self.assert_rejected(record_with(scheme={"name": "none", "version": "1.0"}), "SCH-3")

    def test_version_required_unless_none(self) -> None:
        self.assert_rejected(record_with(scheme={"name": "semver"}), "SCH-3")

    def test_scheme_name_must_be_lowercase(self) -> None:
        self.assert_rejected(record_with(scheme={"name": "DV", "version": "dv-001"}), "SCH-2")

    def test_project_scheme_name_is_valid_with_a_warning(self) -> None:
        """SCH-2 allows any lowercase name; SCH-10 merely recommends the x- prefix."""
        self.assert_warning(record_with(scheme={"name": "du-vortoj", "version": "dv-001"}), "SCH-10")

    def test_authority_must_be_an_absolute_uri(self) -> None:
        self.assert_rejected(record_with(scheme={"name": "semver", "version": "1.4.2", "authority": "semver.org"}), "SCH-4")

    # Lineage ------------------------------------------------------------ #

    def test_self_parent_is_rejected(self) -> None:
        self.assert_rejected(
            record_with(lineage={"parents": [{"id": BASE_RECORD["id"], "relation": "revision"}]}),
            "LIN-5",
        )

    def test_empty_parents_is_rejected(self) -> None:
        self.assert_rejected(record_with(lineage={"parents": []}), "LIN-2")

    def test_unknown_relation_is_rejected(self) -> None:
        self.assert_rejected(
            record_with(lineage={"parents": [{"id": "urn:variorum:sha256:" + "c" * 64, "relation": "upgrade"}]}),
            "LIN-4",
        )

    # Recipe ------------------------------------------------------------- #

    def test_generative_requires_prompt(self) -> None:
        self.assert_rejected(
            record_with(recipe={"kind": "generative", "tool": {"name": "x", "model": "y", "snapshot": "s"}}),
            "REC-6",
        )

    def test_generative_requires_snapshot_or_generated_at(self) -> None:
        self.assert_rejected(
            record_with(recipe={"kind": "generative", "tool": {"name": "x", "model": "y"}, "prompt": "p"}),
            "REC-8",
        )

    def test_build_requires_source(self) -> None:
        self.assert_rejected(record_with(recipe={"kind": "build", "tool": {"name": "make"}}), "REC-4")

    def test_build_requires_toolchain(self) -> None:
        self.assert_rejected(record_with(recipe={"kind": "build", "source": {"ref": "https://example.org/x"}}), "REC-3")

    def test_build_tool_version_is_only_a_warning(self) -> None:
        self.assert_warning(
            record_with(recipe={
                "kind": "build",
                "source": {"ref": "https://example.org/x"},
                "tool": [{"name": "make"}],
            }),
            "REC-5",
        )

    def test_input_ref_must_be_identifiable(self) -> None:
        self.assert_rejected(
            record_with(recipe={"kind": "manual", "inputs": [{"ref": "R4-C1", "role": "start_image"}]}),
            "REC-15",
        )

    def test_hybrid_stage_must_satisfy_its_kind(self) -> None:
        self.assert_rejected(
            record_with(recipe={
                "kind": "hybrid",
                "stages": [{"kind": "generative", "tool": {"name": "x", "model": "y", "snapshot": "s"}}],
            }),
            "REC-6",
        )

    def test_unknown_determinism_is_only_a_warning(self) -> None:
        for grade in ("maybe", "approximate", 42):
            with self.subTest(grade=grade):
                self.assert_warning(record_with(recipe={"kind": "manual", "determinism": grade}), "REC-12")

    def test_every_determinism_grade_is_accepted(self) -> None:
        """REC-12's vocabulary is a SHOULD: no recognised grade may warn."""
        for grade in variorum.DETERMINISM_GRADES:
            with self.subTest(grade=grade):
                recipe: dict[str, object] = {"kind": "manual", "determinism": grade}
                if grade == "content":
                    recipe["parameters"] = {"normalization": "line endings normalized to LF"}
                report = variorum.validate_record(record_with(recipe=recipe))
                self.assertTrue(report.ok, report.errors)
                self.assertEqual([], [issue for issue in report.warnings if issue.rule == "REC-12"])

    def test_a_content_claim_needs_its_normalization(self) -> None:
        """REC-22: 'the same content' is not self-defining, so its absence warns."""
        self.assert_warning(record_with(recipe={"kind": "manual", "determinism": "content"}), "REC-22")

    def test_a_content_claim_with_a_normalization_is_quiet(self) -> None:
        report = variorum.validate_record(record_with(recipe={
            "kind": "manual",
            "determinism": "content",
            "parameters": {"normalization": "binary STL: triangle multiset, facet order ignored"},
        }))
        self.assertTrue(report.ok, report.errors)
        determinism_warnings = [issue for issue in report.warnings if issue.rule in {"REC-12", "REC-22"}]
        self.assertEqual([], determinism_warnings)

    def test_prompt_field_names_the_provider_field(self) -> None:
        """REC-23/REC-24: a multi-field generator names which field `prompt` holds."""
        report = variorum.validate_record(record_with(recipe={
            "kind": "generative",
            "tool": {"name": "suno", "model": "chirp-fenix-t4"},
            "prompt": "Avela eka en mi.",
            "promptField": "lyrics",
            "parameters": {"styles": "Intimate ambient cinematic pop", "title": "Liora"},
            "generatedAt": "2026-08-05T17:21:12Z",
        }))
        self.assertTrue(report.ok, report.errors)
        self.assertEqual([], [issue for issue in report.warnings if issue.rule in {"REC-23", "REC-24"}])

    def test_prompt_field_must_be_a_non_empty_string(self) -> None:
        for value in (6, "", "   ", None):
            with self.subTest(value=value):
                recipe: dict[str, object] = {
                    "kind": "generative",
                    "tool": {"name": "suno", "model": "chirp-fenix-t4"},
                    "prompt": "Avela eka en mi.",
                    "generatedAt": "2026-08-05T17:21:12Z",
                    "promptField": value,
                }
                self.assert_rejected(record_with(recipe=recipe), "REC-24")

    def test_prompt_field_without_prompt_is_rejected(self) -> None:
        self.assert_rejected(
            record_with(recipe={"kind": "manual", "steps": ["Retouched by hand."], "promptField": "lyrics"}),
            "REC-24",
        )

    def test_an_unnamed_prompt_is_not_a_warning(self) -> None:
        """REC-23 is a SHOULD, but a validator cannot see the generator's interface, so silence is legal."""
        report = variorum.validate_record(record_with(recipe={
            "kind": "generative",
            "tool": {"name": "suno", "model": "chirp-fenix-t4"},
            "prompt": "Avela eka en mi.",
            "parameters": {"styles": "Intimate ambient cinematic pop", "title": "Liora"},
            "generatedAt": "2026-08-05T17:21:12Z",
        }))
        self.assertTrue(report.ok, report.errors)
        self.assertEqual([], [issue for issue in report.warnings if issue.rule == "REC-23"])

    # State -------------------------------------------------------------- #

    def test_first_transition_must_start_at_a_premise(self) -> None:
        """STA-9: a history that begins after a decision has lost its beginning."""
        self.assert_rejected(
            record_with(state={"current": "published", "transitions": [
                {"from": "approved", "to": "published", "actor": {"name": "a"}, "at": "2026-11-22T12:00:00-06:00"}
            ]}),
            "STA-9",
        )

    def test_either_premise_may_be_held_with_no_transitions(self) -> None:
        """STA-7: draft says 'may still change', candidate says 'complete, nothing decided' (ADR-0017)."""
        for premise in ("draft", "candidate"):
            with self.subTest(premise=premise):
                report = variorum.validate_record(record_with(state={"current": premise, "transitions": []}))
                self.assertTrue(report.ok, report.errors)

    def test_empty_transitions_cannot_claim_a_decision(self) -> None:
        self.assert_rejected(record_with(state={"current": "approved", "transitions": []}), "STA-7")

    def test_a_candidate_can_be_rejected_without_a_draft_step(self) -> None:
        report = variorum.validate_record(record_with(state={"current": "rejected", "transitions": [
            {"from": "candidate", "to": "rejected", "actor": {"name": "cazucito"}, "at": "2026-11-22T12:00:00-06:00"}
        ]}))
        self.assertTrue(report.ok, report.errors)

    def test_a_candidate_can_be_archived_without_a_judgement(self) -> None:
        report = variorum.validate_record(record_with(state={"current": "archived", "transitions": [
            {"from": "candidate", "to": "archived", "actor": {"name": "cazucito"}, "at": "2026-11-22T12:00:00-06:00"}
        ]}))
        self.assertTrue(report.ok, report.errors)

    def test_illegal_contiguous_transition(self) -> None:
        self.assert_rejected(
            record_with(state={"current": "approved", "transitions": [
                {"from": "draft", "to": "approved", "actor": {"name": "a"}, "at": "2026-11-22T12:00:00-06:00"}
            ]}),
            "STA-10",
        )

    def test_current_must_equal_last_transition(self) -> None:
        self.assert_rejected(
            record_with(state={"current": "published", "transitions": [
                {"from": "draft", "to": "candidate", "actor": {"name": "a"}, "at": "2026-11-22T12:00:00-06:00"}
            ]}),
            "STA-7",
        )

    def test_transition_actor_must_be_an_object(self) -> None:
        self.assert_rejected(
            record_with(state={"current": "candidate", "transitions": [
                {"from": "draft", "to": "candidate", "actor": "cazucito", "at": "2026-11-22T12:00:00-06:00"}
            ]}),
            "STA-6",
        )

    def test_superseded_requires_successor(self) -> None:
        self.assert_rejected(
            record_with(state={"current": "superseded", "transitions": [
                {"from": "draft", "to": "candidate", "actor": {"name": "a"}, "at": "2026-11-22T12:00:00-06:00"},
                {"from": "candidate", "to": "approved", "actor": {"name": "a"}, "at": "2026-11-22T12:00:00-06:00"},
                {"from": "approved", "to": "superseded", "actor": {"name": "a"}, "at": "2026-11-22T12:00:00-06:00"},
            ]}),
            "STA-12",
        )

    def test_successor_must_be_an_identifier(self) -> None:
        self.assert_rejected(
            record_with(state={"current": "superseded", "transitions": [
                {"from": "draft", "to": "candidate", "actor": {"name": "a"}, "at": "2026-11-22T12:00:00-06:00"},
                {"from": "candidate", "to": "approved", "actor": {"name": "a"}, "at": "2026-11-22T12:00:00-06:00"},
                {"from": "approved", "to": "superseded", "actor": {"name": "a"}, "at": "2026-11-22T12:00:00-06:00"},
            ], "supersededBy": "final_v2.mp4"}),
            "STA-12",
        )

    def test_rejected_is_terminal(self) -> None:
        self.assert_rejected(
            record_with(state={"current": "approved", "transitions": [
                {"from": "draft", "to": "candidate", "actor": {"name": "a"}, "at": "2026-11-22T12:00:00-06:00"},
                {"from": "candidate", "to": "rejected", "actor": {"name": "a"}, "at": "2026-11-22T12:00:00-06:00"},
                {"from": "rejected", "to": "approved", "actor": {"name": "a"}, "at": "2026-11-22T12:00:00-06:00"},
            ]}),
            "STA-10",
        )

    def test_a_transition_must_name_two_states(self) -> None:
        """STA-10 applies to a value that is not a state: §5.4 cannot list it."""
        for member, value in (("from", "started"), ("to", "shipped"), ("to", None)):
            with self.subTest(member=member, value=value):
                transition = {
                    "from": "draft",
                    "to": "candidate",
                    "actor": {"name": "a"},
                    "at": "2026-11-22T12:00:00-06:00",
                }
                transition[member] = value
                self.assert_rejected(
                    record_with(state={"current": "candidate", "transitions": [transition]}),
                    "STA-10",
                )

    def test_the_successor_is_shaped_only_by_supersession(self) -> None:
        """STA-12 constrains supersededBy only when current is superseded."""
        self.assert_accepted(
            record_with(state={"current": "draft", "transitions": [], "supersededBy": "not-an-id"})
        )

    # Recipe shapes the sweep found unenforced (ADR-0025) ----------------- #

    def test_source_ref_must_be_a_repository_uri(self) -> None:
        """REC-4 says what ref is, not merely that the key exists."""
        for ref in ("./checkout", "", "not a uri", 7, None, [], {}):
            with self.subTest(ref=ref):
                self.assert_rejected(
                    record_with(recipe={"kind": "build", "source": {"ref": ref}, "tool": {"name": "make"}}),
                    "REC-4",
                )
        self.assert_accepted(
            record_with(recipe={
                "kind": "build",
                "source": {"ref": "https://github.com/cazucito/variorum"},
                "tool": {"name": "make"},
            })
        )

    def test_source_digest_must_be_an_id_or_a_digest(self) -> None:
        """REC-4 bounds the digest to a Variorum id or a sha256: digest."""
        for digest in ("a" * 64, "sha256:" + "A" * 64, "", 7, None):
            with self.subTest(digest=digest):
                self.assert_rejected(
                    record_with(recipe={"kind": "build", "source": {"digest": digest}, "tool": {"name": "make"}}),
                    "REC-4",
                )
        for digest in ("sha256:" + "a" * 64, "urn:variorum:sha256:" + "a" * 64):
            with self.subTest(digest=digest):
                self.assert_accepted(
                    record_with(recipe={"kind": "build", "source": {"digest": digest}, "tool": {"name": "make"}})
                )

    def test_source_commit_has_no_shape(self) -> None:
        """REC-4 names commit and states nothing about its value."""
        self.assert_accepted(
            record_with(recipe={
                "kind": "build",
                "source": {"ref": "https://github.com/cazucito/variorum", "commit": 1234567},
                "tool": {"name": "make"},
            })
        )

    def test_prompt_outside_generation_is_still_one_field(self) -> None:
        """REC-9 forbids a concatenation wherever prompt appears."""
        self.assert_rejected(
            record_with(recipe={"kind": "manual", "steps": ["a"], "prompt": ["one", "two"]}),
            "REC-9",
        )
        self.assert_accepted(record_with(recipe={"kind": "manual", "steps": ["a"], "prompt": "one field"}))

    def test_input_role_must_be_a_non_empty_string(self) -> None:
        for role in ("", 7, None, True, []):
            with self.subTest(role=role):
                self.assert_rejected(
                    record_with(recipe={
                        "kind": "build",
                        "source": {"ref": "https://github.com/cazucito/variorum"},
                        "tool": {"name": "make"},
                        "inputs": [{"ref": "https://example.com/in.png", "role": role}],
                    }),
                    "REC-14",
                )

    def test_generative_tool_name_and_model_must_be_text(self) -> None:
        """REC-7 asks for an object with name and model; a number names nothing."""
        for tool in (
            {"name": 7, "model": "m"},
            {"name": "n", "model": 7},
            {"name": "", "model": "m"},
            {"name": "n", "model": ""},
            {"name": "n"},
            {"model": "m"},
        ):
            with self.subTest(tool=tool):
                self.assert_rejected(
                    record_with(recipe={
                        "kind": "generative",
                        "tool": tool,
                        "prompt": "p",
                        "generatedAt": "2026-11-22T12:00:00-06:00",
                    }),
                    "REC-7",
                )
        self.assert_accepted(record_with(recipe={
            "kind": "generative",
            "tool": {"name": "n", "model": "m"},
            "prompt": "p",
            "generatedAt": "2026-11-22T12:00:00-06:00",
        }))

    def test_tool_version_is_only_a_recommendation(self) -> None:
        """REC-5 is a SHOULD and states no type: a numeric version is not a rejection."""
        self.assert_accepted(
            record_with(recipe={
                "kind": "build",
                "source": {"ref": "https://github.com/cazucito/variorum"},
                "tool": {"name": "make", "version": 4.4},
            })
        )

    def test_a_scheme_version_written_as_null_is_present(self) -> None:
        """SCH-3 asks for the member; §4 makes the key the presence test."""
        self.assert_accepted(record_with(scheme={"name": "x-demo", "version": None}))
        self.assert_rejected(record_with(scheme={"name": "x-demo"}), "SCH-3")

    def test_software_identification_is_only_a_recommendation(self) -> None:
        self.assert_warning(
            record_with(producer={"name": "hermes-agent", "kind": "software", "software": "hermes 0.21.7"}),
            "ID-12",
        )

    # Attestation -------------------------------------------------------- #

    def test_unknown_algorithm_is_rejected(self) -> None:
        self.assert_rejected(
            record_with(attestation={"algorithm": "md5-hmac", "signature": "abc"}),
            "ATT-5",
        )

    def test_padded_signature_is_rejected(self) -> None:
        self.assert_rejected(
            record_with(attestation={"algorithm": "ed25519", "signature": "abc=="}),
            "ATT-3",
        )

    def test_missing_signature_is_rejected(self) -> None:
        self.assert_rejected(record_with(attestation={"algorithm": "ed25519"}), "ATT-2")

    def test_keyid_must_be_a_string(self) -> None:
        self.assert_rejected(
            record_with(attestation={"algorithm": "ed25519", "signature": "abc", "keyid": 7}),
            "ATT-4",
        )

    def test_an_explicit_null_claim_is_a_claim(self) -> None:
        # ATT-1 constrains the member when present; only a missing key is
        # silence. `.get()` read the two as the same value (MEMORY, 2026-11-27).
        self.assert_rejected(record_with(attestation=None), "ATT-1")
        self.assert_accepted(record_with())

    def test_a_bare_string_is_not_an_attestation(self) -> None:
        self.assert_rejected(record_with(attestation="signed by cazucito"), "ATT-1")

    # Conformance declaration -------------------------------------------- #

    def test_declaration_must_be_an_array_of_known_classes(self) -> None:
        self.assert_rejected(
            record_with(extensions={"variorum:conformance": ["core", "provenance"]}),
            "CON-5",
        )

    def test_declared_class_must_be_backed_by_its_member(self) -> None:
        self.assert_rejected(record_with(extensions={"variorum:conformance": ["core", "lineage"]}), "CON-6")

    def test_declared_class_with_member_is_accepted(self) -> None:
        self.assert_accepted(record_with(
            lineage={"parents": [{"id": "urn:variorum:sha256:" + "c" * 64, "relation": "revision"}]},
            extensions={"variorum:conformance": ["core", "lineage"]},
        ))

    def test_undeclared_class_is_only_a_warning(self) -> None:
        self.assert_warning(
            record_with(recipe={"kind": "manual", "steps": ["press"]}),
            "CORE-7",
        )


class SemverBridgeTests(unittest.TestCase):
    """SEM-1..SEM-5 and SEM-7: the bridge binds only the records that claim it (ADR-0009)."""

    def claimed(self, **scheme_overrides) -> dict:
        scheme = {"name": "semver", "version": "1.4.2", "authority": "https://semver.org/spec/v2.0.0.html"}
        scheme.update(scheme_overrides)
        return record_with(scheme=scheme, extensions={"variorum:semver": {}})

    def assert_rejected(self, record: dict, expected_rule: str) -> None:
        report = variorum.validate_record(record)
        rules = {issue.rule for issue in report.errors}
        self.assertFalse(report.ok, "the record should have been rejected")
        self.assertIn(expected_rule, rules, f"expected {expected_rule}, got {sorted(rules)}: {report.errors}")

    def assert_accepted(self, record: dict) -> None:
        report = variorum.validate_record(record)
        self.assertTrue(report.ok, f"the record should have been accepted: {report.errors}")

    def test_claim_must_be_an_object(self) -> None:
        # An explicit JSON null is a present claim, not an absent one: SEM-1
        # says "when present" and every other bridge already refuses it.
        for claim in ("1.4.2", None, [], ["1.4.2"], True):
            with self.subTest(claim=claim):
                self.assert_rejected(record_with(extensions={"variorum:semver": claim}), "SEM-1")

    def test_claim_requires_the_semver_scheme(self) -> None:
        record = record_with(scheme={"name": "custom", "version": "1.4.2"}, extensions={"variorum:semver": {}})
        self.assert_rejected(record, "SEM-2")

    def test_version_must_match_the_semver_grammar(self) -> None:
        for version in ("v1.4.2", "1.4", "^1.4.2", "1.4.2 ", "1.4.2\n", "1.04.2", "latest"):
            with self.subTest(version=version):
                self.assert_rejected(self.claimed(version=version), "SEM-3")

    def test_prerelease_build_and_zero_are_versions(self) -> None:
        for version in ("1.4.2-rc.1", "1.4.2-rc.1+build.5", "0.0.0"):
            with self.subTest(version=version):
                self.assert_accepted(self.claimed(version=version))

    def test_sequence_is_forbidden(self) -> None:
        self.assert_rejected(self.claimed(sequence=3), "SEM-4")

    def test_tag_must_end_with_the_precedence_part(self) -> None:
        rejected = record_with(extensions={"variorum:semver": {"tag": "v1.4.1"}})
        self.assert_rejected(rejected, "SEM-5")
        # A written null is a present tag and not a string (§4, ADR-0024).
        for tag in ("", None):
            with self.subTest(tag=tag):
                self.assert_rejected(record_with(extensions={"variorum:semver": {"tag": tag}}), "SEM-5")
        for tag in ("v1.4.2", "course/v1.4.2", "release-1.4.2"):
            with self.subTest(tag=tag):
                self.assert_accepted(record_with(extensions={"variorum:semver": {"tag": tag}}))

    def test_a_tag_may_omit_build_metadata(self) -> None:
        record = self.claimed(version="1.4.2+build.5")
        record["extensions"]["variorum:semver"]["tag"] = "v1.4.2"
        self.assert_accepted(record)

    def test_without_the_claim_the_label_stays_opaque(self) -> None:
        """SCH-7: 'semver' alone does not make the grammar a core rule."""
        self.assert_accepted(record_with(scheme={"name": "semver", "version": "1.4"}))
        self.assert_accepted(record_with(scheme={"name": "semver", "version": "1.4"}, extensions={"org.example:note": "x"}))

    def test_authority_is_only_a_warning(self) -> None:
        record = self.claimed()
        del record["scheme"]["authority"]
        report = variorum.validate_record(record)
        self.assertTrue(report.ok, f"a missing authority must not invalidate the record: {report.errors}")
        self.assertIn("SEM-7", {issue.rule for issue in report.warnings})


class C2paBridgeTests(unittest.TestCase):
    """C2P-1..C2P-6: the bridge points at a manifest and binds only the records that claim it (ADR-0011)."""

    URN = "urn:c2pa:F9168C5E-CEB2-4FAA-B6BF-329BF39FA1E4"

    def claimed(self, **claim) -> dict:
        return record_with(extensions={"variorum:c2pa": {"manifest": self.URN, "location": "embedded", **claim}})

    def assert_rejected(self, record: dict, expected_rule: str) -> None:
        report = variorum.validate_record(record)
        rules = {issue.rule for issue in report.errors}
        self.assertFalse(report.ok, "the record should have been rejected")
        self.assertIn(expected_rule, rules, f"expected {expected_rule}, got {sorted(rules)}: {report.errors}")

    def assert_accepted(self, record: dict) -> None:
        report = variorum.validate_record(record)
        self.assertTrue(report.ok, f"the record should have been accepted: {report.errors}")

    def test_claim_must_be_an_object(self) -> None:
        for claim in ("urn:c2pa:F9168C5E-CEB2-4FAA-B6BF-329BF39FA1E4", None, []):
            with self.subTest(claim=claim):
                self.assert_rejected(record_with(extensions={"variorum:c2pa": claim}), "C2P-1")

    def test_manifest_must_be_a_c2pa_urn(self) -> None:
        for manifest in ("https://example.com/manifests/asset.c2pa", "urn:c2pa:manifest-1", "", "urn:c2pa:" + "z" * 36):
            with self.subTest(manifest=manifest):
                self.assert_rejected(self.claimed(manifest=manifest), "C2P-2")

    def test_optional_urn_components_are_opaque(self) -> None:
        for manifest in (self.URN + ":Acme", self.URN + ":Acme:2_1", self.URN + "::2_1", self.URN.lower()):
            with self.subTest(manifest=manifest):
                self.assert_accepted(self.claimed(manifest=manifest))

    def test_location_is_required_and_closed(self) -> None:
        self.assert_rejected(record_with(extensions={"variorum:c2pa": {"manifest": self.URN}}), "C2P-3")
        self.assert_rejected(self.claimed(location="sidecar"), "C2P-3")

    def test_external_manifest_requires_an_absolute_uri(self) -> None:
        self.assert_rejected(self.claimed(location="external"), "C2P-4")
        self.assert_rejected(self.claimed(location="external", uri="manifests/asset.c2pa"), "C2P-4")
        self.assert_accepted(self.claimed(location="external", uri="https://example.com/manifests/asset.c2pa"))

    def test_embedded_manifest_forbids_a_uri(self) -> None:
        self.assert_rejected(self.claimed(uri="https://example.com/manifests/asset.c2pa"), "C2P-4")

    def test_claim_defines_three_members(self) -> None:
        self.assert_rejected(self.claimed(signer="Acme"), "C2P-5")

    def test_id_stays_the_digest(self) -> None:
        record = self.claimed()
        record["id"] = self.URN
        rules = {issue.rule for issue in variorum.validate_record(record).errors}
        self.assertIn("C2P-6", rules, "the C2PA URN must never become the record's identity")
        self.assertIn("ID-7", rules)

    def test_without_the_claim_nothing_changes(self) -> None:
        self.assert_accepted(record_with())
        self.assert_accepted(record_with(extensions={"org.example:note": "x"}))


class SwhidBridgeTests(unittest.TestCase):
    """SWH-1..SWH-6: the bridge cites a sibling identifier and binds only the records that claim it (ADR-0012)."""

    FIXTURE = ROOT / "spec" / "vectors" / "fixtures" / "hello.txt"
    CONTENT = "swh:1:cnt:bad480af921edbabd43ecf18df4362aa3c3ae871"
    SNAPSHOT = "swh:1:snp:c7c108084bc0bf3d81436bf980b46e98bd338453"
    REVISION = "swh:1:rev:309cf2674ee7a0749978cf8265ab91a60aea0f7d"
    DIRECTORY = "swh:1:dir:d198bc9d7a6bcf6db04f476d29314f157507d505"

    def claimed(self, value: str = CONTENT, **claim) -> dict:
        return record_with(extensions={"variorum:swhid": {"swhid": value, **claim}})

    def assert_rejected(self, record: dict, expected_rule: str) -> None:
        report = variorum.validate_record(record)
        rules = {issue.rule for issue in report.errors}
        self.assertFalse(report.ok, "the record should have been rejected")
        self.assertIn(expected_rule, rules, f"expected {expected_rule}, got {sorted(rules)}: {report.errors}")

    def assert_accepted(self, record: dict) -> None:
        report = variorum.validate_record(record)
        self.assertTrue(report.ok, f"the record should have been accepted: {report.errors}")

    def test_the_fixture_swhid_is_recomputed_not_stored(self) -> None:
        """SWHID 1.2 §5.2: the content SWHID is SHA-1 over 'blob <size>' + NUL + the bytes.

        The base claim in spec/vectors/swhid.json is asserted against this
        computation, so the vectors cannot drift from the fixture they name.
        """
        data = self.FIXTURE.read_bytes()
        header = b"blob %d\0" % len(data)
        self.assertEqual(hashlib.sha1(header + data).hexdigest(), self.CONTENT.split(":")[-1])
        document = json.loads((ROOT / "spec" / "vectors" / "swhid.json").read_text(encoding="utf-8"))
        self.assertEqual(document["base"]["extensions"]["variorum:swhid"]["swhid"], self.CONTENT)

    def test_claim_must_be_an_object(self) -> None:
        for claim in (self.CONTENT, None, []):
            with self.subTest(claim=claim):
                self.assert_rejected(record_with(extensions={"variorum:swhid": claim}), "SWH-1")

    def test_claim_requires_the_identifier(self) -> None:
        self.assert_rejected(record_with(extensions={"variorum:swhid": {}}), "SWH-2")
        self.assert_rejected(self.claimed(""), "SWH-2")

    def test_core_identifier_shape(self) -> None:
        rejected = (
            "swh:1:cnt:bad480af",                                     # truncated hash
            "swh:2:cnt:bad480af921edbabd43ecf18df4362aa3c3ae871",      # unknown scheme version
            "swh:1:blob:bad480af921edbabd43ecf18df4362aa3c3ae871",     # git's word for the type
            "swh:1:cnt:BAD480AF921EDBABD43ECF18DF4362AA3C3AE871",      # uppercase hex
            "swh:1:cnt:bad480af921edbabd43ecf18df4362aa3c3ae871 ",     # trailing space
        )
        for value in rejected:
            with self.subTest(value=value):
                self.assert_rejected(self.claimed(value), "SWH-2")

    def test_qualifier_shape(self) -> None:
        for value in (
            self.CONTENT + ";collection=swh:1:cnt:" + "0" * 40,  # name outside §6.2/§6.3
            self.CONTENT + ";origin=",                             # empty value
            self.CONTENT + ";origin",                              # not a key/value pair
        ):
            with self.subTest(value=value):
                self.assert_rejected(self.claimed(value), "SWH-2")

    def test_visit_requires_origin_and_a_snapshot(self) -> None:
        self.assert_rejected(self.claimed(self.CONTENT + ";visit=" + self.SNAPSHOT), "SWH-4")
        self.assert_rejected(self.claimed(self.CONTENT + ";origin=https://example.com/r.git;visit=" + self.REVISION), "SWH-4")
        self.assert_accepted(self.claimed(self.CONTENT + ";origin=https://example.com/r.git;visit=" + self.SNAPSHOT))

    def test_path_is_only_for_contents_and_directories(self) -> None:
        self.assert_rejected(self.claimed(self.REVISION + ";path=/src"), "SWH-4")
        self.assert_rejected(self.claimed(self.CONTENT + ";path=src/main.c"), "SWH-4")
        self.assert_accepted(self.claimed(self.DIRECTORY + ";path=/src"))

    def test_anchor_requires_path_and_a_root_object(self) -> None:
        self.assert_rejected(self.claimed(self.CONTENT + ";anchor=" + self.REVISION), "SWH-4")
        self.assert_rejected(self.claimed(self.CONTENT + ";path=/main.c;anchor=" + self.CONTENT), "SWH-4")
        self.assert_accepted(self.claimed(self.CONTENT + ";path=/main.c;anchor=" + self.REVISION))

    def test_qualifiers_must_not_repeat(self) -> None:
        value = self.CONTENT + ";origin=https://example.com/a.git;origin=https://example.com/b.git"
        self.assert_rejected(self.claimed(value), "SWH-4")

    def test_origin_must_be_a_uri(self) -> None:
        self.assert_rejected(self.claimed(self.CONTENT + ";origin=github.com/darktable-org/darktable"), "SWH-4")
        self.assert_accepted(self.claimed(self.CONTENT + ";origin=https://example.com/x%3By.git"))

    def test_fragment_qualifiers_are_forbidden(self) -> None:
        for qualifier in ("lines=9-15", "bytes=154-315"):
            with self.subTest(qualifier=qualifier):
                self.assert_rejected(self.claimed(self.CONTENT + ";" + qualifier), "SWH-5")

    def test_the_claim_defines_one_member(self) -> None:
        record = self.claimed(self.CONTENT, resolver="https://archive.softwareheritage.org/" + self.CONTENT + "/")
        self.assert_rejected(record, "SWH-3")

    def test_identity_never_becomes_a_swhid(self) -> None:
        record = self.claimed()
        record["id"] = self.CONTENT
        rules = {issue.rule for issue in variorum.validate_record(record).errors}
        self.assertIn("SWH-6", rules, "a SWHID must never become the record's identity")
        self.assertIn("ID-7", rules)
        promoted = self.claimed()
        promoted["artifact"]["digest"] = self.CONTENT
        self.assert_rejected(promoted, "SWH-6")

    def test_a_local_check_is_not_the_record_validator_s_job(self) -> None:
        """SWH-7 binds the consumer with the bytes; a shape-valid claim is all the record can decide."""
        self.assert_accepted(self.claimed("swh:1:cnt:" + "4" * 40))

    def test_without_the_claim_nothing_changes(self) -> None:
        self.assert_accepted(record_with())
        self.assert_accepted(record_with(extensions={"org.example:note": "x"}))


class SpdxBridgeTests(unittest.TestCase):
    """SPDX-1..SPDX-6: the bridge points at a bill of materials and binds only the records that claim it (ADR-0013)."""

    FIXTURE = ROOT / "spec" / "vectors" / "fixtures" / "hello.txt"
    DOCUMENT = ROOT / "spec" / "vectors" / "fixtures" / "hello.spdx.json"
    NAMESPACE = "https://variorum.spec/spdxdocs/variorum-hello-fixture-3f2504e0-4f89-41d3-9a0c-0305e82c3301"

    def claimed(self, **claim) -> dict:
        base = {"version": "2.3", "document": self.NAMESPACE, "element": "SPDXRef-File-hello"}
        return record_with(extensions={"variorum:spdx": {**base, **claim}})

    def assert_rejected(self, record: dict, expected_rule: str) -> None:
        report = variorum.validate_record(record)
        rules = {issue.rule for issue in report.errors}
        self.assertFalse(report.ok, "the record should have been rejected")
        self.assertIn(expected_rule, rules, f"expected {expected_rule}, got {sorted(rules)}: {report.errors}")

    def assert_accepted(self, record: dict) -> None:
        report = variorum.validate_record(record)
        self.assertTrue(report.ok, f"the record should have been accepted: {report.errors}")

    def test_the_fixture_document_describes_the_fixture_file(self) -> None:
        """The equality this bridge is about, recomputed rather than stored.

        SPDX 2.3.1 §8.4: a file checksum hashes the file's bytes, so its SHA256
        can equal artifact.digest. §7.9: the package verification code is the
        SHA-1 of the sorted concatenation of the files' SHA-1 *hex strings* — a
        third value, over text, that no algorithm applied to the bytes can
        produce. Both are rebuilt here from the fixture, so neither the document
        nor the spec's table can drift silently.
        """
        document = json.loads(self.DOCUMENT.read_text(encoding="utf-8"))
        data = self.FIXTURE.read_bytes()
        digest = hashlib.sha256(data).hexdigest()
        sha1 = hashlib.sha1(data).hexdigest()

        vectors = json.loads((ROOT / "spec" / "vectors" / "spdx.json").read_text(encoding="utf-8"))
        claim = vectors["base"]["extensions"]["variorum:spdx"]
        self.assertEqual(claim["document"], document["documentNamespace"])
        self.assertEqual(claim["version"], document["spdxVersion"].removeprefix("SPDX-"))
        self.assertEqual(vectors["base"]["artifact"]["digest"], "sha256:" + digest)

        elements = {element["SPDXID"]: element for element in document["files"]}
        self.assertIn(claim["element"], elements, "the claim must name a file the document defines")
        checksums = {entry["algorithm"]: entry["checksumValue"] for entry in elements[claim["element"]]["checksums"]}
        self.assertEqual(checksums["SHA256"], digest, "the element's SHA256 is the digest, not merely like it")
        self.assertEqual(checksums["SHA1"], sha1)

        package = document["packages"][0]
        self.assertIs(package["filesAnalyzed"], True, "a verification code requires filesAnalyzed true (§7.9)")
        code = package["packageVerificationCode"]["packageVerificationCodeValue"]
        self.assertEqual(code, hashlib.sha1(sha1.encode("ascii")).hexdigest())
        self.assertNotEqual(code, digest)
        self.assertNotEqual(code, sha1)

    def test_claim_must_be_an_object(self) -> None:
        for claim in (self.NAMESPACE, None, []):
            with self.subTest(claim=claim):
                self.assert_rejected(record_with(extensions={"variorum:spdx": claim}), "SPDX-1")

    def test_version_is_required_and_closed(self) -> None:
        self.assert_rejected(self.claimed(version=None), "SPDX-2")
        for version in ("3.0.1", "2.2", "2.3.1", 2.3):
            with self.subTest(version=version):
                self.assert_rejected(self.claimed(version=version), "SPDX-2")
        self.assert_accepted(self.claimed(version="2.3"))

    def test_document_must_be_an_absolute_uri_without_a_fragment(self) -> None:
        for value in (None, "", "spdxdocs/variorum-hello", "https://variorum.spec/x#SPDXRef-File-hello", "https://variorum.spec/x y"):
            with self.subTest(document=value):
                self.assert_rejected(self.claimed(document=value), "SPDX-3")
        self.assert_accepted(self.claimed(document="urn:uuid:3f2504e0-4f89-41d3-9a0c-0305e82c3301"))

    def test_element_must_be_an_spdx_element_identifier(self) -> None:
        for value in (
            "DocumentRef-upstream:SPDXRef-File-hello",  # an element of another document (§6.6)
            "SPDXRef-",                                  # empty idstring
            "SPDXRef-File_hello",                        # underscore is not in the idstring charset (§7.2)
            "SPDXRef-File+hello",                        # '+' is allowed in DocumentRef, not here
            "spdxref-file-hello",                        # the prefix is case-sensitive
            42,
            None,                                        # a written null is present (§4, ADR-0024)
        ):
            with self.subTest(element=value):
                self.assert_rejected(self.claimed(element=value), "SPDX-4")
        self.assert_accepted(self.claimed(element="SPDXRef-3D.Printerator.v2"))

    def test_the_element_must_not_be_the_document_itself(self) -> None:
        self.assert_rejected(self.claimed(element="SPDXRef-DOCUMENT"), "SPDX-4")
        self.assert_accepted(self.claimed(element="SPDXRef-Package-hello"))

    def test_the_claim_defines_three_members(self) -> None:
        record = self.claimed(checksum="sha256:" + "a" * 64)
        self.assert_rejected(record, "SPDX-5")

    def test_identity_never_becomes_a_document_name(self) -> None:
        record = self.claimed()
        record["id"] = self.NAMESPACE
        rules = {issue.rule for issue in variorum.validate_record(record).errors}
        self.assertIn("SPDX-6", rules, "a namespace must never become the record's identity")
        self.assertIn("ID-7", rules)

        element_uri = self.claimed()
        element_uri["id"] = self.NAMESPACE + "#SPDXRef-File-hello"
        self.assert_rejected(element_uri, "SPDX-6")

        other_element = self.claimed()
        other_element["id"] = self.NAMESPACE + "#SPDXRef-Something-Else"
        self.assert_rejected(other_element, "SPDX-6")

    def test_the_claim_need_not_name_an_element(self) -> None:
        record = self.claimed()
        del record["extensions"]["variorum:spdx"]["element"]
        self.assert_accepted(record)

    def test_without_the_claim_nothing_changes(self) -> None:
        self.assert_accepted(record_with())
        self.assert_accepted(record_with(extensions={"org.example:sbom": self.NAMESPACE}))


class CheckSpdxTests(unittest.TestCase):
    """SPDX-7 as a command: the digest against the file element the claim names.

    `validate` never opens a foreign document, so the bridge's consumer
    obligation had no implementation at all. `check-spdx` is that
    implementation, and these tests hold it to the distinction the rule draws:
    agreement, disagreement, and no comparison defined — the third is not a
    weaker pass, it is a different answer (ADR-0019).
    """

    FIXTURE = ROOT / "spec" / "vectors" / "fixtures" / "hello.txt"
    DOCUMENT = ROOT / "spec" / "vectors" / "fixtures" / "hello.spdx.json"
    NAMESPACE = "https://variorum.spec/spdxdocs/variorum-hello-fixture-3f2504e0-4f89-41d3-9a0c-0305e82c3301"

    def setUp(self) -> None:
        self.document = json.loads(self.DOCUMENT.read_text(encoding="utf-8"))
        digest = variorum.file_digest(self.FIXTURE)
        self.record = record_with(
            id=variorum.record_id_for(digest),
            artifact={"digest": digest, "size": self.FIXTURE.stat().st_size, "mediaType": "text/plain"},
            scheme={"name": "none"},
            extensions={"variorum:spdx": {
                "version": "2.3",
                "document": self.NAMESPACE,
                "element": "SPDXRef-File-hello",
            }},
        )

    def test_the_fixture_record_and_document_agree(self) -> None:
        comparison = variorum.compare_spdx(self.record, self.document)
        self.assertEqual(0, comparison.status, comparison.failures)
        self.assertEqual([], comparison.failures)
        self.assertTrue(any("OK —" in line for line in comparison.lines))
        self.assertTrue(any(variorum.file_digest(self.FIXTURE) in line for line in comparison.lines))
        self.assertTrue(any("not a recomputation" in line for line in comparison.lines))

    def test_a_different_digest_is_a_disagreement(self) -> None:
        other = "sha256:" + "b" * 64
        record = copy.deepcopy(self.record)
        record["artifact"]["digest"] = other
        record["id"] = variorum.record_id_for(other)
        comparison = variorum.compare_spdx(record, self.document)
        self.assertEqual(1, comparison.status)
        self.assertTrue(comparison.failures[0].startswith("[SPDX-7]"), comparison.failures)

    def test_a_different_namespace_is_not_the_document_claimed(self) -> None:
        self.document["documentNamespace"] = "https://example.org/another-sbom"
        comparison = variorum.compare_spdx(self.record, self.document)
        self.assertEqual(1, comparison.status)
        self.assertTrue(comparison.failures[0].startswith("[SPDX-3]"), comparison.failures)

    def test_a_document_without_a_namespace_defines_no_comparison(self) -> None:
        del self.document["documentNamespace"]
        comparison = variorum.compare_spdx(self.record, self.document)
        self.assertEqual(2, comparison.status)
        self.assertTrue(comparison.failures[0].startswith("[SPDX-3]"), comparison.failures)

    def test_an_edition_mismatch_is_a_disagreement(self) -> None:
        self.document["spdxVersion"] = "SPDX-2.2"
        comparison = variorum.compare_spdx(self.record, self.document)
        self.assertEqual(1, comparison.status)
        self.assertTrue(comparison.failures[0].startswith("[SPDX-2]"), comparison.failures)

    def test_a_document_without_an_edition_defines_no_comparison(self) -> None:
        del self.document["spdxVersion"]
        comparison = variorum.compare_spdx(self.record, self.document)
        self.assertEqual(2, comparison.status)
        self.assertTrue(comparison.failures[0].startswith("[SPDX-2]"), comparison.failures)

    def test_an_element_the_document_lacks_is_a_disagreement(self) -> None:
        self.record["extensions"]["variorum:spdx"]["element"] = "SPDXRef-File-absent"
        comparison = variorum.compare_spdx(self.record, self.document)
        self.assertEqual(1, comparison.status)
        self.assertTrue(comparison.failures[0].startswith("[SPDX-4]"), comparison.failures)

    def test_a_package_element_defines_no_comparison(self) -> None:
        self.record["extensions"]["variorum:spdx"]["element"] = "SPDXRef-Package-hello"
        comparison = variorum.compare_spdx(self.record, self.document)
        self.assertEqual(2, comparison.status)
        self.assertTrue(comparison.failures[0].startswith("[SPDX-7]"), comparison.failures)

    def test_a_package_checksum_equal_to_the_digest_is_not_evidence(self) -> None:
        """§90.3: the value can coincide; SPDX-7 defines no comparison for it.

        Reporting this equality as agreement is the copy the bridge refuses
        (ADR-0013): numerically right and not a statement the claim licenses.
        """
        digest = self.record["artifact"]["digest"].removeprefix("sha256:")
        self.document["packages"][0]["checksums"] = [{"algorithm": "SHA256", "checksumValue": digest}]
        self.record["extensions"]["variorum:spdx"]["element"] = "SPDXRef-Package-hello"
        comparison = variorum.compare_spdx(self.record, self.document)
        self.assertEqual(2, comparison.status)
        self.assertTrue(any(digest in line for line in comparison.lines), comparison.lines)
        self.assertFalse(any("OK —" in line for line in comparison.lines))

    def test_a_claim_without_an_element_defines_no_comparison(self) -> None:
        del self.record["extensions"]["variorum:spdx"]["element"]
        comparison = variorum.compare_spdx(self.record, self.document)
        self.assertEqual(2, comparison.status)
        self.assertTrue(comparison.failures[0].startswith("[SPDX-8]"), comparison.failures)

    def test_a_file_without_a_sha256_defines_no_comparison(self) -> None:
        element = self.document["files"][0]
        element["checksums"] = [entry for entry in element["checksums"] if entry["algorithm"] != "SHA256"]
        comparison = variorum.compare_spdx(self.record, self.document)
        self.assertEqual(2, comparison.status)
        self.assertIn("SHA256", comparison.failures[0])
        self.assertIn("SPDX-7", comparison.failures[0])

    def test_a_value_that_is_not_a_sha256_defines_no_comparison(self) -> None:
        for value in ("a370e4f1", "z" * 64, "sha256:" + "a" * 64):
            with self.subTest(value=value):
                self.document["files"][0]["checksums"] = [
                    entry for entry in self.document["files"][0]["checksums"] if entry["algorithm"] != "SHA256"
                ] + [{"algorithm": "SHA256", "checksumValue": value}]
                comparison = variorum.compare_spdx(self.record, self.document)
                self.assertEqual(2, comparison.status, value)
                self.assertTrue(comparison.failures[0].startswith("[SPDX-7]"), comparison.failures)

    def test_an_uppercase_checksum_still_compares(self) -> None:
        """The check compares values, not documents: case is not a disagreement.

        An uppercase checksum is not conformant SPDX (§8.4), and this command
        is not the place that decides so — but the bytes it names are the same.
        """
        for entry in self.document["files"][0]["checksums"]:
            if entry["algorithm"] == "SHA256":
                entry["checksumValue"] = entry["checksumValue"].upper()
        comparison = variorum.compare_spdx(self.record, self.document)
        self.assertEqual(0, comparison.status, comparison.failures)

    def test_the_artifact_is_recomputed_when_given(self) -> None:
        comparison = variorum.compare_spdx(self.record, self.document, self.FIXTURE)
        self.assertEqual(0, comparison.status, comparison.failures)
        self.assertTrue(any("recomputed from" in line for line in comparison.lines))
        self.assertTrue(any("the record, the document and the artifact agree" in line for line in comparison.lines))

        with tempfile.TemporaryDirectory() as directory:
            other = Path(directory) / "other.txt"
            other.write_bytes(self.FIXTURE.read_bytes() + b"\n")
            comparison = variorum.compare_spdx(self.record, self.document, other)
        self.assertEqual(1, comparison.status)
        self.assertTrue(comparison.failures[0].startswith("[ID-3]"), comparison.failures)

    def test_a_record_without_the_claim_has_nothing_to_check(self) -> None:
        comparison = variorum.compare_spdx(record_with(), self.document)
        self.assertEqual(2, comparison.status)
        self.assertTrue(comparison.failures[0].startswith("[SPDX-1]"), comparison.failures)

    def test_an_spdx_document_must_be_a_json_object(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory)
            for name, text, expected in (
                ("array.json", "[]", "must be a JSON object"),
                ("broken.json", "{", "not valid JSON"),
            ):
                path = directory / name
                path.write_text(text, encoding="utf-8")
                with self.subTest(name=name), self.assertRaises(SystemExit) as raised:
                    variorum.load_json_object(path)
                self.assertIn(expected, str(raised.exception))
            with self.assertRaises(SystemExit) as raised:
                variorum.load_json_object(directory / "absent.json")
            self.assertIn("not a file", str(raised.exception))

    def test_the_command_prints_the_comparison_and_returns_its_status(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory)
            record_path = directory / "hello.variorum.json"
            record_path.write_text(json.dumps(self.record), encoding="utf-8")
            arguments = argparse.Namespace(record=str(record_path), document=str(self.DOCUMENT), artifact=str(self.FIXTURE))

            output, errors = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
                status = variorum.command_check_spdx(arguments)
            self.assertEqual(0, status, errors.getvalue())
            self.assertIn("SPDX-7", output.getvalue())
            self.assertEqual("", errors.getvalue())

            record_path.write_text(json.dumps(record_with()), encoding="utf-8")
            arguments = argparse.Namespace(record=str(record_path), document=str(self.DOCUMENT), artifact=None)
            output, errors = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
                status = variorum.command_check_spdx(arguments)
            self.assertEqual(2, status)
            self.assertIn("[SPDX-1]", errors.getvalue())

    def test_the_command_refuses_a_record_that_does_not_validate(self) -> None:
        broken = copy.deepcopy(self.record)
        del broken["scheme"]
        with tempfile.TemporaryDirectory() as directory:
            record_path = Path(directory) / "broken.variorum.json"
            record_path.write_text(json.dumps(broken), encoding="utf-8")
            arguments = argparse.Namespace(record=str(record_path), document=str(self.DOCUMENT), artifact=None)
            output, errors = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
                status = variorum.command_check_spdx(arguments)
        self.assertEqual(1, status)
        self.assertIn("[SCH-1]", errors.getvalue())
        self.assertEqual("", output.getvalue())


class CyclonedxBridgeTests(unittest.TestCase):
    """CYC-1..CYC-7: the bridge pins one BOM revision and binds only the records that claim it (ADR-0020)."""

    FIXTURE = ROOT / "spec" / "vectors" / "fixtures" / "hello.txt"
    DOCUMENT = ROOT / "spec" / "vectors" / "fixtures" / "hello.cdx.json"
    SERIAL = "urn:uuid:4298455f-c8de-4904-8e85-3fa0d1f5334d"

    def claimed(self, **claim) -> dict:
        base = {
            "specVersion": "1.7",
            "serialNumber": self.SERIAL,
            "revision": 1,
            "component": "pkg:generic/hello.txt",
        }
        return record_with(extensions={"variorum:cyclonedx": {**base, **claim}})

    def assert_rejected(self, record: dict, expected_rule: str) -> None:
        report = variorum.validate_record(record)
        rules = {issue.rule for issue in report.errors}
        self.assertFalse(report.ok, "the record should have been rejected")
        self.assertIn(expected_rule, rules, f"expected {expected_rule}, got {sorted(rules)}: {report.errors}")

    def assert_accepted(self, record: dict) -> None:
        report = variorum.validate_record(record)
        self.assertTrue(report.ok, f"the record should have been accepted: {report.errors}")

    def test_the_fixture_document_describes_the_fixture_file(self) -> None:
        """The equality this bridge is about, recomputed rather than stored.

        ECMA-424 §6.6.1.16: a component's hashes carry an algorithm and a
        content value; for a component of type file, §6.6.1.1's "a computer
        file" is those bytes, so its SHA-256 can equal artifact.digest. The
        fixture is rebuilt here from hello.txt, so neither the document nor
        the spec's table can drift silently.
        """
        document = json.loads(self.DOCUMENT.read_text(encoding="utf-8"))
        data = self.FIXTURE.read_bytes()
        digest = hashlib.sha256(data).hexdigest()
        sha1 = hashlib.sha1(data).hexdigest()

        vectors = json.loads((ROOT / "spec" / "vectors" / "cyclonedx.json").read_text(encoding="utf-8"))
        claim = vectors["base"]["extensions"]["variorum:cyclonedx"]
        self.assertEqual(claim["specVersion"], document["specVersion"])
        self.assertEqual(claim["serialNumber"], document["serialNumber"])
        self.assertEqual(claim["revision"], document["version"])
        self.assertEqual(vectors["base"]["artifact"]["digest"], "sha256:" + digest)

        components = {entry.get("bom-ref"): entry for entry in document["components"]}
        self.assertIn(claim["component"], components, "the claim must name a component the document defines")
        component = components[claim["component"]]
        self.assertEqual("file", component["type"], "CYC-9 needs a file component for the comparison to exist")
        hashes = {entry["alg"]: entry["content"] for entry in component["hashes"]}
        self.assertEqual(hashes["SHA-256"], digest, "the component's SHA-256 is the digest, not merely like it")
        self.assertEqual(hashes["SHA-1"], sha1)

    def test_claim_must_be_an_object(self) -> None:
        for claim in (self.SERIAL, None, [], 1):
            with self.subTest(claim=claim):
                self.assert_rejected(record_with(extensions={"variorum:cyclonedx": claim}), "CYC-1")

    def test_spec_version_is_required_and_closed(self) -> None:
        self.assert_rejected(self.claimed(specVersion=None), "CYC-2")
        for version in ("1.5", "1.8", "2.0", 1.7):
            with self.subTest(specVersion=version):
                self.assert_rejected(self.claimed(specVersion=version), "CYC-2")
        self.assert_accepted(self.claimed(specVersion="1.6"))

    def test_serial_number_must_be_a_lowercase_uuid_urn(self) -> None:
        for value in (
            None,
            "",
            "4298455f-c8de-4904-8e85-3fa0d1f5334d",                # no urn: prefix
            "urn:uuid:4298455F-C8DE-4904-8E85-3FA0D1F5334D",      # uppercase hex
            "urn:uuid:4298455f-c8de-4904-8e85-3fa0d1f5334",       # eleven digits in the tail
            42,
        ):
            with self.subTest(serialNumber=value):
                self.assert_rejected(self.claimed(serialNumber=value), "CYC-3")
        self.assert_accepted(self.claimed())

    def test_revision_is_an_integer_of_at_least_one(self) -> None:
        for value in (None, 0, -1, "1", 1.0, True):
            with self.subTest(revision=value):
                self.assert_rejected(self.claimed(revision=value), "CYC-4")
        self.assert_accepted(self.claimed(revision=2))

    def test_component_must_be_a_non_empty_bom_ref(self) -> None:
        for value in ("", 42, [], None, "urn:cdx:4298455f-c8de-4904-8e85-3fa0d1f5334d/1#pkg:generic/hello.txt"):
            with self.subTest(component=value):
                self.assert_rejected(self.claimed(component=value), "CYC-5")
        self.assert_accepted(self.claimed(component="pkg:generic/Hello.World@1.0"))

    def test_the_claim_defines_four_members(self) -> None:
        for extra in (
            {"hash": "sha256:" + "a" * 64},
            {"version": 1},
            {"document": "urn:cdx:4298455f-c8de-4904-8e85-3fa0d1f5334d/1"},
        ):
            with self.subTest(extra=extra):
                self.assert_rejected(self.claimed(**extra), "CYC-6")

    def test_identity_never_becomes_a_document_name(self) -> None:
        for value in (
            self.SERIAL,
            "urn:cdx:4298455f-c8de-4904-8e85-3fa0d1f5334d/1#pkg:generic/hello.txt",
            "pkg:generic/hello.txt",
        ):
            with self.subTest(id=value):
                record = self.claimed()
                record["id"] = value
                rules = {issue.rule for issue in variorum.validate_record(record).errors}
                self.assertIn("CYC-7", rules, f"a document name must never become the record's identity: {value}")
                self.assertIn("ID-7", rules)

    def test_the_claim_need_not_name_a_component(self) -> None:
        record = self.claimed()
        del record["extensions"]["variorum:cyclonedx"]["component"]
        self.assert_accepted(record)

    def test_without_the_claim_nothing_changes(self) -> None:
        self.assert_accepted(record_with())
        self.assert_accepted(record_with(extensions={"org.example:bom": self.SERIAL}))


class CheckCyclonedxTests(unittest.TestCase):
    """CYC-8 and CYC-9 as a command: the claim against the BOM revision it names.

    `validate` never opens a foreign document (90.10), so the bridge's consumer
    obligations had no implementation. `check-cyclonedx` is that
    implementation, and these tests hold it to the same distinction
    `check-spdx` draws: agreement, disagreement, and no comparison defined —
    the third is not a weaker pass, it is a different answer (ADR-0020).
    """

    FIXTURE = ROOT / "spec" / "vectors" / "fixtures" / "hello.txt"
    DOCUMENT = ROOT / "spec" / "vectors" / "fixtures" / "hello.cdx.json"
    SERIAL = "urn:uuid:4298455f-c8de-4904-8e85-3fa0d1f5334d"

    def setUp(self) -> None:
        self.document = json.loads(self.DOCUMENT.read_text(encoding="utf-8"))
        digest = variorum.file_digest(self.FIXTURE)
        self.record = record_with(
            id=variorum.record_id_for(digest),
            artifact={"digest": digest, "size": self.FIXTURE.stat().st_size, "mediaType": "text/plain"},
            scheme={"name": "none"},
            extensions={"variorum:cyclonedx": {
                "specVersion": "1.7",
                "serialNumber": self.SERIAL,
                "revision": 1,
                "component": "pkg:generic/hello.txt",
            }},
        )

    def file_component(self) -> dict:
        return self.document["components"][0]

    def test_the_fixture_record_and_document_agree(self) -> None:
        comparison = variorum.compare_cyclonedx(self.record, self.document)
        self.assertEqual(0, comparison.status, comparison.failures)
        self.assertEqual([], comparison.failures)
        self.assertTrue(any("OK —" in line for line in comparison.lines))
        self.assertTrue(any(variorum.file_digest(self.FIXTURE) in line for line in comparison.lines))
        self.assertTrue(any("not a recomputation" in line for line in comparison.lines))

    def test_a_different_digest_is_a_disagreement(self) -> None:
        other = "sha256:" + "b" * 64
        record = copy.deepcopy(self.record)
        record["artifact"]["digest"] = other
        record["id"] = variorum.record_id_for(other)
        comparison = variorum.compare_cyclonedx(record, self.document)
        self.assertEqual(1, comparison.status)
        self.assertTrue(comparison.failures[0].startswith("[CYC-9]"), comparison.failures)

    def test_a_different_format_is_a_disagreement(self) -> None:
        self.document["bomFormat"] = "SPDX"
        comparison = variorum.compare_cyclonedx(self.record, self.document)
        self.assertEqual(1, comparison.status)
        self.assertTrue(comparison.failures[0].startswith("[CYC-8]"), comparison.failures)

    def test_a_document_without_a_format_defines_no_comparison(self) -> None:
        del self.document["bomFormat"]
        comparison = variorum.compare_cyclonedx(self.record, self.document)
        self.assertEqual(2, comparison.status)
        self.assertTrue(comparison.failures[0].startswith("[CYC-8]"), comparison.failures)

    def test_an_edition_mismatch_is_a_disagreement(self) -> None:
        self.document["specVersion"] = "1.6"
        comparison = variorum.compare_cyclonedx(self.record, self.document)
        self.assertEqual(1, comparison.status)
        self.assertTrue(comparison.failures[0].startswith("[CYC-2]"), comparison.failures)

    def test_a_document_without_an_edition_defines_no_comparison(self) -> None:
        del self.document["specVersion"]
        comparison = variorum.compare_cyclonedx(self.record, self.document)
        self.assertEqual(2, comparison.status)
        self.assertTrue(comparison.failures[0].startswith("[CYC-2]"), comparison.failures)

    def test_a_different_serial_number_is_a_disagreement(self) -> None:
        self.document["serialNumber"] = "urn:uuid:3f2504e0-4f89-41d3-9a0c-0305e82c3301"
        comparison = variorum.compare_cyclonedx(self.record, self.document)
        self.assertEqual(1, comparison.status)
        self.assertTrue(comparison.failures[0].startswith("[CYC-3]"), comparison.failures)

    def test_a_document_without_a_serial_number_defines_no_comparison(self) -> None:
        del self.document["serialNumber"]
        comparison = variorum.compare_cyclonedx(self.record, self.document)
        self.assertEqual(2, comparison.status)
        self.assertTrue(comparison.failures[0].startswith("[CYC-3]"), comparison.failures)

    def test_a_different_revision_is_a_disagreement(self) -> None:
        self.document["version"] = 2
        comparison = variorum.compare_cyclonedx(self.record, self.document)
        self.assertEqual(1, comparison.status)
        self.assertTrue(comparison.failures[0].startswith("[CYC-4]"), comparison.failures)

    def test_a_document_without_a_version_defaults_to_revision_one(self) -> None:
        """§6.4: the member's default is 1, and the claim states that default."""
        del self.document["version"]
        comparison = variorum.compare_cyclonedx(self.record, self.document)
        self.assertEqual(0, comparison.status, comparison.failures)

    def test_a_component_the_document_lacks_is_a_disagreement(self) -> None:
        self.record["extensions"]["variorum:cyclonedx"]["component"] = "pkg:generic/absent"
        comparison = variorum.compare_cyclonedx(self.record, self.document)
        self.assertEqual(1, comparison.status)
        self.assertTrue(comparison.failures[0].startswith("[CYC-5]"), comparison.failures)

    def test_two_components_sharing_one_bom_ref_is_a_disagreement(self) -> None:
        self.document["components"].append(copy.deepcopy(self.file_component()))
        comparison = variorum.compare_cyclonedx(self.record, self.document)
        self.assertEqual(1, comparison.status)
        self.assertTrue(comparison.failures[0].startswith("[CYC-5]"), comparison.failures)

    def test_a_nested_component_resolves(self) -> None:
        """§6.6.1.28: components nest as assemblies; a resolver reads the nested array too."""
        nested = self.document["components"].pop()
        self.document["components"] = [{
            "type": "application",
            "bom-ref": "pkg:generic/assembly",
            "name": "assembly",
            "components": [nested],
        }]
        comparison = variorum.compare_cyclonedx(self.record, self.document)
        self.assertEqual(0, comparison.status, comparison.failures)

    def test_a_claim_without_a_component_defines_no_comparison(self) -> None:
        del self.record["extensions"]["variorum:cyclonedx"]["component"]
        comparison = variorum.compare_cyclonedx(self.record, self.document)
        self.assertEqual(2, comparison.status)
        self.assertTrue(comparison.failures[0].startswith("[CYC-10]"), comparison.failures)

    def test_a_component_that_is_not_a_file_defines_no_comparison(self) -> None:
        self.file_component()["type"] = "application"
        comparison = variorum.compare_cyclonedx(self.record, self.document)
        self.assertEqual(2, comparison.status)
        self.assertTrue(comparison.failures[0].startswith("[CYC-9]"), comparison.failures)
        self.assertIn("SHA-256", comparison.failures[0])

    def test_a_file_without_a_sha256_defines_no_comparison(self) -> None:
        component = self.file_component()
        component["hashes"] = [entry for entry in component["hashes"] if entry["alg"] != "SHA-256"]
        comparison = variorum.compare_cyclonedx(self.record, self.document)
        self.assertEqual(2, comparison.status)
        self.assertTrue(comparison.failures[0].startswith("[CYC-9]"), comparison.failures)

    def test_two_sha256_hashes_define_no_comparison(self) -> None:
        component = self.file_component()
        component["hashes"].append({"alg": "SHA-256", "content": "b" * 64})
        comparison = variorum.compare_cyclonedx(self.record, self.document)
        self.assertEqual(2, comparison.status)
        self.assertTrue(comparison.failures[0].startswith("[CYC-9]"), comparison.failures)

    def test_a_value_that_is_not_a_sha256_defines_no_comparison(self) -> None:
        for value in ("a370e4f1", "z" * 64, "sha256:" + "a" * 64):
            with self.subTest(value=value):
                component = self.file_component()
                component["hashes"] = [
                    entry for entry in component["hashes"] if entry["alg"] != "SHA-256"
                ] + [{"alg": "SHA-256", "content": value}]
                comparison = variorum.compare_cyclonedx(self.record, self.document)
                self.assertEqual(2, comparison.status, value)
                self.assertTrue(comparison.failures[0].startswith("[CYC-9]"), comparison.failures)

    def test_an_uppercase_sha256_still_compares(self) -> None:
        """§6.6.1.16.3 admits either case and the bytes are the same: the command judges values, not documents."""
        for entry in self.file_component()["hashes"]:
            if entry["alg"] == "SHA-256":
                entry["content"] = entry["content"].upper()
        comparison = variorum.compare_cyclonedx(self.record, self.document)
        self.assertEqual(0, comparison.status, comparison.failures)

    def test_the_artifact_is_recomputed_when_given(self) -> None:
        comparison = variorum.compare_cyclonedx(self.record, self.document, self.FIXTURE)
        self.assertEqual(0, comparison.status, comparison.failures)
        self.assertTrue(any("recomputed from" in line for line in comparison.lines))
        self.assertTrue(any("the record, the document and the artifact agree" in line for line in comparison.lines))

        with tempfile.TemporaryDirectory() as directory:
            other = Path(directory) / "other.txt"
            other.write_bytes(self.FIXTURE.read_bytes() + b"\n")
            comparison = variorum.compare_cyclonedx(self.record, self.document, other)
        self.assertEqual(1, comparison.status)
        self.assertTrue(comparison.failures[0].startswith("[ID-3]"), comparison.failures)

    def test_a_record_without_the_claim_has_nothing_to_check(self) -> None:
        comparison = variorum.compare_cyclonedx(record_with(), self.document)
        self.assertEqual(2, comparison.status)
        self.assertTrue(comparison.failures[0].startswith("[CYC-1]"), comparison.failures)

    def test_the_command_prints_the_comparison_and_returns_its_status(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory)
            record_path = directory / "hello.variorum.json"
            record_path.write_text(json.dumps(self.record), encoding="utf-8")
            arguments = argparse.Namespace(record=str(record_path), document=str(self.DOCUMENT), artifact=str(self.FIXTURE))

            output, errors = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
                status = variorum.command_check_cyclonedx(arguments)
            self.assertEqual(0, status, errors.getvalue())
            self.assertIn("OK —", output.getvalue())
            self.assertEqual("", errors.getvalue())

            record_path.write_text(json.dumps(record_with()), encoding="utf-8")
            arguments = argparse.Namespace(record=str(record_path), document=str(self.DOCUMENT), artifact=None)
            output, errors = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
                status = variorum.command_check_cyclonedx(arguments)
            self.assertEqual(2, status)
            self.assertIn("[CYC-1]", errors.getvalue())

    def test_the_command_refuses_a_record_that_does_not_validate(self) -> None:
        broken = copy.deepcopy(self.record)
        del broken["scheme"]
        with tempfile.TemporaryDirectory() as directory:
            record_path = Path(directory) / "broken.variorum.json"
            record_path.write_text(json.dumps(broken), encoding="utf-8")
            arguments = argparse.Namespace(record=str(record_path), document=str(self.DOCUMENT), artifact=None)
            output, errors = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
                status = variorum.command_check_cyclonedx(arguments)
        self.assertEqual(1, status)
        self.assertIn("[SCH-1]", errors.getvalue())
        self.assertEqual("", output.getvalue())


class ProvBridgeTests(unittest.TestCase):
    """PROV-1..PROV-3: the bridge fixes a projection and binds only the records that claim it (ADR-0014)."""

    def claimed(self, **claim) -> dict:
        return record_with(extensions={"variorum:prov": {"version": "2013", **claim}})

    def assert_rejected(self, record: dict, expected_rule: str) -> None:
        report = variorum.validate_record(record)
        rules = {issue.rule for issue in report.errors}
        self.assertFalse(report.ok, "the record should have been rejected")
        self.assertIn(expected_rule, rules, f"expected {expected_rule}, got {sorted(rules)}: {report.errors}")

    def assert_accepted(self, record: dict) -> None:
        report = variorum.validate_record(record)
        self.assertTrue(report.ok, f"the record should have been accepted: {report.errors}")

    def test_claim_must_be_an_object(self) -> None:
        for claim in ("2013", None, [], ["2013"], 2013):
            with self.subTest(claim=claim):
                self.assert_rejected(record_with(extensions={"variorum:prov": claim}), "PROV-1")

    def test_version_is_required_and_closed(self) -> None:
        self.assert_rejected(record_with(extensions={"variorum:prov": {}}), "PROV-2")
        for version in ("2.0", "2013-04-30", "PROV-2013", 2013, None):
            with self.subTest(version=version):
                self.assert_rejected(self.claimed(version=version), "PROV-2")
        self.assert_accepted(self.claimed())

    def test_the_claim_defines_one_member(self) -> None:
        """90.8: a document, an entity or a checksum would point at something PROV does not define."""
        for extra in (
            {"document": "https://example.org/prov/hello.json"},
            {"entity": "ex:artifact-v2"},
            {"checksum": "sha256:" + "a" * 64},
            {"bundle": "urn:variorum:sha256:" + "b" * 64},
        ):
            with self.subTest(extra=extra):
                self.assert_rejected(self.claimed(**extra), "PROV-3")

    def test_the_claim_requires_no_section_and_forbids_none(self) -> None:
        """A projection of a core record is legal; so is one that carries every section it can name."""
        self.assert_accepted(self.claimed())
        # The sections are top-level members of the record, never members of the
        # claim: PROV-3 closes the claim object, and a projection names sections
        # that live beside it.
        full = record_with(
            extensions={"variorum:prov": {"version": "2013"}},
            producer={"name": "cazucito", "kind": "human"},
            lineage={"parents": [{"id": "urn:variorum:sha256:" + "c" * 64, "relation": "revision"}]},
            recipe={
                "kind": "build",
                "source": {"ref": "https://github.com/cazucito/variorum", "commit": "0" * 40},
                "tool": {"name": "printf", "version": "1.0"},
            },
            state={
                "current": "candidate",
                "transitions": [
                    {
                        "from": "draft",
                        "to": "candidate",
                        "actor": {"name": "cazucito", "kind": "human"},
                        "at": "2026-11-27T00:00:00-06:00",
                    }
                ],
            },
        )
        self.assert_accepted(full)

    def test_without_the_claim_nothing_changes(self) -> None:
        """ADR-0009: the bridge binds a claim, never a name — even a scheme literally named 'prov'."""
        self.assert_accepted(record_with())
        self.assert_accepted(record_with(scheme={"name": "prov", "version": "2013"}))
        self.assert_accepted(record_with(extensions={"org.example:prov": {"version": "2013"}}))

    def test_the_reference_tool_announces_the_bridge(self) -> None:
        """The coverage scanner only counts families it knows: a bridge without one is invisible."""
        self.assertIn("PROV", variorum.RULE_FAMILIES)
        self.assertEqual(variorum.PROV_BRIDGE, "variorum:prov")
        self.assertEqual(variorum.PROV_VERSIONS, ("2013",))


class SeverityTests(unittest.TestCase):
    def test_warnings_do_not_make_a_report_fail(self) -> None:
        report = variorum.validate_record(record_with(extensions={"note": "x"}))
        self.assertTrue(report.ok)
        self.assertEqual(report.errors, [])
        self.assertEqual(len(report.warnings), 1)
        self.assertEqual(report.warnings[0].severity, "warning")

    def test_errors_are_errors(self) -> None:
        report = variorum.validate_record(record_with(variorum="one"))
        self.assertFalse(report.ok)
        self.assertEqual([issue.severity for issue in report.errors], ["error"])


class SatisfiedClassTests(unittest.TestCase):
    def test_minimal_record_is_core(self) -> None:
        self.assertEqual(variorum.satisfied_classes(BASE_RECORD), ["core"])

    def test_members_extend_the_class_set(self) -> None:
        record = record_with(
            lineage={"parents": [{"id": "urn:variorum:sha256:" + "c" * 64, "relation": "revision"}]},
            recipe={"kind": "manual"},
        )
        self.assertEqual(variorum.satisfied_classes(record), ["core", "lineage", "recipe"])


class GraphTests(unittest.TestCase):
    def test_edges_are_extracted(self) -> None:
        child = record_with(lineage={"parents": [{"id": "urn:variorum:sha256:" + "b" * 64, "relation": "revision"}]})
        edges, cycles = variorum.build_graph([child])
        self.assertEqual(len(edges), 1)
        self.assertEqual(edges[0][2], "revision")
        self.assertEqual(cycles, [])

    def test_cycle_is_detected(self) -> None:
        first_id = "urn:variorum:sha256:" + "a" * 64
        second_id = "urn:variorum:sha256:" + "b" * 64
        first = record_with(id=first_id, artifact={"digest": "sha256:" + "a" * 64},
                            lineage={"parents": [{"id": second_id, "relation": "revision"}]})
        second = record_with(id=second_id, artifact={"digest": "sha256:" + "b" * 64},
                             lineage={"parents": [{"id": first_id, "relation": "revision"}]})
        _edges, cycles = variorum.build_graph([first, second])
        self.assertTrue(cycles, "a cycle should have been detected")


class ShowTests(unittest.TestCase):
    """`show` must render every tool shape the schema allows (REC-5)."""

    def test_a_single_tool_object(self) -> None:
        self.assertEqual(
            variorum.render_tool_chain({"name": "openscad", "version": "2021.01"}),
            "openscad 2021.01",
        )

    def test_a_tool_chain(self) -> None:
        chain = [
            {"name": "openscad", "version": "2021.01"},
            {"name": "orca-slicer", "version": "2.2"},
        ]
        self.assertEqual(
            variorum.render_tool_chain(chain), "openscad 2021.01, orca-slicer 2.2"
        )

    def test_a_generative_tool_prints_its_model(self) -> None:
        self.assertEqual(
            variorum.render_tool_chain({"name": "higgsfield", "model": "grok_video"}),
            "higgsfield/grok_video",
        )

    def test_an_unknown_shape_is_not_a_crash(self) -> None:
        for value in (None, [], {}, [{}], "openscad"):
            with self.subTest(value=value):
                self.assertEqual(variorum.render_tool_chain(value), "?")

    def test_show_prints_a_chain_instead_of_a_question_mark(self) -> None:
        record = record_with(
            recipe={
                "kind": "build",
                "source": {"digest": "sha256:" + "d" * 64},
                "tool": [{"name": "openscad", "version": "2021.01"}],
            }
        )
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "variorum.json"
            path.write_text(json.dumps(record), encoding="utf-8")
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                variorum.command_show(argparse.Namespace(record=str(path)))
        self.assertIn("via openscad 2021.01", output.getvalue())

    def test_attestation_renders_every_shape_the_member_allows(self) -> None:
        """ATT-1 allows one object or a non-empty array; each entry names its algorithm (ADR-0043)."""
        cases = {
            "single": ({"algorithm": "ed25519", "signature": "abc"}, ["ed25519"]),
            "keyid": (
                {"algorithm": "ed25519", "signature": "abc", "keyid": "kael-2026"},
                ["ed25519 (keyid kael-2026)"],
            ),
            "array": (
                [
                    {"algorithm": "ed25519", "signature": "a", "keyid": "one"},
                    {"algorithm": "rsa-pss-sha256", "signature": "b"},
                ],
                ["ed25519 (keyid one)", "rsa-pss-sha256"],
            ),
            "no-algorithm": ({}, ["?"]),
            "empty-array": ([], ["(empty array)"]),
            "not-an-object": ("signed by cazucito", ["(not an object or an array)"]),
            "null": (None, ["(not an object or an array)"]),
            "entry-not-an-object": (["zz"], ["(not an object)"]),
        }
        for label, (value, expected) in cases.items():
            with self.subTest(shape=label):
                self.assertEqual(variorum.render_attestation(value), expected)


class ShowProducerTests(unittest.TestCase):
    """`show` renders the producer it never read, and names a shape it cannot (ADR-0045).

    `producer` was the last member of §5 the summary did not look at: a record
    whose `producer` is the string `"cazucito"` — one `validate` refuses with
    `[ID-10]` — printed the same five lines as a record carrying no producer at
    all, and the shipped example that carries `{"name": "cazucito", "kind":
    "human"}` printed no line about who made the artifact.
    """

    def render_summary(self, record: dict) -> list[str]:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "record.variorum.json"
            path.write_text(json.dumps(record), encoding="utf-8")
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                variorum.command_show(argparse.Namespace(record=str(path)))
        return output.getvalue().splitlines()

    def test_a_producer_names_its_actor_kind_and_software(self) -> None:
        cases = {
            "name and kind": ({"name": "cazucito", "kind": "human"}, "cazucito (human)"),
            "name only": ({"name": "cazucito"}, "cazucito"),
            "software with version": (
                {
                    "name": "hermes-agent",
                    "kind": "software",
                    "software": {"name": "hermes", "version": "0.25.0"},
                },
                "hermes-agent (software) via hermes 0.25.0",
            ),
            "software without version": (
                {"name": "hermes-agent", "kind": "software", "software": {"name": "hermes"}},
                "hermes-agent (software) via hermes",
            ),
        }
        for label, (value, expected) in cases.items():
            with self.subTest(shape=label):
                self.assertEqual(variorum.render_producer(value), expected)

    def test_a_producer_shape_the_reader_cannot_read_is_named(self) -> None:
        cases = {
            "string": ("cazucito", "(not an object)"),
            "array": ([], "(not an object)"),
            "number": (7, "(not an object)"),
            "null": (None, "(not an object)"),
            "boolean": (True, "(not an object)"),
            "empty object": ({}, "(unnamed)"),
            "unreadable name": ({"name": 42}, "(unnamed)"),
            "unreadable kind": ({"name": "a", "kind": 5}, "a (kind unreadable)"),
            "unknown kind": ({"name": "a", "kind": "robot"}, "a (robot)"),
            "unreadable software": (
                {"name": "a", "kind": "software", "software": "x"},
                "a (software) (software unreadable)",
            ),
        }
        for label, (value, expected) in cases.items():
            with self.subTest(shape=label):
                self.assertEqual(variorum.render_producer(value), expected)

    def test_show_prints_the_producer_the_record_carries(self) -> None:
        record = record_with(producer={"name": "cazucito", "kind": "human"})
        self.assertIn("producer  cazucito (human)", self.render_summary(record))

    def test_show_names_every_producer_shape(self) -> None:
        shapes = (
            "cazucito",
            [],
            None,
            7,
            True,
            {},
            {"name": 42},
            {"name": "a", "kind": 5},
            {"name": "a", "kind": "software", "software": "x"},
            {"name": "a", "kind": "software", "software": {"name": "hermes", "version": "0.25.0"}},
        )
        for value in shapes:
            with self.subTest(value=value):
                lines = self.render_summary(record_with(producer=value))
                self.assertIn(f"producer  {variorum.render_producer(value)}", lines)
                self.assertEqual(1, sum(1 for line in lines if line.startswith("producer  ")))


def reader_member_paths(value: object, prefix: tuple[object, ...] = ()) -> list[tuple[object, ...]]:
    """Every path inside a record: members of objects and items of arrays."""
    paths: list[tuple[object, ...]] = []
    if isinstance(value, dict):
        for key, child in value.items():
            path = prefix + (key,)
            paths.append(path)
            paths.extend(reader_member_paths(child, path))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            path = prefix + (index,)
            paths.append(path)
            paths.extend(reader_member_paths(child, path))
    return paths


def set_reader_member(record: object, path: tuple[object, ...], value: object) -> None:
    node = record
    for part in path[:-1]:
        node = node[part]  # type: ignore[index]
    node[path[-1]] = value  # type: ignore[index]


#: One value of each JSON type, plus the empty forms a producer writes by
#: mistake — the same sweep `SchemaMutationTests` uses, applied to the readers.
READER_MUTATION_VALUES = {
    "null": None,
    "true": True,
    "false": False,
    "int": 7,
    "zero": 0,
    "neg": -1,
    "float": 1.5,
    "str": "zz",
    "empty": "",
    "space": " ",
    "arr": [],
    "obj": {},
    "nested": {"k": "v"},
}


class ReaderRobustnessTests(unittest.TestCase):
    """A reader that cannot read a member names it instead of tracebacking (ADR-0032).

    `show` and `graph` read members the validator would have rejected a record
    for — `artifact` as a string, `lineage.parents` as an object — and the
    fifth such shape ended the command in an `AttributeError`. Measured before
    the repair: 7,179 crashes over 104,728 calls (every member of every
    vector record overwritten with one value of each JSON type, both commands),
    at ten distinct sites; none on the 6,736 calls whose record the tool
    accepts. `show` is a reader and not a validator — a record with a wrong
    digest is still worth a summary — so the repair names the member rather
    than refusing the record.
    """

    @classmethod
    def setUpClass(cls) -> None:
        cls.vectors, cls.suite_errors = variorum.load_vectors(ROOT / "spec" / "vectors")
        assert cls.suite_errors == [], cls.suite_errors

    def read(self, command, record: object) -> tuple[str, str]:
        """Run `command` over a record in memory, returning (stdout, stderr)."""
        original = variorum.load_record
        variorum.load_record = lambda path: record
        try:
            arguments = argparse.Namespace(record="record.json", records=["record.json"], mermaid=False)
            output, error = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(output), contextlib.redirect_stderr(error):
                command(arguments)
            return output.getvalue(), error.getvalue()
        finally:
            variorum.load_record = original

    def test_no_mutation_of_a_vector_record_ends_in_a_traceback(self) -> None:
        failures: list[str] = []
        calls = 0
        for vector in self.vectors:
            if not isinstance(vector.record, dict):
                continue
            for path in reader_member_paths(vector.record):
                for label, value in READER_MUTATION_VALUES.items():
                    record = copy.deepcopy(vector.record)
                    try:
                        set_reader_member(record, path, value)
                    except (KeyError, IndexError, TypeError):
                        continue
                    for command, name in ((variorum.command_show, "show"), (variorum.command_graph, "graph")):
                        calls += 1
                        try:
                            self.read(command, record)
                        except SystemExit:
                            pass
                        except Exception as error:  # noqa: BLE001 - the finding is the point
                            where = ".".join(str(part) for part in path)
                            failures.append(f"{vector.name}: {where} = {label} ({name}): {error!r}")
        self.assertGreaterEqual(calls, 100000, "the sweep stopped visiting the suite")
        self.assertEqual([], failures, "readers ended in a traceback:\n" + "\n".join(failures[:20]))

    def test_a_member_that_is_not_an_object_is_named(self) -> None:
        record = record_with(artifact="x", scheme="y", state="z", lineage="w", recipe=7)
        output, _error = self.read(variorum.command_show, record)
        for marker in (
            "artifact  (not an object)",
            "scheme    (not an object)",
            "state     (not an object)",
            "from      (not an object)",
            "recipe    (not an object)",
        ):
            with self.subTest(marker=marker):
                self.assertIn(marker, output)

    def test_a_state_with_unreadable_transitions_is_named(self) -> None:
        for value in (None, "zz", {"k": "v"}, 7):
            with self.subTest(value=value):
                output, _error = self.read(
                    variorum.command_show,
                    record_with(state={"current": "draft", "transitions": value}),
                )
                self.assertIn("state     draft (transitions unreadable)", output)

    def test_a_state_without_transitions_still_counts_zero(self) -> None:
        output, _error = self.read(variorum.command_show, record_with(state={"current": "draft"}))
        self.assertIn("state     draft (0 transitions)", output)

    def test_lineage_parents_that_are_not_an_array_are_named(self) -> None:
        output, _error = self.read(
            variorum.command_show, record_with(lineage={"parents": {"k": "v"}})
        )
        self.assertIn("from      (parents unreadable)", output)
        output, _error = self.read(variorum.command_show, record_with(lineage={"parents": ["zz"]}))
        self.assertIn("from      (not an object)", output)

    def test_graph_names_the_records_it_cannot_read(self) -> None:
        record = copy.deepcopy(BASE_RECORD)
        record["lineage"] = "zz"
        _output, error = self.read(variorum.command_graph, record)
        self.assertIn("lineage is not an object", error)
        record = copy.deepcopy(BASE_RECORD)
        record["lineage"] = {"parents": None}
        _output, error = self.read(variorum.command_graph, record)
        self.assertIn("lineage.parents is not an array", error)

    def test_a_record_that_is_not_an_object_gets_a_sentence(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "variorum.json"
            path.write_text("[]", encoding="utf-8")
            for command in (variorum.command_show, variorum.command_graph):
                with self.subTest(command=command.__name__):
                    with self.assertRaises(SystemExit) as raised:
                        command(argparse.Namespace(record=str(path), records=[str(path)], mermaid=False))
                    self.assertIn("the record is not a JSON object", str(raised.exception))

    def test_a_valid_record_still_prints_its_summary(self) -> None:
        output, _error = self.read(variorum.command_show, record_with())
        self.assertIn("artifact  (unnamed)  10 bytes  video/mp4", output)
        self.assertNotIn("(not an object)", output)
        self.assertNotIn("unreadable", output)

    def test_show_renders_the_attestation_the_record_carries(self) -> None:
        """`show` is the summary of a record its own `sign` produced; silence read as unsigned (ADR-0043)."""
        output, _error = self.read(
            variorum.command_show,
            record_with(
                attestation={
                    "algorithm": "ed25519",
                    "signature": "abc",
                    "keyid": "kael-2026",
                }
            ),
        )
        self.assertIn("signed    ed25519 (keyid kael-2026)", output)

    def test_show_names_an_attestation_it_cannot_read(self) -> None:
        for value, marker in (
            ("signed by cazucito", "signed    (not an object or an array)"),
            (None, "signed    (not an object or an array)"),
            ([], "signed    (empty array)"),
            (["zz"], "signed    (not an object)"),
            ({}, "signed    ?"),
        ):
            with self.subTest(value=value):
                output, _error = self.read(variorum.command_show, record_with(attestation=value))
                self.assertIn(marker, output)


class ExamplesTests(unittest.TestCase):
    def test_every_shipped_example_conforms(self) -> None:
        examples = sorted((ROOT / "examples").glob("*/*.variorum.json"))
        self.assertGreaterEqual(len(examples), 3, "expected at least three shipped examples")
        for path in examples:
            with self.subTest(example=path.name):
                record = json.loads(path.read_text(encoding="utf-8"))
                report = variorum.validate_record(record)
                self.assertTrue(report.ok, f"{path}: {report.errors}")

    def test_every_shipped_example_declares_what_it_carries(self) -> None:
        """CON-6: the shipped examples must not over-claim."""
        for path in sorted((ROOT / "examples").glob("*/*.variorum.json")):
            with self.subTest(example=path.name):
                record = json.loads(path.read_text(encoding="utf-8"))
                declared = (record.get("extensions") or {}).get("variorum:conformance", [])
                for class_name in declared:
                    if class_name == "core":
                        continue
                    self.assertIn(class_name, record, f"{path} declares {class_name} but does not carry it")


class RecordLoadingTests(unittest.TestCase):
    """A path that is not a readable record gets a sentence, not a traceback."""

    def test_a_directory_is_not_a_record(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(SystemExit) as raised:
                variorum.load_record(Path(directory))
        self.assertIn("not a file", str(raised.exception))

    def test_a_missing_path_is_not_a_record(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(SystemExit) as raised:
                variorum.load_record(Path(directory) / "absent.variorum.json")
        self.assertIn("not a file", str(raised.exception))

    def test_a_missing_artifact_gets_a_sentence_not_a_traceback(self) -> None:
        # Every command that takes --artifact reaches the digest through
        # validate_record, so a path that is not a file must be refused there,
        # for the same reason load_record refuses one.
        with tempfile.TemporaryDirectory() as directory:
            record = record_with()
            with self.assertRaises(SystemExit) as raised:
                variorum.validate_record(record, Path(directory) / "absent.bin")
        self.assertIn("not a file", str(raised.exception))


class UnreadableInputTests(unittest.TestCase):
    """An input the process cannot decode or open is a sentence naming it.

    Measured at the commit before ADR-0034: fifteen shapes across the CLI, of
    which thirteen ended in a traceback — `UnicodeDecodeError` when the bytes
    were not UTF-8, `PermissionError` when the mode denied the open — and the
    remaining two printed the codec's message with no path at all. Every
    reader now goes through `read_text_file`, so the shape is one sentence in
    the tool's voice; the suite and coverage files become an issue.
    """

    def setUp(self) -> None:
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)

    def path(self, name: str) -> Path:
        return Path(self.directory.name) / name

    def write(self, name: str, content: bytes) -> Path:
        path = self.path(name)
        path.write_bytes(content)
        return path

    def deny(self, path: Path) -> Path:
        """Remove every read bit, restoring the mode when the test ends."""
        os.chmod(path, 0o000)
        self.addCleanup(os.chmod, path, 0o600)
        return path

    def test_a_record_that_is_not_utf8_is_refused_by_its_path(self) -> None:
        path = self.write("record.json", b'\xff\xfe{"variorum": "0.1"}')
        with self.assertRaises(SystemExit) as raised:
            variorum.load_record(path)
        message = str(raised.exception)
        self.assertIn(str(path), message)
        self.assertIn("not valid UTF-8", message)

    @unittest.skipIf(os.name == "nt" or getattr(os, "geteuid", lambda: 1)() == 0,
                     "permission bits do not deny this process")
    def test_a_record_that_cannot_be_opened_is_refused_by_its_path(self) -> None:
        path = self.deny(self.write("record.json", b"{}"))
        with self.assertRaises(SystemExit) as raised:
            variorum.load_record(path)
        message = str(raised.exception)
        self.assertIn(str(path), message)
        self.assertIn("cannot be read", message)

    @unittest.skipIf(os.name == "nt" or getattr(os, "geteuid", lambda: 1)() == 0,
                     "permission bits do not deny this process")
    def test_an_artifact_that_cannot_be_opened_is_refused_by_its_path(self) -> None:
        path = self.deny(self.write("artifact.bin", b"hello"))
        for reader in (variorum.file_digest, variorum.artifact_identifiers):
            with self.subTest(reader=reader.__name__), self.assertRaises(SystemExit) as raised:
                reader(path)
            self.assertIn("cannot be read", str(raised.exception))
            self.assertIn(str(path), str(raised.exception))

    def test_a_document_that_is_not_utf8_is_refused_by_its_path(self) -> None:
        path = self.write("document.spdx.json", b"\xff\xfe{}")
        with self.assertRaises(SystemExit) as raised:
            variorum.load_json_object(path)
        self.assertIn("not valid UTF-8", str(raised.exception))
        self.assertIn(str(path), str(raised.exception))

    def test_a_key_that_is_not_utf8_is_a_usage_error_naming_it(self) -> None:
        path = self.write("key.jwk", b"\xff\xfe{}")
        with self.assertRaises(ValueError) as raised:
            variorum.load_jwk(path)
        self.assertIn("not valid UTF-8", str(raised.exception))
        self.assertIn(str(path), str(raised.exception))

    @unittest.skipIf(os.name == "nt" or getattr(os, "geteuid", lambda: 1)() == 0,
                     "permission bits do not deny this process")
    def test_a_key_that_cannot_be_opened_is_a_usage_error_naming_it(self) -> None:
        path = self.deny(self.write("key.jwk", b"{}"))
        with self.assertRaises(ValueError) as raised:
            variorum.load_jwk(path)
        self.assertIn("cannot be read", str(raised.exception))
        self.assertIn(str(path), str(raised.exception))

    def test_a_suite_file_that_is_not_utf8_is_a_suite_error(self) -> None:
        directory = self.path("vectors")
        directory.mkdir()
        (directory / "core.json").write_bytes(b"\xff\xfe{}")
        vectors, issues = variorum.load_vectors(directory)
        self.assertEqual([], vectors)
        self.assertEqual(["CON-14"], [issue.rule for issue in issues])
        self.assertIn("not valid UTF-8", str(issues[0]))
        self.assertIn("core.json", str(issues[0]))

    def test_an_exemptions_file_that_is_not_utf8_is_a_coverage_error(self) -> None:
        path = self.write("exemptions.json", b"\xff\xfe{}")
        exemptions, issues = variorum.load_exemptions(path)
        self.assertEqual({}, exemptions)
        self.assertEqual(["CON-24"], [issue.rule for issue in issues])
        self.assertIn("not valid UTF-8", str(issues[0]))

    def test_a_specification_file_that_is_not_utf8_is_a_coverage_error(self) -> None:
        spec = self.path("spec")
        (spec / "90-extensions").mkdir(parents=True)
        (spec / "00-overview.md").write_bytes(b"# \xff\xfe\n")
        summary, issues = variorum.coverage_report([], spec, {})
        self.assertEqual([], summary)
        self.assertEqual(["CON-24"], [issue.rule for issue in issues])
        self.assertIn("00-overview.md", str(issues[0]))
        self.assertIn("not valid UTF-8", str(issues[0]))


class UnwritableOutputTests(unittest.TestCase):
    """An output the process cannot create or write is a sentence naming it.

    Measured at `aaaa2c8`: thirteen shapes across the three commands that
    write a file — a parent directory that does not exist, a parent that is a
    file, a directory that denies the create, a target that is a directory, a
    record made read-only — of which twelve ended in a traceback, and
    `keygen --public-out` wrote the private key before the public half failed
    and left it behind. Every writer now goes through `write_text_file`, and
    `keygen` creates both halves before either is written (ADR-0041).
    """

    FIXTURE = ROOT / "spec" / "vectors" / "fixtures" / "hello.txt"

    def setUp(self) -> None:
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)

    def path(self, name: str) -> Path:
        return self.root / name

    def call(self, handler, **arguments: object) -> tuple[int, str]:
        stderr = io.StringIO()
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(stderr):
            status = handler(argparse.Namespace(**arguments))
        return status, stderr.getvalue()

    def deny(self, path: Path, mode: int = 0o555) -> Path:
        os.chmod(path, mode)
        self.addCleanup(os.chmod, path, 0o755)
        return path

    def keygen(self, output: Path, public_out: Path | None = None) -> tuple[int, str]:
        return self.call(
            variorum.command_keygen,
            output=str(output),
            kid=None,
            public_out=str(public_out) if public_out is not None else None,
        )

    def stamp(self, output: Path) -> tuple[int, str]:
        return self.call(
            variorum.command_stamp,
            artifact=str(self.FIXTURE),
            output=str(output),
            scheme=None,
            media_type=None,
            producer=None,
            parent=None,
            relation="derivation",
            state=None,
            superseded_by=None,
        )

    def signing_key(self) -> Path:
        path = self.path("signing.jwk")
        status, errors = self.keygen(path)
        self.assertEqual(0, status, errors)
        return path

    def record_file(self, name: str = "record.json") -> Path:
        path = self.path(name)
        path.write_text(json.dumps(record_with()), encoding="utf-8")
        return path

    def sign(self, record: Path, key: Path, output: Path | None = None) -> tuple[int, str]:
        return self.call(
            variorum.command_sign,
            record=str(record),
            key=str(key),
            artifact=None,
            keyid=None,
            output=str(output) if output is not None else None,
        )

    # The primitive ------------------------------------------------------ #

    def test_write_text_file_names_the_path_it_cannot_write(self) -> None:
        target = self.path("missing") / "record.json"
        with self.assertRaises(ValueError) as raised:
            variorum.write_text_file(target, "{}\n")
        self.assertIn(str(target), str(raised.exception))
        self.assertIn("cannot be written", str(raised.exception))

    @unittest.skipIf(os.name == "nt" or getattr(os, "geteuid", lambda: 1)() == 0,
                     "permission bits do not deny this process")
    def test_write_text_file_reports_a_denied_mode_as_one_sentence(self) -> None:
        directory = self.path("locked")
        directory.mkdir()
        self.deny(directory)
        target = directory / "record.json"
        with self.assertRaises(ValueError) as raised:
            variorum.write_text_file(target, "{}\n")
        self.assertIn(str(target), str(raised.exception))
        self.assertIn("Permission denied", str(raised.exception))

    # keygen -------------------------------------------------------------- #

    def test_keygen_refuses_a_key_it_cannot_create_with_the_path(self) -> None:
        (self.root / "plain.txt").write_text("not a directory\n", encoding="utf-8")
        shapes = {
            "missing-parent": self.path("a") / "b" / "key.jwk",
            "parent-is-a-file": self.path("plain.txt") / "key.jwk",
        }
        for name, target in shapes.items():
            with self.subTest(shape=name):
                status, errors = self.keygen(target)
                self.assertEqual(2, status, errors)
                self.assertIn(str(target), errors)
                self.assertIn("cannot be written", errors)
                self.assertFalse(target.exists())

    @unittest.skipIf(os.name == "nt" or getattr(os, "geteuid", lambda: 1)() == 0,
                     "permission bits do not deny this process")
    def test_keygen_refuses_a_directory_that_denies_the_create(self) -> None:
        directory = self.path("locked")
        directory.mkdir()
        self.deny(directory)
        status, errors = self.keygen(directory / "key.jwk")
        self.assertEqual(2, status, errors)
        self.assertIn("cannot be written", errors)
        self.assertIn("Permission denied", errors)

    def test_keygen_creates_both_halves_before_writing_either(self) -> None:
        # The half-a-job control: before the fix the private key was written
        # and then the public half ended in a traceback (ADR-0041).
        private = self.path("key.jwk")
        public = self.path("missing") / "key.pub.jwk"
        status, errors = self.keygen(private, public)
        self.assertEqual(2, status, errors)
        self.assertIn(str(public), errors)
        self.assertIn("cannot be written", errors)
        self.assertIn("nothing was written", errors)
        self.assertFalse(private.exists(), "a refused keygen must not leave a private key behind")
        self.assertFalse(public.exists())

    # stamp --------------------------------------------------------------- #

    def test_stamp_refuses_an_output_it_cannot_write_with_the_path(self) -> None:
        (self.root / "plain.txt").write_text("not a directory\n", encoding="utf-8")
        (self.root / "target-dir").mkdir()
        shapes = {
            "missing-parent": self.path("a") / "b" / "record.json",
            "parent-is-a-file": self.path("plain.txt") / "record.json",
            "target-is-a-directory": self.path("target-dir"),
        }
        for name, target in shapes.items():
            with self.subTest(shape=name):
                status, errors = self.stamp(target)
                self.assertEqual(2, status, errors)
                self.assertIn(str(target), errors)
                self.assertIn("cannot be written", errors)
                self.assertFalse(target.is_file())

    @unittest.skipIf(os.name == "nt" or getattr(os, "geteuid", lambda: 1)() == 0,
                     "permission bits do not deny this process")
    def test_stamp_refuses_a_directory_that_denies_the_create(self) -> None:
        directory = self.path("locked")
        directory.mkdir()
        self.deny(directory)
        status, errors = self.stamp(directory / "record.json")
        self.assertEqual(2, status, errors)
        self.assertIn("cannot be written", errors)
        self.assertIn("Permission denied", errors)

    # sign ---------------------------------------------------------------- #

    def test_sign_refuses_an_output_it_cannot_write_with_the_path(self) -> None:
        key = self.signing_key()
        record = self.record_file()
        (self.root / "plain.txt").write_text("not a directory\n", encoding="utf-8")
        (self.root / "target-dir").mkdir()
        shapes = {
            "missing-parent": self.path("a") / "b" / "signed.json",
            "parent-is-a-file": self.path("plain.txt") / "signed.json",
            "target-is-a-directory": self.path("target-dir"),
        }
        for name, target in shapes.items():
            with self.subTest(shape=name):
                status, errors = self.sign(record, key, target)
                self.assertEqual(2, status, errors)
                self.assertIn(str(target), errors)
                self.assertIn("cannot be written", errors)
                self.assertFalse(target.is_file())

    @unittest.skipIf(os.name == "nt" or getattr(os, "geteuid", lambda: 1)() == 0,
                     "permission bits do not deny this process")
    def test_sign_refuses_to_rewrite_a_record_it_cannot_write(self) -> None:
        key = self.signing_key()
        record = self.record_file()
        before = record.read_bytes()
        os.chmod(record, 0o444)
        self.addCleanup(os.chmod, record, 0o644)
        status, errors = self.sign(record, key)
        self.assertEqual(2, status, errors)
        self.assertIn(str(record), errors)
        self.assertIn("cannot be written", errors)
        self.assertEqual(before, record.read_bytes())


class StampTests(unittest.TestCase):
    """`stamp` writes only what it can state, and never a record it would reject.

    The command is the one place the tool composes a record from nothing, and
    it had no test at all. Measured: four of the seven lifecycle states came
    out as records `validate` rejects — `draft -> approved` is one hop and §5.4
    allows two — a scheme name `SCH-2` forbids was written verbatim, and a
    parent that is not a Variorum identifier was written into `lineage`.
    ADR-0033 makes the state member the shortest legal run from a premise and
    puts the composed record through the validator before anything is written.
    """

    FIXTURE = ROOT / "spec" / "vectors" / "fixtures" / "hello.txt"
    SUCCESSOR = "urn:variorum:sha256:" + "b" * 64

    def stamp(self, directory: str, **overrides: object) -> tuple[int, str, Path]:
        options: dict[str, object] = {
            "artifact": str(self.FIXTURE),
            "output": str(Path(directory) / "variorum.json"),
            "scheme": None,
            "media_type": None,
            "producer": None,
            "parent": None,
            "relation": "derivation",
            "state": None,
            "superseded_by": None,
        }
        options.update(overrides)
        stderr = io.StringIO()
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(stderr):
            status = variorum.command_stamp(argparse.Namespace(**options))
        return status, stderr.getvalue(), Path(str(options["output"]))

    def test_every_state_is_written_as_a_record_that_conforms(self) -> None:
        for state in sorted(variorum.STATES):
            with self.subTest(state=state), tempfile.TemporaryDirectory() as directory:
                options: dict[str, object] = {"state": state, "producer": "kael"}
                if state == "superseded":
                    options["superseded_by"] = self.SUCCESSOR
                status, stderr, path = self.stamp(directory, **options)
                self.assertEqual(0, status, stderr)
                record = json.loads(path.read_text(encoding="utf-8"))
                self.assertEqual(state, record["state"]["current"])
                report = variorum.validate_record(record)
                self.assertTrue(report.ok, [str(issue) for issue in report.errors])

    def test_a_premise_is_written_without_a_transition_and_without_a_producer(self) -> None:
        for state in ("draft", "candidate"):
            with self.subTest(state=state), tempfile.TemporaryDirectory() as directory:
                status, stderr, path = self.stamp(directory, state=state)
                self.assertEqual(0, status, stderr)
                self.assertEqual({"current": state, "transitions": []},
                                 json.loads(path.read_text(encoding="utf-8"))["state"])

    def test_no_state_member_without_the_flag(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            status, stderr, path = self.stamp(directory, producer="kael")
            self.assertEqual(0, status, stderr)
            self.assertNotIn("state", json.loads(path.read_text(encoding="utf-8")))

    def test_a_decision_state_needs_the_producer_who_decided(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            status, stderr, path = self.stamp(directory, state="approved")
            self.assertEqual(2, status)
            self.assertIn("--producer", stderr)
            self.assertIn("STA-6", stderr)
            self.assertFalse(path.exists())

    def test_published_is_written_through_the_approval_the_matrix_requires(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            status, stderr, path = self.stamp(directory, state="published", producer="kael")
            self.assertEqual(0, status, stderr)
            transitions = json.loads(path.read_text(encoding="utf-8"))["state"]["transitions"]
        self.assertEqual([("candidate", "approved"), ("approved", "published")],
                         [(edge["from"], edge["to"]) for edge in transitions])
        for edge in transitions:
            self.assertEqual({"name": "kael", "kind": "human"}, edge["actor"])
            self.assertRegex(edge["at"], variorum.TIMESTAMP_PATTERN)

    def test_superseded_without_a_successor_is_refused(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            status, stderr, path = self.stamp(directory, state="superseded", producer="kael")
            self.assertEqual(2, status)
            self.assertIn("STA-12", stderr)
            self.assertIn("--superseded-by", stderr)
            self.assertFalse(path.exists())

    def test_superseded_with_a_successor_carries_it(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            status, stderr, path = self.stamp(
                directory, state="superseded", producer="kael", superseded_by=self.SUCCESSOR
            )
            self.assertEqual(0, status, stderr)
            record = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(self.SUCCESSOR, record["state"]["supersededBy"])
        self.assertTrue(variorum.validate_record(record).ok)

    def test_a_successor_without_supersession_is_refused(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            status, stderr, path = self.stamp(directory, state="draft", superseded_by=self.SUCCESSOR)
            self.assertEqual(2, status)
            self.assertIn("--superseded-by", stderr)
            self.assertFalse(path.exists())

    def test_a_scheme_name_the_rules_reject_is_refused_and_nothing_is_written(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            status, stderr, path = self.stamp(directory, scheme=("Bad Name", "1.0"))
            self.assertEqual(1, status)
            self.assertIn("[SCH-2]", stderr)
            self.assertIn("nothing was written", stderr)
            self.assertFalse(path.exists())

    def test_a_parent_that_is_not_an_identifier_is_refused(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            status, stderr, path = self.stamp(directory, parent="not-an-id")
            self.assertEqual(1, status)
            self.assertIn("[LIN-3]", stderr)
            self.assertFalse(path.exists())

    def test_a_warning_is_reported_and_the_record_is_still_written(self) -> None:
        # CORE-7 is a SHOULD: a lineage without the declaration warns and the
        # record is valid (ADR-0005). The probe must not turn it into a refusal.
        with tempfile.TemporaryDirectory() as directory:
            status, stderr, path = self.stamp(directory, parent=variorum.record_id_for("sha256:" + "c" * 64))
            self.assertEqual(0, status, stderr)
            self.assertIn("warning [CORE-7]", stderr)
            self.assertTrue(path.exists())
            self.assertTrue(variorum.validate_record(json.loads(path.read_text(encoding="utf-8"))).ok)

    def test_the_digest_and_the_size_come_from_the_bytes(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            status, stderr, path = self.stamp(directory)
            self.assertEqual(0, status, stderr)
            record = json.loads(path.read_text(encoding="utf-8"))
        digest = "sha256:" + hashlib.sha256(self.FIXTURE.read_bytes()).hexdigest()
        self.assertEqual(digest, record["artifact"]["digest"])
        self.assertEqual(variorum.record_id_for(digest), record["id"])
        self.assertEqual(self.FIXTURE.stat().st_size, record["artifact"]["size"])
        self.assertEqual(self.FIXTURE.name, record["artifact"]["name"])

    def test_the_default_output_sits_next_to_the_artifact(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            artifact = Path(directory) / "copied.txt"
            artifact.write_bytes(self.FIXTURE.read_bytes())
            default = Path(directory) / "variorum.json"
            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(io.StringIO()):
                status = variorum.command_stamp(argparse.Namespace(
                    artifact=str(artifact), output=None, scheme=None, media_type=None,
                    producer=None, parent=None, relation="derivation", state=None,
                    superseded_by=None,
                ))
            self.assertEqual(0, status)
            self.assertTrue(default.exists())
            self.assertEqual(str(default), stdout.getvalue().strip())


if __name__ == "__main__":
    unittest.main()
