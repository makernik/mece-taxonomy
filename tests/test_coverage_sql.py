"""Regression tests for the shared coverage SQL.

The Python checker confirms that each scenario copies this file. It does not
run it. These tests execute the statements, so a residue list or a predicate
that drifts fails even when the comment text stays put.
"""

from __future__ import annotations

import sqlite3
import unittest
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SQL = (REPO / ".agents" / "skills" / "mece-context" / "assets" / "coverage.sql").read_text(encoding="utf-8")

Value = tuple[str | None, str, int, str, str | None, str]
Pair = tuple[str, str]
Cross = tuple[str, str, str | None, str, str | None]
Event = tuple[str | None, str | None, str | None, str, str]


def run(values: list[Value], observed: list[Pair], crosswalk: list[Cross]) -> Counter[Event]:
    connection = sqlite3.connect(":memory:")
    try:
        connection.executescript(
            """
            CREATE TABLE observed_value (source_system TEXT, source_value TEXT);
            CREATE TABLE code_list_value (
              id TEXT, label TEXT, sort_order INT, definition TEXT, parent_id TEXT, status TEXT
            );
            CREATE TABLE crosswalk_mapping (
              source_system TEXT, source_value TEXT, target_id TEXT, match_type TEXT, note TEXT
            );
            """
        )
        connection.executemany("INSERT INTO code_list_value VALUES (?, ?, ?, ?, ?, ?)", values)
        connection.executemany("INSERT INTO observed_value VALUES (?, ?)", observed)
        connection.executemany(
            "INSERT INTO crosswalk_mapping VALUES (?, ?, ?, ?, ?)",
            crosswalk,
        )
        rows = connection.execute(SQL).fetchall()
    finally:
        connection.close()
    return Counter(rows)


def baseline() -> tuple[list[Value], list[Pair], list[Cross]]:
    values: list[Value] = [
        ("a", "Alpha", 10, "A selling party.", "", "active"),
        ("b", "Beta", 20, "A child of Alpha.", "a", "active"),
        ("UNMAPPED", "Unmapped", 9000, "No target in this list.", "", "active"),
    ]
    observed = [
        ("crm", "Alpha"),
        ("crm", "Lead"),
        ("erp", "Wide"),
        ("web", "Alias"),
        ("pos", "Child"),
        ("api", "Kin"),
    ]
    crosswalk: list[Cross] = [
        ("crm", "Alpha", "a", "exact", ""),
        ("crm", "Lead", "a", "many-to-one", "collapsed on purpose"),
        ("erp", "Wide", "a", "broader", "one fair child"),
        ("web", "Alias", "a", "synonym", ""),
        ("pos", "Child", "a", "narrower", "detail dropped"),
        ("api", "Kin", "a", "related", "weak"),
    ]
    return values, observed, crosswalk


class TestCoverageSql(unittest.TestCase):
    def test_mapped_match_types_emit_no_events(self) -> None:
        self.assertEqual(run(*baseline()), Counter())

    def test_observed_and_crosswalk_pairs_must_match_once(self) -> None:
        values, observed, crosswalk = baseline()
        missing = run(values, observed + [("file", ""), ("file", "ZZ")], crosswalk)
        self.assertEqual(
            missing,
            Counter(
                [
                    ("file", "", "UNMAPPED", "failed-check", "missing crosswalk row"),
                    ("file", "ZZ", "UNMAPPED", "failed-check", "missing crosswalk row"),
                ]
            ),
        )

        extra = run(
            values,
            observed,
            crosswalk + [("file", "ZZ", "a", "exact", "not in the extract")],
        )
        self.assertEqual(
            extra,
            Counter([("file", "ZZ", "UNMAPPED", "failed-check", "crosswalk row was not observed")]),
        )

        duplicate = run(
            values,
            observed,
            crosswalk + [("crm", "Alpha", "a", "exact", "second row")],
        )
        self.assertEqual(
            duplicate,
            Counter([("crm", "Alpha", "a", "failed-check", "source value is not unique")]),
        )

    def test_blank_ids_are_not_duplicates_and_repeated_ids_are(self) -> None:
        values, observed, crosswalk = baseline()
        values = [*values, ("a", "Also Alpha", 30, "Same id.", "", "active")]
        repeated = run(values, observed, crosswalk)
        self.assertEqual(
            repeated,
            Counter([(None, None, "a", "failed-check", "duplicate id")]),
        )

        blank_ids: list[Value] = [
            ("", "Alpha", 10, "Source will assign this.", "", "active"),
            ("", "Beta", 20, "Source will assign this too.", "", "active"),
            (None, "Gamma", 30, "Loaded as SQL NULL.", None, "active"),
            (None, "Delta", 40, "A second SQL NULL.", None, "active"),
            ("UNMAPPED", "Unmapped", 9000, "No target in this list.", "", "active"),
        ]
        blank = run(
            blank_ids,
            [("crm", "Alpha")],
            [("crm", "Alpha", "UNMAPPED", "unmapped", "no id yet")],
        )
        self.assertEqual(
            blank,
            Counter([("crm", "Alpha", "UNMAPPED", "unmapped", "no id yet")]),
        )

    def test_active_unmapped_sentinel_is_exactly_one(self) -> None:
        values, observed, crosswalk = baseline()
        without = [row for row in values if row[0] != "UNMAPPED"]
        self.assertEqual(
            run(without, observed, crosswalk),
            Counter([(None, None, "UNMAPPED", "failed-check", "UNMAPPED value is missing")]),
        )

        deprecated = [row if row[0] != "UNMAPPED" else (row[0], row[1], row[2], row[3], row[4], "deprecated") for row in values]
        self.assertEqual(
            run(deprecated, observed, crosswalk),
            Counter([(None, None, "UNMAPPED", "failed-check", "UNMAPPED value is missing")]),
        )

        twin = values + [("UNMAPPED", "Unmapped again", 9010, "Second sentinel.", "", "deprecated")]
        twinned = run(twin, observed, crosswalk)
        self.assertEqual(twinned, Counter([(None, None, "UNMAPPED", "failed-check", "duplicate id")]))
        self.assertNotIn("UNMAPPED value is missing", {detail for *_, detail in twinned})

        two_active = values + [("UNMAPPED", "Unmapped again", 9010, "Second sentinel.", "", "active")]
        self.assertEqual(
            run(two_active, observed, crosswalk),
            Counter(
                [
                    (None, None, "UNMAPPED", "failed-check", "duplicate id"),
                    (None, None, "UNMAPPED", "failed-check", "UNMAPPED value is missing"),
                ]
            ),
        )

    def test_targets_parents_and_residue_fail_closed(self) -> None:
        values, observed, crosswalk = baseline()

        unknown = [row if row[1] != "Alpha" else ("crm", "Alpha", "missing", "exact", "") for row in crosswalk]
        self.assertEqual(
            run(values, observed, unknown),
            Counter([("crm", "Alpha", "missing", "failed-check", "target id is not in the code list")]),
        )

        blank = [row if row[1] != "Alpha" else ("crm", "Alpha", "", "exact", "") for row in crosswalk]
        self.assertEqual(
            run(values, observed, blank),
            Counter([("crm", "Alpha", "", "failed-check", "blank target id")]),
        )

        null_target = [row if row[1] != "Alpha" else ("crm", "Alpha", None, "exact", "") for row in crosswalk]
        self.assertEqual(
            run(values, observed, null_target),
            Counter([("crm", "Alpha", None, "failed-check", "blank target id")]),
        )

        orphan = [row if row[0] != "b" else ("b", "Beta", 20, "A child of Alpha.", "missing", "active") for row in values]
        self.assertEqual(
            run(orphan, observed, crosswalk),
            Counter([(None, "Beta", "missing", "failed-check", "parent id is not in the code list")]),
        )

        no_parent = [row if row[0] != "b" else ("b", "Beta", 20, "A child of Alpha.", None, "active") for row in values]
        self.assertEqual(run(no_parent, observed, crosswalk), Counter())

        residue = [
            row if row[1] != "Alpha" else ("crm", "Alpha", "UNMAPPED", "one-to-many", "a or b")
            for row in crosswalk
        ]
        residue = [
            row if row[1] != "Lead" else ("crm", "Lead", "UNMAPPED", "unmapped", None)
            for row in residue
        ]
        self.assertEqual(
            run(values, observed, residue),
            Counter(
                [
                    ("crm", "Alpha", "UNMAPPED", "one-to-many", "a or b"),
                    ("crm", "Lead", "UNMAPPED", "unmapped", ""),
                ]
            ),
        )

        wrong = [
            row if row[1] != "Alpha" else ("crm", "Alpha", "a", "one-to-many", "a or b")
            for row in crosswalk
        ]
        self.assertEqual(
            run(values, observed, wrong),
            Counter(
                [
                    ("crm", "Alpha", "a", "failed-check", "residue target is not UNMAPPED"),
                    ("crm", "Alpha", "a", "one-to-many", "a or b"),
                ]
            ),
        )


if __name__ == "__main__":
    unittest.main()
