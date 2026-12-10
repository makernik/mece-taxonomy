"""Regression tests for seed SQL, slug assignment, and the taxonomy schema.

The skill checker scores the published fixtures. These tests cover the edges
those fixtures never hit: quotes in SQL, blank ids, slug collisions, a
crosswalk that is not one row per observed literal, and dates or types the
schema checker could silently accept.
"""

from __future__ import annotations

import csv
import importlib.util
import io
import re
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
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


def write_csv(path: Path, columns: list[str], rows: list[dict[str, str]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def value(id_: str, label: str, order: str = "10", status: str = "active") -> dict[str, str]:
    return {
        "id": id_,
        "label": label,
        "sort_order": order,
        "definition": "d",
        "parent_id": "",
        "status": status,
    }


def pair(system: str, literal: str) -> dict[str, str]:
    return {"source_system": system, "source_value": literal}


class TestIngestSql(unittest.TestCase):
    def test_quotes_blank_ids_and_file_order(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            values = folder / "values.csv"
            crosswalk = folder / "crosswalk.csv"
            write_csv(
                values,
                VALUE_COLUMNS,
                [
                    {
                        "id": "",
                        "label": "O'Brien",
                        "sort_order": "30",
                        "definition": "Don't guess.",
                        "parent_id": "",
                        "status": "active",
                    },
                    {
                        "id": "child",
                        "label": "Child",
                        "sort_order": "10",
                        "definition": "Line one\nO'Brien",
                        "parent_id": "parent",
                        "status": "active",
                    },
                ],
            )
            write_csv(
                crosswalk,
                CROSS_COLUMNS,
                [
                    {
                        "source_system": "crm",
                        "source_value": "O'Brien",
                        "target_id": "",
                        "match_type": "exact",
                        "note": "It's a name",
                    },
                    {
                        "source_system": "",
                        "source_value": "",
                        "target_id": "UNMAPPED",
                        "match_type": "unmapped",
                        "note": "",
                    },
                    {
                        "source_system": "crm",
                        "source_value": "",
                        "target_id": "UNMAPPED",
                        "match_type": "unmapped",
                        "note": "",
                    },
                ],
            )
            rendered = ingest.render(values, crosswalk, "seed")

        expected = (
            "-- Inserts for seed. Generated from the seed CSVs.\n"
            "-- This script does not remap values.\n"
            "INSERT INTO seed_code (id, label, sort_order, definition, parent_id, status) "
            "VALUES (NULL, 'O''Brien', 30, 'Don''t guess.', NULL, 'active');\n"
            "INSERT INTO seed_code (id, label, sort_order, definition, parent_id, status) "
            "VALUES ('child', 'Child', 10, 'Line one\nO''Brien', 'parent', 'active');\n"
            "INSERT INTO seed_crosswalk (source_system, source_value, target_id, match_type, note) "
            "VALUES ('crm', 'O''Brien', NULL, 'exact', 'It''s a name');\n"
            "INSERT INTO seed_crosswalk (source_system, source_value, target_id, match_type, note) "
            "VALUES ('', NULL, 'UNMAPPED', 'unmapped', NULL);\n"
            "INSERT INTO seed_crosswalk (source_system, source_value, target_id, match_type, note) "
            "VALUES ('crm', NULL, 'UNMAPPED', 'unmapped', NULL);\n"
        )
        self.assertEqual(rendered, expected)

    def test_contract_blank_mode_example_emits_null_ids(self) -> None:
        contract = (REPO / ".agents" / "skills" / "mece-context" / "references" / "contract.md").read_text(
            encoding="utf-8"
        )
        fences = re.findall(r"```csv\n(.*?)```", contract, flags=re.S)
        self.assertEqual(len(fences), 2, "blank-mode example should stay a values CSV and a crosswalk CSV")
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            values = folder / "values.csv"
            crosswalk = folder / "crosswalk.csv"
            values.write_text(fences[0] if fences[0].endswith("\n") else fences[0] + "\n", encoding="utf-8")
            crosswalk.write_text(fences[1] if fences[1].endswith("\n") else fences[1] + "\n", encoding="utf-8")
            rendered = ingest.render(values, crosswalk, "party")

        self.assertTrue(
            rendered.startswith(
                "-- Inserts for party. Generated from the seed CSVs.\n-- This script does not remap values.\n"
            )
        )
        code_rows = [line for line in rendered.splitlines() if line.startswith("INSERT INTO party_code")]
        cross_rows = [line for line in rendered.splitlines() if line.startswith("INSERT INTO party_crosswalk")]
        self.assertEqual(len(code_rows), 3)
        self.assertIn("VALUES (NULL, 'Prospect', 10,", code_rows[0])
        self.assertIn("VALUES (NULL, 'Active', 20,", code_rows[1])
        self.assertIn("VALUES ('UNMAPPED', 'Unmapped', 9000,", code_rows[2])
        self.assertIn("NULL, 'active');", code_rows[2])
        self.assertEqual(len(cross_rows), 2)
        self.assertIn("'Prospect', NULL, 'exact'", cross_rows[0])
        self.assertIn("'N/A', 'UNMAPPED', 'unmapped'", cross_rows[1])

    def test_non_integer_sort_order_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            values = folder / "values.csv"
            crosswalk = folder / "crosswalk.csv"
            write_csv(
                values,
                VALUE_COLUMNS,
                [
                    {
                        "id": "a",
                        "label": "A",
                        "sort_order": "10.5",
                        "definition": "d",
                        "parent_id": "",
                        "status": "active",
                    }
                ],
            )
            write_csv(
                crosswalk,
                CROSS_COLUMNS,
                [
                    {
                        "source_system": "crm",
                        "source_value": "A",
                        "target_id": "a",
                        "match_type": "exact",
                        "note": "",
                    }
                ],
            )
            with self.assertRaises(ValueError):
                ingest.render(values, crosswalk, "seed")

    def test_main_usage_and_stdout(self) -> None:
        out = io.StringIO()
        err = io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = ingest.main(["ingest.py"])
        self.assertEqual(code, 2)
        self.assertEqual(out.getvalue(), "")
        self.assertIn("usage:", err.getvalue())

        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            values = folder / "values.csv"
            crosswalk = folder / "crosswalk.csv"
            write_csv(
                values,
                VALUE_COLUMNS,
                [
                    {
                        "id": "a",
                        "label": "A",
                        "sort_order": "10",
                        "definition": "d",
                        "parent_id": "",
                        "status": "active",
                    }
                ],
            )
            write_csv(
                crosswalk,
                CROSS_COLUMNS,
                [
                    {
                        "source_system": "crm",
                        "source_value": "A",
                        "target_id": "a",
                        "match_type": "exact",
                        "note": "",
                    }
                ],
            )
            out = io.StringIO()
            with redirect_stdout(out):
                code = ingest.main(["ingest.py", str(values), str(crosswalk), "seed"])
            self.assertEqual(code, 0)
            self.assertEqual(out.getvalue(), ingest.render(values, crosswalk, "seed"))


class TestSlugCoverageAndScores(unittest.TestCase):
    def test_slug_collision_order_and_reserved_names(self) -> None:
        assigned = ctx.assign_slugs([("A B 2", 30), ("A-B", 20), ("A B", 10)])
        self.assertEqual(assigned[("A B", 10)], "a-b")
        self.assertEqual(assigned[("A-B", 20)], "a-b-2")
        self.assertEqual(assigned[("A B 2", 30)], "a-b-2-2")

        tied = ctx.assign_slugs([("A-B", 10), ("A B", 10)])
        self.assertEqual(tied[("A B", 10)], "a-b")
        self.assertEqual(tied[("A-B", 10)], "a-b-2")

        casefold = [("On Hold", 20), ("on hold", 10), ("ON-HOLD", 30)]
        self.assertEqual(ctx.assign_slugs(casefold), ctx.assign_slugs(list(reversed(casefold))))
        minted = ctx.assign_slugs(casefold)
        self.assertEqual(minted[("on hold", 10)], "on-hold")
        self.assertEqual(minted[("On Hold", 20)], "on-hold-2")
        self.assertEqual(minted[("ON-HOLD", 30)], "on-hold-3")

        self.assertEqual(ctx.slug("Café"), "caf")
        self.assertEqual(ctx.slug("US."), "us")
        self.assertEqual(ctx.slug("Unmapped residue"), "unmapped-residue")
        with self.assertRaises(ValueError):
            ctx.assign_slugs([("東京", 10)])
        with self.assertRaises(ValueError):
            ctx.assign_slugs([("Unmapped", 10)])

    def test_short_code_and_slug_scoring_fail_closed(self) -> None:
        official = {"United States": "US", "Germany": "DE"}
        self.assertTrue(
            ctx.deterministic(
                [value("US", "United States"), value("UNMAPPED", "Unmapped", "9000")],
                "short-code",
                official,
            )
        )
        self.assertTrue(ctx.deterministic([value("US", "USA")], "short-code", official))
        self.assertFalse(ctx.deterministic([value("UK", "United Kingdom")], "short-code", official))
        self.assertFalse(ctx.deterministic([value("DE", "United States")], "short-code", official))
        self.assertFalse(ctx.deterministic([value("US", "United States")], "uuid", official))

        self.assertTrue(
            ctx.deterministic(
                [value("on-hold", "On hold"), value("UNMAPPED", "Unmapped", "9000")],
                "slug",
                {},
            )
        )
        self.assertFalse(ctx.deterministic([value("on-hold", "Paused")], "slug", {}))
        self.assertFalse(ctx.deterministic([value("unmapped", "Unmapped")], "slug", {}))

    def test_coverage_is_one_row_per_observed_pair(self) -> None:
        observed = [pair("crm", "US"), pair("erp", "DE"), pair("file", "")]
        crosswalk = [pair("file", ""), pair("crm", "US"), pair("erp", "DE")]
        self.assertTrue(ctx.coverage_ok(observed, crosswalk))
        self.assertEqual(ctx.coverage_fraction(observed, crosswalk), (3, 3))

        extra = crosswalk + [pair("crm", "USA")]
        self.assertFalse(ctx.coverage_ok(observed, extra))
        self.assertEqual(ctx.coverage_fraction(observed, extra), (3, 3))

        duplicate = [pair("crm", "US"), pair("crm", "US"), pair("erp", "DE"), pair("file", "")]
        self.assertFalse(ctx.coverage_ok(observed, duplicate))
        self.assertEqual(ctx.coverage_fraction(observed, duplicate), (2, 3))
        self.assertFalse(ctx.coverage_ok([pair("crm", ""), pair("erp", "")], [pair("crm", "")]))

    def test_blank_ids_and_one_active_unmapped(self) -> None:
        self.assertTrue(ctx.unique_ids([value("", "A"), value("", "B"), value("UNMAPPED", "Unmapped")]))
        self.assertFalse(ctx.unique_ids([value("US", "A"), value("US", "B")]))
        self.assertTrue(ctx.explicit_unmapped([value("UNMAPPED", "Unmapped")]))
        self.assertFalse(ctx.explicit_unmapped([value("UNMAPPED", "Unmapped", status="deprecated")]))
        self.assertFalse(
            ctx.explicit_unmapped([value("UNMAPPED", "Unmapped"), value("UNMAPPED", "Unmapped", "20")])
        )
        self.assertFalse(ctx.explicit_unmapped([value("US", "United States")]))

    def test_package_credit_follows_the_path(self) -> None:
        self.assertTrue(ctx.package_score("source-aligned", "", Path("."), skill=True))
        self.assertFalse(ctx.package_score("business-rules", "Path: business-rules", Path("."), skill=True))
        self.assertTrue(ctx.package_score("business-rules", "Steward: Ada Lovelace", Path("."), skill=True))
        self.assertFalse(ctx.package_score("upstream", "", Path("."), skill=False))
        with tempfile.TemporaryDirectory() as temporary:
            self.assertFalse(ctx.package_score("upstream", "", Path(temporary), skill=True))
        self.assertFalse(ctx.package_score("warehouse", "Steward: Ada Lovelace", Path("."), skill=True))


class TestTaxonomySchemaEdges(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        schema = check_skill.load_json(check_skill.SKILL_DIR / "assets" / "taxonomy.schema.json")
        assert isinstance(schema, dict)
        cls.schema = schema

    def document(self, structure: str = "flat") -> dict:
        return {
            "field_name": "Access Request Type",
            "field_type": "dropdown",
            "structure": structure,
            "version": "1.0",
            "generated": "2026-11-26",
            "values": [
                {"id": "01", "label": "New Access", "parent": None, "children": []},
                {"id": "02", "label": "Change Access", "parent": None, "children": []},
            ],
        }

    def test_calendar_dates_and_empty_labels(self) -> None:
        valid = self.document()
        valid["generated"] = "2024-02-29"
        self.assertEqual(check_skill.document_errors(valid, self.schema), [])

        impossible = self.document()
        impossible["generated"] = "2026-02-31"
        self.assertIn("$.generated is not a real date", check_skill.document_errors(impossible, self.schema))

        not_a_leap_day = self.document()
        not_a_leap_day["generated"] = "2023-02-29"
        self.assertIn("$.generated is not a real date", check_skill.document_errors(not_a_leap_day, self.schema))

        blank_name = self.document()
        blank_name["field_name"] = ""
        self.assertTrue(
            any("shorter than 1" in error for error in check_skill.document_errors(blank_name, self.schema))
        )

    def test_flat_constraint_is_conditional(self) -> None:
        nested = self.document("nested")
        nested["values"] = [
            {
                "id": "01",
                "label": "Access",
                "parent": None,
                "children": [{"id": "01a", "label": "New Access", "parent": "01", "children": []}],
            }
        ]
        self.assertEqual(check_skill.validate_instance(nested, self.schema, self.schema, "$"), [])

        flat = self.document("flat")
        flat["values"][0]["children"] = [{"id": "01a", "label": "Temp", "parent": "01", "children": []}]
        errors = check_skill.validate_instance(flat, self.schema, self.schema, "$")
        self.assertTrue(any("more than 0 items" in error for error in errors))

    def test_boolean_is_not_a_number(self) -> None:
        integer = {"type": "integer"}
        boolean = {"type": "boolean"}
        number = {"type": "number"}
        self.assertTrue(check_skill.validate_instance(True, integer, integer, "$"))
        self.assertEqual(check_skill.validate_instance(1, integer, integer, "$"), [])
        self.assertEqual(check_skill.validate_instance(False, boolean, boolean, "$"), [])
        self.assertTrue(check_skill.validate_instance(0, boolean, boolean, "$"))
        self.assertTrue(check_skill.validate_instance(True, number, number, "$"))
        self.assertEqual(check_skill.validate_instance(0, number, number, "$"), [])


if __name__ == "__main__":
    unittest.main()
