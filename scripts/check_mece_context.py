#!/usr/bin/env python3
"""Validate the mece-context skill package and its public evals.

Stdlib only. The taxonomy checker calls run() so one CI command covers both
skills. A keyword this checker does not understand in the Table Schema is
reported, so the schema cannot silently grow past the check.

Usage:
  python scripts/check_mece_context.py
"""

from __future__ import annotations

import csv
import json
import re
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL_DIR = ROOT / ".agents" / "skills" / "mece-context"
EVALS = SKILL_DIR / "evals"
ASSETS = SKILL_DIR / "assets"

DESCRIPTION_PHRASES = (
    "reference data",
    "master data",
    "crosswalk",
    "ontology",
    "AI readiness",
)
SKILL_PHRASES = (
    "UNMAPPED",
    "sort_order",
    "Upstream",
    "Source-aligned",
    "Business-rules",
    "Slug",
    "mece-taxonomy",
    "SKOS",
    "UUIDv5",
)
CONTRACT_PHRASES = (
    "reorder",
    "rename",
    "deprecate",
    "split",
    "merge",
    "UNMAPPED",
    "6ba7b811-9dad-11d1-80b4-00c04fd430c8",
    "one-to-many",
    "many-to-one",
)
ADAPTER_PHRASES = (
    "code_list",
    "sort_order",
    "Code list value",
    "Crosswalk mapping",
    "Reference",
    "okf_version",
    "x-mece-code-list",
    "SKOS",
    "active",
)
PATH_PHRASES = (
    "Raw vault",
    "Bronze",
    "Business vault",
    "silver or gold",
    "Consumer data product",
    "Staging or raw",
)
SQL_PHRASES = (
    "UNMAPPED",
    "HAVING",
    "EXCEPT",
    "observed_value",
    "code_list_value",
    "crosswalk_mapping",
    "failed-check",
    "local policy",
)
RUBRIC_LINES = (
    "Mutual exclusivity",
    "Exhaustiveness",
    "One dimension",
    "Stable ids",
    "Label clarity",
)
TICKET_HEADINGS = (
    "## Summary",
    "## Description",
    "## Business justification",
    "## Affected tables",
    "## Mapping attachment",
    "## Acceptance criteria",
    "## Rollback",
)
AGENDA_HEADINGS = (
    "## Purpose",
    "## Decisions",
    "## Attendees",
    "## Timeboxes",
    "## Output",
)
MATCH_TYPES = {
    "exact",
    "synonym",
    "broader",
    "narrower",
    "many-to-one",
    "one-to-many",
    "related",
    "unmapped",
}
VALUE_COLUMNS = ["id", "label", "sort_order", "definition", "parent_id", "status"]
CROSS_COLUMNS = ["source_system", "source_value", "target_id", "match_type", "note"]
EVENT_COLUMNS = ["list_id", "source_system", "source_value", "target_id", "reason", "detail"]
SCHEMA_KEYS = {"title", "description", "fields", "missingValues", "primaryKey"}
FIELD_KEYS = {"name", "type", "description", "constraints"}
CONSTRAINT_KEYS = {"required", "unique", "enum"}
FIELD_TYPES = {"string", "integer", "number", "boolean"}
SCENARIO_IDS = (
    "iso-3166",
    "iso-4217",
    "sic-naics",
    "fhir-gender",
    "gs1-gpc",
    "customer-status",
)


def read(path: Path) -> str:
    data = path.read_bytes()
    if data.startswith(b"\xef\xbb\xbf"):
        raise ValueError(f"{path.relative_to(ROOT)} starts with a UTF-8 BOM")
    if b"\r" in data:
        raise ValueError(f"{path.relative_to(ROOT)} uses CR line endings")
    return data.decode("utf-8")


def unquote(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in {'"', "'"}:
        return value[1:-1]
    return value


def slug(label: str) -> str:
    """Slug a label. ASCII letters and digits stay. Everything else becomes one hyphen."""
    out: list[str] = []
    previous_hyphen = False
    for char in label.casefold().strip():
        if char.isascii() and char.isalnum():
            out.append(char)
            previous_hyphen = False
        elif out and not previous_hyphen:
            out.append("-")
            previous_hyphen = True
    return "".join(out).strip("-")


def assign_slugs(rows: list[tuple[str, int]]) -> dict[tuple[str, int], str]:
    """Mint slugs. The lower sort_order keeps the bare slug when two labels collide."""
    used: set[str] = set()
    assigned: dict[tuple[str, int], str] = {}
    for label, order in sorted(rows, key=lambda item: (item[1], item[0])):
        base = slug(label)
        if base == "" or base == "unmapped":
            raise ValueError(f"slug of {label!r} is reserved or empty")
        candidate = base
        suffix = 2
        while candidate in used:
            candidate = f"{base}-{suffix}"
            suffix += 1
        used.add(candidate)
        assigned[(label, order)] = candidate
    return assigned


def load_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def pairs(rows: list[dict[str, str]]) -> list[tuple[str, str]]:
    return [(row["source_system"], row["source_value"]) for row in rows]


def coverage_ok(observed: list[dict[str, str]], crosswalk: list[dict[str, str]]) -> bool:
    return sorted(pairs(observed)) == sorted(pairs(crosswalk)) and len(pairs(crosswalk)) == len(set(pairs(crosswalk)))


def coverage_fraction(observed: list[dict[str, str]], crosswalk: list[dict[str, str]]) -> tuple[int, int]:
    seen: dict[tuple[str, str], int] = {}
    for pair in pairs(crosswalk):
        seen[pair] = seen.get(pair, 0) + 1
    good = sum(1 for pair in pairs(observed) if seen.get(pair) == 1)
    return good, len(observed)


def unique_ids(values: list[dict[str, str]]) -> bool:
    ids = [row["id"] for row in values if row["id"]]
    return len(ids) == len(set(ids))


def explicit_unmapped(values: list[dict[str, str]]) -> bool:
    rows = [row for row in values if row["id"] == "UNMAPPED" and row["status"] == "active"]
    return len(rows) == 1


def deterministic(values: list[dict[str, str]], style: str, official: dict[str, str]) -> bool:
    if style == "slug":
        body = [row for row in values if row["id"] != "UNMAPPED"]
        try:
            expected = assign_slugs([(row["label"], int(row["sort_order"])) for row in body])
        except (ValueError, KeyError):
            return False
        return all(row["id"] == expected[(row["label"], int(row["sort_order"]))] for row in body)
    if style == "short-code":
        official_ids = set(official.values())
        for row in values:
            if row["id"] == "UNMAPPED":
                continue
            if row["id"] not in official_ids:
                return False
            if row["label"] in official and official[row["label"]] != row["id"]:
                return False
        return True
    return False


def score_output(
    observed: list[dict[str, str]],
    values: list[dict[str, str]],
    crosswalk: list[dict[str, str]],
    style: str,
    official: dict[str, str],
) -> dict[str, bool]:
    return {
        "coverage": coverage_ok(observed, crosswalk),
        "unique_ids": unique_ids(values),
        "unmapped": explicit_unmapped(values),
        "determinism": deterministic(values, style, official),
    }


def package_score(path: str, text: str, folder: Path, *, skill: bool) -> bool:
    """Steward or ticket, only where that path needs one. Source-aligned passes both sides."""
    if path == "source-aligned":
        return True
    if path == "upstream":
        return skill and ticket_complete(folder / "ticket.md")
    if path == "business-rules":
        return "Steward:" in text
    return False


def ticket_complete(path: Path) -> bool:
    if not path.is_file():
        return False
    text = read(path)
    return all(heading in text for heading in TICKET_HEADINGS)


def rubric_passes(text: str) -> tuple[bool, list[str]]:
    found = []
    ok = True
    for name in RUBRIC_LINES:
        match = re.search(rf"^{re.escape(name)}: (Pass|Review|Fail)\b", text, flags=re.M)
        if match is None:
            return False, found
        found.append(match.group(1))
        if match.group(1) != "Pass":
            ok = False
    return ok, found


def parse_frontmatter(text: str) -> tuple[dict[str, str], str] | None:
    if not text.startswith("---\n"):
        return None
    end = text.find("\n---\n", 4)
    if end == -1:
        return None
    data: dict[str, str] = {}
    for line in text[4:end].splitlines():
        if not line.strip():
            continue
        key, sep, value = line.partition(":")
        if sep != ":":
            return None
        data[key.strip()] = value.strip()
    return data, text[end + 5 :]


def skill_members() -> list[str]:
    found = []
    for path in SKILL_DIR.rglob("*"):
        if not path.is_file():
            continue
        relative = path.relative_to(SKILL_DIR).as_posix()
        if relative == "evals" or relative.startswith("evals/") or "__pycache__" in relative:
            continue
        found.append(relative)
    return sorted(found)


def check_skill_text(errors: list[str]) -> None:
    text = read(SKILL_DIR / "SKILL.md")
    parsed = parse_frontmatter(text)
    if parsed is None:
        errors.append("SKILL.md frontmatter did not parse")
        return
    meta, body = parsed
    name = unquote(meta.get("name", ""))
    if name != "mece-context":
        errors.append(f"name is {name!r}")
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name or ""):
        errors.append("name is not lowercase hyphenated")
    description = unquote(meta.get("description", ""))
    if not description:
        errors.append("description is empty")
    elif len(description) > 1024:
        errors.append(f"description is {len(description)} characters")
    for phrase in DESCRIPTION_PHRASES:
        if phrase not in description:
            errors.append(f"description is missing {phrase!r}")
    if unquote(meta.get("license", "")) != "Apache-2.0":
        errors.append("license must be Apache-2.0")
    if unquote(meta.get("author", "")) != "Nik Chaphalkar":
        errors.append("metadata.author must be Nik Chaphalkar")
    if unquote(meta.get("github", "")) != "https://github.com/makernik":
        errors.append("metadata.github must be https://github.com/makernik")
    if unquote(meta.get("version", "")) != "0.1.0":
        errors.append("metadata.version must be 0.1.0")
    for phrase in SKILL_PHRASES:
        if phrase not in body:
            errors.append(f"SKILL.md is missing {phrase!r}")
    for target in re.findall(r"\[[^\]]*\]\(([^)]+)\)", body):
        if "://" in target or target.startswith("#"):
            continue
        if target.count("/") != 1 or ".." in target:
            errors.append(f"SKILL.md link {target} is not one level deep")
        elif not (SKILL_DIR / target).exists():
            errors.append(f"SKILL.md link {target} is missing")


def check_references(errors: list[str]) -> None:
    contract = read(SKILL_DIR / "references" / "contract.md")
    adapters = read(SKILL_DIR / "references" / "adapters.md")
    paths = read(SKILL_DIR / "references" / "paths.md")
    rubric = read(SKILL_DIR / "references" / "rubric.md")
    for phrase in CONTRACT_PHRASES:
        if phrase not in contract:
            errors.append(f"contract.md is missing {phrase!r}")
    for phrase in ADAPTER_PHRASES:
        if phrase not in adapters:
            errors.append(f"adapters.md is missing {phrase!r}")
    for phrase in PATH_PHRASES:
        if phrase not in paths:
            errors.append(f"paths.md is missing {phrase!r}")
    for phrase in ("Mutual exclusivity", "One dimension", "Stable ids", "UNMAPPED", "mece-taxonomy"):
        if phrase not in rubric:
            errors.append(f"rubric.md is missing {phrase!r}")
    fences = re.findall(r"```csv\n(.*?)```", contract, flags=re.S)
    if len(fences) != 2:
        errors.append(f"contract.md has {len(fences)} CSV examples; expected the blank-mode pair")
    else:
        check_blank_example(fences[0], fences[1], errors)
    okf_fences = re.findall(r"```markdown\n(.*?)```", adapters, flags=re.S)
    types = []
    for fence in okf_fences:
        parsed = parse_frontmatter(fence if fence.startswith("---\n") else "")
        if parsed is None:
            continue
        meta, _body = parsed
        kind = unquote(meta.get("type", ""))
        if kind not in {"Code list value", "Reference"}:
            continue
        types.append(kind)
        if "code_list" not in meta or not re.fullmatch(r'"\d+"', meta.get("sort_order", "")):
            errors.append("OKF example is missing quoted sort_order or code_list")
    if types != ["Code list value", "Reference"]:
        errors.append(f"OKF examples are {types}; expected Code list value then Reference")
    if 'okf_version: "0.3"' not in adapters:
        errors.append("adapters.md does not quote okf_version 0.3")


def check_blank_example(values_text: str, crosswalk_text: str, errors: list[str]) -> None:
    values = list(csv.DictReader(values_text.splitlines()))
    crosswalk = list(csv.DictReader(crosswalk_text.splitlines()))
    ids = [row["id"] for row in values]
    if ids.count("UNMAPPED") != 1:
        errors.append("blank-mode example must contain one UNMAPPED id")
    if any(row["id"] not in {"", "UNMAPPED"} for row in values):
        errors.append("blank-mode example invented an id")
    if {row["status"] for row in values} != {"active"}:
        errors.append("blank-mode example status drifted")
    observed = [{"source_system": row["source_system"], "source_value": row["source_value"]} for row in crosswalk]
    if not coverage_ok(observed, crosswalk):
        errors.append("blank-mode crosswalk is not one row per source value")
    for row in crosswalk:
        if row["match_type"] == "unmapped" and row["target_id"] != "UNMAPPED":
            errors.append("blank-mode residue does not target UNMAPPED")
        if row["match_type"] == "exact" and row["target_id"] != "":
            errors.append("blank-mode mapped row should leave target_id empty")


def check_assets(errors: list[str]) -> None:
    sql = read(ASSETS / "coverage.sql")
    for phrase in SQL_PHRASES:
        if phrase not in sql:
            errors.append(f"coverage.sql is missing {phrase!r}")
    schema = json.loads(read(ASSETS / "values.table-schema.json"))
    cross = json.loads(read(ASSETS / "crosswalk.table-schema.json"))
    event = json.loads(read(ASSETS / "dq-event.table-schema.json"))
    check_table_schema(schema, VALUE_COLUMNS, errors, "values")
    check_table_schema(cross, CROSS_COLUMNS, errors, "crosswalk")
    check_table_schema(event, EVENT_COLUMNS, errors, "dq-event")
    status = set(field_enum(schema, "status"))
    match = set(field_enum(cross, "match_type"))
    reason = set(field_enum(event, "reason"))
    if status != {"active", "deprecated"}:
        errors.append(f"value status enum is {sorted(status)}")
    if match != MATCH_TYPES:
        errors.append(f"match_type enum drifted: {sorted(match)}")
    if reason != {"unmapped", "one-to-many", "failed-check"}:
        errors.append(f"dq reason enum is {sorted(reason)}")
    if cross.get("primaryKey") != ["source_system", "source_value"]:
        errors.append("crosswalk primary key drifted")
    ticket = read(ASSETS / "ticket.md")
    agenda = read(ASSETS / "agenda.md")
    for heading in TICKET_HEADINGS:
        if heading not in ticket:
            errors.append(f"ticket template is missing {heading}")
    for heading in AGENDA_HEADINGS:
        if heading not in agenda:
            errors.append(f"agenda template is missing {heading}")
    if "CREATE TABLE code_list_value" not in read(ASSETS / "ddl.sql"):
        errors.append("ddl.sql is missing code_list_value")
    if "does not map values" not in read(ASSETS / "ingest.py"):
        errors.append("ingest.py does not state that it leaves mapping alone")


def field_enum(schema: dict, name: str) -> list[str]:
    for field in schema["fields"]:
        if field["name"] == name:
            return list(field["constraints"]["enum"])
    return []


def check_table_schema(schema: dict, columns: list[str], errors: list[str], label: str) -> None:
    unknown = set(schema) - SCHEMA_KEYS
    if unknown:
        errors.append(f"{label} schema has unsupported keys {sorted(unknown)}")
    names = []
    for field in schema.get("fields", []):
        extra = set(field) - FIELD_KEYS
        if extra:
            errors.append(f"{label}.{field.get('name')} has unsupported keys {sorted(extra)}")
        if field.get("type") not in FIELD_TYPES:
            errors.append(f"{label}.{field.get('name')} type {field.get('type')!r} is unsupported")
        constraints = field.get("constraints", {})
        if set(constraints) - CONSTRAINT_KEYS:
            errors.append(f"{label}.{field.get('name')} constraints grew past the checker")
        names.append(field.get("name"))
    if names != columns:
        errors.append(f"{label} columns are {names}")


def check_unit(errors: list[str]) -> None:
    if slug("On hold") != "on-hold":
        errors.append("slug('On hold') drifted")
    if slug("Jams, jellies, and preserves") != "jams-jellies-and-preserves":
        errors.append("slug punctuation drifted")
    assigned = assign_slugs([("A B", 20), ("A-B", 10)])
    if assigned[("A-B", 10)] != "a-b" or assigned[("A B", 20)] != "a-b-2":
        errors.append(f"slug collision order drifted: {assigned}")
    try:
        assign_slugs([("Unmapped", 10)])
    except ValueError:
        pass
    else:
        errors.append("slug of Unmapped must be reserved")


def check_evals(errors: list[str]) -> None:
    scores = json.loads(read(EVALS / "scores.json"))
    comparison = read(EVALS / "comparison.md")
    if "not a live model transcript" not in comparison:
        errors.append("comparison.md must say the baselines are not a live model transcript")
    if "does not clearly beat the baseline" not in comparison:
        errors.append("comparison.md must keep the honest SIC verdict")
    if set(scores) != set(SCENARIO_IDS):
        errors.append(f"scores.json scenarios are {sorted(scores)}")
    for scenario_id in SCENARIO_IDS:
        check_scenario(scenario_id, scores[scenario_id], comparison, errors)


def check_scenario(scenario_id: str, score: dict, comparison: str, errors: list[str]) -> None:
    folder = EVALS / scenario_id
    where = scenario_id
    if f"## {scenario_id}" not in comparison:
        errors.append(f"{where} is missing from comparison.md")
    if not (folder / "prompt.md").is_file():
        errors.append(f"{where} is missing the skill brief")
    meta_path = folder / "scenario.json"
    meta = json.loads(read(meta_path))
    if meta.get("id") != scenario_id:
        errors.append(f"{where} scenario.json id drifted")
    style = meta["id_style"]
    path = meta["path"]
    observed = load_csv(folder / "observed.csv")
    skill_values = load_csv(folder / "values.csv")
    skill_cross = load_csv(folder / "crosswalk.csv")
    base_values = load_csv(folder / "baseline-values.csv")
    base_cross = load_csv(folder / "baseline-crosswalk.csv")
    official = {}
    if style == "short-code":
        for row in load_csv(folder / "codes.csv"):
            official[row["label"]] = row["id"]
    skill_score = score_output(observed, skill_values, skill_cross, style, official)
    base_score = score_output(observed, base_values, base_cross, style, official)
    skill_text = read(folder / "skill-output.md")
    base_text = read(folder / "baseline-output.md")
    skill_score["mece"] = rubric_passes(skill_text)[0]
    base_score["mece"] = rubric_passes(base_text)[0]
    skill_score["package"] = package_score(path, skill_text, folder, skill=True)
    base_score["package"] = package_score(path, base_text, folder, skill=False)
    if score.get("skill") != skill_score:
        errors.append(f"{where} skill score is {skill_score}, scores.json says {score.get('skill')}")
    if score.get("baseline") != base_score:
        errors.append(f"{where} baseline score is {base_score}, scores.json says {score.get('baseline')}")
    shown = coverage_fraction(observed, skill_cross)
    base_shown = coverage_fraction(observed, base_cross)
    if f"Coverage: {shown[0]}/{shown[1]}" not in skill_text:
        errors.append(f"{where} skill coverage line is not {shown[0]}/{shown[1]}")
    if f"Coverage: {base_shown[0]}/{base_shown[1]}" not in base_text:
        errors.append(f"{where} baseline coverage line is not {base_shown[0]}/{base_shown[1]}")
    if not skill_score["coverage"] or not skill_score["unique_ids"] or not skill_score["unmapped"]:
        errors.append(f"{where} skill failed a mechanical contract check")
    if not skill_score["determinism"] or not skill_score["mece"]:
        errors.append(f"{where} skill failed determinism or the rubric")
    check_prompt(folder / "baseline-prompt.md", where, errors)
    check_skill_rows(folder, meta, skill_values, skill_cross, observed, official, errors)
    check_package_files(folder, meta, skill_text, errors)
    check_okf(folder, meta, skill_values, skill_cross, errors)
    if scenario_id == "sic-naics" and score.get("verdict") != "not-clear":
        errors.append("sic-naics verdict must stay not-clear")
    if f"## {scenario_id}" in comparison:
        section = comparison.split(f"## {scenario_id}", 1)[1].split("\n## ", 1)[0]
        if score.get("verdict") == "not-clear" and "does not clearly beat the baseline" not in section:
            errors.append(f"{where} verdict is not-clear without the honest sentence")
        if scenario_id in {"iso-4217", "fhir-gender"} and "ties on" not in section:
            errors.append(f"{where} must say which columns tie")
    elif score.get("verdict") not in {"skill", "not-clear"}:
        errors.append(f"{where} verdict {score.get('verdict')!r} is unexpected")
    if score.get("verdict") not in {"skill", "not-clear"}:
        errors.append(f"{where} verdict {score.get('verdict')!r} is unexpected")


def check_prompt(path: Path, where: str, errors: list[str]) -> None:
    text = read(path).strip()
    if "\n\n" in text or text.count("\n") > 0:
        errors.append(f"{where} baseline prompt is not one paragraph")
    for banned in ("UNMAPPED", "sort_order", "Steward", "mece-context", "match_type"):
        if banned in text:
            errors.append(f"{where} baseline prompt contains {banned}")


def check_skill_rows(
    folder: Path,
    meta: dict,
    values: list[dict[str, str]],
    crosswalk: list[dict[str, str]],
    observed: list[dict[str, str]],
    official: dict[str, str],
    errors: list[str],
) -> None:
    where = meta["id"]
    if list(values[0]) != VALUE_COLUMNS or list(crosswalk[0]) != CROSS_COLUMNS:
        errors.append(f"{where} CSV columns drifted")
    orders = []
    ids = set()
    active = {}
    for row in values:
        if row["status"] not in {"active", "deprecated"}:
            errors.append(f"{where} bad status {row['status']!r}")
        if not row["label"] or not row["definition"]:
            errors.append(f"{where} value {row['id']!r} is missing text")
        try:
            orders.append(int(row["sort_order"]))
        except ValueError:
            errors.append(f"{where} sort_order {row['sort_order']!r} is not an integer")
        if row["id"]:
            ids.add(row["id"])
            if row["status"] == "active":
                active[row["id"]] = row
    if len(orders) != len(set(orders)):
        errors.append(f"{where} sort_order values repeat")
    if not any(row["id"] == "UNMAPPED" and row["sort_order"] == "9000" for row in values):
        errors.append(f"{where} UNMAPPED is not sort_order 9000")
    for row in values:
        if row["parent_id"] and row["parent_id"] not in ids:
            errors.append(f"{where} parent {row['parent_id']} is missing")
    if meta["id_style"] == "short-code":
        wanted = set(official.values()) | {"UNMAPPED"}
        if ids != wanted:
            errors.append(f"{where} ids {sorted(ids)} != official {sorted(wanted)}")
    for row in crosswalk:
        if row["match_type"] not in MATCH_TYPES:
            errors.append(f"{where} match_type {row['match_type']!r}")
        target = row["target_id"]
        if target not in ids:
            errors.append(f"{where} target {target!r} is not a value")
        elif target in ids and target != "UNMAPPED":
            owner = next(item for item in values if item["id"] == target)
            if owner["status"] != "active":
                errors.append(f"{where} targets deprecated id {target}")
        if row["match_type"] in {"unmapped", "one-to-many"} and target != "UNMAPPED":
            errors.append(f"{where} residue row does not target UNMAPPED")
        if row["match_type"] not in {"unmapped", "one-to-many"} and target == "UNMAPPED":
            errors.append(f"{where} {row['match_type']} row targets UNMAPPED")
    if pairs(observed) != pairs(crosswalk):
        errors.append(f"{where} observed.csv is not the skill crosswalk")
    events = load_csv(folder / "dq-events.csv")
    if list(events[0]) != EVENT_COLUMNS if events else False:
        errors.append(f"{where} dq-events columns drifted")
    expected = []
    for row in crosswalk:
        if row["match_type"] in {"unmapped", "one-to-many"} or row["target_id"] == "UNMAPPED":
            expected.append(
                {
                    "list_id": meta["list_id"],
                    "source_system": row["source_system"],
                    "source_value": row["source_value"],
                    "target_id": row["target_id"],
                    "reason": row["match_type"],
                    "detail": row["note"],
                }
            )
    if sorted(events, key=lambda item: (item["source_system"], item["source_value"])) != sorted(
        expected, key=lambda item: (item["source_system"], item["source_value"])
    ):
        errors.append(f"{where} dq-events do not match the residue rows")
    sql = read(folder / "coverage.sql")
    asset = read(ASSETS / "coverage.sql")
    if not sql.startswith(f"-- Scenario: {where}\n"):
        errors.append(f"{where} coverage.sql is missing its scenario line")
    elif sql.split("\n", 1)[1] != asset:
        errors.append(f"{where} coverage.sql is not the shared check")


def check_package_files(folder: Path, meta: dict, skill_text: str, errors: list[str]) -> None:
    where = meta["id"]
    path = meta["path"]
    if "Id style:" not in skill_text or "Path:" not in skill_text or "Layer:" not in skill_text:
        errors.append(f"{where} skill output is missing path, layer, or id style")
    has_ddl = (folder / "ddl.sql").is_file()
    has_ingest = (folder / "ingest.sql").is_file()
    has_ticket = (folder / "ticket.md").is_file()
    if path == "upstream":
        if not ticket_complete(folder / "ticket.md"):
            errors.append(f"{where} ticket is incomplete")
        if has_ddl or has_ingest:
            errors.append(f"{where} upstream package includes a load")
        if "Steward:" in skill_text:
            errors.append(f"{where} upstream package names a steward")
    else:
        if has_ticket:
            errors.append(f"{where} load package includes a source ticket")
        if not has_ddl or not has_ingest:
            errors.append(f"{where} load package is missing DDL or ingest")
        else:
            ddl = read(folder / "ddl.sql")
            prefix = meta["table_prefix"]
            if f"CREATE TABLE {prefix}_code" not in ddl or f"CREATE TABLE {prefix}_crosswalk" not in ddl:
                errors.append(f"{where} DDL names drifted")
            if path == "source-aligned" and "Raw vault" not in ddl:
                errors.append(f"{where} DDL does not name the source-aligned layer")
            if path == "business-rules" and "Business vault" not in ddl:
                errors.append(f"{where} DDL does not name the business-rules layer")
            rendered = subprocess.run(
                [
                    sys.executable,
                    str(ASSETS / "ingest.py"),
                    str(folder / "values.csv"),
                    str(folder / "crosswalk.csv"),
                    prefix,
                ],
                check=False,
                capture_output=True,
                text=True,
            )
            if rendered.returncode != 0:
                errors.append(f"{where} ingest.py failed: {rendered.stderr.strip()}")
            elif rendered.stdout != read(folder / "ingest.sql"):
                errors.append(f"{where} ingest.sql does not match ingest.py")
        if path == "business-rules" and "Steward:" not in skill_text:
            errors.append(f"{where} is missing the steward line")
        if path == "source-aligned" and "Steward:" in skill_text:
            errors.append(f"{where} source-aligned output names a steward")
    if meta.get("agenda"):
        agenda = read(folder / "agenda.md") if (folder / "agenda.md").is_file() else ""
        if any(heading not in agenda for heading in AGENDA_HEADINGS):
            errors.append(f"{where} agenda is incomplete")
    elif (folder / "agenda.md").is_file():
        errors.append(f"{where} has an agenda it did not declare")
    if meta.get("paste"):
        paste = load_csv(folder / "paste.csv")
        active = [row for row in load_csv(folder / "values.csv") if row["status"] == "active"]
        active.sort(key=lambda row: int(row["sort_order"]))
        expected = [{"code": row["id"], "name": row["label"]} for row in active]
        if paste != expected:
            errors.append(f"{where} paste.csv is not the active rows in sort_order")


def check_okf(
    folder: Path,
    meta: dict,
    values: list[dict[str, str]],
    crosswalk: list[dict[str, str]],
    errors: list[str],
) -> None:
    where = meta["id"]
    bundle = folder / "okf"
    index = parse_frontmatter(read(bundle / "index.md"))
    if index is None:
        errors.append(f"{where} OKF index has no frontmatter")
        return
    front, body = index
    if unquote(front.get("okf_version", "")) != "0.3":
        errors.append(f"{where} okf_version is not 0.3")
    if unquote(front.get("license", "")) != "Apache-2.0":
        errors.append(f"{where} OKF license drifted")
    if front.get("type"):
        errors.append(f"{where} bundle index must not be a concept")
    for reserved in ("values/index.md", "crosswalk/index.md", "log.md"):
        text = read(bundle / reserved)
        if text.startswith("---"):
            errors.append(f"{where} {reserved} has frontmatter")
    if not re.search(r"^## \d{4}-\d{2}-\d{2}$", read(bundle / "log.md"), flags=re.M):
        errors.append(f"{where} log.md date heading drifted")
    by_id = {}
    for path in sorted((bundle / "values").glob("*.md")):
        if path.name == "index.md":
            continue
        parsed = parse_frontmatter(read(path))
        if parsed is None:
            errors.append(f"{where} {path.name} has no frontmatter")
            continue
        concept, concept_body = parsed
        problems = concept_problems(concept, meta["list_id"], "Code list value")
        errors.extend(f"{where} {path.name}: {problem}" for problem in problems)
        match = re.search(r"^Id: (.+)$", concept_body, flags=re.M)
        if match is None:
            errors.append(f"{where} {path.name} has no Id line")
            continue
        by_id[match.group(1)] = (concept, concept_body, path.name)
    if set(by_id) != {row["id"] for row in values}:
        errors.append(f"{where} OKF value ids do not match values.csv")
    for row in values:
        found = by_id.get(row["id"])
        if found is None:
            continue
        concept, concept_body, _name = found
        if unquote(concept.get("sort_order", "")) != row["sort_order"]:
            errors.append(f"{where} OKF sort_order for {row['id']} drifted")
        wanted = "deprecated" if row["status"] == "deprecated" else "stable"
        if unquote(concept.get("status", "")) != wanted:
            errors.append(f"{where} OKF status for {row['id']} is not {wanted}")
        if f"List status: {row['status']}" not in concept_body:
            errors.append(f"{where} OKF body status for {row['id']} drifted")
        if row["status"] == "deprecated":
            target = unquote(concept.get("superseded_by", ""))
            if not target.startswith("/values/") or not (bundle / target.lstrip("/")).is_file():
                errors.append(f"{where} deprecated {row['id']} has no live superseded_by")
        if row["status"] == "active" and "superseded_by" in concept:
            errors.append(f"{where} active {row['id']} has superseded_by")
        if row["parent_id"] and f"{row['parent_id']}.md" not in concept_body:
            errors.append(f"{where} {row['id']} does not link its parent")
    seen = set()
    for path in sorted((bundle / "crosswalk").glob("*.md")):
        if path.name == "index.md":
            continue
        parsed = parse_frontmatter(read(path))
        if parsed is None:
            errors.append(f"{where} crosswalk {path.name} has no frontmatter")
            continue
        concept, concept_body = parsed
        problems = concept_problems(concept, meta["list_id"], "Crosswalk mapping")
        errors.extend(f"{where} {path.name}: {problem}" for problem in problems)
        source = body_line(concept_body, "Source system")
        literal = body_line(concept_body, "Source value")
        target = body_line(concept_body, "Target id")
        match = body_line(concept_body, "Match type")
        if literal == '""':
            literal = ""
        seen.add((source, literal, target, match))
    wanted = {(row["source_system"], row["source_value"], row["target_id"], row["match_type"]) for row in crosswalk}
    if seen != wanted:
        errors.append(f"{where} OKF crosswalk rows do not match crosswalk.csv")
    if "Reference" in body:
        errors.append(f"{where} primary bundle uses the Reference fallback")


def concept_problems(concept: dict[str, str], list_id: str, expected_type: str) -> list[str]:
    problems = []
    if unquote(concept.get("type", "")) != expected_type:
        problems.append(f"type is {concept.get('type')!r}")
    if unquote(concept.get("code_list", "")) != list_id:
        problems.append("code_list drifted")
    if not re.fullmatch(r'"\d+"', concept.get("sort_order", "")):
        problems.append("sort_order is not a quoted integer")
    generated = concept.get("generated", "")
    if 'mece-context/0.1.0' not in generated or "2026-11-29T00:00:00Z" not in generated:
        problems.append("generated actor or timestamp drifted")
    if unquote(concept.get("status", "stable")) not in {"draft", "stable", "deprecated"}:
        problems.append("OKF status is outside the vocabulary")
    return problems


def body_line(body: str, label: str) -> str:
    match = re.search(rf"^{re.escape(label)}: (.*)$", body, flags=re.M)
    return "" if match is None else match.group(1).strip()


def package_zip(destination: Path, errors: list[str]) -> None:
    members = skill_members()
    if "SKILL.md" not in members:
        errors.append("skill folder is missing SKILL.md")
    if any(member.startswith("evals/") for member in members):
        errors.append("zip set includes evals")
    if destination.exists():
        destination.unlink()
    with zipfile.ZipFile(destination, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for member in members:
            archive.write(SKILL_DIR / member, f"mece-context/{member}")
    with zipfile.ZipFile(destination) as archive:
        names = archive.namelist()
        if "mece-context/SKILL.md" not in names:
            errors.append("zip is missing mece-context/SKILL.md")
        if any(name.startswith("/") or ".." in name for name in names):
            errors.append("zip contains an unsafe path")
        if any("/evals/" in f"/{name}" for name in names):
            errors.append("zip contains evals")


def run(zip_path: Path | None = None) -> list[str]:
    errors: list[str] = []
    try:
        check_skill_text(errors)
        check_references(errors)
        check_assets(errors)
        check_unit(errors)
        check_evals(errors)
        with tempfile.TemporaryDirectory() as temporary:
            package_zip(Path(temporary) / "mece-context.zip", errors)
        if zip_path is not None:
            package_zip(zip_path if zip_path.is_absolute() else ROOT / zip_path, errors)
        changelog = read(ROOT / "CHANGELOG.md")
        if "mece-context 0.1.0" not in changelog:
            errors.append("CHANGELOG.md does not mention mece-context 0.1.0")
        if "mece-context" not in read(ROOT / "README.md"):
            errors.append("README.md does not point at mece-context")
    except (OSError, UnicodeError, json.JSONDecodeError, csv.Error, ValueError, zipfile.BadZipFile) as exc:
        errors.append(str(exc))
    return errors


def main() -> int:
    parser = __import__("argparse").ArgumentParser(description="Validate the mece-context skill")
    parser.add_argument("--zip", type=Path, help="Write the skill zip to this path")
    args = parser.parse_args()
    errors = run(args.zip)
    if errors:
        for error in errors:
            print(f"FAIL {error}")
        print(f"{len(errors)} mece-context check(s) failed")
        return 1
    print("OK mece-context frontmatter, adapters, eval scores, OKF bundles, and zip layout")
    return 0


if __name__ == "__main__":
    sys.exit(main())
