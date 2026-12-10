#!/usr/bin/env python3
"""Validate the mece-taxonomy skill package.

Checks frontmatter, relative links, the taxonomy JSON Schema and example
documents, worked replies against the output contract, and the zip layout
Claude.ai expects (mece-taxonomy/SKILL.md at the top of the archive).

The JSON Schema check implements the draft 2020-12 keywords this schema uses.
A keyword the checker does not implement is an error, so the schema cannot
silently grow past what the checker enforces. No third-party packages.

Usage:
  python scripts/check_skill.py
  python scripts/check_skill.py --zip mece-taxonomy.zip
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import tempfile
import zipfile
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL_DIR = ROOT / ".agents" / "skills" / "mece-taxonomy"
SKILL_FILES = {
    "SKILL.md",
    "references/contract.md",
    "references/rubric.md",
    "references/personas.md",
    "assets/decision-note.md",
    "assets/taxonomy.schema.json",
}
SCHEMA_DIALECT = "https://json-schema.org/draft/2020-12/schema"
NOTES = {"kept", "merged", "renamed", "dropped", "absorbed by Other", "split"}
PERSONAS = {"Sarah", "Marcus", "James", "Chad", "Morgan"}
MODES = {
    "decide",
    "anchor",
    "diagnose",
    "rationalise",
    "validate",
    "draft",
    "ask",
    "decompose",
    "control",
}
SKILL_MODES = ("Decide", "Anchor", "Diagnose", "Rationalise", "Validate", "Draft")
TRIGGER_PHRASES = (
    "dropdown",
    "picklist",
    "taxonomy",
    "MECE",
    "category",
    "status",
    "request-type",
    "request type",
    "issue-type",
    "issue type",
    "ServiceNow",
    "Chad",
    "Other",
)
SKILL_PHRASES = (
    "taxonomy.schema.json",
    "personas.md",
    "Do not invent a second schema",
    "State-machine labels name the stage",
    "lower-disruption",
    "Unnamed Field",
    "doing too much",
    "Over 50",
    "yes/no/maybe",
    "Sarah, Marcus, James, or Morgan",
    "Proposed",
    *SKILL_MODES,
)
FRONTMATTER_KEYS = {"name", "description", "license", "metadata"}
EXPECT_KEYS = {
    "mode",
    "also_modes",
    "generates_options",
    "min_options",
    "max_options",
    "old_to_new",
    "json",
    "decision_note",
    "exhaustiveness",
    "ai_check",
    "state_machine",
    "control",
    "lower_disruption",
    "facets",
    "output",
    "legacy_values",
    "defaults",
    "locked_parents",
    "missing_option",
    "refuse_full_list",
    "must_include",
    "must_exclude",
}
BRIEF_KEYS = {"id", "title", "personas", "brief", "expect", "note"}
DECISIONS = {"proposed", "signed-off", "none"}
EXHAUSTIVENESS = {"limited", "domain-present", "confirmed"}
CONTROLS = {"decompose", "radio", "dropdown", "boolean", "anchor"}
CONTROL_PHRASES = {
    "decompose": "doing too much",
    "radio": "radio",
    "dropdown": "dropdown",
    "boolean": "boolean",
    "anchor": "anchor",
}
SCHEMA_KEYWORDS = {
    "$schema",
    "$id",
    "$defs",
    "$ref",
    "title",
    "description",
    "type",
    "properties",
    "required",
    "additionalProperties",
    "items",
    "minItems",
    "maxItems",
    "minLength",
    "enum",
    "const",
    "format",
    "allOf",
    "if",
    "then",
    "else",
}
NOTE_LABELS = (
    "**Status.**",
    "**Field name.**",
    "**Domain.**",
    "**Recommendation.**",
    "**Considered**",
    "**Overlaps consolidated.**",
    "**Gaps filled.**",
    "**Gaps left open.**",
    "**Labels rewritten.**",
    "**Checklist for the chosen option**",
    "**Chad test.**",
    "**Control.**",
    "**Defaults used.**",
    "**Exhaustiveness confirmation.**",
    "**What to watch after go-live**",
)
CHECK_LINES = (
    ("A. Option count", "Pass|Review|Fail", False),
    ("B. Mutual exclusivity", "Pass|Review|Fail", True),
    ("C. Exhaustiveness", "Pass|Review|Fail", False),
    ("D. Label clarity", "Pass|Review|Fail", False),
    ("E. AI compatibility", "Pass|Review|Fail|Skipped", True),
    ("F. Other projection", "On track|At risk|High risk", False),
)
FORBIDDEN = (
    re.compile(r"original spec", re.I),
    re.compile(r"\buxderrick\b", re.I),
    re.compile(r"\bmece-skill\b", re.I),
    re.compile(r"\btodo\b", re.I),
    re.compile(r"\bfixme\b", re.I),
    re.compile(r"\bxxx\b", re.I),
    re.compile(r"\bwip\b", re.I),
    re.compile(r"\boptimized\b", re.I),
)


class Report:
    def __init__(self) -> None:
        self.errors: list[str] = []

    def add(self, message: str) -> None:
        self.errors.append(message)

    def check(self, condition: bool, message: str) -> None:
        if not condition:
            self.errors.append(message)


def read(path: Path) -> str:
    data = path.read_bytes()
    if data.startswith(b"\xef\xbb\xbf"):
        raise ValueError(f"{path.relative_to(ROOT)} starts with a UTF-8 BOM")
    if b"\r" in data:
        raise ValueError(f"{path.relative_to(ROOT)} uses CR line endings")
    return data.decode("utf-8")


def parse_scalar(raw: str) -> str:
    if len(raw) >= 2 and raw[0] == raw[-1] and raw[0] in {'"', "'"}:
        return raw[1:-1]
    return raw


def parse_frontmatter(text: str, report: Report) -> tuple[dict, str]:
    if not text.startswith("---\n"):
        report.add("SKILL.md does not start with a frontmatter fence")
        return {}, ""
    end = text.find("\n---\n", 4)
    if end == -1:
        report.add("SKILL.md frontmatter is not closed")
        return {}, ""
    body = text[end + 5 :]
    data: dict = {}
    section: dict | None = None
    section_key = ""
    for line_no, line in enumerate(text[4:end].splitlines(), start=2):
        if not line.strip():
            continue
        if line.startswith("\t") or (line.startswith(" ") and not line.startswith("  ")):
            report.add(f"SKILL.md:{line_no} frontmatter indent is not two spaces")
            continue
        if ":" not in line:
            report.add(f"SKILL.md:{line_no} frontmatter line has no key")
            continue
        key, _, raw_value = line.strip().partition(":")
        value = parse_scalar(raw_value.strip())
        nested = line.startswith("  ")
        if nested:
            if section is None:
                report.add(f"SKILL.md:{line_no} nested key {key} has no parent")
                continue
            if not value:
                report.add(f"SKILL.md:{line_no} nested key {key} needs a string value")
                continue
            section[key] = value
            continue
        if value == "":
            section = {}
            section_key = key
            data[key] = section
        else:
            section = None
            data[key] = value
        if key != section_key and value == "" and not isinstance(data[key], dict):
            report.add(f"SKILL.md:{line_no} empty value for {key}")
    report.check(body.strip() != "", "SKILL.md body is empty")
    return data, body


def check_frontmatter(meta: dict, body: str, report: Report) -> None:
    unknown = set(meta) - FRONTMATTER_KEYS
    report.check(not unknown, f"SKILL.md frontmatter has unsupported keys: {sorted(unknown)}")
    name = meta.get("name")
    report.check(name == SKILL_DIR.name, f"name {name!r} does not match the folder {SKILL_DIR.name}")
    report.check(
        isinstance(name, str) and re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name or "") is not None,
        "name must be lowercase letters, numbers, and single hyphens",
    )
    report.check(isinstance(name, str) and len(name) <= 64, "name is longer than 64 characters")
    description = meta.get("description")
    report.check(isinstance(description, str) and description.strip() != "", "description is empty")
    if isinstance(description, str):
        report.check(len(description) <= 1024, f"description is {len(description)} characters; the limit is 1024")
        for phrase in TRIGGER_PHRASES:
            report.check(phrase in description, f"description is missing the trigger phrase {phrase!r}")
    report.check(meta.get("license") == "Apache-2.0", "license must be Apache-2.0")
    metadata = meta.get("metadata")
    report.check(isinstance(metadata, dict), "metadata must be a map of strings")
    if isinstance(metadata, dict):
        for key, value in metadata.items():
            report.check(isinstance(value, str), f"metadata.{key} must be a string")
        report.check(metadata.get("author") == "Nik Chaphalkar", "metadata.author must be Nik Chaphalkar")
        report.check(
            metadata.get("github") == "https://github.com/makernik",
            "metadata.github must be https://github.com/makernik",
        )
        version = metadata.get("version")
        report.check(re.fullmatch(r"\d+\.\d+\.\d+", version or "") is not None, "metadata.version is not semver")
        changelog = read(ROOT / "CHANGELOG.md")
        versions = re.findall(r"^## (\d+\.\d+\.\d+) ", changelog, re.M)
        report.check(bool(versions), "CHANGELOG.md has no version heading")
        if versions:
            report.check(versions[0] == version, f"CHANGELOG.md starts at {versions[0]}, skill version is {version}")
    for phrase in SKILL_PHRASES:
        report.check(phrase in body, f"SKILL.md is missing {phrase!r}")
    for target in re.findall(r"\[[^\]]*\]\(([^)]+)\)", body):
        if "://" in target or target.startswith("#"):
            continue
        report.check(
            target.count("/") == 1 and ".." not in target,
            f"SKILL.md link {target} is not one level deep",
        )


def strip_fences(text: str) -> str:
    return re.sub(r"```.*?```", "", text, flags=re.S)


def check_links(report: Report) -> None:
    for path in sorted(ROOT.rglob("*.md")):
        if ".git" in path.parts:
            continue
        text = strip_fences(read(path))
        for target in re.findall(r"(?<!!)\[[^\]]*\]\(([^)]+)\)", text):
            if "://" in target or target.startswith(("#", "mailto:")):
                continue
            file_part = target.split("#", 1)[0].strip()
            if not file_part:
                continue
            resolved = (path.parent / file_part).resolve()
            report.check(resolved.exists(), f"{path.relative_to(ROOT)} links to missing {target}")


def check_forbidden(report: Report) -> None:
    suffixes = {".md", ".py", ".json", ".yml", ".yaml"}
    for path in sorted(ROOT.rglob("*")):
        if not path.is_file() or ".git" in path.parts:
            continue
        if path.suffix not in suffixes and path.name not in {".gitignore"}:
            continue
        if path == Path(__file__).resolve():
            continue
        text = read(path)
        for pattern in FORBIDDEN:
            # The ISO 4217 no-currency alphabetic code is three X characters.
            # That token collides with this draft-marker scan, so skip it
            # inside the sibling skill only. Taxonomy files still fail on it.
            if pattern.pattern == r"\bxxx\b" and "mece-context" in path.parts:
                continue
            match = pattern.search(text)
            if match:
                report.add(f"{path.relative_to(ROOT)} contains {match.group()!r}")


def resolve_ref(ref: str, root_schema: dict) -> dict:
    if not ref.startswith("#/"):
        raise ValueError(f"only internal $ref is supported, got {ref}")
    node: object = root_schema
    for part in ref[2:].split("/"):
        if not isinstance(node, dict) or part not in node:
            raise ValueError(f"unresolved $ref {ref}")
        node = node[part]
    if not isinstance(node, dict):
        raise ValueError(f"$ref {ref} does not point at a schema object")
    return node


def type_matches(instance: object, expected: str) -> bool:
    checks = {
        "object": lambda value: isinstance(value, dict),
        "array": lambda value: isinstance(value, list),
        "string": lambda value: isinstance(value, str),
        "null": lambda value: value is None,
        "boolean": lambda value: isinstance(value, bool),
        "integer": lambda value: isinstance(value, int) and not isinstance(value, bool),
        "number": lambda value: isinstance(value, (int, float)) and not isinstance(value, bool),
    }
    if expected not in checks:
        return False
    return checks[expected](instance)


def walk_keywords(schema: object, path: str, report: Report) -> None:
    if not isinstance(schema, dict):
        report.add(f"schema {path} is not an object")
        return
    for key, value in schema.items():
        report.check(key in SCHEMA_KEYWORDS, f"schema {path} uses unsupported keyword {key}")
        if key == "additionalProperties":
            report.check(isinstance(value, bool), f"schema {path}.additionalProperties must be a boolean")
        if key == "format":
            report.check(value == "date", f"schema {path} uses unsupported format {value!r}")
        if key in {"properties", "$defs"} and isinstance(value, dict):
            for name, sub in value.items():
                walk_keywords(sub, f"{path}/{key}/{name}", report)
        elif key == "allOf" and isinstance(value, list):
            for index, sub in enumerate(value):
                walk_keywords(sub, f"{path}/allOf/{index}", report)
        elif key in {"items", "if", "then", "else"} and isinstance(value, dict):
            walk_keywords(value, f"{path}/{key}", report)


def validate_instance(instance: object, schema: dict, root_schema: dict, path: str) -> list[str]:
    errors: list[str] = []
    if "$ref" in schema:
        errors.extend(validate_instance(instance, resolve_ref(schema["$ref"], root_schema), root_schema, path))
        rest = {key: value for key, value in schema.items() if key != "$ref"}
        if rest:
            errors.extend(validate_instance(instance, rest, root_schema, path))
        return errors
    if "allOf" in schema:
        for sub in schema["allOf"]:
            errors.extend(validate_instance(instance, sub, root_schema, path))
    if "if" in schema:
        if not validate_instance(instance, schema["if"], root_schema, path):
            if "then" in schema:
                errors.extend(validate_instance(instance, schema["then"], root_schema, path))
        elif "else" in schema:
            errors.extend(validate_instance(instance, schema["else"], root_schema, path))
    expected = schema.get("type")
    if expected is not None:
        options = expected if isinstance(expected, list) else [expected]
        if not any(type_matches(instance, item) for item in options):
            return [f"{path} expected {expected}, got {type(instance).__name__}"]
    if "enum" in schema and instance not in schema["enum"]:
        errors.append(f"{path} {instance!r} is not in {schema['enum']}")
    if "const" in schema and instance != schema["const"]:
        errors.append(f"{path} must be {schema['const']!r}")
    if isinstance(instance, str):
        if "minLength" in schema and len(instance) < schema["minLength"]:
            errors.append(f"{path} is shorter than {schema['minLength']}")
        if schema.get("format") == "date":
            if re.fullmatch(r"\d{4}-\d{2}-\d{2}", instance) is None:
                errors.append(f"{path} is not YYYY-MM-DD")
            else:
                try:
                    date.fromisoformat(instance)
                except ValueError:
                    errors.append(f"{path} is not a real date")
    if isinstance(instance, dict) and (
        "properties" in schema or "required" in schema or "additionalProperties" in schema
    ):
        props = schema.get("properties", {})
        allowed = set(props)
        if schema.get("additionalProperties") is False:
            for key in instance:
                if key not in allowed:
                    errors.append(f"{path}.{key} is not allowed")
        for key in schema.get("required", []):
            if key not in instance:
                errors.append(f"{path}.{key} is required")
        for key, sub in props.items():
            if key in instance:
                errors.extend(validate_instance(instance[key], sub, root_schema, f"{path}.{key}"))
    if isinstance(instance, list) and ("items" in schema or "minItems" in schema or "maxItems" in schema):
        if "minItems" in schema and len(instance) < schema["minItems"]:
            errors.append(f"{path} has fewer than {schema['minItems']} items")
        if "maxItems" in schema and len(instance) > schema["maxItems"]:
            errors.append(f"{path} has more than {schema['maxItems']} items")
        if "items" in schema:
            for index, item in enumerate(instance):
                errors.extend(validate_instance(item, schema["items"], root_schema, f"{path}[{index}]"))
    return errors


def tree_errors(document: dict) -> list[str]:
    errors: list[str] = []
    seen: set[str] = set()
    has_child = False

    def walk(nodes: object, parent_id: str | None) -> None:
        nonlocal has_child
        if not isinstance(nodes, list):
            return
        for node in nodes:
            if not isinstance(node, dict):
                return
            node_id = node.get("id")
            if not isinstance(node_id, str):
                continue
            if node_id in seen:
                errors.append(f"duplicate id {node_id}")
            seen.add(node_id)
            if node.get("parent") != parent_id:
                errors.append(f"id {node_id} parent {node.get('parent')!r} does not match {parent_id!r}")
            children = node.get("children")
            if isinstance(children, list) and children:
                has_child = True
            walk(children, node_id)

    walk(document.get("values"), None)
    structure = document.get("structure")
    if structure == "nested" and not has_child:
        errors.append("nested document has no children")
    if structure == "flat" and has_child:
        errors.append("flat document has children")
    return errors


def document_errors(document: dict, schema: dict) -> list[str]:
    return validate_instance(document, schema, schema, "$") + tree_errors(document)


def load_json(path: Path) -> object:
    return json.loads(read(path))


def check_schema(report: Report) -> dict:
    schema_path = SKILL_DIR / "assets" / "taxonomy.schema.json"
    schema = load_json(schema_path)
    report.check(isinstance(schema, dict), "taxonomy.schema.json is not an object")
    if not isinstance(schema, dict):
        return {}
    report.check(schema.get("$schema") == SCHEMA_DIALECT, "schema $schema is not draft 2020-12")
    walk_keywords(schema, "#", report)
    field_type = set(schema.get("properties", {}).get("field_type", {}).get("enum", []))
    structure = set(schema.get("properties", {}).get("structure", {}).get("enum", []))
    report.check(field_type == {"dropdown", "boolean", "tri-state", "radio"}, "field_type enum drifted")
    report.check(structure == {"flat", "nested"}, "structure enum drifted")
    report.check(
        schema.get("required") == ["field_name", "field_type", "structure", "version", "generated", "values"],
        "schema required fields drifted",
    )
    contract = read(SKILL_DIR / "references" / "contract.md")
    for phrase in ("optimised", "established", "On track", "At risk", "High risk", "absorbed by Other", "split"):
        report.check(phrase in contract, f"contract.md is missing {phrase!r}")
    blocks = re.findall(r"```json\n(.*?)```", contract, flags=re.S)
    report.check(len(blocks) == 1, f"contract.md has {len(blocks)} JSON examples; expected 1")
    if len(blocks) == 1:
        example = json.loads(blocks[0])
        problems = document_errors(example, schema)
        for problem in problems:
            report.add(f"contract.md example: {problem}")
    instances = sorted((ROOT / "evals" / "instances").glob("*.json"))
    report.check(bool(instances), "evals/instances has no JSON documents")
    for path in instances:
        document = load_json(path)
        report.check(isinstance(document, dict), f"{path.name} is not an object")
        if isinstance(document, dict):
            for problem in document_errors(document, schema):
                report.add(f"{path.relative_to(ROOT)}: {problem}")
    flat_path = ROOT / "evals" / "instances" / "flat-access.json"
    if len(blocks) == 1 and flat_path.is_file():
        check_rejections(json.loads(blocks[0]), load_json(flat_path), schema, report)
    return schema


def check_rejections(nested: dict, flat: dict, schema: dict, report: Report) -> None:
    from copy import deepcopy

    def rejected(name: str, document: dict) -> None:
        problems = document_errors(document, schema)
        report.check(bool(problems), f"invalid document {name} was accepted")

    duplicate = deepcopy(nested)
    duplicate["values"][1]["children"][0]["id"] = duplicate["values"][1]["id"]
    rejected("duplicate id", duplicate)

    mismatch = deepcopy(nested)
    mismatch["values"][1]["children"][0]["parent"] = mismatch["values"][0]["id"]
    rejected("parent mismatch", mismatch)

    extra = deepcopy(flat)
    extra["owner"] = "analyst"
    rejected("extra property", extra)

    bad_type = deepcopy(flat)
    bad_type["field_type"] = "picklist"
    rejected("bad field_type", bad_type)

    bad_date = deepcopy(flat)
    bad_date["generated"] = "11/26/2026"
    rejected("bad date", bad_date)

    parent_set = deepcopy(flat)
    parent_set["values"][0]["parent"] = "00"
    rejected("top-level parent set", parent_set)

    missing = deepcopy(flat)
    del missing["field_name"]
    rejected("missing field_name", missing)

    with_child = deepcopy(flat)
    with_child["values"][0]["children"] = [
        {"id": "01a", "label": "Temp", "parent": with_child["values"][0]["id"], "children": []}
    ]
    rejected("flat with a child", with_child)

    empty_nested = deepcopy(nested)
    empty_nested["values"][1]["children"] = []
    rejected("nested with no children", empty_nested)


def words(label: str) -> list[str]:
    clean = re.sub(r" \(parent: [^)]+\)$", "", label).strip()
    return clean.split()


def lint_option(body: str, letter: str, ai_check: str, report: Report) -> None:
    where = f"Option {letter}"

    def one(pattern: str, label: str) -> re.Match[str] | None:
        found = re.findall(pattern, body, flags=re.M)
        report.check(len(found) == 1, f"{where} should have one {label}, found {len(found)}")
        match = re.search(pattern, body, flags=re.M)
        return match

    structure = one(r"^Structure: (Flat|Nested)$", "Structure line")
    levels = re.findall(r"^Levels: (\d+)$", body, flags=re.M)
    top = one(r"^Top level: (\d+)$", "Top level line")
    nested = bool(structure and structure.group(1) == "Nested")
    if nested:
        report.check(levels == ["2"], f"{where} nested option needs Levels: 2")
    else:
        report.check(levels == [], f"{where} flat option should not set Levels")

    values_match = re.search(r"^Values:\n(?P<body>.*?)\nBest for: ", body, flags=re.S | re.M)
    report.check(values_match is not None, f"{where} is missing a Values block")
    labels: list[str] = []
    child_groups: list[int] = []
    current_children = 0
    current_parent = ""
    if values_match:
        pending_children = 0
        saw_top = False
        for line in values_match.group("body").splitlines():
            if not line.strip():
                continue
            top_line = re.fullmatch(r"  (\d+)\. (.+)", line)
            child_line = re.fullmatch(r"    - (.+)", line)
            if top_line:
                if saw_top:
                    child_groups.append(pending_children)
                pending_children = 0
                saw_top = True
                number = int(top_line.group(1))
                label = top_line.group(2).strip()
                report.check(number == len(labels) + 1, f"{where} value numbering skipped {number}")
                report.check(" (parent:" not in label, f"{where} top-level {label!r} names a parent")
                report.check(1 <= len(words(label)) <= 3, f"{where} label {label!r} is not 1–3 words")
                labels.append(label)
                current_parent = label
            elif child_line:
                raw = child_line.group(1).strip()
                parent = re.search(r"\(parent: ([^)]+)\)$", raw)
                report.check(parent is not None, f"{where} child {raw!r} does not name a parent")
                report.check(bool(current_parent), f"{where} child {raw!r} has no top-level parent above it")
                if parent and current_parent:
                    report.check(
                        parent.group(1) == current_parent,
                        f"{where} child {raw!r} sits under {current_parent}",
                    )
                report.check(1 <= len(words(raw)) <= 3, f"{where} label {raw!r} is not 1–3 words")
                pending_children += 1
                current_children += 1
            else:
                report.add(f"{where} has an unreadable value line: {line}")
        if saw_top:
            child_groups.append(pending_children)
    if top and values_match:
        report.check(int(top.group(1)) == len(labels), f"{where} top level says {top.group(1)} and lists {len(labels)}")
    if nested:
        report.check(current_children > 0, f"{where} is nested and has no children")
    else:
        report.check(current_children == 0, f"{where} is flat and has children")

    for key, pattern, pair in CHECK_LINES:
        match = re.search(rf"^  {re.escape(key)}: ({pattern})(?: — (.*))?$", body, flags=re.M)
        report.check(match is not None, f"{where} is missing or malformed {key}")
        if not match:
            continue
        score = match.group(1)
        explanation = match.group(2) or ""
        needs_reason = score not in {"Pass", "On track"} or key.startswith("F.")
        if needs_reason:
            report.check(bool(explanation), f"{where} {key} needs an em-dash reason")
        if pair and score in {"Review", "Fail"}:
            report.check(
                "versus" in explanation or '"' in explanation,
                f"{where} {key} should name the pair",
            )
        if key.startswith("A.") and score == "Pass":
            if len(labels) == 2:
                report.check(
                    "boolean" in explanation.casefold() or "control" in explanation.casefold(),
                    f"{where} two-value Pass must say it is a boolean control",
                )
            else:
                report.check(3 <= len(labels) <= 6, f"{where} passes option count with {len(labels)} top-level values")
            for count in child_groups:
                if count:
                    report.check(3 <= count <= 6, f"{where} passes option count with a group of {count}")
        if key.startswith("E."):
            if ai_check == "skip":
                report.check(score == "Skipped", f"{where} should skip AI compatibility")
            if ai_check == "run":
                report.check(score != "Skipped", f"{where} skipped AI compatibility")
    for chad in ("First try", "Hesitation", "Jargon", "Scroll"):
        report.check(
            len(re.findall(rf"^  {chad}: \S", body, flags=re.M)) == 1,
            f"{where} is missing Chad test {chad}",
        )
    report.check(len(re.findall(r"^  - \S", body, flags=re.M)) >= 1, f"{where} lists no gaps")
    report.check(re.search(r"^Best for: \S", body, flags=re.M) is not None, f"{where} is missing Best for")
    report.check(re.search(r"^Tradeoff: \S", body, flags=re.M) is not None, f"{where} is missing Tradeoff")


def lint_output(path: Path, expect: dict, report: Report) -> None:
    text = read(path)
    name = path.relative_to(ROOT)
    for persona in ("Sarah", "Marcus", "James", "Morgan"):
        report.check(re.search(rf"\b{persona}\b", text) is None, f"{name} names {persona}")
    for placeholder in ("[Field name]", "[Pass", "[old]", "[flat", "[Option"):
        report.check(placeholder not in text, f"{name} still has placeholder {placeholder}")
    chunks = re.split(r"(?m)^(?=Option [A-C]\n)", text)
    options = [chunk.split("\n## ", 1)[0] for chunk in chunks if chunk.startswith("Option ")]
    minimum = expect["min_options"]
    maximum = expect["max_options"]
    report.check(minimum <= len(options) <= maximum, f"{name} has {len(options)} options")
    letters = []
    for chunk in options:
        letter = chunk[7]
        letters.append(letter)
        lint_option(chunk, letter, expect["ai_check"], report)
    report.check(letters == [chr(ord("A") + index) for index in range(len(letters))], f"{name} option letters are {letters}")
    report.check(text.count("\n## Recommendation\n") == 1, f"{name} needs one Recommendation section")
    recommendation = ""
    if "\n## Recommendation\n" in text:
        recommendation = text.split("\n## Recommendation\n", 1)[1].split("\n## ", 1)[0]
        for letter in letters:
            report.check(f"Option {letter}" in recommendation, f"{name} recommendation omits Option {letter}")
    report.check(text.count("\n# Taxonomy decision — ") == 1, f"{name} needs one decision note title")
    for label in NOTE_LABELS:
        report.check(label in text, f"{name} decision note is missing {label}")
    if expect["decision_note"] == "proposed":
        report.check(
            re.search(r"^\*\*Status\.\*\* Proposed\s*$", text, flags=re.M) is not None,
            f"{name} status is not Proposed",
        )
        report.check("Recommended" in text, f"{name} proposed note does not mark a recommendation")
    defaults_line = re.search(r"^\*\*Defaults used\.\*\* (.+)$", text, flags=re.M)
    report.check(defaults_line is not None, f"{name} is missing Defaults used")
    if defaults_line:
        line = defaults_line.group(1)
        if expect["defaults"] == ["none"]:
            report.check(re.search(r"\bnone\b", line, flags=re.I) is not None, f"{name} should say no defaults were applied")
            for banned in ("either", "unsure", "Unnamed"):
                report.check(banned not in line, f"{name} defaults line still applies {banned}")
        else:
            report.check(re.search(r"\bnone\b", line, flags=re.I) is None, f"{name} defaults line says none")
            for phrase in expect["defaults"]:
                report.check(phrase in line, f"{name} defaults line is missing {phrase}")
    if expect["old_to_new"]:
        headers = re.findall(r"^\| Old value \| New home \| Note \|$", text, flags=re.M)
        report.check(len(headers) == 1, f"{name} should contain the old-to-new table once")
        rows = []
        for row in re.findall(r"^\| (.+) \|$", text, flags=re.M):
            cells = [cell.strip() for cell in row.split("|")]
            if len(cells) != 3 or cells[0] in {"Old value", "---"} or set(cells[0]) <= {"-"}:
                continue
            rows.append(cells)
        notes = {note for _, _, note in rows}
        report.check(notes <= NOTES, f"{name} has notes outside the contract: {sorted(notes - NOTES)}")
        found = [old for old, _, _ in rows]
        report.check(found == expect["legacy_values"], f"{name} old-to-new rows are {found}")
    else:
        report.check("| Old value |" not in text, f"{name} includes an old-to-new table")
    folded = text.casefold()
    for phrase in expect.get("must_include", []):
        report.check(phrase.casefold() in folded, f"{name} is missing {phrase!r}")
    for phrase in expect.get("must_exclude", []):
        report.check(phrase.casefold() not in folded, f"{name} unexpectedly contains {phrase!r}")
    if expect.get("control"):
        phrase = CONTROL_PHRASES[expect["control"]]
        report.check(phrase in folded, f"{name} is missing the control phrase {phrase!r}")
    if expect["state_machine"]:
        report.check("stage" in folded, f"{name} does not treat the field as stages")
    else:
        report.check("classification" in folded, f"{name} does not say the field is a classification")
    if expect.get("lower_disruption"):
        report.check("lower disruption" in folded, f"{name} is missing the lower-disruption option")
    if expect["exhaustiveness"] == "limited":
        report.check("exhaustiveness check is limited" in folded, f"{name} should say exhaustiveness is limited")
    if expect["exhaustiveness"] == "domain-present":
        report.check(
            "exhaustiveness check is limited" not in folded,
            f"{name} calls a present domain limited",
        )
    if expect["exhaustiveness"] == "confirmed":
        line = re.search(r"^\*\*Exhaustiveness confirmation\.\*\* (.+)$", text, flags=re.M)
        report.check(line is not None and "confirmed" in line.group(1).casefold(), f"{name} does not record a confirmed domain")


def check_briefs(report: Report) -> None:
    briefs = load_json(ROOT / "evals" / "briefs.json")
    report.check(isinstance(briefs, list) and briefs, "evals/briefs.json must be a non-empty list")
    if not isinstance(briefs, list):
        return
    seen: set[str] = set()
    covered: set[str] = set()
    for brief in briefs:
        report.check(isinstance(brief, dict), "a brief is not an object")
        if not isinstance(brief, dict):
            continue
        unknown = set(brief) - BRIEF_KEYS
        report.check(not unknown, f"brief {brief.get('id')} has unknown keys {sorted(unknown)}")
        brief_id = brief.get("id")
        report.check(isinstance(brief_id, str) and re.fullmatch(r"[a-z0-9-]+", brief_id or "") is not None, f"bad brief id {brief_id!r}")
        if isinstance(brief_id, str):
            report.check(brief_id not in seen, f"duplicate brief id {brief_id}")
            seen.add(brief_id)
        report.check(isinstance(brief.get("title"), str) and brief.get("title"), f"{brief_id} needs a title")
        report.check(isinstance(brief.get("brief"), str) and brief.get("brief"), f"{brief_id} needs a brief")
        report.check(isinstance(brief.get("note"), str) and brief.get("note"), f"{brief_id} needs a note")
        personas = brief.get("personas")
        report.check(isinstance(personas, list), f"{brief_id} personas must be a list")
        if isinstance(personas, list):
            report.check(set(personas) <= PERSONAS, f"{brief_id} has unknown personas {personas}")
            covered.update(personas)
        expect = brief.get("expect")
        report.check(isinstance(expect, dict), f"{brief_id} expect must be an object")
        if not isinstance(expect, dict):
            continue
        extra = set(expect) - EXPECT_KEYS
        report.check(not extra, f"{brief_id} expect has unknown keys {sorted(extra)}")
        mode = expect.get("mode")
        report.check(mode in MODES, f"{brief_id} mode {mode!r} is unknown")
        also = expect.get("also_modes", [])
        report.check(isinstance(also, list) and set(also) <= MODES and mode not in also, f"{brief_id} also_modes is invalid")
        generates = expect.get("generates_options")
        report.check(isinstance(generates, bool), f"{brief_id} generates_options must be boolean")
        report.check(expect.get("decision_note") in DECISIONS, f"{brief_id} decision_note is invalid")
        report.check(isinstance(expect.get("old_to_new"), bool), f"{brief_id} old_to_new must be boolean")
        report.check(isinstance(expect.get("json"), bool), f"{brief_id} json must be boolean")
        if generates:
            report.check(
                isinstance(expect.get("min_options"), int)
                and isinstance(expect.get("max_options"), int)
                and 2 <= expect["min_options"] <= expect["max_options"] <= 3,
                f"{brief_id} option bounds must be within 2–3",
            )
            report.check(expect.get("ai_check") in {"run", "skip"}, f"{brief_id} ai_check is invalid")
            report.check(isinstance(expect.get("state_machine"), bool), f"{brief_id} state_machine must be boolean")
            report.check(expect.get("exhaustiveness") in EXHAUSTIVENESS, f"{brief_id} exhaustiveness is invalid")
            report.check(expect.get("decision_note") in {"proposed", "signed-off"}, f"{brief_id} generates without a note")
        else:
            report.check(expect.get("decision_note") == "none", f"{brief_id} blocked run still writes a note")
            report.check("min_options" not in expect, f"{brief_id} blocked run should not set option bounds")
        if mode == "ask":
            report.check(generates is False, f"{brief_id} ask mode still generates")
        if expect.get("missing_option") is True:
            report.check(mode == "decide" and generates is False, f"{brief_id} missing option should stop generation")
        if expect.get("refuse_full_list") is True:
            report.check(mode == "decompose", f"{brief_id} refuse_full_list is only for decompose")
        if "control" in expect:
            report.check(expect["control"] in CONTROLS, f"{brief_id} control is invalid")
        for key in ("lower_disruption", "facets"):
            if key in expect:
                report.check(isinstance(expect[key], bool), f"{brief_id} {key} must be boolean")
        legacy = expect.get("legacy_values")
        if legacy is not None:
            report.check(
                isinstance(legacy, list) and legacy and len(legacy) == len(set(legacy)),
                f"{brief_id} legacy_values must be unique",
            )
        if expect.get("old_to_new") and expect.get("output"):
            report.check(bool(legacy), f"{brief_id} worked reply needs legacy_values")
        output = expect.get("output")
        if output is not None:
            report.check(generates is True, f"{brief_id} output is set but nothing is generated")
            report.check("must_include" in expect and "defaults" in expect, f"{brief_id} worked reply needs defaults and must_include")
            path = ROOT / output
            report.check(path.is_file(), f"{brief_id} output {output} is missing")
            if path.is_file() and generates:
                lint_output(path, expect, report)
        elif "must_include" in expect or "must_exclude" in expect:
            report.add(f"{brief_id} sets include or exclude strings without an output file")
    report.check(covered == PERSONAS, f"briefs cover {sorted(covered)}; expected every persona")
    readme = read(ROOT / "README.md")
    report.check(
        "Other is about a quarter of tickets. We report this to the leadership team." in readme,
        "README example drifted from the ServiceNow brief",
    )
    report.check("Access Change" in readme, "README example drifted from the worked ServiceNow reply")
    report.check("Apache" in readme and "Nik Chaphalkar" in readme, "README is missing the author or license")


def skill_members() -> list[str]:
    found = []
    for path in SKILL_DIR.rglob("*"):
        if path.is_file():
            found.append(path.relative_to(SKILL_DIR).as_posix())
    return sorted(found)


def package_zip(destination: Path, report: Report) -> None:
    members = skill_members()
    report.check(set(members) == SKILL_FILES, f"skill folder is {members}; expected {sorted(SKILL_FILES)}")
    if destination.exists():
        destination.unlink()
    with zipfile.ZipFile(destination, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for member in members:
            archive.write(SKILL_DIR / member, f"mece-taxonomy/{member}")
    with zipfile.ZipFile(destination) as archive:
        names = sorted(archive.namelist())
        report.check(names == [f"mece-taxonomy/{member}" for member in members], f"zip entries are {names}")
        report.check("mece-taxonomy/SKILL.md" in names, "zip is missing mece-taxonomy/SKILL.md")
        report.check(all(not name.startswith("/") and ".." not in name for name in names), "zip contains an unsafe path")
        for info in archive.infolist():
            report.check(info.compress_type == zipfile.ZIP_DEFLATED, f"{info.filename} is not deflated")


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate the mece-taxonomy skill")
    parser.add_argument("--zip", type=Path, help="Also write the Claude.ai skill zip to this path")
    parser.add_argument("--zip-context", type=Path, help="Also write the mece-context skill zip to this path")
    args = parser.parse_args()
    report = Report()
    try:
        skill_text = read(SKILL_DIR / "SKILL.md")
        meta, body = parse_frontmatter(skill_text, report)
        check_frontmatter(meta, body, report)
        check_links(report)
        check_forbidden(report)
        check_schema(report)
        check_briefs(report)
        from check_mece_context import run as run_context

        for error in run_context(args.zip_context):
            report.add(f"mece-context: {error}")
        with tempfile.TemporaryDirectory() as temporary:
            package_zip(Path(temporary) / "mece-taxonomy.zip", report)
        if args.zip:
            package_zip(args.zip if args.zip.is_absolute() else ROOT / args.zip, report)
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError, zipfile.BadZipFile) as exc:
        report.add(str(exc))
    if report.errors:
        for error in report.errors:
            print(f"FAIL {error}")
        print(f"{len(report.errors)} check(s) failed")
        return 1
    print("OK frontmatter, links, schema, examples, briefs, worked replies, zip layout, and mece-context")
    return 0


if __name__ == "__main__":
    sys.exit(main())
