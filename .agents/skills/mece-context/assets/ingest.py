#!/usr/bin/env python3
"""Print SQL INSERT statements for a code-list seed and its crosswalk.

The seed CSV is the extract for this run. This script does not map values.
The crosswalk already did.

Usage:
  python assets/ingest.py values.csv crosswalk.csv table_prefix
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path


def sql_string(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def sql_id(value: str) -> str:
    if value == "":
        return "NULL"
    return sql_string(value)


def inserts(table: str, columns: list[str], rows: list[dict[str, str]], nullable: set[str]) -> list[str]:
    lines = []
    column_list = ", ".join(columns)
    for row in rows:
        values = []
        for column in columns:
            raw = row.get(column, "")
            if column in nullable:
                values.append(sql_id(raw))
            elif column == "sort_order":
                values.append(str(int(raw)))
            else:
                values.append(sql_string(raw))
        lines.append(f"INSERT INTO {table} ({column_list}) VALUES ({', '.join(values)});")
    return lines


def render(values_path: Path, crosswalk_path: Path, prefix: str) -> str:
    with values_path.open(newline="", encoding="utf-8") as handle:
        values = list(csv.DictReader(handle))
    with crosswalk_path.open(newline="", encoding="utf-8") as handle:
        crosswalk = list(csv.DictReader(handle))
    value_columns = ["id", "label", "sort_order", "definition", "parent_id", "status"]
    cross_columns = ["source_system", "source_value", "target_id", "match_type", "note"]
    lines = [
        f"-- Inserts for {prefix}. Generated from the seed CSVs.",
        "-- This script does not remap values.",
        *inserts(f"{prefix}_code", value_columns, values, {"id", "parent_id"}),
        *inserts(
            f"{prefix}_crosswalk",
            cross_columns,
            crosswalk,
            {"source_value", "target_id", "note"},
        ),
    ]
    return "\n".join(lines) + "\n"


def main(argv: list[str]) -> int:
    if len(argv) != 4:
        print("usage: ingest.py values.csv crosswalk.csv table_prefix", file=sys.stderr)
        return 2
    sys.stdout.write(render(Path(argv[1]), Path(argv[2]), argv[3]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
