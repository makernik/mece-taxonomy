"""Regression tests for gates the published fixtures never fail.

The skill checker accepts the worked replies, the eval packages, and the
taxonomy examples. These tests cover the rejections those fixtures never
trigger: a Pass outside the option-count band, a nested list whose child
names the wrong parent, an upstream package that ships a load, a brief that
generates after it was told to stop, and schema branches the examples do
not exercise.
"""

from __future__ import annotations

import copy
import csv
import importlib.util
import json
import re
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

VALUE_COLUMNS = ["id", "label", "sort_order", "definition", "parent_id", "status"]
CROSS_COLUMNS = ["source_system", "source_value", "target_id", "match_type", "note"]
EVENT_COLUMNS = ["list_id", "source_system", "source_value", "target_id", "reason", "detail"]


def write_csv(path: Path, columns: list[str], rows: list[dict[str, str]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def value(
    id_: str,
    label: str,
    order: str = "10",
    *,
    definition: str = "Defined.",
    status: str = "active",
) -> dict[str, str]:
    return {
        "id": id_,
        "label": label,
        "sort_order": order,
        "definition": definition,
        "parent_id": "",
        "status": status,
    }


def cross(system: str, literal: str, target: str, match: str, note: str = "") -> dict[str, str]:
    return {
        "source_system": system,
        "source_value": literal,
        "target_id": target,
        "match_type": match,
        "note": note,
    }


def option_body(
    *,
    structure: str = "Flat",
    levels: str | None = None,
    top: int | None = None,
    lines: list[str] | None = None,
    checks: list[str] | None = None,
    best: str = "Agents who already know the request.",
    tradeoff: str = "A time-boxed request has no label.",
    chad: list[str] | None = None,
    gaps: list[str] | None = None,
) -> str:
    if lines is None:
        lines = [
            "  1. New Access",
            "  2. Change Access",
            "  3. Remove Access",
        ]
    if top is None:
        top = sum(1 for line in lines if re.match(r"  \d+\. ", line))
    if checks is None:
        checks = [
            "  A. Option count: Pass",
            "  B. Mutual exclusivity: Pass",
            "  C. Exhaustiveness: Pass",
            "  D. Label clarity: Pass",
            "  E. AI compatibility: Pass",
            "  F. Other projection: On track — residue stays small.",
        ]
    if chad is None:
        chad = [
            "  First try: yes.",
            "  Hesitation: none.",
            "  Jargon: none.",
            "  Scroll: no.",
        ]
    if gaps is None:
        gaps = ["  - Temporary access stays out of scope."]
    parts = [f"Structure: {structure}"]
    if levels is not None:
        parts.append(f"Levels: {levels}")
    parts.append(f"Top level: {top}")
    parts.append("Values:")
    parts.extend(lines)
    parts.append(f"Best for: {best}")
    parts.append(f"Tradeoff: {tradeoff}")
    parts.append("Checklist")
    parts.extend(checks)
    parts.append("Chad test")
    parts.extend(chad)
    parts.append("Gaps")
    parts.extend(gaps)
    return "\n".join(parts) + "\n"


def nested_lines() -> list[str]:
    return [
        "  1. Something Broke",
        "    - Plant Equipment (parent: Something Broke)",
        "    - Line Software (parent: Something Broke)",
        "    - Shift Data (parent: Something Broke)",
        "  2. Access Change",
        "    - Grant More Access (parent: Access Change)",
        "    - Change The Access (parent: Access Change)",
        "    - Remove Old Access (parent: Access Change)",
        "  3. How-to Question",
    ]


class TestOptionLint(unittest.TestCase):
    def errors(self, body: str, ai: str = "run") -> list[str]:
        report = check_skill.Report()
        check_skill.lint_option(body, "A", ai, report)
        return report.errors

    def test_flat_nested_and_boolean_options_pass(self) -> None:
        self.assertEqual(self.errors(option_body()), [])
        self.assertEqual(self.errors(option_body(structure="Nested", levels="2", lines=nested_lines())), [])
        boolean = option_body(
            lines=["  1. Yes", "  2. No"],
            checks=[
                "  A. Option count: Pass — boolean control, not a short dropdown.",
                "  B. Mutual exclusivity: Pass",
                "  C. Exhaustiveness: Pass",
                "  D. Label clarity: Pass",
                "  E. AI compatibility: Skipped — AI use was set to no.",
                "  F. Other projection: On track — a boolean has no Other value.",
            ],
        )
        self.assertEqual(self.errors(boolean, ai="skip"), [])

    def test_structure_count_and_parents_fail_closed(self) -> None:
        cases = [
            ("flat sets levels", option_body(levels="2"), "flat option should not set Levels"),
            (
                "nested levels are not 2",
                option_body(structure="Nested", levels="02", lines=nested_lines()),
                "nested option needs Levels: 2",
            ),
            (
                "nested omits levels",
                option_body(structure="Nested", lines=nested_lines()),
                "nested option needs Levels: 2",
            ),
            (
                "nested has no children",
                option_body(structure="Nested", levels="2"),
                "is nested and has no children",
            ),
            (
                "flat has children",
                option_body(
                    lines=[
                        "  1. Access Change",
                        "    - Grant More Access (parent: Access Change)",
                        "    - Change The Access (parent: Access Change)",
                        "    - Remove Old Access (parent: Access Change)",
                    ]
                ),
                "is flat and has children",
            ),
            (
                "numbering skips",
                option_body(lines=["  1. New Access", "  3. Remove Access"]),
                "value numbering skipped 3",
            ),
            (
                "label is four words",
                option_body(lines=["  1. Brand New Account Access", "  2. Change Access", "  3. Remove Access"]),
                "is not 1–3 words",
            ),
            (
                "top level names a parent",
                option_body(lines=["  1. New Access (parent: Root)", "  2. Change Access", "  3. Remove Access"]),
                "names a parent",
            ),
            (
                "child names the wrong parent",
                option_body(
                    structure="Nested",
                    levels="2",
                    lines=[
                        "  1. Access Change",
                        "    - Grant More Access (parent: Something Broke)",
                        "    - Change The Access (parent: Access Change)",
                        "    - Remove Old Access (parent: Access Change)",
                    ],
                ),
                "sits under Access Change",
            ),
            (
                "child comes before a parent",
                option_body(
                    structure="Nested",
                    levels="2",
                    lines=[
                        "    - Grant More Access (parent: Access Change)",
                        "  1. Access Change",
                    ],
                ),
                "has no top-level parent above it",
            ),
            (
                "child does not name a parent",
                option_body(
                    structure="Nested",
                    levels="2",
                    lines=[
                        "  1. Access Change",
                        "    - Grant",
                        "    - Change",
                        "    - Remove",
                    ],
                ),
                "does not name a parent",
            ),
            (
                "value line is unreadable",
                option_body(lines=["  1. New Access", "  Equipment", "  3. Remove Access"]),
                "unreadable value line",
            ),
            (
                "top level count disagrees",
                option_body(top=4),
                "top level says 4 and lists 3",
            ),
            (
                "two structure lines",
                option_body() + "Structure: Nested\n",
                "should have one Structure line, found 2",
            ),
        ]
        for name, body, fragment in cases:
            with self.subTest(name=name):
                errors = self.errors(body)
                self.assertTrue(any(fragment in error for error in errors), errors)

    def test_pass_band_reasons_and_ai_skip_fail_closed(self) -> None:
        def with_checks(replacements: dict[str, str]) -> str:
            checks = [
                "  A. Option count: Pass",
                "  B. Mutual exclusivity: Pass",
                "  C. Exhaustiveness: Pass",
                "  D. Label clarity: Pass",
                "  E. AI compatibility: Pass",
                "  F. Other projection: On track — residue stays small.",
            ]
            checks = [replacements.get(line[:3], line) for line in checks]
            return option_body(checks=checks)

        seven = [f"  {index}. Label{index}" for index in range(1, 8)]
        pair = option_body(
            lines=["  1. Yes", "  2. No"],
            checks=[
                "  A. Option count: Pass — two answers.",
                "  B. Mutual exclusivity: Pass",
                "  C. Exhaustiveness: Pass",
                "  D. Label clarity: Pass",
                "  E. AI compatibility: Pass",
                "  F. Other projection: On track — residue stays small.",
            ],
        )
        named = with_checks({"  B": '  B. Mutual exclusivity: Fail — "New Access" versus "Change Access".'})
        cases = [
            ("seven values pass", option_body(lines=seven), "run", "passes option count with 7 top-level values"),
            (
                "child group of two passes",
                option_body(
                    structure="Nested",
                    levels="2",
                    lines=[
                        "  1. Access Change",
                        "    - Grant Access (parent: Access Change)",
                        "    - Remove Access (parent: Access Change)",
                    ],
                ),
                "run",
                "passes option count with a group of 2",
            ),
            ("two values pass without saying boolean", pair, "run", "two-value Pass must say it is a boolean control"),
            ("review has no reason", with_checks({"  C": "  C. Exhaustiveness: Review"}), "run", "needs an em-dash reason"),
            (
                "overlap fail does not name the pair",
                with_checks({"  B": "  B. Mutual exclusivity: Fail — they overlap."}),
                "run",
                "should name the pair",
            ),
            ("ai check was not skipped", option_body(), "skip", "should skip AI compatibility"),
            (
                "ai check was skipped",
                with_checks({"  E": "  E. AI compatibility: Skipped — AI use was set to no."}),
                "run",
                "skipped AI compatibility",
            ),
            ("chad line is missing", option_body(chad=["  Hesitation: none.", "  Jargon: none.", "  Scroll: no."]), "run", "missing Chad test First try"),
            ("no gap is listed", option_body(gaps=[]), "run", "lists no gaps"),
            ("best for is blank", option_body(best=""), "run", "is missing Best for"),
            ("tradeoff is blank", option_body(tradeoff=""), "run", "is missing Tradeoff"),
        ]
        for name, body, ai, fragment in cases:
            with self.subTest(name=name):
                errors = self.errors(body, ai)
                self.assertTrue(any(fragment in error for error in errors), errors)
        self.assertFalse(any("should name the pair" in error for error in self.errors(named)), self.errors(named))


class TestReplyGates(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        briefs = json.loads((REPO / "evals" / "briefs.json").read_text(encoding="utf-8"))
        cls.expect = next(brief["expect"] for brief in briefs if brief["id"] == "yes-no")
        cls.yes_no = (REPO / "evals" / "outputs" / "yes-no.md").read_text(encoding="utf-8")
        cls.access = next(brief["expect"] for brief in briefs if brief["id"] == "access-request-pass")
        cls.access_text = (REPO / "evals" / "outputs" / "access-request-pass.md").read_text(encoding="utf-8")

    def errors(self, text: str, expect: dict | None = None) -> list[str]:
        path = REPO / "evals" / "outputs" / "_probe_output.md"
        path.write_text(text, encoding="utf-8")
        try:
            report = check_skill.Report()
            check_skill.lint_output(path, self.expect if expect is None else expect, report)
            return report.errors
        finally:
            path.unlink(missing_ok=True)

    def test_published_yes_no_reply_passes(self) -> None:
        self.assertEqual(self.errors(self.yes_no), [])

    def test_reply_shape_fails_closed(self) -> None:
        head, sep, tail = self.yes_no.partition("\n## Recommendation\n")
        recommendation, sep2, rest = tail.partition("\n## ")
        omitted = head + sep + recommendation.replace("Option B", "the second list") + sep2 + rest
        lettered = self.yes_no.replace("Option B\n", "Option C\n", 1)
        defaults = self.yes_no.replace(
            "**Defaults used.** Hierarchy either, Audience both, AI use unsure, Maturity new.",
            "**Defaults used.** none",
        )
        invented = self.yes_no.replace("| kept |", "| invented |")
        unclassified = self.yes_no.replace("classification", "taxonomy-kind")
        expect = copy.deepcopy(self.expect)
        stage = copy.deepcopy(self.expect)
        stage["state_machine"] = True
        present = copy.deepcopy(self.expect)
        present["exhaustiveness"] = "domain-present"
        confirmed = copy.deepcopy(self.expect)
        confirmed["exhaustiveness"] = "confirmed"
        disruption = copy.deepcopy(self.expect)
        disruption["lower_disruption"] = True
        absent = copy.deepcopy(self.expect)
        absent["must_include"] = ["this phrase is absent"]
        decompose = copy.deepcopy(self.expect)
        decompose["control"] = "decompose"
        access_expect = copy.deepcopy(self.access)
        applied = self.access_text.replace(
            "**Defaults used.** None. The brief set hierarchy, audience, AI use, and maturity.",
            "**Defaults used.** Hierarchy either.",
        )

        cases = [
            ("names a persona", self.yes_no + "\nSarah reviewed the list.\n", None, "names Sarah"),
            ("keeps a placeholder", self.yes_no + "\n[Field name]\n", None, "still has placeholder [Field name]"),
            ("skips option B", lettered, None, "option letters are"),
            ("recommendation drops an option", omitted, None, "recommendation omits Option B"),
            ("status is not proposed", self.yes_no.replace("**Status.** Proposed", "**Status.** Signed off"), None, "status is not Proposed"),
            ("defaults line says none", defaults, None, "defaults line says none"),
            ("migration note is outside the vocabulary", invented, None, "notes outside the contract"),
            ("required phrase is missing", self.yes_no, absent, "is missing 'this phrase is absent'"),
            ("does not say classification", unclassified, None, "does not say the field is a classification"),
            ("state machine does not say stage", self.yes_no, stage, "does not treat the field as stages"),
            ("present domain is called limited", self.yes_no, present, "calls a present domain limited"),
            ("confirmation is not confirmed", self.yes_no, confirmed, "does not record a confirmed domain"),
            ("lower disruption is missing", self.yes_no, disruption, "missing the lower-disruption option"),
            ("control phrase is missing", self.yes_no, decompose, "missing the control phrase 'doing too much'"),
            ("none-defaults line still applies a flag", applied, access_expect, "defaults line still applies either"),
        ]
        for name, text, override, fragment in cases:
            with self.subTest(name=name):
                errors = self.errors(text, override)
                self.assertTrue(any(fragment in error for error in errors), errors)
        self.assertEqual(self.errors(self.access_text, access_expect), [])


class TestBriefStops(unittest.TestCase):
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

    def test_stop_rules_reject_a_generated_ask_and_an_unbacked_include(self) -> None:
        def brief(briefs: list[dict], brief_id: str) -> dict:
            return next(item for item in briefs if item["id"] == brief_id)

        def ask_generates(briefs: list[dict]) -> None:
            brief(briefs, "empty-brief")["expect"]["generates_options"] = True

        def blocked_note(briefs: list[dict]) -> None:
            brief(briefs, "empty-brief")["expect"]["decision_note"] = "proposed"

        def missing_option(briefs: list[dict]) -> None:
            brief(briefs, "decide-missing")["expect"]["mode"] = "draft"

        def output_without_generation(briefs: list[dict]) -> None:
            brief(briefs, "decide-missing")["expect"]["output"] = "evals/outputs/yes-no.md"

        def refuse_elsewhere(briefs: list[dict]) -> None:
            brief(briefs, "fifty-five-values")["expect"]["mode"] = "draft"

        def include_without_file(briefs: list[dict]) -> None:
            brief(briefs, "thin-hr")["expect"]["must_include"] = ["a phrase with no file"]

        def wide_bounds(briefs: list[dict]) -> None:
            brief(briefs, "servicenow-category")["expect"]["max_options"] = 4

        def duplicate(briefs: list[dict]) -> None:
            briefs.append(copy.deepcopy(brief(briefs, "yes-no")))

        cases = [
            ("ask mode generates", ask_generates, "ask mode still generates"),
            ("blocked run writes a note", blocked_note, "blocked run still writes a note"),
            ("missing option does not stop", missing_option, "missing option should stop generation"),
            ("output is set on a blocked run", output_without_generation, "output is set but nothing is generated"),
            ("refuse_full_list leaves decompose", refuse_elsewhere, "refuse_full_list is only for decompose"),
            ("include strings have no output file", include_without_file, "sets include or exclude strings without an output file"),
            ("option bounds leave 2–3", wide_bounds, "option bounds must be within 2–3"),
            ("brief id repeats", duplicate, "duplicate brief id yes-no"),
        ]
        for name, mutate, fragment in cases:
            with self.subTest(name=name):
                errors = self.errors_for(mutate)
                self.assertTrue(any(fragment in error for error in errors), errors)


class TestPackagePaths(unittest.TestCase):
    def skill(self, path: str, layer: str, *, steward: bool = False) -> str:
        text = f"Path: {path}\nLayer: {layer}\nId style: short-code\n"
        if steward:
            text += "Steward: Ada\n"
        return text

    def write_load(self, folder: Path, layer: str, *, ingest_text: str | None = None, sort: str = "10") -> None:
        values = [value("a", "Alpha", sort), value("UNMAPPED", "Unmapped", "9000")]
        rows = [cross("crm", "Alpha", "a", "exact")]
        write_csv(folder / "values.csv", VALUE_COLUMNS, values)
        write_csv(folder / "crosswalk.csv", CROSS_COLUMNS, rows)
        (folder / "ddl.sql").write_text(
            f"-- {layer}\nCREATE TABLE sample_code (\n);\nCREATE TABLE sample_crosswalk (\n);\n",
            encoding="utf-8",
        )
        rendered = ""
        if sort == "10":
            rendered = ingest.render(folder / "values.csv", folder / "crosswalk.csv", "sample")
        (folder / "ingest.sql").write_text(rendered if ingest_text is None else ingest_text, encoding="utf-8")

    def errors(self, folder: Path, meta: dict, skill: str) -> list[str]:
        found: list[str] = []
        ctx.check_package_files(folder, meta, skill, found)
        return found

    def test_each_path_accepts_its_own_package(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            upstream = root / "upstream"
            upstream.mkdir()
            (upstream / "ticket.md").write_text("\n".join(ctx.TICKET_HEADINGS) + "\n", encoding="utf-8")
            (upstream / "agenda.md").write_text("\n".join(ctx.AGENDA_HEADINGS) + "\n", encoding="utf-8")
            self.assertEqual(
                self.errors(
                    upstream,
                    {"id": "sample", "path": "upstream", "agenda": True},
                    self.skill("upstream", "Staging or raw"),
                ),
                [],
            )

            source = root / "source"
            source.mkdir()
            self.write_load(source, "Raw vault")
            self.assertEqual(
                self.errors(
                    source,
                    {"id": "sample", "path": "source-aligned", "table_prefix": "sample"},
                    self.skill("source-aligned", "Raw vault"),
                ),
                [],
            )

            rules = root / "rules"
            rules.mkdir()
            self.write_load(rules, "Business vault")
            self.assertEqual(
                self.errors(
                    rules,
                    {"id": "sample", "path": "business-rules", "table_prefix": "sample"},
                    self.skill("business-rules", "Business vault", steward=True),
                ),
                [],
            )

    def test_path_rules_fail_closed(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)

            def upstream(name: str) -> tuple[Path, dict, str]:
                folder = root / name
                folder.mkdir()
                (folder / "ticket.md").write_text("\n".join(ctx.TICKET_HEADINGS) + "\n", encoding="utf-8")
                return folder, {"id": "sample", "path": "upstream"}, self.skill("upstream", "Staging or raw")

            no_ticket, meta, skill = upstream("no-ticket")
            (no_ticket / "ticket.md").unlink()
            dropped = [heading for heading in ctx.TICKET_HEADINGS if heading != "## Rollback"]
            partial, partial_meta, partial_skill = upstream("partial-ticket")
            (partial / "ticket.md").write_text("\n".join(dropped) + "\n", encoding="utf-8")
            loaded, loaded_meta, loaded_skill = upstream("loaded")
            (loaded / "ddl.sql").write_text("CREATE TABLE sample_code (\n);\n", encoding="utf-8")
            steward, steward_meta, _skill = upstream("steward")
            undeclared, undeclared_meta, undeclared_skill = upstream("agenda")
            (undeclared / "agenda.md").write_text("\n".join(ctx.AGENDA_HEADINGS) + "\n", encoding="utf-8")
            incomplete, incomplete_meta, incomplete_skill = upstream("incomplete-agenda")
            incomplete_meta["agenda"] = True
            (incomplete / "agenda.md").write_text("# Agenda\n\n## Purpose\n", encoding="utf-8")
            missing_path, missing_meta, missing_skill = upstream("missing-path")

            source = root / "source"
            source.mkdir()
            self.write_load(source, "Business vault")
            rules = root / "rules"
            rules.mkdir()
            self.write_load(rules, "Raw vault")
            drifted = root / "drifted"
            drifted.mkdir()
            self.write_load(drifted, "Raw vault", ingest_text="-- edited\n")
            broken = root / "broken"
            broken.mkdir()
            self.write_load(broken, "Raw vault", sort="10.5")
            ticketed = root / "ticketed"
            ticketed.mkdir()
            self.write_load(ticketed, "Raw vault")
            (ticketed / "ticket.md").write_text("\n".join(ctx.TICKET_HEADINGS) + "\n", encoding="utf-8")
            renamed = root / "renamed"
            renamed.mkdir()
            self.write_load(renamed, "Raw vault")
            (renamed / "ddl.sql").write_text("-- Raw vault\nCREATE TABLE other_code (\n);\n", encoding="utf-8")

            cases = [
                ("upstream has no ticket", no_ticket, meta, skill, "ticket is incomplete"),
                ("ticket omits rollback", partial, partial_meta, partial_skill, "ticket is incomplete"),
                ("upstream ships a load", loaded, loaded_meta, loaded_skill, "upstream package includes a load"),
                ("upstream names a steward", steward, steward_meta, self.skill("upstream", "Staging or raw", steward=True), "upstream package names a steward"),
                ("agenda was not declared", undeclared, undeclared_meta, undeclared_skill, "has an agenda it did not declare"),
                ("agenda is incomplete", incomplete, incomplete_meta, incomplete_skill, "agenda is incomplete"),
                ("skill output omits the path", missing_path, missing_meta, "Id style: short-code\nLayer: Staging or raw\n", "missing path, layer, or id style"),
                (
                    "source-aligned names a steward",
                    source,
                    {"id": "sample", "path": "source-aligned", "table_prefix": "sample"},
                    self.skill("source-aligned", "Raw vault", steward=True),
                    "source-aligned output names a steward",
                ),
                (
                    "source-aligned ddl names the wrong layer",
                    source,
                    {"id": "sample", "path": "source-aligned", "table_prefix": "sample"},
                    self.skill("source-aligned", "Raw vault"),
                    "does not name the source-aligned layer",
                ),
                (
                    "business-rules omits the steward",
                    rules,
                    {"id": "sample", "path": "business-rules", "table_prefix": "sample"},
                    self.skill("business-rules", "Business vault"),
                    "is missing the steward line",
                ),
                (
                    "business-rules ddl names the wrong layer",
                    rules,
                    {"id": "sample", "path": "business-rules", "table_prefix": "sample"},
                    self.skill("business-rules", "Business vault", steward=True),
                    "does not name the business-rules layer",
                ),
                (
                    "ingest sql was edited",
                    drifted,
                    {"id": "sample", "path": "source-aligned", "table_prefix": "sample"},
                    self.skill("source-aligned", "Raw vault"),
                    "ingest.sql does not match ingest.py",
                ),
                (
                    "ingest rejects a fractional sort",
                    broken,
                    {"id": "sample", "path": "source-aligned", "table_prefix": "sample"},
                    self.skill("source-aligned", "Raw vault"),
                    "ingest.py failed",
                ),
                (
                    "load package includes a ticket",
                    ticketed,
                    {"id": "sample", "path": "source-aligned", "table_prefix": "sample"},
                    self.skill("source-aligned", "Raw vault"),
                    "load package includes a source ticket",
                ),
                (
                    "ddl table name drifted",
                    renamed,
                    {"id": "sample", "path": "source-aligned", "table_prefix": "sample"},
                    self.skill("source-aligned", "Raw vault"),
                    "DDL names drifted",
                ),
            ]
            for name, folder, meta, text, fragment in cases:
                with self.subTest(name=name):
                    errors = self.errors(folder, meta, text)
                    self.assertTrue(any(fragment in error for error in errors), errors)


class TestSkillRows(unittest.TestCase):
    def errors_for(
        self,
        values: list[dict[str, str]],
        crosswalk: list[dict[str, str]],
        *,
        events: list[dict[str, str]] | None = None,
        event_columns: list[str] | None = None,
        coverage: str | None = None,
    ) -> list[str]:
        asset = (ctx.ASSETS / "coverage.sql").read_text(encoding="utf-8")
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            write_csv(folder / "dq-events.csv", event_columns or EVENT_COLUMNS, events or [])
            (folder / "coverage.sql").write_text(
                coverage if coverage is not None else f"-- Scenario: sample\n{asset}",
                encoding="utf-8",
            )
            found: list[str] = []
            ctx.check_skill_rows(
                folder,
                {"id": "sample", "id_style": "slug", "list_id": "sample-list"},
                values,
                crosswalk,
                [{"source_system": row["source_system"], "source_value": row["source_value"]} for row in crosswalk],
                {},
                found,
            )
            return found

    def exact_rows(self) -> tuple[list[dict[str, str]], list[dict[str, str]]]:
        return (
            [value("a", "Alpha", "10"), value("UNMAPPED", "Unmapped", "9000")],
            [cross("crm", "Alpha", "a", "exact")],
        )

    def test_exact_only_rows_allow_an_empty_event_file(self) -> None:
        values, rows = self.exact_rows()
        self.assertEqual(self.errors_for(values, rows), [])

    def test_definition_sort_header_and_scenario_line_fail_closed(self) -> None:
        values, rows = self.exact_rows()
        blank = [value("a", "Alpha", "10", definition=""), value("UNMAPPED", "Unmapped", "9000")]
        padded = [
            value("a", "Alpha", "10"),
            value("b", "Beta", "010"),
            value("UNMAPPED", "Unmapped", "9000"),
        ]
        residue = [cross("crm", "", "UNMAPPED", "unmapped", "blank")]
        event = {
            "list_id": "sample-list",
            "source_system": "crm",
            "source_value": "",
            "target_id": "UNMAPPED",
            "reason": "unmapped",
            "detail": "blank",
        }
        swapped = ["source_system", "list_id", "source_value", "target_id", "reason", "detail"]
        with_residue = values + []
        cases = [
            ("blank definition", blank, rows, None, None, None, "is missing text"),
            ("padded sort collides", padded, rows + [cross("erp", "Beta", "b", "exact")], None, None, None, "sort_order values repeat"),
            (
                "event columns are reordered",
                with_residue,
                rows[:1] + residue,
                [event],
                swapped,
                None,
                "dq-events columns drifted",
            ),
            ("coverage sql has no scenario line", values, rows, None, None, (ctx.ASSETS / "coverage.sql").read_text(encoding="utf-8"), "coverage.sql is missing its scenario line"),
        ]
        for name, used_values, used_rows, events, columns, coverage, fragment in cases:
            with self.subTest(name=name):
                errors = self.errors_for(used_values, used_rows, events=events, event_columns=columns, coverage=coverage)
                self.assertTrue(any(fragment in error for error in errors), errors)
                if name == "event columns are reordered":
                    self.assertFalse(any("do not match the residue rows" in error for error in errors), errors)


class TestFrontmatterAndSchema(unittest.TestCase):
    def test_published_frontmatter_passes_and_mutations_fail(self) -> None:
        text = (check_skill.SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
        parsed = check_skill.Report()
        meta, body = check_skill.parse_frontmatter(text, parsed)
        self.assertEqual(parsed.errors, [])
        report = check_skill.Report()
        check_skill.check_frontmatter(meta, body, report)
        self.assertEqual(report.errors, [])

        leaked = check_skill.Report()
        check_skill.check_frontmatter(meta, body + "\nSee [leak](../secret.md).\n", leaked)
        self.assertTrue(any("not one level deep" in error for error in leaked.errors), leaked.errors)

        licensed = copy.deepcopy(meta)
        licensed["license"] = "MIT"
        report = check_skill.Report()
        check_skill.check_frontmatter(licensed, body, report)
        self.assertTrue(any("license must be Apache-2.0" in error for error in report.errors), report.errors)

        named = copy.deepcopy(meta)
        named["name"] = "mece-context"
        report = check_skill.Report()
        check_skill.check_frontmatter(named, body, report)
        self.assertTrue(any("does not match the folder" in error for error in report.errors), report.errors)

        described = copy.deepcopy(meta)
        described["description"] = meta["description"].replace("Chad", "the reviewer")
        report = check_skill.Report()
        check_skill.check_frontmatter(described, body, report)
        self.assertTrue(any("trigger phrase 'Chad'" in error for error in report.errors), report.errors)

        versioned = copy.deepcopy(meta)
        versioned["metadata"] = dict(meta["metadata"])
        versioned["metadata"]["version"] = "9.9.9"
        report = check_skill.Report()
        check_skill.check_frontmatter(versioned, body, report)
        self.assertTrue(any("CHANGELOG.md starts at 1.0.0" in error for error in report.errors), report.errors)

    def test_frontmatter_fence_rejects_bad_shape(self) -> None:
        def errors(text: str) -> list[str]:
            report = check_skill.Report()
            check_skill.parse_frontmatter(text, report)
            return report.errors

        self.assertTrue(any("does not start" in error for error in errors("name: mece-taxonomy\n")))
        self.assertTrue(any("is not closed" in error for error in errors("---\nname: mece-taxonomy\n")))
        indented = "---\nname: mece-taxonomy\n\tbad: x\n---\n\nBody\n"
        self.assertTrue(any("indent is not two spaces" in error for error in errors(indented)))
        orphan = "---\n  author: Ada\n---\n\nBody\n"
        self.assertTrue(any("has no parent" in error for error in errors(orphan)))
        empty = "---\nmetadata:\n  author:\n---\n\nBody\n"
        self.assertTrue(any("needs a string value" in error for error in errors(empty)))
        report = check_skill.Report()
        data, body = check_skill.parse_frontmatter("---\nname: mece-taxonomy\nmetadata:\n  author: Nik\n---\n\nBody\n", report)
        self.assertEqual(report.errors, [])
        self.assertEqual(data["metadata"]["author"], "Nik")
        self.assertEqual(body, "\nBody\n")

    def test_forbidden_marker_is_reported_outside_the_checker(self) -> None:
        token = "to" + "do"
        path = REPO / "tests" / "_forbidden_probe.md"
        path.write_text(f"This is a {token} item\n", encoding="utf-8")
        try:
            report = check_skill.Report()
            check_skill.check_forbidden(report)
        finally:
            path.unlink(missing_ok=True)
        self.assertTrue(any("_forbidden_probe.md" in error and token in error for error in report.errors), report.errors)

    def test_draft_2020_12_branches_the_examples_skip(self) -> None:
        root = {"$defs": {"name": {"type": "string"}}, "$ref": "#/$defs/name", "minLength": 3}
        self.assertEqual(check_skill.validate_instance("abcd", root, root, "$"), [])
        short = check_skill.validate_instance("ab", root, root, "$")
        self.assertTrue(any("shorter than 3" in error for error in short), short)

        choice = {"if": {"type": "string"}, "then": {"minLength": 2}, "else": {"type": "integer"}}
        self.assertTrue(check_skill.validate_instance("a", choice, choice, "$"))
        self.assertEqual(check_skill.validate_instance("ab", choice, choice, "$"), [])
        self.assertEqual(check_skill.validate_instance(1, choice, choice, "$"), [])
        rejected = check_skill.validate_instance(True, choice, choice, "$")
        self.assertTrue(any("expected integer" in error for error in rejected), rejected)

        report = check_skill.Report()
        check_skill.walk_keywords({"else": {"pattern": "^"}}, "#", report)
        self.assertTrue(any("unsupported keyword pattern" in error for error in report.errors), report.errors)
        self.assertFalse(any("unsupported keyword else" in error for error in report.errors), report.errors)

        with self.assertRaises(ValueError) as external:
            check_skill.resolve_ref("https://example.com/schema", {})
        self.assertIn("only internal", str(external.exception))
        with self.assertRaises(ValueError) as scalar:
            check_skill.resolve_ref("#/$defs/name", {"$defs": {"name": "string"}})
        self.assertIn("does not point at a schema object", str(scalar.exception))

        duplicate = check_skill.tree_errors(
            {
                "structure": "flat",
                "values": [
                    {"id": "a", "parent": None, "children": []},
                    {"id": "a", "parent": None, "children": []},
                ],
            }
        )
        self.assertEqual(duplicate, ["duplicate id a"])
        mismatch = check_skill.tree_errors(
            {
                "structure": "nested",
                "values": [
                    {
                        "id": "a",
                        "parent": None,
                        "children": [{"id": "b", "parent": "nope", "children": []}],
                    }
                ],
            }
        )
        self.assertTrue(any("does not match 'a'" in error for error in mismatch), mismatch)
        self.assertIn(
            "nested document has no children",
            check_skill.tree_errors(
                {"structure": "nested", "values": [{"id": "a", "parent": None, "children": []}]}
            ),
        )
        self.assertIn(
            "flat document has children",
            check_skill.tree_errors(
                {
                    "structure": "flat",
                    "values": [
                        {
                            "id": "a",
                            "parent": None,
                            "children": [{"id": "b", "parent": "a", "children": []}],
                        }
                    ],
                }
            ),
        )
        self.assertEqual(check_skill.tree_errors({"structure": "flat", "values": ["nope"]}), [])


if __name__ == "__main__":
    unittest.main()
