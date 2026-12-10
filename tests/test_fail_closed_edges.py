"""Regression tests for gates the published fixtures never fail.

The tree walker skips a node whose id is not a string, and it never looks at
labels. Required fields on a taxonomy node are enforced only by the schema,
through allOf for a top-level value and through $ref for a child. The brief
checker accepts the published eval file, so a misspelled expect key or a
non-boolean generates_options flag would not fail that run. These tests fail
if those checks stop rejecting the bad input.
"""

from __future__ import annotations

import copy
import json
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))

import check_mece_context as ctx  # noqa: E402
import check_skill  # noqa: E402


def nested_document() -> dict:
    return {
        "field_name": "Access Request Type",
        "field_type": "dropdown",
        "structure": "nested",
        "version": "1.0",
        "generated": "2026-11-26",
        "values": [
            {
                "id": "01",
                "label": "Access",
                "parent": None,
                "children": [
                    {"id": "01a", "label": "New Access", "parent": "01", "children": []},
                ],
            }
        ],
    }


class TestSchemaAllOf(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        schema = check_skill.load_json(check_skill.SKILL_DIR / "assets" / "taxonomy.schema.json")
        assert isinstance(schema, dict)
        cls.schema = schema

    def schema_errors(self, document: dict) -> list[str]:
        return check_skill.validate_instance(document, self.schema, self.schema, "$")

    def test_published_shape_passes_both_gates(self) -> None:
        document = nested_document()
        self.assertEqual(self.schema_errors(document), [])
        self.assertEqual(check_skill.tree_errors(document), [])

    def test_allof_applies_the_node_schema_and_the_null_parent(self) -> None:
        missing_label = nested_document()
        del missing_label["values"][0]["label"]
        self.assertIn("$.values[0].label is required", self.schema_errors(missing_label))
        self.assertEqual(check_skill.tree_errors(missing_label), [])

        extra = nested_document()
        extra["values"][0]["note"] = "analyst aside"
        self.assertIn("$.values[0].note is not allowed", self.schema_errors(extra))
        self.assertEqual(check_skill.tree_errors(extra), [])

        string_parent = nested_document()
        string_parent["values"][0]["parent"] = "root"
        self.assertIn("$.values[0].parent expected null, got str", self.schema_errors(string_parent))

    def test_child_without_an_id_is_rejected_by_the_schema_only(self) -> None:
        document = nested_document()
        del document["values"][0]["children"][0]["id"]
        self.assertIn("$.values[0].children[0].id is required", self.schema_errors(document))
        self.assertEqual(check_skill.tree_errors(document), [])


class TestBriefKeys(unittest.TestCase):
    def errors_for(self, mutate) -> list[str]:
        briefs = json.loads((REPO / "evals" / "briefs.json").read_text(encoding="utf-8"))
        mutate(briefs)
        original = check_skill.load_json

        def fake(path: Path):
            if path.name == "briefs.json":
                return briefs
            return original(path)

        check_skill.load_json = fake
        try:
            report = check_skill.Report()
            check_skill.check_briefs(report)
            return report.errors
        finally:
            check_skill.load_json = original

    def brief(self, briefs: list[dict], brief_id: str) -> dict:
        return next(item for item in briefs if item["id"] == brief_id)

    def test_unknown_keys_and_bad_enums_fail_closed(self) -> None:
        def unknown_expect(briefs: list[dict]) -> None:
            self.brief(briefs, "thin-hr")["expect"]["must_includ"] = ["quarter"]

        def unknown_mode(briefs: list[dict]) -> None:
            self.brief(briefs, "thin-hr")["expect"]["mode"] = "workshop"

        def mode_listed_twice(briefs: list[dict]) -> None:
            self.brief(briefs, "thin-hr")["expect"]["also_modes"] = ["draft"]

        def generates_is_a_string(briefs: list[dict]) -> None:
            self.brief(briefs, "thin-hr")["expect"]["generates_options"] = "yes"

        def invalid_control(briefs: list[dict]) -> None:
            self.brief(briefs, "thin-hr")["expect"]["control"] = "slider"

        def legacy_repeats(briefs: list[dict]) -> None:
            self.brief(briefs, "thin-hr")["expect"]["legacy_values"] = ["Access", "Access"]

        cases = [
            ("expect key is not in the contract", unknown_expect, "expect has unknown keys ['must_includ']"),
            ("mode is not one the checker knows", unknown_mode, "mode 'workshop' is unknown"),
            ("primary mode is also listed as an extra mode", mode_listed_twice, "also_modes is invalid"),
            ("generates_options is a string", generates_is_a_string, "generates_options must be boolean"),
            ("control is outside the vocabulary", invalid_control, "control is invalid"),
            ("legacy values repeat", legacy_repeats, "legacy_values must be unique"),
        ]
        for name, mutate, fragment in cases:
            with self.subTest(name=name):
                errors = self.errors_for(mutate)
                self.assertTrue(any(fragment in error for error in errors), errors)


class TestConceptAndSlugScoring(unittest.TestCase):
    def concept(self, **overrides: str) -> dict[str, str]:
        fields = {
            "type": '"Code list value"',
            "code_list": "sample-list",
            "sort_order": '"10"',
            "generated": '{ by: "mece-context/0.1.0", at: "2026-11-29T00:00:00Z" }',
            "status": "stable",
        }
        fields.update(overrides)
        return fields

    def test_concept_problems_reject_a_drifted_bundle_row(self) -> None:
        self.assertEqual(ctx.concept_problems(self.concept(), "sample-list", "Code list value"), [])
        cases = [
            ("type", self.concept(type='"Reference"'), "type is '\"Reference\"'"),
            ("code list", self.concept(code_list="other-list"), "code_list drifted"),
            (
                "actor",
                self.concept(generated='{ by: "other/0.1.0", at: "2026-11-29T00:00:00Z" }'),
                "generated actor or timestamp drifted",
            ),
            (
                "timestamp",
                self.concept(generated='{ by: "mece-context/0.1.0", at: "2020-01-01T00:00:00Z" }'),
                "generated actor or timestamp drifted",
            ),
            ("status", self.concept(status="retired"), "OKF status is outside the vocabulary"),
        ]
        for name, fields, fragment in cases:
            with self.subTest(name=name):
                problems = ctx.concept_problems(fields, "sample-list", "Code list value")
                self.assertTrue(any(fragment in problem for problem in problems), problems)

    def test_slug_scoring_fails_closed_on_a_bad_sort(self) -> None:
        valid = {"id": "paused", "label": "Paused", "sort_order": "10", "status": "active"}
        self.assertTrue(ctx.deterministic([valid], "slug", {}))

        fractional = copy.deepcopy(valid)
        fractional["sort_order"] = "10.5"
        self.assertFalse(ctx.deterministic([fractional], "slug", {}))

        blank = copy.deepcopy(valid)
        blank["sort_order"] = ""
        self.assertFalse(ctx.deterministic([blank], "slug", {}))


if __name__ == "__main__":
    unittest.main()
