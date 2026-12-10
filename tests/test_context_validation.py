"""Regression tests for mece-context row checks and the taxonomy schema.

The package checker scores valid fixtures. These tests cover the rejections
those fixtures never trigger: a mapped row aimed at UNMAPPED, a residue row
aimed at a real id, a deprecated target, a blank literal dropped from the
data-quality events, an official code missing from a short-code list, and a
taxonomy document with no values.
"""

from __future__ import annotations

import copy
import csv
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))

import check_mece_context as ctx  # noqa: E402
import check_skill  # noqa: E402

META = {
    "id": "sample",
    "id_style": "slug",
    "list_id": "sample-list",
}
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
    parent: str = "",
    status: str = "active",
) -> dict[str, str]:
    return {
        "id": id_,
        "label": label,
        "sort_order": order,
        "definition": definition,
        "parent_id": parent,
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


def event(system: str, literal: str, target: str, reason: str, detail: str = "") -> dict[str, str]:
    return {
        "list_id": META["list_id"],
        "source_system": system,
        "source_value": literal,
        "target_id": target,
        "reason": reason,
        "detail": detail,
    }


def base_values() -> list[dict[str, str]]:
    return [
        value("a", "Alpha", "10"),
        value("b", "Beta", "20", parent="a"),
        value("old", "Old", "30", status="deprecated"),
        value("UNMAPPED", "Unmapped", "9000"),
    ]


def base_crosswalk() -> list[dict[str, str]]:
    return [
        cross("crm", "Alpha", "a", "exact"),
        cross("crm", "Beta", "b", "many-to-one", "same state"),
        cross("erp", "Old name", "a", "synonym", "renamed"),
        cross("crm", "Other", "UNMAPPED", "unmapped", "residue"),
        cross("erp", "Split", "UNMAPPED", "one-to-many", "a or b"),
        cross("file", "", "UNMAPPED", "unmapped", "blank"),
    ]


def base_events() -> list[dict[str, str]]:
    return [
        event("crm", "Other", "UNMAPPED", "unmapped", "residue"),
        event("erp", "Split", "UNMAPPED", "one-to-many", "a or b"),
        event("file", "", "UNMAPPED", "unmapped", "blank"),
    ]


def observed_of(rows: list[dict[str, str]]) -> list[dict[str, str]]:
    return [{"source_system": row["source_system"], "source_value": row["source_value"]} for row in rows]


class TestSkillRows(unittest.TestCase):
    def errors_for(
        self,
        values: list[dict[str, str]],
        crosswalk: list[dict[str, str]],
        *,
        observed: list[dict[str, str]] | None = None,
        events: list[dict[str, str]] | None = None,
        meta: dict | None = None,
        official: dict[str, str] | None = None,
        coverage_body: str | None = None,
    ) -> list[str]:
        meta = META if meta is None else meta
        if observed is None:
            observed = observed_of(crosswalk)
        if events is None:
            events = base_events()
        asset = (ctx.ASSETS / "coverage.sql").read_text(encoding="utf-8")
        body = asset if coverage_body is None else coverage_body
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            write_csv(folder / "dq-events.csv", EVENT_COLUMNS, events)
            (folder / "coverage.sql").write_text(f"-- Scenario: {meta['id']}\n{body}", encoding="utf-8")
            errors: list[str] = []
            ctx.check_skill_rows(folder, meta, values, crosswalk, observed, official or {}, errors)
            return errors

    def test_valid_rows_keep_many_to_one_and_blank_literals(self) -> None:
        self.assertEqual(self.errors_for(base_values(), base_crosswalk()), [])

    def test_mapped_and_residue_targets_fail_closed(self) -> None:
        cases = []

        values, rows = base_values(), base_crosswalk()
        rows[0]["target_id"] = "UNMAPPED"
        events = base_events() + [event("crm", "Alpha", "UNMAPPED", "exact")]
        cases.append(("exact targets UNMAPPED", values, rows, events, "exact row targets UNMAPPED"))

        values, rows = base_values(), base_crosswalk()
        rows[3]["target_id"] = "a"
        events = base_events()
        events[0] = event("crm", "Other", "a", "unmapped", "residue")
        cases.append(("unmapped targets a real id", values, rows, events, "residue row does not target UNMAPPED"))

        values, rows = base_values(), base_crosswalk()
        rows[4]["target_id"] = "b"
        events = base_events()
        events[1] = event("erp", "Split", "b", "one-to-many", "a or b")
        cases.append(("one-to-many targets a real id", values, rows, events, "residue row does not target UNMAPPED"))

        values, rows = base_values(), base_crosswalk()
        rows[2]["target_id"] = "old"
        cases.append(("synonym targets a deprecated id", values, rows, base_events(), "targets deprecated id old"))

        values, rows = base_values(), base_crosswalk()
        rows[0]["target_id"] = "nope"
        cases.append(("unknown target", values, rows, base_events(), "target 'nope' is not a value"))

        values, rows = base_values(), base_crosswalk()
        rows.append(cross("crm", "Nearby", "UNMAPPED", "related", "not a map"))
        events = base_events() + [event("crm", "Nearby", "UNMAPPED", "related", "not a map")]
        cases.append(("related targets UNMAPPED", values, rows, events, "related row targets UNMAPPED"))

        values, rows = base_values(), base_crosswalk()
        rows.append(cross("crm", "Fuzzy", "a", "fuzzy"))
        cases.append(("unknown match type", values, rows, base_events(), "match_type 'fuzzy'"))

        for name, values, rows, events, fragment in cases:
            with self.subTest(name=name):
                errors = self.errors_for(values, rows, events=events)
                self.assertTrue(any(fragment in error for error in errors), errors)
                self.assertFalse(any("dq-events" in error for error in errors), errors)

    def test_value_shape_fails_closed(self) -> None:
        cases = []

        values = base_values()
        values[1]["parent_id"] = "missing"
        cases.append(("missing parent", values, "parent missing is missing"))

        values = base_values()
        values[1]["sort_order"] = "10"
        cases.append(("duplicate sort order", values, "sort_order values repeat"))

        values = base_values()
        values[0]["status"] = "retired"
        cases.append(("bad status", values, "bad status 'retired'"))

        values = base_values()
        values[0]["label"] = ""
        cases.append(("blank label", values, "is missing text"))

        values = base_values()
        values[0]["sort_order"] = "10.5"
        cases.append(("non-integer sort order", values, "sort_order '10.5' is not an integer"))

        values = base_values()
        values[3]["sort_order"] = "09000"
        cases.append(("UNMAPPED sentinel", values, "UNMAPPED is not sort_order 9000"))

        values = base_values()
        first = values[0]
        values[0] = {
            "status": first["status"],
            "id": first["id"],
            "label": first["label"],
            "sort_order": first["sort_order"],
            "definition": first["definition"],
            "parent_id": first["parent_id"],
        }
        cases.append(("column order", values, "CSV columns drifted"))

        for name, values, fragment in cases:
            with self.subTest(name=name):
                errors = self.errors_for(values, base_crosswalk())
                self.assertTrue(any(fragment in error for error in errors), errors)

    def test_observed_order_and_residue_events(self) -> None:
        swapped = observed_of(base_crosswalk())
        swapped[0], swapped[1] = swapped[1], swapped[0]
        errors = self.errors_for(base_values(), base_crosswalk(), observed=swapped)
        self.assertTrue(any("observed.csv is not the skill crosswalk" in error for error in errors), errors)

        dropped = [row for row in base_events() if row["reason"] != "one-to-many"]
        errors = self.errors_for(base_values(), base_crosswalk(), events=dropped)
        self.assertTrue(any("dq-events do not match the residue rows" in error for error in errors), errors)

        blank_dropped = [row for row in base_events() if row["source_value"] != ""]
        errors = self.errors_for(base_values(), base_crosswalk(), events=blank_dropped)
        self.assertTrue(any("dq-events do not match the residue rows" in error for error in errors), errors)

        extra = base_events() + [event("crm", "Alpha", "a", "exact")]
        errors = self.errors_for(base_values(), base_crosswalk(), events=extra)
        self.assertTrue(any("dq-events do not match the residue rows" in error for error in errors), errors)

        changed = base_events()
        changed[1] = event("erp", "Split", "UNMAPPED", "one-to-many", "different note")
        errors = self.errors_for(base_values(), base_crosswalk(), events=changed)
        self.assertTrue(any("dq-events do not match the residue rows" in error for error in errors), errors)

        asset = (ctx.ASSETS / "coverage.sql").read_text(encoding="utf-8")
        errors = self.errors_for(base_values(), base_crosswalk(), coverage_body=asset + "\n-- local edit\n")
        self.assertTrue(any("coverage.sql is not the shared check" in error for error in errors), errors)

    def test_short_code_list_must_include_every_official_id(self) -> None:
        official = {"Alpha": "AL", "Beta": "BE"}
        values = [value("AL", "Alpha", "10"), value("UNMAPPED", "Unmapped", "9000")]
        rows = [cross("crm", "Alpha", "AL", "exact")]
        meta = {**META, "id_style": "short-code"}
        self.assertTrue(ctx.deterministic(values, "short-code", official))
        errors = self.errors_for(values, rows, events=[], meta=meta, official=official)
        self.assertTrue(any("!= official" in error for error in errors), errors)
        self.assertFalse(any("dq-events" in error for error in errors), errors)


class TestOkfBundle(unittest.TestCase):
    def write_bundle(
        self,
        folder: Path,
        *,
        source_literal: str = '""',
        superseded: bool = True,
        active_superseded: bool = False,
        quote_sort: bool = True,
        index_type: str = "",
        log_dated: bool = True,
        parent_link: bool = True,
        index_body: str = "# Values\n",
    ) -> None:
        bundle = folder / "okf"
        (bundle / "values").mkdir(parents=True)
        (bundle / "crosswalk").mkdir()
        sort = '"10"' if quote_sort else "10"
        active_extra = "superseded_by: /values/old.md\n" if active_superseded else ""
        deprecated_extra = "superseded_by: /values/a.md\n" if superseded else ""
        parent = "Parent: [Alpha](a.md)\n" if parent_link else "Parent: Alpha\n"
        type_line = f"type: {index_type}\n" if index_type else ""
        (bundle / "index.md").write_text(
            "---\n"
            'okf_version: "0.3"\n'
            'title: "Sample"\n'
            'description: "Sample list."\n'
            "license: Apache-2.0\n"
            f"{type_line}"
            "---\n\n"
            f"{index_body}",
            encoding="utf-8",
        )
        (bundle / "values" / "index.md").write_text("# Values\n", encoding="utf-8")
        (bundle / "crosswalk" / "index.md").write_text("# Crosswalk\n", encoding="utf-8")
        log = "# Update log\n\n## 2026-11-29\n* Created.\n" if log_dated else "# Update log\n\n* Created.\n"
        (bundle / "log.md").write_text(log, encoding="utf-8")
        (bundle / "values" / "a.md").write_text(
            self.concept(
                "Code list value",
                "Alpha",
                "The first value.",
                "stable",
                sort,
                "Id: a\n\nThe first value.\n\nList status: active\n",
                active_extra,
            ),
            encoding="utf-8",
        )
        (bundle / "values" / "b.md").write_text(
            self.concept(
                "Code list value",
                "Beta",
                "The child.",
                "stable",
                '"20"',
                f"Id: b\n\nThe child.\n\nList status: active\n{parent}",
            ),
            encoding="utf-8",
        )
        (bundle / "values" / "old.md").write_text(
            self.concept(
                "Code list value",
                "Old",
                "Retired.",
                "deprecated",
                '"30"',
                "Id: old\n\nRetired.\n\nList status: deprecated\n",
                deprecated_extra,
            ),
            encoding="utf-8",
        )
        (bundle / "values" / "unmapped.md").write_text(
            self.concept(
                "Code list value",
                "Unmapped",
                "No target.",
                "stable",
                '"9000"',
                "Id: UNMAPPED\n\nNo target.\n\nList status: active\n",
            ),
            encoding="utf-8",
        )
        (bundle / "crosswalk" / "001.md").write_text(
            self.concept(
                "Crosswalk mapping",
                "crm Alpha",
                "Mapped.",
                "stable",
                '"10"',
                "Source system: crm\nSource value: Alpha\nTarget id: a\nMatch type: exact\nNote: Mapped.\n",
            ),
            encoding="utf-8",
        )
        (bundle / "crosswalk" / "002.md").write_text(
            self.concept(
                "Crosswalk mapping",
                "file blank",
                "Missing.",
                "stable",
                '"20"',
                "Source system: file\n"
                f"Source value: {source_literal}\n"
                "Target id: UNMAPPED\n"
                "Match type: unmapped\n"
                "Note: Missing.\n",
            ),
            encoding="utf-8",
        )

    def concept(
        self,
        kind: str,
        title: str,
        description: str,
        status: str,
        sort: str,
        body: str,
        extra: str = "",
    ) -> str:
        return (
            "---\n"
            f'type: "{kind}"\n'
            f'title: "{title}"\n'
            f'description: "{description}"\n'
            f"status: {status}\n"
            "code_list: sample-list\n"
            f"sort_order: {sort}\n"
            'generated: { by: "mece-context/0.1.0", at: "2026-11-29T00:00:00Z" }\n'
            f"{extra}"
            "---\n\n"
            f"{body}"
        )

    def errors_for(self, **kwargs) -> list[str]:
        values = [
            value("a", "Alpha", "10", definition="The first value."),
            value("b", "Beta", "20", definition="The child.", parent="a"),
            value("old", "Old", "30", definition="Retired.", status="deprecated"),
            value("UNMAPPED", "Unmapped", "9000", definition="No target."),
        ]
        crosswalk = [
            cross("crm", "Alpha", "a", "exact", "Mapped."),
            cross("file", "", "UNMAPPED", "unmapped", "Missing."),
        ]
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            self.write_bundle(folder, **kwargs)
            errors: list[str] = []
            ctx.check_okf(folder, META, values, crosswalk, errors)
            return errors

    def test_blank_literal_parent_and_deprecated_link(self) -> None:
        self.assertEqual(self.errors_for(), [])

    def test_bundle_rejections(self) -> None:
        cases = [
            ("literal is not the quoted blank", {"source_literal": "blank"}, "crosswalk rows do not match"),
            ("deprecated value has no successor", {"superseded": False}, "has no live superseded_by"),
            ("active value names a successor", {"active_superseded": True}, "has superseded_by"),
            ("sort order is not quoted", {"quote_sort": False}, "sort_order is not a quoted integer"),
            ("index is a concept", {"index_type": '"Reference"'}, "bundle index must not be a concept"),
            ("log has no date", {"log_dated": False}, "log.md date heading drifted"),
            ("child does not link its parent", {"parent_link": False}, "does not link its parent"),
            ("index uses the Reference fallback", {"index_body": "# Values\n\nSee Reference.\n"}, "Reference fallback"),
        ]
        for name, kwargs, fragment in cases:
            with self.subTest(name=name):
                errors = self.errors_for(**kwargs)
                self.assertTrue(any(fragment in error for error in errors), errors)


class TestParsingAndRubric(unittest.TestCase):
    def test_frontmatter_and_quotes(self) -> None:
        self.assertIsNone(ctx.parse_frontmatter("name: mece-context\n"))
        self.assertIsNone(ctx.parse_frontmatter("---\nname: mece-context\n"))
        self.assertIsNone(ctx.parse_frontmatter("---\nname mece-context\n---\n"))
        parsed = ctx.parse_frontmatter('---\nname: "mece-context"\n\nlicense: Apache-2.0\n---\n\nBody\n')
        self.assertIsNotNone(parsed)
        assert parsed is not None
        meta, body = parsed
        self.assertEqual(meta["name"], '"mece-context"')
        self.assertEqual(meta["license"], "Apache-2.0")
        self.assertEqual(body, "\nBody\n")
        self.assertEqual(ctx.unquote('  "mece-context"  '), "mece-context")
        self.assertEqual(ctx.unquote("'Apache-2.0'"), "Apache-2.0")
        self.assertEqual(ctx.unquote("\"Apache-2.0'"), "\"Apache-2.0'")
        self.assertEqual(ctx.body_line("Source value: \"\"\n", "Source value"), '""')
        self.assertEqual(ctx.body_line("Note:  spaced \n", "Note"), "spaced")
        self.assertEqual(ctx.body_line("Note: nothing to see\n", "Source value"), "")

    def test_rubric_requires_every_line_and_rejects_review(self) -> None:
        passed = "\n".join(f"{name}: Pass" for name in ctx.RUBRIC_LINES)
        self.assertEqual(ctx.rubric_passes(passed), (True, ["Pass"] * len(ctx.RUBRIC_LINES)))

        review = passed.replace("Label clarity: Pass", "Label clarity: Review — vague")
        ok, grades = ctx.rubric_passes(review)
        self.assertFalse(ok)
        self.assertEqual(grades, ["Pass", "Pass", "Pass", "Pass", "Review"])

        missing = "\n".join(f"{name}: Pass" for name in ctx.RUBRIC_LINES if name != "Stable ids")
        ok, grades = ctx.rubric_passes(missing)
        self.assertFalse(ok)
        self.assertEqual(grades, ["Pass", "Pass", "Pass"])

        passing = passed.replace("Mutual exclusivity: Pass", "Mutual exclusivity: Passing", 1)
        self.assertEqual(ctx.rubric_passes(passing), (False, []))

    def test_seed_text_rejects_bom_and_cr(self) -> None:
        with tempfile.TemporaryDirectory(dir=REPO) as temporary:
            path = Path(temporary) / "values.csv"
            path.write_bytes(b"\xef\xbb\xbfid,label\n")
            for reader in (ctx.read, check_skill.read):
                with self.subTest(reader=reader.__module__):
                    with self.assertRaises(ValueError) as raised:
                        reader(path)
                    self.assertIn("UTF-8 BOM", str(raised.exception))
            path.write_bytes(b"id,label\r\n")
            for reader in (ctx.read, check_skill.read):
                with self.subTest(reader=reader.__module__, endings="cr"):
                    with self.assertRaises(ValueError) as raised:
                        reader(path)
                    self.assertIn("CR line endings", str(raised.exception))

    def test_table_schema_rejects_unknown_keys(self) -> None:
        schema = {
            "title": "Values",
            "description": "One value.",
            "primaryKey": ["id"],
            "fields": [
                {
                    "name": "id",
                    "type": "string",
                    "description": "Id.",
                    "constraints": {"required": True, "enum": ["a"]},
                }
            ],
        }
        errors: list[str] = []
        ctx.check_table_schema(schema, ["id"], errors, "values")
        self.assertEqual(errors, [])
        self.assertEqual(ctx.field_enum(schema, "id"), ["a"])
        self.assertEqual(ctx.field_enum(schema, "missing"), [])

        grown = copy.deepcopy(schema)
        grown["pattern"] = "^"
        grown["fields"][0]["type"] = "date"
        grown["fields"][0]["constraints"]["minLength"] = 1
        errors = []
        ctx.check_table_schema(grown, ["id"], errors, "values")
        self.assertTrue(any("unsupported keys" in error for error in errors), errors)
        self.assertTrue(any("type 'date' is unsupported" in error for error in errors), errors)
        self.assertTrue(any("constraints grew past the checker" in error for error in errors), errors)

    def test_ticket_needs_every_heading(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            path = folder / "ticket.md"
            path.write_text("\n".join(ctx.TICKET_HEADINGS) + "\n", encoding="utf-8")
            self.assertTrue(ctx.ticket_complete(path))
            self.assertTrue(ctx.package_score("upstream", "", folder, skill=True))
            kept = [heading for heading in ctx.TICKET_HEADINGS if heading != "## Rollback"]
            path.write_text("\n".join(kept) + "\nRollback is described in prose.\n", encoding="utf-8")
            self.assertFalse(ctx.ticket_complete(path))
            self.assertFalse(ctx.package_score("upstream", "", folder, skill=True))

    def test_baseline_prompt_stays_one_paragraph(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "baseline-prompt.md"
            path.write_text("Map the country codes we received.\n", encoding="utf-8")
            errors: list[str] = []
            ctx.check_prompt(path, "sample", errors)
            self.assertEqual(errors, [])

            path.write_text("Map the country codes.\nUse the official list.\n", encoding="utf-8")
            errors = []
            ctx.check_prompt(path, "sample", errors)
            self.assertTrue(any("not one paragraph" in error for error in errors), errors)

            path.write_text("Map the country codes and record the match_type.\n", encoding="utf-8")
            errors = []
            ctx.check_prompt(path, "sample", errors)
            self.assertTrue(any("match_type" in error for error in errors), errors)


class TestPasteAndSchema(unittest.TestCase):
    def test_paste_keeps_active_rows_in_sort_order(self) -> None:
        values = [
            value("closed", "Closed", "40"),
            value("inactive", "Inactive", "50", status="deprecated"),
            value("prospect", "Prospect", "10"),
            value("UNMAPPED", "Unmapped", "9000"),
        ]
        crosswalk = [cross("crm", "Prospect", "prospect", "exact", "Mapped.")]
        ordered = [
            {"code": "prospect", "name": "Prospect"},
            {"code": "closed", "name": "Closed"},
            {"code": "UNMAPPED", "name": "Unmapped"},
        ]
        skill = "Path: business-rules\nLayer: Business vault\nId style: slug\nSteward: Ada\n"
        meta = {"id": "sample", "path": "business-rules", "table_prefix": "sample", "paste": True}

        def run(paste: list[dict[str, str]]) -> list[str]:
            with tempfile.TemporaryDirectory() as temporary:
                folder = Path(temporary)
                write_csv(folder / "values.csv", VALUE_COLUMNS, values)
                write_csv(folder / "crosswalk.csv", CROSS_COLUMNS, crosswalk)
                write_csv(folder / "paste.csv", ["code", "name"], paste)
                (folder / "ddl.sql").write_text(
                    "-- Business vault\nCREATE TABLE sample_code (\n);\nCREATE TABLE sample_crosswalk (\n);\n",
                    encoding="utf-8",
                )
                rendered = subprocess.run(
                    [
                        sys.executable,
                        str(ctx.ASSETS / "ingest.py"),
                        str(folder / "values.csv"),
                        str(folder / "crosswalk.csv"),
                        "sample",
                    ],
                    check=False,
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(rendered.returncode, 0, rendered.stderr)
                (folder / "ingest.sql").write_text(rendered.stdout, encoding="utf-8")
                errors: list[str] = []
                ctx.check_package_files(folder, meta, skill, errors)
                return errors

        self.assertEqual(run(ordered), [])
        with_deprecated = ordered + [{"code": "inactive", "name": "Inactive"}]
        self.assertTrue(any("paste.csv" in error for error in run(with_deprecated)))
        file_order = [
            {"code": "closed", "name": "Closed"},
            {"code": "prospect", "name": "Prospect"},
            {"code": "UNMAPPED", "name": "Unmapped"},
        ]
        self.assertTrue(any("paste.csv" in error for error in run(file_order)))
        without_unmapped = ordered[:-1]
        self.assertTrue(any("paste.csv" in error for error in run(without_unmapped)))

    def test_schema_guardrails(self) -> None:
        schema = check_skill.load_json(check_skill.SKILL_DIR / "assets" / "taxonomy.schema.json")
        self.assertIsInstance(schema, dict)
        assert isinstance(schema, dict)
        empty = {
            "field_name": "Access Request Type",
            "field_type": "dropdown",
            "structure": "flat",
            "version": "1.0",
            "generated": "2026-11-26",
            "values": [],
        }
        self.assertEqual(
            check_skill.document_errors(empty, schema),
            ["$.values has fewer than 1 items"],
        )

        nested = {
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
                    "children": [{"id": "01a", "label": "New Access", "parent": 1, "children": []}],
                }
            ],
        }
        errors = check_skill.document_errors(nested, schema)
        self.assertTrue(any("expected ['string', 'null']" in error and error.endswith("got int") for error in errors), errors)
        self.assertTrue(any("parent 1 does not match '01'" in error for error in errors), errors)

        null_parent = copy.deepcopy(nested)
        null_parent["values"][0]["children"][0]["parent"] = None
        errors = check_skill.document_errors(null_parent, schema)
        self.assertFalse(any("expected" in error for error in errors), errors)
        self.assertTrue(any("parent None does not match '01'" in error for error in errors), errors)

        report = check_skill.Report()
        check_skill.walk_keywords(
            {"pattern": "^a", "format": "date-time", "additionalProperties": "yes"},
            "#",
            report,
        )
        self.assertTrue(any("unsupported keyword pattern" in error for error in report.errors), report.errors)
        self.assertTrue(any("unsupported format 'date-time'" in error for error in report.errors), report.errors)
        self.assertTrue(any("additionalProperties must be a boolean" in error for error in report.errors), report.errors)
        with self.assertRaises(ValueError):
            check_skill.resolve_ref("#/$defs/missing", schema)


if __name__ == "__main__":
    unittest.main()
