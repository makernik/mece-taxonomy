"""Regression tests for gates the published fixtures never fail.

The fixture checker scores valid seeds, valid replies, and valid briefs.
These tests fail if a missing crosswalk row still counts as covered, a fenced
link is treated as a real one, an On track Other line needs no reason, or a
brief flag of the wrong type is accepted.
"""

from __future__ import annotations

import copy
import csv
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))

import check_mece_context as ctx  # noqa: E402
import check_skill  # noqa: E402

_INGEST_PATH = REPO / ".agents" / "skills" / "mece-context" / "assets" / "ingest.py"
_SPEC = importlib.util.spec_from_file_location("mece_context_ingest", _INGEST_PATH)
ingest = importlib.util.module_from_spec(_SPEC)
assert _SPEC.loader is not None
_SPEC.loader.exec_module(ingest)


def write_csv(path: Path, columns: list[str], rows: list[dict[str, str]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def option(f_line: str, values: str, *, structure: str = "Flat", levels: str = "", top: int = 3) -> str:
    level_line = f"Levels: {levels}\n" if levels else ""
    return f"""Option A
Structure: {structure}
{level_line}Top level: {top}
Values:
{values}
Best for: A list a person can scan.
Tradeoff: Hardware still needs examples.

Checklist
  A. Option count: Pass
  B. Mutual exclusivity: Pass
  C. Exhaustiveness: Pass
  D. Label clarity: Pass
  E. AI compatibility: Pass
  {f_line}

Chad test
  First try: yes.
  Hesitation: none.
  Jargon: none.
  Scroll: no.

Gaps
  - Shared mailboxes stay out of this list.
"""


FLAT_VALUES = """  1. New Access
  2. Change Access
  3. Remove Access"""

NESTED_VALUES = """  1. Access Change
    - Grant (parent: Access Change)
    - Remove (parent: Access Change)
    - Update (parent: Access Change)
  2. Hardware
  3. Software"""

ON_TRACK = "F. Other projection: On track — residue stays small."


class TestReplyBands(unittest.TestCase):
    def errors(self, body: str) -> list[str]:
        report = check_skill.Report()
        check_skill.lint_option(body, "A", "run", report)
        return report.errors

    def test_on_track_other_still_needs_a_reason(self) -> None:
        passing = option(ON_TRACK, FLAT_VALUES)
        self.assertEqual(self.errors(passing), [])

        bare = option("F. Other projection: On track", FLAT_VALUES)
        errors = self.errors(bare)
        self.assertTrue(any("F. Other projection needs an em-dash reason" in error for error in errors), errors)
        self.assertFalse(any("C. Exhaustiveness needs an em-dash reason" in error for error in errors), errors)

    def test_empty_child_group_does_not_fail_the_band(self) -> None:
        passing = option(ON_TRACK, NESTED_VALUES, structure="Nested", levels="2", top=3)
        self.assertEqual(self.errors(passing), [])

        short = NESTED_VALUES.replace("    - Update (parent: Access Change)\n", "")
        errors = self.errors(option(ON_TRACK, short, structure="Nested", levels="2", top=3))
        self.assertTrue(any("passes option count with a group of 2" in error for error in errors), errors)
        self.assertFalse(any("group of 0" in error for error in errors), errors)
        self.assertFalse(any("is not 1–3 words" in error for error in errors), errors)


class TestScoringAndSeed(unittest.TestCase):
    def test_a_missing_crosswalk_row_does_not_count_as_covered(self) -> None:
        observed = [
            {"source_system": "crm", "source_value": "US"},
            {"source_system": "erp", "source_value": "DE"},
        ]
        crosswalk = [{"source_system": "crm", "source_value": "US"}]
        self.assertFalse(ctx.coverage_ok(observed, crosswalk))
        self.assertEqual(ctx.coverage_fraction(observed, crosswalk), (1, 2))

    def test_a_deprecated_unmapped_row_does_not_displace_the_active_one(self) -> None:
        rows = [
            {"id": "UNMAPPED", "status": "active"},
            {"id": "UNMAPPED", "status": "deprecated"},
        ]
        self.assertTrue(ctx.explicit_unmapped(rows))

    def test_slug_scoring_returns_false_when_the_label_is_missing(self) -> None:
        self.assertFalse(ctx.deterministic([{"id": "paused", "sort_order": "10", "status": "active"}], "slug", {}))

    def test_omitted_csv_columns_stay_in_place(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            values = folder / "values.csv"
            crosswalk = folder / "crosswalk.csv"
            write_csv(
                values,
                ["id", "label", "sort_order", "parent_id", "status"],
                [{"id": "a", "label": "Alpha", "sort_order": "10", "parent_id": "", "status": "active"}],
            )
            write_csv(
                crosswalk,
                ["source_system", "source_value", "target_id", "match_type"],
                [{"source_system": "crm", "source_value": "Alpha", "target_id": "a", "match_type": "exact"}],
            )
            rendered = ingest.render(values, crosswalk, "seed")
        self.assertIn("VALUES ('a', 'Alpha', 10, '', NULL, 'active');", rendered)
        self.assertIn("VALUES ('crm', 'Alpha', 'a', 'exact', NULL);", rendered)


class TestLinksMarkersAndTypes(unittest.TestCase):
    def test_fenced_and_absolute_links_are_not_files(self) -> None:
        path = REPO / "tests" / "_link_probe.md"
        path.write_text(
            "See [gone](missing-target.md).\n\n"
            "Mail [me](mailto:ada@example.com) and web [web](https://example.com/missing) "
            "and [section](#missing-target).\n\n"
            "```\n[fenced](fenced-missing.md)\n```\n",
            encoding="utf-8",
        )
        try:
            report = check_skill.Report()
            check_skill.check_links(report)
        finally:
            path.unlink(missing_ok=True)
        text = "\n".join(report.errors)
        self.assertIn("tests/_link_probe.md links to missing missing-target.md", text)
        self.assertNotIn("fenced-missing.md", text)
        self.assertNotIn("mailto:", text)
        self.assertNotIn("https://example.com", text)
        self.assertNotIn("links to missing #missing-target", text)

    def test_no_currency_code_is_banned_outside_the_context_skill(self) -> None:
        marker = "X" * 3
        path = REPO / "tests" / f"_{marker}_probe.md"
        path.write_text(f"The draft marker {marker} is still banned in taxonomy files.\n", encoding="utf-8")
        try:
            report = check_skill.Report()
            check_skill.check_forbidden(report)
        finally:
            path.unlink(missing_ok=True)
        text = "\n".join(report.errors)
        self.assertIn(f"tests/_{marker}_probe.md contains '{marker}'", text)
        self.assertNotIn(f"mece-context/evals/iso-4217/okf/values/{marker.lower()}.md", text)

    def test_frontmatter_limits_fail_closed(self) -> None:
        parsed = check_skill.Report()
        meta, body = check_skill.parse_frontmatter((check_skill.SKILL_DIR / "SKILL.md").read_text(encoding="utf-8"), parsed)
        self.assertEqual(parsed.errors, [])

        def errors_for(mutated: dict) -> list[str]:
            report = check_skill.Report()
            check_skill.check_frontmatter(mutated, body, report)
            return report.errors

        at_name_limit = copy.deepcopy(meta)
        at_name_limit["name"] = "a" * 64
        over_name_limit = copy.deepcopy(meta)
        over_name_limit["name"] = "a" * 65
        self.assertFalse(any("longer than 64" in error for error in errors_for(at_name_limit)))
        self.assertTrue(any("longer than 64" in error for error in errors_for(over_name_limit)))

        at_description_limit = copy.deepcopy(meta)
        at_description_limit["description"] = "x" * 1024
        over_description_limit = copy.deepcopy(meta)
        over_description_limit["description"] = "x" * 1025
        self.assertFalse(any("limit is 1024" in error for error in errors_for(at_description_limit)))
        self.assertTrue(any("description is 1025 characters" in error for error in errors_for(over_description_limit)))

        versioned = copy.deepcopy(meta)
        versioned["metadata"] = dict(meta["metadata"])
        versioned["metadata"]["version"] = "1.0"
        self.assertTrue(any("metadata.version is not semver" in error for error in errors_for(versioned)))

    def test_an_unknown_json_type_does_not_match_every_value(self) -> None:
        schema = {"type": ["string", "date"]}
        self.assertEqual(check_skill.validate_instance("text", schema, schema, "$"), [])
        errors = check_skill.validate_instance(1, schema, schema, "$")
        self.assertEqual(errors, ["$ expected ['string', 'date'], got int"])


class TestBriefGates(unittest.TestCase):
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

    def test_persona_coverage_and_flag_types_fail_closed(self) -> None:
        def unknown_persona(briefs: list[dict]) -> None:
            briefs[0]["personas"] = ["Sarah", "Pat"]

        def drop_chad(briefs: list[dict]) -> None:
            for brief in briefs:
                brief["personas"] = [persona for persona in brief["personas"] if persona != "Chad"]

        def empty(briefs: list[dict]) -> None:
            briefs.clear()

        def flag(name: str, value: object, brief_id: str = "thin-hr"):
            def mutate(briefs: list[dict]) -> None:
                expect = next(item["expect"] for item in briefs if item["id"] == brief_id)
                expect[name] = value

            return mutate

        cases = [
            ("persona is not in the roster", unknown_persona, "has unknown personas"),
            ("Chad is missing from every brief", drop_chad, "expected every persona"),
            ("the brief file is empty", empty, "must be a non-empty list"),
            ("json is a string", flag("json", "false"), "json must be boolean"),
            ("ai_check is not run or skip", flag("ai_check", "maybe"), "ai_check is invalid"),
            ("exhaustiveness is outside the vocabulary", flag("exhaustiveness", "sometimes"), "exhaustiveness is invalid"),
            ("state_machine is a string", flag("state_machine", "no"), "state_machine must be boolean"),
            ("lower_disruption is a string", flag("lower_disruption", "yes"), "lower_disruption must be boolean"),
            ("facets is a string", flag("facets", "yes"), "facets must be boolean"),
        ]
        for name, mutate, fragment in cases:
            with self.subTest(name=name):
                errors = self.errors_for(mutate)
                self.assertTrue(any(fragment in error for error in errors), errors)

    def test_migration_rows_keep_order_and_excluded_phrases_stay_out(self) -> None:
        briefs = json.loads((REPO / "evals" / "briefs.json").read_text(encoding="utf-8"))
        expect = next(brief["expect"] for brief in briefs if brief["id"] == "yes-no")
        text = (REPO / "evals" / "outputs" / "yes-no.md").read_text(encoding="utf-8")
        path = REPO / "tests" / "_reply_probe.md"

        def errors(body: str, used: dict) -> list[str]:
            path.write_text(body, encoding="utf-8")
            try:
                report = check_skill.Report()
                check_skill.lint_output(path, used, report)
                return report.errors
            finally:
                path.unlink(missing_ok=True)

        self.assertEqual(errors(text, expect), [])

        swapped = text.replace(
            "| Yes | Yes | kept |\n| No | No | kept |",
            "| No | No | kept |\n| Yes | Yes | kept |",
            1,
        )
        swapped_errors = errors(swapped, expect)
        self.assertTrue(any("old-to-new rows are" in error for error in swapped_errors), swapped_errors)

        banned = copy.deepcopy(expect)
        banned["must_exclude"] = [*expect["must_exclude"], "boolean"]
        banned_errors = errors(text, banned)
        self.assertTrue(any("unexpectedly contains 'boolean'" in error for error in banned_errors), banned_errors)


if __name__ == "__main__":
    unittest.main()
