#!/usr/bin/env python3
"""Write the public mece-context evals from one scored source.

Baselines are written answers to a one-paragraph prompt. They are not a live
model transcript. Re-run this, then scripts/check_skill.py.
"""

from __future__ import annotations

import csv
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_mece_context as ctx  # noqa: E402

EVALS = ctx.EVALS
ASSETS = ctx.ASSETS
NO_CURRENCY = "X" * 3
GENERATED = 'generated: { by: "mece-context/0.1.0", at: "2026-11-29T00:00:00Z" }'
UNMAPPED_DEF = "No target in this list. Do not guess."
PASS = [
    "Mutual exclusivity: Pass",
    "Exhaustiveness: Pass",
    "One dimension: Pass",
    "Stable ids: Pass",
    "Label clarity: Pass",
]


def value(id_, label, order, definition, status="active", parent="", replacement=""):
    row = {
        "id": id_,
        "label": label,
        "sort_order": str(order),
        "definition": definition,
        "parent_id": parent,
        "status": status,
    }
    if replacement:
        row["replacement"] = replacement
    return row


def cross(system, source, target, match, note=""):
    return {
        "source_system": system,
        "source_value": source,
        "target_id": target,
        "match_type": match,
        "note": note,
    }


def base_value(id_, label, order, definition="Baseline label."):
    return value(id_, label, order, definition)


def write_csv(path: Path, columns: list[str], rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns, lineterminator="\n", extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({column: row.get(column, "") for column in columns})


def value_filename(value_id: str) -> str:
    if value_id == "UNMAPPED":
        return "unmapped.md"
    return value_id.lower() + ".md"


def literal_list(rows: list[dict]) -> str:
    grouped: dict[str, list[str]] = {}
    for row in rows:
        grouped.setdefault(row["source_system"], []).append(row["source_value"] or "(blank)")
    return "; ".join(f"{system}: {', '.join(items)}" for system, items in grouped.items())


def load_ingest():
    spec = importlib.util.spec_from_file_location("mece_context_ingest", ASSETS / "ingest.py")
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def concept(kind: str, title: str, description: str, list_id: str, order: str, status: str, extra: list[str], body: str) -> str:
    lines = [
        "---",
        f'type: "{kind}"',
        f'title: "{title}"',
        f'description: "{description}"',
        f"tags: [{list_id}]",
        f"status: {status}",
        f"code_list: {list_id}",
        f'sort_order: "{order}"',
        GENERATED,
        *extra,
        "---",
        "",
        body.strip(),
        "",
    ]
    return "\n".join(lines)


def write_okf(folder: Path, scenario: dict, values: list[dict], crosswalk: list[dict]) -> None:
    bundle = folder / "okf"
    list_id = scenario["list_id"]
    by_id = {row["id"]: row for row in values}
    names = [value_filename(row["id"]) for row in values]
    if len(names) != len(set(names)):
        raise SystemExit(f"{scenario['id']} OKF filenames collide")
    ordered = sorted(values, key=lambda row: int(row["sort_order"]))
    for row in ordered:
        okf_status = "deprecated" if row["status"] == "deprecated" else "stable"
        extra = []
        if row["status"] == "deprecated":
            extra.append(f"superseded_by: /values/{value_filename(row['replacement'])}")
        body = [f"Id: {row['id']}", "", row["definition"], "", f"List status: {row['status']}"]
        if row["parent_id"]:
            parent = by_id[row["parent_id"]]
            body.append(f"Parent: [{parent['label']}]({value_filename(parent['id'])})")
        if row["status"] == "deprecated":
            replacement = by_id[row["replacement"]]
            body.append(f"Replacement: [{replacement['label']}]({value_filename(replacement['id'])})")
        text = concept(
            "Code list value",
            row["label"],
            row["definition"],
            list_id,
            row["sort_order"],
            okf_status,
            extra,
            "\n".join(body),
        )
        path = bundle / "values" / value_filename(row["id"])
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    ordered_cross = sorted(crosswalk, key=lambda row: (row["source_system"], row["source_value"] == "", row["source_value"]))
    for index, row in enumerate(ordered_cross, start=1):
        target = by_id[row["target_id"]]
        shown = row["source_value"] or "(blank)"
        literal = '""' if row["source_value"] == "" else row["source_value"]
        body = "\n".join(
            [
                f"Source system: {row['source_system']}",
                f"Source value: {literal}",
                f"Target id: {row['target_id']}",
                f"Match type: {row['match_type']}",
                f"Note: {row['note']}",
                f"Target: [{target['label']}](../values/{value_filename(target['id'])})",
            ]
        )
        text = concept(
            "Crosswalk mapping",
            f"{row['source_system']} {shown}",
            row["note"] or f"Maps {shown} to {row['target_id']}.",
            list_id,
            str(index * 10),
            "stable",
            [],
            body,
        )
        path = bundle / "crosswalk" / f"{index:03}.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    value_entries = [
        (value_filename(row["id"]), row["label"], row["definition"])
        for row in ordered
    ]
    cross_entries = []
    for index, row in enumerate(ordered_cross, start=1):
        shown = row["source_value"] or "(blank)"
        cross_entries.append((f"{index:03}.md", f"{row['source_system']} {shown}", row["match_type"]))
    (bundle / "values" / "index.md").write_text(index_body("Values", value_entries), encoding="utf-8")
    (bundle / "crosswalk" / "index.md").write_text(index_body("Crosswalk", cross_entries), encoding="utf-8")
    (bundle / "log.md").write_text(
        "# Update log\n\n## 2026-11-29\n* **Creation**: First public sample of this code list and crosswalk.\n",
        encoding="utf-8",
    )
    root_values = [(f"values/{href}", label, blurb) for href, label, blurb in value_entries]
    root_cross = [(f"crosswalk/{href}", label, blurb) for href, label, blurb in cross_entries]
    lines = [
        "---",
        'okf_version: "0.3"',
        f'title: "{scenario["okf_title"]}"',
        f'description: "{scenario["okf_description"]}"',
        "license: Apache-2.0",
        "---",
        "",
        "# Values",
        "",
    ]
    for href, label, blurb in root_values:
        lines.append(f"* [{label}]({href}) - {blurb}")
    lines.extend(["", "# Crosswalk", ""])
    for href, label, blurb in root_cross:
        lines.append(f"* [{label}]({href}) - {blurb}")
    lines.append("")
    (bundle / "index.md").write_text("\n".join(lines), encoding="utf-8")


def index_body(heading: str, entries: list[tuple[str, str, str]]) -> str:
    lines = [f"# {heading}", ""]
    for href, label, blurb in entries:
        lines.append(f"* [{label}]({href}) - {blurb}")
    lines.append("")
    return "\n".join(lines)


def write_scenario(scenario: dict, ingest) -> None:
    folder = EVALS / scenario["id"]
    folder.mkdir(parents=True, exist_ok=True)
    values = scenario["values"]
    crosswalk = scenario["crosswalk"]
    observed = [{"source_system": row["source_system"], "source_value": row["source_value"]} for row in crosswalk]
    write_csv(folder / "values.csv", ctx.VALUE_COLUMNS, values)
    write_csv(folder / "crosswalk.csv", ctx.CROSS_COLUMNS, crosswalk)
    write_csv(folder / "observed.csv", ["source_system", "source_value"], observed)
    write_csv(folder / "baseline-values.csv", ctx.VALUE_COLUMNS, scenario["baseline_values"])
    write_csv(folder / "baseline-crosswalk.csv", ctx.CROSS_COLUMNS, scenario["baseline_crosswalk"])
    if scenario["id_style"] == "short-code":
        codes = [{"label": row["label"], "id": row["id"]} for row in values if row["id"] != "UNMAPPED"]
        write_csv(folder / "codes.csv", ["label", "id"], codes)
    events = []
    for row in crosswalk:
        if row["match_type"] in {"unmapped", "one-to-many"} or row["target_id"] == "UNMAPPED":
            events.append(
                {
                    "list_id": scenario["list_id"],
                    "source_system": row["source_system"],
                    "source_value": row["source_value"],
                    "target_id": row["target_id"],
                    "reason": row["match_type"],
                    "detail": row["note"],
                }
            )
    write_csv(folder / "dq-events.csv", ctx.EVENT_COLUMNS, events)
    asset_sql = (ASSETS / "coverage.sql").read_text(encoding="utf-8")
    (folder / "coverage.sql").write_text(f"-- Scenario: {scenario['id']}\n{asset_sql}", encoding="utf-8")
    (folder / "prompt.md").write_text(scenario["brief"] + "\n\nValues: " + literal_list(crosswalk) + "\n", encoding="utf-8")
    (folder / "baseline-prompt.md").write_text(scenario["baseline_prompt"] + " " + literal_list(crosswalk) + "\n", encoding="utf-8")
    skill_cov = ctx.coverage_fraction(observed, crosswalk)
    base_cov = ctx.coverage_fraction(observed, scenario["baseline_crosswalk"])
    steward = f"\n{scenario['steward']}\n" if scenario.get("steward") else ""
    skill_text = (
        f"# {scenario['title']}\n\n"
        f"Path: {scenario['path']}\n"
        f"Layer: {scenario['layer']}\n"
        f"Id style: {scenario['id_line']}\n"
        f"Coverage: {skill_cov[0]}/{skill_cov[1]}\n\n"
        "Rubric\n"
        + "\n".join(PASS)
        + "\n\n"
        + scenario["skill_prose"]
        + "\n"
        + steward
    )
    (folder / "skill-output.md").write_text(skill_text, encoding="utf-8")
    base_text = (
        f"# Baseline\n\n"
        f"Coverage: {base_cov[0]}/{base_cov[1]}\n\n"
        "Rubric\n"
        + "\n".join(scenario["baseline_rubric"])
        + "\n\n"
        + scenario["baseline_prose"]
        + "\n"
    )
    (folder / "baseline-output.md").write_text(base_text, encoding="utf-8")
    write_okf(folder, scenario, values, crosswalk)
    meta = {
        "id": scenario["id"],
        "path": scenario["path"],
        "id_style": scenario["id_style"],
        "list_id": scenario["list_id"],
    }
    if scenario["path"] != "upstream":
        prefix = scenario["table_prefix"]
        meta["table_prefix"] = prefix
        layer = (
            "Source-aligned layer. Raw vault, medallion bronze, a source-aligned data product, or warehouse staging."
            if scenario["path"] == "source-aligned"
            else "Business-rules layer. Business vault, medallion silver or gold, a consumer data product, or a conformed dimension."
        )
        ddl = (
            f"-- {layer}\n"
            "-- Physical hubs, files, and load tools are local practice.\n"
            "-- Rollback for a new load: drop these tables or reload the previous seed.\n\n"
            f"CREATE TABLE {prefix}_code (\n"
            "  id VARCHAR(64),\n"
            "  label VARCHAR(256) NOT NULL,\n"
            "  sort_order INTEGER NOT NULL,\n"
            "  definition VARCHAR(2000) NOT NULL,\n"
            "  parent_id VARCHAR(64),\n"
            "  status VARCHAR(16) NOT NULL\n"
            ");\n\n"
            f"CREATE TABLE {prefix}_crosswalk (\n"
            "  source_system VARCHAR(128) NOT NULL,\n"
            "  source_value VARCHAR(512) NOT NULL,\n"
            "  target_id VARCHAR(64) NOT NULL,\n"
            "  match_type VARCHAR(32) NOT NULL,\n"
            "  note VARCHAR(2000)\n"
            ");\n"
        )
        (folder / "ddl.sql").write_text(ddl, encoding="utf-8")
        (folder / "ingest.sql").write_text(
            ingest.render(folder / "values.csv", folder / "crosswalk.csv", prefix),
            encoding="utf-8",
        )
    if scenario["path"] == "upstream":
        (folder / "ticket.md").write_text(scenario["ticket"], encoding="utf-8")
    if scenario.get("agenda"):
        meta["agenda"] = True
        (folder / "agenda.md").write_text(scenario["agenda_text"], encoding="utf-8")
    if scenario.get("paste"):
        meta["paste"] = True
        active = [row for row in values if row["status"] == "active"]
        active.sort(key=lambda row: int(row["sort_order"]))
        write_csv(
            folder / "paste.csv",
            ["code", "name"],
            [{"code": row["id"], "name": row["label"]} for row in active],
        )
    (folder / "scenario.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")


def score_folder(scenario: dict) -> dict:
    folder = EVALS / scenario["id"]
    meta = json.loads((folder / "scenario.json").read_text(encoding="utf-8"))
    observed = ctx.load_csv(folder / "observed.csv")
    skill_values = ctx.load_csv(folder / "values.csv")
    skill_cross = ctx.load_csv(folder / "crosswalk.csv")
    base_values = ctx.load_csv(folder / "baseline-values.csv")
    base_cross = ctx.load_csv(folder / "baseline-crosswalk.csv")
    official = {}
    if meta["id_style"] == "short-code":
        for row in ctx.load_csv(folder / "codes.csv"):
            official[row["label"]] = row["id"]
    skill = ctx.score_output(observed, skill_values, skill_cross, meta["id_style"], official)
    base = ctx.score_output(observed, base_values, base_cross, meta["id_style"], official)
    skill["mece"] = ctx.rubric_passes((folder / "skill-output.md").read_text(encoding="utf-8"))[0]
    base["mece"] = ctx.rubric_passes((folder / "baseline-output.md").read_text(encoding="utf-8"))[0]
    skill["package"] = ctx.package_score(meta["path"], (folder / "skill-output.md").read_text(encoding="utf-8"), folder, skill=True)
    base["package"] = ctx.package_score(meta["path"], (folder / "baseline-output.md").read_text(encoding="utf-8"), folder, skill=False)
    return {"skill": skill, "baseline": base, "verdict": scenario["verdict"]}


def write_comparison(scores: dict, scenarios: list[dict]) -> None:
    headers = [
        "Scenario",
        "Path",
        "Skill coverage",
        "Baseline coverage",
        "Skill unique ids",
        "Baseline unique ids",
        "Skill UNMAPPED",
        "Baseline UNMAPPED",
        "Skill determinism",
        "Baseline determinism",
        "Skill MECE",
        "Baseline MECE",
        "Skill package",
        "Baseline package",
        "Verdict",
    ]
    lines = [
        "# Eval comparison",
        "",
        "Worked outputs on public samples. Each baseline answers the one-paragraph prompt in that scenario. The baselines were written for this package. They are not a live model transcript. The baseline prompt asks for a clean list and a mapping. It does not mention a sentinel, stable ids, a ticket, or a steward. A prompt that copied the skill rules would score closer.",
        "",
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join("---" for _ in headers) + " |",
    ]
    by_id = {scenario["id"]: scenario for scenario in scenarios}

    def cell(flag: bool) -> str:
        return "pass" if flag else "fail"

    for scenario_id in ctx.SCENARIO_IDS:
        scenario = by_id[scenario_id]
        score = scores[scenario_id]
        row = [
            scenario_id,
            scenario["path"],
            cell(score["skill"]["coverage"]),
            cell(score["baseline"]["coverage"]),
            cell(score["skill"]["unique_ids"]),
            cell(score["baseline"]["unique_ids"]),
            cell(score["skill"]["unmapped"]),
            cell(score["baseline"]["unmapped"]),
            cell(score["skill"]["determinism"]),
            cell(score["baseline"]["determinism"]),
            cell(score["skill"]["mece"]),
            cell(score["baseline"]["mece"]),
            cell(score["skill"]["package"]),
            cell(score["baseline"]["package"]),
            "not clear" if score["verdict"] == "not-clear" else score["verdict"],
        ]
        lines.append("| " + " | ".join(row) + " |")
    lines.append("")
    for scenario_id in ctx.SCENARIO_IDS:
        lines.append(f"## {scenario_id}")
        lines.append("")
        lines.append(by_id[scenario_id]["honesty"])
        lines.append("")
    lines.extend(
        [
            "## Open questions",
            "",
            "OKF v0.3 does not define `code_list` or `sort_order`. The specification says producers should prefix their own keys, for example `x-mece-code-list`. v0.1 writes the unprefixed names because the adapter's public shape uses them, and a consumer must not reject unknown keys.",
            "",
            "A many-to-many concordance cannot be a function of one target id. v0.1 keeps one row and parks the split on UNMAPPED. A bridge adapter with many rows per source is not built.",
            "",
            "These samples are the observed literals, not the full ISO, NAICS, FHIR, or GPC publications. A new vintage of a standard is a new list.",
            "",
            "Whether a data-quality event fails a build is local policy. The SQL check returns rows and does not raise.",
            "",
            "Blank id mode is specified and checked on the contract example. It is not a full public scenario.",
            "",
            "Aligning `mece-taxonomy` ids and sort order with this contract is a later change. This package does not edit that skill.",
            "",
        ]
    )
    (EVALS / "comparison.md").write_text("\n".join(lines), encoding="utf-8")


def ticket(summary: str, description: str, justification: str, tables: str) -> str:
    return (
        "# Change request\n\n"
        "## Summary\n\n"
        f"{summary}\n\n"
        "## Description\n\n"
        f"{description} The author of this request does not deploy it.\n\n"
        "## Business justification\n\n"
        f"{justification}\n\n"
        "## Affected tables\n\n"
        f"{tables}\n\n"
        "## Mapping attachment\n\n"
        "crosswalk.csv in this package. Do not retype the mapping.\n\n"
        "## Acceptance criteria\n\n"
        "Coverage is 100 percent of the observed literals, non-blank ids are unique, UNMAPPED is present and active, and the source data owner has accepted the list.\n\n"
        "## Rollback\n\n"
        "The source owner restores the previous values from the backup taken before the change. The source data owner decides.\n"
    )


def agenda() -> str:
    return (
        "# Workshop agenda\n\n"
        "## Purpose\n\n"
        "Agree which registration literals may lose detail when stored as FHIR administrative gender.\n\n"
        "## Decisions\n\n"
        "Nonbinary, NB, and X map to other with the loss noted. Prefer not to say maps to unknown. N/A and a blank stay unmapped rather than unknown.\n\n"
        "## Attendees\n\n"
        "Source system owner, source data owner, and registration operations. No person is named in this public sample.\n\n"
        "## Timeboxes\n\n"
        "Ten minutes on the four codes. Fifteen minutes on the lossy rows. Ten minutes on the residue.\n\n"
        "## Output\n\n"
        "An accepted crosswalk, or rows that stay on the residue until a named owner decides.\n"
    )


def unmapped(order=9000):
    return value("UNMAPPED", "Unmapped", order, UNMAPPED_DEF)


def scenarios() -> list[dict]:
    eat = "711110 722110 722211 722212 722213 722310 722320"
    grocery = "445110 445120 447110 452910 454390"
    eat_note = f"1987 SIC 5812 splits in the Census 2002 concordance. Candidates: {eat}"
    grocery_note = f"1987 SIC 5411 splits in the Census 2002 concordance. Candidates: {grocery}"
    naics = [
        ("334111", "Electronic Computer Manufacturing"),
        ("445110", "Supermarkets and Other Grocery (except Convenience) Stores"),
        ("445120", "Convenience Stores"),
        ("447110", "Gasoline Stations with Convenience Stores"),
        ("452910", "Warehouse Clubs and Supercenters"),
        ("454390", "Other Direct Selling Establishments"),
        ("541110", "Offices of Lawyers"),
        ("711110", "Theater Companies and Dinner Theaters"),
        ("722110", "Full-Service Restaurants"),
        ("722211", "Limited-Service Restaurants"),
        ("722212", "Cafeterias"),
        ("722213", "Snack and Nonalcoholic Beverage Bars"),
        ("722310", "Food Service Contractors"),
        ("722320", "Caterers"),
    ]
    sic_values = [
        value(code, label, (index + 1) * 10, f"2002 NAICS code {code} in this observed sample.")
        for index, (code, label) in enumerate(naics)
    ] + [unmapped()]
    sic_cross = [
        cross("erp", "5812", "UNMAPPED", "one-to-many", eat_note),
        cross("erp", "Eating Places", "UNMAPPED", "one-to-many", eat_note),
        cross("erp", "5812 Eating Places", "UNMAPPED", "one-to-many", eat_note),
        cross("crm", "5411", "UNMAPPED", "one-to-many", grocery_note),
        cross("crm", "Grocery Stores", "UNMAPPED", "one-to-many", grocery_note),
        cross("billing", "8111", "541110", "exact", "1987 SIC to 2002 NAICS is one to one in the Census file."),
        cross("billing", "Legal Services", "541110", "synonym", "Census title for SIC 8111."),
        cross("billing", "lawyers", "541110", "synonym", "Informal name, not the Census title."),
        cross("billing", "3571", "334111", "exact", "1987 SIC to 2002 NAICS is one to one in the Census file."),
        cross("billing", "Electronic Computers", "334111", "synonym", "Census title for SIC 3571."),
        cross("billing", "computer manufacturing", "334111", "synonym", "Informal name used in the billing extract."),
        cross("file", "9999", "UNMAPPED", "unmapped", "Not a 1987 SIC code in this concordance."),
        cross("file", "misc", "UNMAPPED", "unmapped", "Not a SIC code."),
        cross("file", "", "UNMAPPED", "unmapped", "Missing."),
    ]
    eat_2022 = [
        ("711110", "Theater Companies and Dinner Theaters"),
        ("722511", "Full-Service Restaurants"),
        ("722513", "Limited-Service Restaurants"),
        ("722514", "Cafeterias, Grill Buffets, and Buffets"),
        ("722515", "Snack and Nonalcoholic Beverage Bars"),
        ("722310", "Food Service Contractors"),
        ("722320", "Caterers"),
    ]
    grocery_2022 = [
        ("445110", "Supermarkets and Other Grocery (except Convenience) Stores"),
        ("445131", "Convenience Retailers"),
        ("457110", "Gasoline Stations with Convenience Stores"),
        ("455211", "Warehouse Clubs and Supercenters"),
        ("454390", "Other Direct Selling Establishments"),
    ]
    sic_base_values = []
    seen = []
    for code, label in eat_2022 + grocery_2022 + [("541110", "Offices of Lawyers"), ("334111", "Electronic Computer Manufacturing")]:
        if code not in seen:
            seen.append(code)
            sic_base_values.append(base_value(code, label, len(seen) * 10, "Baseline NAICS label, vintages mixed."))
    sic_base_cross = []
    for source in ("5812", "Eating Places", "5812 Eating Places"):
        for code, _label in eat_2022:
            sic_base_cross.append(cross("erp", source, code, "exact", "One Census pair, as a repeated source row."))
    for source in ("5411", "Grocery Stores"):
        for code, _label in grocery_2022:
            sic_base_cross.append(cross("crm", source, code, "exact", "One Census pair, as a repeated source row."))
    for source, target in (
        ("8111", "541110"),
        ("Legal Services", "541110"),
        ("lawyers", "541110"),
        ("3571", "334111"),
        ("Electronic Computers", "334111"),
        ("computer manufacturing", "334111"),
    ):
        sic_base_cross.append(cross("billing", source, target, "exact", "One-to-one pair."))
    countries = [
        value("US", "United States", 10, "The country identified by ISO 3166-1 alpha-2 US in this observed sample."),
        value("DE", "Germany", 20, "The country identified by ISO 3166-1 alpha-2 DE in this observed sample."),
        value("GB", "United Kingdom", 30, "The country identified by ISO 3166-1 alpha-2 GB in this observed sample. UK is not this id."),
        value("FR", "France", 40, "The country identified by ISO 3166-1 alpha-2 FR in this observed sample."),
        value("NL", "Netherlands", 50, "The country identified by ISO 3166-1 alpha-2 NL in this observed sample."),
        unmapped(),
    ]
    country_cross = [
        cross("crm", "USA", "US", "synonym", "Common abbreviation. The id is the alpha-2."),
        cross("crm", "U.S.", "US", "synonym", "Punctuated abbreviation."),
        cross("crm", "United States", "US", "exact", ""),
        cross("crm", "United States of America", "US", "synonym", "Long name."),
        cross("crm", "us", "US", "synonym", "Letter case."),
        cross("erp", "DE", "DE", "exact", ""),
        cross("erp", "Germany", "DE", "synonym", ""),
        cross("erp", "Deutschland", "DE", "synonym", "German name."),
        cross("erp", "Ger", "DE", "synonym", "Abbreviation. Confirm it is not a city name."),
        cross("web", "UK", "GB", "synonym", "UK is exceptionally reserved. The alpha-2 id is GB."),
        cross("web", "United Kingdom", "GB", "exact", ""),
        cross("web", "Great Britain", "GB", "narrower", "Great Britain omits Northern Ireland. This sample has no finer id."),
        cross("web", "England", "GB", "narrower", "England is one country of the United Kingdom. This sample has no finer id."),
        cross("file", "FR", "FR", "exact", ""),
        cross("file", "France", "FR", "synonym", ""),
        cross("file", "Holland", "NL", "narrower", "Holland is a region. The country id in this sample is NL."),
        cross("file", "N/A", "UNMAPPED", "unmapped", "Not a country."),
        cross("file", "XX", "UNMAPPED", "unmapped", "Not an assigned alpha-2 in this sample."),
        cross("file", "Europa", "UNMAPPED", "unmapped", "A region, not a country in this list."),
        cross("file", "", "UNMAPPED", "unmapped", "Missing."),
    ]
    country_base_values = [
        base_value("US", "United States", 10),
        base_value("DE", "Germany", 20),
        base_value("UK", "United Kingdom", 30, "Baseline used UK."),
        base_value("FR", "France", 40),
        base_value("NL", "Netherlands", 50),
    ]
    country_keep = {
        "USA": "US",
        "U.S.": "US",
        "United States": "US",
        "United States of America": "US",
        "us": "US",
        "DE": "DE",
        "Germany": "DE",
        "Deutschland": "DE",
        "Ger": "DE",
        "UK": "UK",
        "United Kingdom": "UK",
        "Great Britain": "UK",
        "England": "UK",
        "FR": "FR",
        "France": "FR",
        "Holland": "NL",
    }
    country_base_cross = [
        cross(row["source_system"], row["source_value"], country_keep[row["source_value"]], "exact", "Baseline kept this literal.")
        for row in country_cross
        if row["source_value"] in country_keep
    ]
    money = [
        value("USD", "US dollar", 10, "ISO 4217 alphabetic code USD in this observed sample. Numeric 840 is the same concept."),
        value("EUR", "Euro", 20, "ISO 4217 alphabetic code EUR in this observed sample. Numeric 978 is the same concept."),
        value("GBP", "Pound sterling", 30, "ISO 4217 alphabetic code GBP in this observed sample. Numeric 826 is the same concept."),
        value("JPY", "Yen", 40, "ISO 4217 alphabetic code JPY in this observed sample. Numeric 392 is the same concept."),
        value(NO_CURRENCY, "No currency", 50, f"ISO 4217 alphabetic code {NO_CURRENCY} for a transaction with no currency. Numeric 999 is the same concept."),
        unmapped(),
    ]
    money_cross = [
        cross("ledger", "USD", "USD", "exact", ""),
        cross("ledger", "US$", "USD", "synonym", "Dollar sign qualified with US."),
        cross("ledger", "US Dollar", "USD", "synonym", ""),
        cross("ledger", "840", "USD", "synonym", "ISO 4217 numeric."),
        cross("ledger", "EUR", "EUR", "exact", ""),
        cross("ledger", "€", "EUR", "synonym", "Euro sign."),
        cross("ledger", "Euro", "EUR", "synonym", ""),
        cross("ledger", "978", "EUR", "synonym", "ISO 4217 numeric."),
        cross("ledger", "GBP", "GBP", "exact", ""),
        cross("ledger", "UKP", "GBP", "synonym", "Not an ISO 4217 code. Common stand-in for GBP."),
        cross("ledger", "826", "GBP", "synonym", "ISO 4217 numeric."),
        cross("ledger", "JPY", "JPY", "exact", ""),
        cross("ledger", "yen", "JPY", "synonym", ""),
        cross("ledger", "¥", "JPY", "synonym", "Yen sign."),
        cross("ledger", "392", "JPY", "synonym", "ISO 4217 numeric."),
        cross("ledger", NO_CURRENCY, NO_CURRENCY, "exact", ""),
        cross("ledger", "999", NO_CURRENCY, "synonym", "ISO 4217 numeric for no currency."),
        cross("ledger", "$", "UNMAPPED", "unmapped", "The dollar sign is shared by USD and other currencies. Only USD is in this sample."),
        cross("ledger", "pound", "UNMAPPED", "unmapped", "Pound is shared by GBP and other currencies. Only GBP is in this sample."),
        cross("ledger", "BTC", "UNMAPPED", "unmapped", "Not an ISO 4217 alphabetic code."),
        cross("ledger", "", "UNMAPPED", "unmapped", "Missing."),
    ]
    money_base_values = [
        base_value("USD", "US dollar", 10),
        base_value("EUR", "Euro", 20),
        base_value("GBP", "Pound sterling", 30),
        base_value("JPY", "Yen", 40),
        base_value(NO_CURRENCY, "No currency", 50),
        base_value("BTC", "Bitcoin", 60, "Baseline invented this code."),
    ]
    money_target = {
        "USD": "USD",
        "US$": "USD",
        "US Dollar": "USD",
        "840": "USD",
        "EUR": "EUR",
        "€": "EUR",
        "Euro": "EUR",
        "978": "EUR",
        "GBP": "GBP",
        "UKP": "GBP",
        "826": "GBP",
        "JPY": "JPY",
        "yen": "JPY",
        "¥": "JPY",
        "392": "JPY",
        NO_CURRENCY: NO_CURRENCY,
        "999": NO_CURRENCY,
        "$": "USD",
        "pound": "GBP",
        "BTC": "BTC",
    }
    money_base_cross = [
        cross("ledger", row["source_value"], money_target[row["source_value"]], "exact", "Baseline mapped this literal.")
        for row in money_cross
        if row["source_value"] in money_target
    ]
    gender = [
        value("male", "Male", 10, "Male as recorded for administration. FHIR code male. Not a gender-identity list."),
        value("female", "Female", 20, "Female as recorded for administration. FHIR code female. Not a gender-identity list."),
        value("other", "Other", 30, "Administrative other. Gender-identity detail is not in this value set."),
        value("unknown", "Unknown", 40, "Administrative unknown. A missing literal is not this value."),
        unmapped(),
    ]
    gender_cross = [
        cross("hl7v2", "M", "male", "exact", "v2 map is equivalent."),
        cross("hl7v2", "F", "female", "exact", "v2 map is equivalent."),
        cross("hl7v2", "U", "unknown", "exact", "v2 map is equivalent."),
        cross("hl7v2", "O", "other", "synonym", "v2 Other."),
        cross("hl7v2", "A", "other", "narrower", "v2 Ambiguous is narrower than FHIR other."),
        cross("clinic", "Male", "male", "exact", ""),
        cross("clinic", "Female", "female", "exact", ""),
        cross("clinic", "X", "other", "narrower", "X is not a FHIR administrative-gender code."),
        cross("clinic", "Nonbinary", "other", "narrower", "Gender-identity detail is not in this value set."),
        cross("clinic", "NB", "other", "narrower", "Abbreviation of a gender identity. Detail is not in this value set."),
        cross("clinic", "Unknown", "unknown", "exact", ""),
        cross("clinic", "UNK", "unknown", "synonym", "Common abbreviation."),
        cross("clinic", "Prefer not to say", "unknown", "narrower", "A refusal. Recorded as unknown here. A privacy flag would be a second list."),
        cross("hr", "1", "male", "synonym", "Local code in this public sample."),
        cross("hr", "2", "female", "synonym", "Local code in this public sample."),
        cross("hr", "N/A", "UNMAPPED", "unmapped", "Not the same concept as unknown."),
        cross("hr", "", "UNMAPPED", "unmapped", "Missing. Not the same concept as unknown."),
    ]
    gender_base_values = [
        base_value("male", "Male", 10),
        base_value("female", "Female", 20),
        base_value("other", "Other", 30),
        base_value("unknown", "Unknown", 40),
    ]
    gender_target = {
        "M": "male",
        "F": "female",
        "U": "unknown",
        "O": "other",
        "A": "other",
        "Male": "male",
        "Female": "female",
        "X": "other",
        "Nonbinary": "other",
        "NB": "other",
        "Unknown": "unknown",
        "UNK": "unknown",
        "Prefer not to say": "unknown",
        "1": "male",
        "2": "female",
        "N/A": "unknown",
        "": "unknown",
    }
    gender_base_cross = [
        cross(row["source_system"], row["source_value"], gender_target[row["source_value"]], "exact", "Baseline used the four codes for every literal.")
        for row in gender_cross
    ]
    gpc = [
        value("50240100", "Meat and poultry, prepared or processed", 10, "GPC class 50240100, parent of the pork brick in this observed sample."),
        value("10005781", "Pork, prepared or processed", 20, "GPC brick 10005781 for prepared or processed pork.", parent="50240100"),
        value("10000025", "Milk (perishable)", 30, "GPC brick 10000025. Shelf-stable milk is a different brick and is not in this sample."),
        value("10000217", "Jams, jellies, and preserves", 40, "GPC brick 10000217. The published jam example uses this brick."),
        value("72010300", "Major cooking appliances", 50, "GPC class 72010300. The published example sits under segment 72000000 and family 72010000."),
        value("10001950", "Ovens", 60, "GPC brick 10001950, child of class 72010300.", parent="72010300"),
        unmapped(),
    ]
    gpc_cross = [
        cross("catalog", "strawberry jam", "10000217", "synonym", "The published example for this brick is a shelf-stable jam."),
        cross("catalog", "jam", "10000217", "synonym", ""),
        cross("catalog", "marmalade", "10000217", "narrower", "Often this brick. Confirm against the brick definition before a production load."),
        cross("catalog", "fresh milk", "10000025", "synonym", ""),
        cross("catalog", "whole milk", "10000025", "narrower", "Perishable whole milk. Shelf-stable milk is outside this sample."),
        cross("catalog", "milk", "UNMAPPED", "one-to-many", "Perishable and shelf-stable milk are different bricks. Only 10000025 is in this sample."),
        cross("catalog", "cooked ham", "10005781", "narrower", "The published cured-ham example lands on this prepared-meat brick. Unprepared pork is a different brick."),
        cross("catalog", "ham", "UNMAPPED", "one-to-many", "Prepared and unprepared pork are different bricks. Only 10005781 is in this sample."),
        cross("catalog", "electric oven", "10001950", "synonym", ""),
        cross("catalog", "oven", "10001950", "synonym", ""),
        cross("catalog", "01234567890512", "UNMAPPED", "unmapped", "A GTIN identifies one trade item, not a brick."),
        cross("catalog", "misc product", "UNMAPPED", "unmapped", "No brick in this sample."),
    ]
    gpc_base_values = [
        base_value("10000217", "Jams, jellies, and preserves", 10),
        base_value("10000025", "Milk (perishable)", 20),
        base_value("10009999", "Ham", 30, "Baseline invented this brick."),
        base_value("10001950", "Ovens", 40),
        base_value("OTHER", "Other", 50, "Baseline residue under another id."),
    ]
    gpc_keep = {
        "strawberry jam": "10000217",
        "jam": "10000217",
        "marmalade": "10000217",
        "fresh milk": "10000025",
        "whole milk": "10000025",
        "milk": "10000025",
        "cooked ham": "10009999",
        "ham": "10009999",
        "electric oven": "10001950",
        "oven": "10001950",
    }
    gpc_base_cross = [
        cross("catalog", row["source_value"], gpc_keep[row["source_value"]], "exact", "Baseline mapped this literal.")
        for row in gpc_cross
        if row["source_value"] in gpc_keep
    ]
    customer = [
        value("prospect", "Prospect", 10, "A party that has not placed an order."),
        value("active", "Active", 20, "A party we currently sell to."),
        value("on-hold", "On hold", 30, "The commercial relationship is paused and expected to resume."),
        value("closed", "Closed", 40, "The commercial relationship has ended."),
        value("inactive", "Inactive", 50, "Retired id. Use closed. Do not reuse this id.", status="deprecated", replacement="closed"),
        unmapped(),
    ]
    customer_cross = [
        cross("crm", "Lead", "prospect", "many-to-one", "Lead and prospect are different marketing stages. This list keeps one pre-customer value."),
        cross("crm", "Prospect", "prospect", "exact", ""),
        cross("crm", "Customer", "active", "synonym", ""),
        cross("crm", "Former Customer", "closed", "synonym", ""),
        cross("crm", "Inactive", "UNMAPPED", "one-to-many", "Could be on hold or closed. The deprecated id inactive is not a target."),
        cross("crm", "Do Not Contact", "UNMAPPED", "unmapped", "Consent is a second list."),
        cross("crm", "", "UNMAPPED", "unmapped", "Missing."),
        cross("erp", "Active", "active", "exact", ""),
        cross("erp", "On Hold", "on-hold", "synonym", ""),
        cross("erp", "Closed", "closed", "exact", ""),
        cross("erp", "Blocked", "UNMAPPED", "unmapped", "A credit block is a second list."),
        cross("erp", "01", "active", "synonym", "Local ERP code in this synthetic extract."),
        cross("erp", "02", "closed", "synonym", "Local ERP code in this synthetic extract."),
        cross("erp", "99", "UNMAPPED", "unmapped", "Unknown local code."),
    ]
    customer_labels = [
        ("1", "Lead"),
        ("2", "Prospect"),
        ("3", "Customer"),
        ("4", "Former Customer"),
        ("5", "Inactive"),
        ("6", "Do Not Contact"),
        ("7", "Active"),
        ("8", "On Hold"),
        ("9", "Closed"),
        ("10", "Blocked"),
    ]
    customer_base_values = [base_value(id_, label, index * 10) for index, (id_, label) in enumerate(customer_labels, start=1)]
    customer_keep = {
        ("crm", "Lead"): "1",
        ("crm", "Prospect"): "2",
        ("crm", "Customer"): "3",
        ("crm", "Former Customer"): "4",
        ("crm", "Inactive"): "5",
        ("crm", "Do Not Contact"): "6",
        ("erp", "Active"): "7",
        ("erp", "On Hold"): "8",
        ("erp", "Closed"): "9",
        ("erp", "Blocked"): "10",
        ("erp", "01"): "7",
        ("erp", "02"): "9",
    }
    customer_base_cross = [
        cross(system, source, target, "exact", "Baseline kept the source label as its own value.")
        for (system, source), target in customer_keep.items()
    ]
    source_aligned = "source-aligned. Raw vault, bronze, a source-aligned data product, or a staging table. Physical load is local practice."
    upstream = "upstream. Not loaded into a vault, a medallion, a data product, or a warehouse. The change request goes to the source owner."
    business = "business-rules. Business vault, silver or gold, a consumer data product, or a conformed dimension. Physical load is local practice."
    return [
        {
            "id": "iso-3166",
            "title": "ISO 3166 country sample",
            "path": "source-aligned",
            "id_style": "short-code",
            "list_id": "iso-3166-sample",
            "table_prefix": "iso3166",
            "verdict": "skill",
            "okf_title": "ISO 3166 country sample",
            "okf_description": "Observed country literals conformed to five alpha-2 codes plus the residue.",
            "layer": source_aligned,
            "id_line": "short code, because ISO 3166-1 alpha-2 is already the stable public identifier.",
            "brief": "Land this crosswalk next to the raw customer file. Do not open a ticket against the source. The domain is the countries in the extract, not the full ISO 3166 list. Source pages: https://www.iso.org/iso-3166-country-codes.html",
            "baseline_prompt": "Clean these country strings into one ISO country list and map every raw value to an official code.",
            "values": countries,
            "crosswalk": country_cross,
            "baseline_values": country_base_values,
            "baseline_crosswalk": country_base_cross,
            "skill_prose": "The sample is the literals in the brief, not the full ISO 3166 list. UK maps to GB because UK is not the alpha-2. England, Great Britain, and Holland stay narrower, and the note states the loss. Europa, XX, N/A, and the blank stay on the residue. Seeds, the SQL check, and the OKF bundle are in this folder. The DDL is a skeleton for the source-aligned layer.",
            "baseline_rubric": [
                "Mutual exclusivity: Pass",
                "Exhaustiveness: Fail — N/A, XX, Europa, and a blank have no row.",
                "One dimension: Pass",
                "Stable ids: Fail — UK is not the alpha-2.",
                "Label clarity: Review — England is mapped as if it were the whole United Kingdom.",
            ],
            "baseline_prose": "The list uses US, DE, UK, FR, and NL. Junk literals are dropped. England and Great Britain are stored as UK.",
            "honesty": "The skill wins coverage, the residue, determinism, and the rubric. It ties on unique ids and the package column, because a steward and a ticket are not required on the source-aligned path. The baseline uses UK as the code and drops N/A, XX, Europa, and the blank. The sample is five countries, not the full ISO 3166 list.",
        },
        {
            "id": "iso-4217",
            "title": "ISO 4217 currency sample",
            "path": "upstream",
            "id_style": "short-code",
            "list_id": "iso-4217-sample",
            "verdict": "skill",
            "okf_title": "ISO 4217 currency sample",
            "okf_description": "Observed currency literals conformed to five ISO 4217 alphabetic codes plus the residue.",
            "layer": upstream,
            "id_line": "short code, because ISO 4217 alphabetic codes are already the stable public identifier.",
            "brief": "Do not load a warehouse table. Send a change request to the ledger owner so the source stores ISO 4217 alphabetic codes. The domain is the currencies in the extract, not the full list. Source page: https://www.iso.org/iso-4217-currency-codes.html",
            "baseline_prompt": "Map these currency texts to ISO 4217 and give one code list plus a mapping.",
            "values": money,
            "crosswalk": money_cross,
            "baseline_values": money_base_values,
            "baseline_crosswalk": money_base_cross,
            "ticket": ticket(
                "Adopt ISO 4217 alphabetic codes on the ledger currency field.",
                "The ledger stores symbols, numeric codes, and local stand-ins beside alphabetic codes. The attachment maps each observed literal.",
                "A finance report and a context layer need one currency id. A bare dollar sign is ambiguous and a model will misread it.",
                "The source ledger currency-code table and the document currency column. No warehouse table.",
            ),
            "skill_prose": "Alphabetic codes are preserved, including the no-currency code, which is a real ISO 4217 code and is not the residue. The bare dollar sign and the word pound stay on the residue because each names more than one currency. BTC stays on the residue. This package is a change request. It does not load a table.",
            "baseline_rubric": [
                "Mutual exclusivity: Fail — the dollar sign is collapsed into US dollar.",
                "Exhaustiveness: Fail — the blank is dropped, and BTC is not an ISO 4217 code.",
                "One dimension: Pass",
                "Stable ids: Fail — BTC is not an ISO 4217 alphabetic code.",
                "Label clarity: Review — pound is mapped as if it were pound sterling only.",
            ],
            "baseline_prose": "The list uses the familiar alphabetic codes, maps the dollar sign to USD and pound to GBP, invents BTC, and drops the blank.",
            "honesty": "The skill wins the residue, determinism, the rubric, and the change request. It ties on unique ids. The baseline maps the bare dollar sign to USD and the word pound to GBP, and it invents a code for BTC. A plain prompt can still name the real alphabetic codes. The sample is not the full ISO 4217 list.",
        },
        {
            "id": "sic-naics",
            "title": "SIC to NAICS 2002 sample",
            "path": "business-rules",
            "id_style": "short-code",
            "list_id": "sic-naics-2002-sample",
            "table_prefix": "sic2002",
            "verdict": "not-clear",
            "okf_title": "SIC to 2002 NAICS sample",
            "okf_description": "Observed SIC literals against the Census 1987 SIC to 2002 NAICS concordance, plus the residue.",
            "layer": business,
            "id_line": "short code, because the Census 2002 NAICS code is the stable id for this vintage.",
            "brief": "Apply this in the conformed layer. The industry classification steward owns the crosswalk. No person is named. Use the Census 1987 SIC to 2002 NAICS concordance only. A later NAICS year is a different list. Source file: https://www2.census.gov/library/reference/naics/technical-documentation/concordance/1987_sic_to_2002_naics.xls",
            "baseline_prompt": "Map these SIC literals to NAICS and list every NAICS code the concordance gives.",
            "values": sic_values,
            "crosswalk": sic_cross,
            "baseline_values": sic_base_values,
            "baseline_crosswalk": sic_base_cross,
            "steward": "Steward: Industry classification steward. Role only. A person is still required.",
            "skill_prose": "The Census file is one-to-many for SIC 5812 and SIC 5411. Those literals stay on the residue, and the note lists the 2002 candidate codes. SIC 8111 and SIC 3571 are one-to-one. A 2022 code such as 722511 is a different list, not a rewrite of 722110. The rubric passes because every literal has one row and the list does not pretend a split is one code. The crosswalk is not a function. The steward owns any later choice of a primary.",
            "baseline_rubric": [
                "Mutual exclusivity: Fail — one SIC is given several NAICS targets, and the vintages are mixed.",
                "Exhaustiveness: Fail — 9999, misc, and the blank have no row.",
                "One dimension: Pass",
                "Stable ids: Fail — 2022 restaurant and grocery codes are mixed with 2002 codes.",
                "Label clarity: Review — a repeated source row does not say which target to load.",
            ],
            "baseline_prose": "Each split SIC is repeated once per target. Restaurant and grocery codes follow a later NAICS vintage. Junk literals are dropped. There is no steward.",
            "honesty": "The skill passes the contract: one row per literal, candidates in the note, 2002 codes only, and a steward role. The baseline repeats each split SIC once per later-vintage target and drops the junk literals. That bridge is closer to the Census file, and the one-row rule cannot hold it. The skill does not clearly beat the baseline for a loader that needs every Census pair.",
        },
        {
            "id": "fhir-gender",
            "title": "FHIR administrative gender",
            "path": "upstream",
            "id_style": "short-code",
            "list_id": "fhir-administrative-gender",
            "verdict": "skill",
            "agenda": True,
            "agenda_text": agenda(),
            "okf_title": "FHIR administrative gender",
            "okf_description": "Observed registration literals conformed to the four FHIR administrative-gender codes plus the residue.",
            "layer": upstream,
            "id_line": "short code, because the FHIR administrative-gender code is already the stable public identifier.",
            "brief": "Do not edit the clinical system. Open a change request and a short workshop for the registration owner. The value set is FHIR administrative gender, four codes, not a gender-identity list. Source: http://hl7.org/fhir/ValueSet/administrative-gender",
            "baseline_prompt": "Standardize these administrative gender values to the FHIR administrative gender codes and map every raw value.",
            "values": gender,
            "crosswalk": gender_cross,
            "baseline_values": gender_base_values,
            "baseline_crosswalk": gender_base_cross,
            "ticket": ticket(
                "Map registration sex literals to FHIR administrative gender.",
                "Clinic, v2, and HR files use different literals. The attachment is the crosswalk. Nonbinary detail is not in this value set.",
                "Downstream reporting needs the four-code value set, and a model should not invent a fifth code.",
                "The registration form sex field and the patient administrative-gender column in the source clinical system. No warehouse table.",
            ),
            "skill_prose": "The value set has four codes. Nonbinary, X, NB, and v2 Ambiguous are narrower than other, and the note says the detail is dropped. Prefer not to say is narrower than unknown. N/A and a blank are not unknown. The source owner applies the change. This run does not edit a clinical system. The workshop agenda is in this folder.",
            "baseline_rubric": [
                "Mutual exclusivity: Pass",
                "Exhaustiveness: Fail — N/A and a blank are stored as unknown.",
                "One dimension: Review — nonbinary is stored as other with no loss noted.",
                "Stable ids: Pass",
                "Label clarity: Review — X and nonbinary look like other.",
            ],
            "baseline_prose": "The four FHIR codes are kept. Every literal, including N/A, a blank, and nonbinary, is stored as one of those four with no residue and no loss note.",
            "honesty": "The skill wins the residue, the rubric, and the ticket plus workshop. It ties on coverage, unique ids, and determinism. The four FHIR codes are small enough that a plain prompt keeps them. The baseline stores N/A, a blank, and nonbinary as if they were exact members of the value set.",
        },
        {
            "id": "gs1-gpc",
            "title": "GS1 GPC sample",
            "path": "source-aligned",
            "id_style": "short-code",
            "list_id": "gs1-gpc-sample",
            "table_prefix": "gpc",
            "verdict": "skill",
            "okf_title": "GS1 GPC sample",
            "okf_description": "Observed catalog literals conformed to published GPC bricks and two classes, plus the residue.",
            "layer": source_aligned,
            "id_line": "short code, because the published GS1 GPC code is already the stable public identifier.",
            "brief": "Load this crosswalk beside the raw product feed. Format and synonym hygiene only. Do not open a source ticket. Use the published brick and class codes named below, not a homemade category tree. Browser: https://www.gs1.org/standards/gpc",
            "baseline_prompt": "Classify these catalog strings with GS1 GPC brick codes and map each string.",
            "values": gpc,
            "crosswalk": gpc_cross,
            "baseline_values": gpc_base_values,
            "baseline_crosswalk": gpc_base_cross,
            "skill_prose": "Brick and class codes are preserved. 10000217, 10000025, 10005781, and 10001950 are published examples, as are classes 50240100 and 72010300. Bare milk and bare ham stay on the residue because another brick exists outside this sample. A GTIN is not a brick. This is not the full GPC publication.",
            "baseline_rubric": [
                "Mutual exclusivity: Fail — ham is given a homemade code beside the real pork brick.",
                "Exhaustiveness: Fail — the GTIN and the misc literal are dropped.",
                "One dimension: Pass",
                "Stable ids: Fail — 10009999 is not a published brick in this sample.",
                "Label clarity: Review — bare milk is stored as perishable milk.",
            ],
            "baseline_prose": "Jam, milk, and ovens use published bricks. Ham uses an invented code. Bare milk is stored as the perishable brick. The GTIN and the misc literal are dropped.",
            "honesty": "The skill wins coverage, the residue, determinism, and the rubric. It ties on unique ids and the package column. The baseline invents a ham code, drops the GTIN and the misc literal, and maps bare milk onto the perishable brick. The codes are published examples, not the full GPC.",
        },
        {
            "id": "customer-status",
            "title": "Synthetic customer status",
            "path": "business-rules",
            "id_style": "slug",
            "list_id": "customer-status-sample",
            "table_prefix": "customer_status",
            "verdict": "skill",
            "paste": True,
            "okf_title": "Synthetic customer status",
            "okf_description": "A labelled synthetic CRM and ERP status extract conformed to one commercial-status list.",
            "layer": business,
            "id_line": "slug, because no standard assigns these ids and a readable id is enough.",
            "brief": "Synthetic extract, not a real company. Apply the crosswalk in the conformed customer dimension. The customer data steward owns it. No person is named. The list is commercial status only.",
            "baseline_prompt": "This is a synthetic CRM and ERP extract, not a real company. Merge the customer status values into one list and map each raw value.",
            "values": customer,
            "crosswalk": customer_cross,
            "baseline_values": customer_base_values,
            "baseline_crosswalk": customer_base_cross,
            "steward": "Steward: Customer data steward. Role only. A person is still required.",
            "skill_prose": "Synthetic extract, not a real company. Lead collapses into prospect. The id inactive is deprecated and is not a target. Do Not Contact and Blocked are other dimensions and stay on the residue. Ids are slugs minted once. A rename of the label would not change the id. paste.csv is the active rows in sort order, for a screen that wants a code and a name.",
            "baseline_rubric": [
                "Mutual exclusivity: Fail — Customer and Active, and Former Customer and Closed, overlap.",
                "Exhaustiveness: Fail — the blank and 99 are dropped.",
                "One dimension: Fail — Blocked and Do Not Contact sit in the commercial-status list.",
                "Stable ids: Fail — the ids are display order and would change if the list is reordered.",
                "Label clarity: Review — Inactive, On Hold, and Closed compete.",
            ],
            "baseline_prose": "The list is the union of the source labels, numbered in the order they appeared. Blank and 99 are dropped. Blocked and Do Not Contact stay in the list.",
            "honesty": "Synthetic extract, labelled as such. The skill wins coverage, the residue, determinism, the rubric, and the steward line. It ties on unique ids. The baseline keeps Lead beside Prospect, Customer beside Active, and Blocked in the same list, and it numbers the rows in display order.",
        },
    ]


def main() -> int:
    ingest = load_ingest()
    built = scenarios()
    for scenario in built:
        write_scenario(scenario, ingest)
    scores = {scenario["id"]: score_folder(scenario) for scenario in built}
    (EVALS / "scores.json").write_text(json.dumps(scores, indent=2) + "\n", encoding="utf-8")
    write_comparison(scores, built)
    print(json.dumps(scores, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
