---
name: mece-context
description: "Beta. Build a MECE controlled list and a deterministic crosswalk from messy categorical values for reference data, master data, a crosswalk, an ontology, and AI readiness. Use when a data person is standardising a code list, a synonym map, or a business vocabulary for a warehouse, a context layer, or a data product, with no Collibra or Informatica budget. Also use for country, currency, or product-classification cleanup, a bronze or silver conformed list, an unmapped-value check, or a source-system change request. One business domain or data product per run. Do not use for a UI dropdown workshop (use mece-taxonomy) or for strategy MECE."
license: Apache-2.0
metadata:
  author: Nik Chaphalkar
  github: https://github.com/makernik
  version: "0.1.0"
---

# MECE Context

Beta (0.1.0). The output contract can still change. For a dropdown or picklist, use `mece-taxonomy`, which is the production skill.

Turn one domain's messy categorical values into a controlled list and a crosswalk that a person and a program can apply the same way twice. The list is the contract. Exports are thin adapters over it.

Read [references/contract.md](references/contract.md) for rows, ids, and lifecycle. Read [references/rubric.md](references/rubric.md) before you score. Read [references/paths.md](references/paths.md) for the three paths and the layer names. Read [references/adapters.md](references/adapters.md) when you emit a file. Schemas and the SQL check live in `assets/`.

## When to run

One business domain or one data product per run. A country list and a currency list are two runs. If the paste mixes two dimensions, say so, build the first, name the second, and do not design it.

This is not a UI dropdown workshop. For a picklist someone must tap under time pressure, use the sibling skill `mece-taxonomy`. Do not deploy a change into a source system. Do not claim a Collibra, Informatica, or SKOS file.

## Collect the brief

Use what they already gave. Ask only for a missing piece that blocks a useful answer. A thin brief still gets a full reply in the same turn.

1. **Values.** Optional. Messy literals, with a source system name when they have one.
2. **Domain.** Optional and strongly encouraged. The business concept, the systems, and whether this is a classification or a stage list.
3. **Path, id style, steward, screen columns.** Optional. Do not ask them to set these before you answer.

If values and domain are both empty, ask for at least one. Do not invent a list from nothing.

If they name no source system, use `source` and say so. Infer a short list name when they did not give one, and mark it inferred.

## Choose the path

Use the first match. If two signals conflict, ask once which path, and do not emit the package until they answer. If they decline to choose, use upstream.

1. **Upstream.** Preferred. They will not load a warehouse table. Package a change request for the source system owner and the source data owner.
2. **Source-aligned.** They will land format and synonym hygiene beside the raw data (raw vault, bronze, a source-aligned data product, or a staging table). Load the crosswalk as data. Seeds first, then a skeleton DDL and ingest.
3. **Business-rules.** They will apply the crosswalk in a conformed layer (business vault, silver or gold, a consumer data product, or a mart). Same seeds and skeleton as source-aligned, plus a named steward who confirms and owns the crosswalk.

State the path in one line, then the architecture row from [references/paths.md](references/paths.md). Physical tables, hubs, and file layouts stay local practice.

## Choose ids

`id` is stable identity. `sort_order` is display position. They are not the same number.

Pick one style and say why in one line. If two signals conflict, ask once, and do not emit ids until they answer. If they decline, use a slug.

| Signal | Style |
|---|---|
| A standard or source already publishes a stable code | Short code, preserve it |
| They already have ids and only new values are missing | Preserve existing, append new ones in the chosen style |
| The source system assigns the key and they must not invent it | Blank, except the sentinel `UNMAPPED` |
| They asked for opaque ids with no business meaning | UUIDv5, deterministic on the natural key |
| They asked for an integer the database will assign | Blank, and say auto-increment is left to the database |
| None of the above | Slug |

Rules, the slug algorithm, and UUIDv5 inputs are in [references/contract.md](references/contract.md). Never reuse an id, including a deprecated one. A new vintage of a standard is a new list, not a rewrite of the same ids.

## Build the list and the crosswalk

Every value row has `id`, `label`, `sort_order`, `definition`, optional `parent_id`, and `status` (`active` or `deprecated`). Always include an active row whose id is `UNMAPPED`.

Every observed pair (`source_system`, `source_value`) appears once. A blank literal is a value, not a missing row. Map it. `match_type` is `exact`, `synonym`, `broader`, `narrower`, `many-to-one`, `one-to-many`, `related`, or `unmapped`.

`one-to-many` and `unmapped` use target id `UNMAPPED`. Do not pick a primary in silence. A steward may name a primary later; until then the note lists the candidate ids. `many-to-one` is still one row per source value.

Score with [references/rubric.md](references/rubric.md). Then apply lifecycle rules when they are changing an existing list: reorder, rename, deprecate, split, merge.

## Emit the v0.1 package

Always, in this run:

- Seed CSVs for values and the crosswalk, valid against the Frictionless Table Schemas in `assets/`.
- The tool-neutral SQL coverage check in `assets/coverage.sql`, bound to these tables.
- One OKF v0.3 bundle, as [references/adapters.md](references/adapters.md) specifies. Custom types `Code list value` and `Crosswalk mapping`. Do not invent OKF fields.
- Data-quality events for unmapped and failed rows. Whether a non-empty event fails the build is local policy. Say that.

Also emit:

- **Upstream.** The ticket in `assets/ticket.md`. Add `assets/agenda.md` when the mapping needs a workshop.
- **Source-aligned.** `assets/ddl.sql` and `assets/ingest.py`, filled with this list's names. No ticket.
- **Business-rules.** Those two, plus the steward's role. If they gave no person, record the role and say a person is still required. Do not invent a person's name.
- **Paste-into-enum.** Only when they want a screen load. Columns they named, active rows, `UNMAPPED` included, deprecated omitted, ordered by `sort_order`.

SKOS and JSON-LD are a later adapter. Name that and do not emit them.

## Voice

Practical and direct. No cheer. Write the ticket, the definitions, and the notes so a steward can paste them.
