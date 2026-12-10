# Adapters

v0.1 emits four adapters. Each one is a projection of the rows in [contract.md](contract.md). If an adapter cannot say something the contract says, fix the adapter, not the rows.

Checked against the Open Knowledge Format specification, version 0.3, in `SPEC.md` at <https://github.com/open-knowledge-format/open-knowledge-format> (read 2026-11-29). OKF does not register concept types. Consumers must accept unknown types and unknown keys.

## Seeds and Table Schema

Two CSVs, header row, UTF-8, comma separated, empty field for a blank:

- `values.csv` validates against [../assets/values.table-schema.json](../assets/values.table-schema.json).
- `crosswalk.csv` validates against [../assets/crosswalk.table-schema.json](../assets/crosswalk.table-schema.json).
- `dq-events.csv` validates against [../assets/dq-event.table-schema.json](../assets/dq-event.table-schema.json).

Those files are Frictionless Table Schema documents: a `fields` array, field `type`, and `constraints`. They are not JSON Schema for the taxonomy sibling.

## SQL check

[../assets/coverage.sql](../assets/coverage.sql) is tool-neutral SQL. It uses `SELECT`, `JOIN`, `GROUP BY`, `HAVING`, `UNION ALL`, and `EXCEPT`. Bind `observed_value`, `code_list_value`, and `crosswalk_mapping`. A non-empty result is the data-quality event. The script does not raise. BigQuery spells the set operator `EXCEPT DISTINCT`. Oracle needs `FROM dual` on a bare `SELECT`. Say so if that is the engine. Do not rewrite the check in a vendor dialect unless they ask.

## OKF v0.3 bundle

One bundle per list. Directory of Markdown files.

Official frontmatter keys used, and only these: `type`, `title`, `description`, `resource`, `tags`, `status`, `superseded_by`, `generated`. On the bundle-root `index.md` only: `okf_version`, `title`, `description`, `license`.

`type` is `Code list value` or `Crosswalk mapping`.

`code_list` and `sort_order` are **not** OKF v0.3 fields. §4.1 allows unknown keys and says producers should name their own keys `x-<producer>-<name>`, for example `x-mece-code-list`. v0.1 writes the contract names `code_list` and `sort_order` anyway, because that is the adapter's public shape and a consumer must not reject unknown keys. This is a deliberate deviation from the should-rule. Do not add further unprefixed keys.

Other rules taken from the specification:

- The file starts with a line that is exactly `---`, then YAML, then a closing `---`.
- Quote values that look like numbers or booleans. `okf_version` and `sort_order` are quoted. Timestamps are quoted.
- `status` is `draft`, `stable`, or `deprecated`. A value row `active` is OKF `stable`. A value row `deprecated` is OKF `deprecated`. Do not write `active` into OKF `status`. When deprecated, set `superseded_by` to a bundle-root path such as `/values/closed.md`.
- `generated.by` is `mece-context/0.1.0`. `generated.at` is an RFC 3339 instant.
- `index.md` and `log.md` are reserved. A subdirectory `index.md` has **no** frontmatter. `log.md` has **no** frontmatter. Date headings are `YYYY-MM-DD`.
- The concept id is the file path without `.md`. The stable code is also a line in the body: `Id: US`. The body holds the definition.
- Markdown links in the examples are relative so a repository check can resolve them. OKF also allows a path that starts with `/`.
- Do not mark `verified` unless a named person confirmed this text.

Strict-compat fallback, only if a consumer refuses unknown types despite the specification: the same body and the same two extension keys, with `type` set to `Reference`. `Reference` is an example type in §4.1, not a registered schema. Do not use it as the primary export.

```markdown
---
type: Code list value
title: "United States"
description: "Country identified by ISO 3166-1 alpha-2 US in this sample."
tags: [country, iso-3166-sample]
status: stable
code_list: iso-3166-sample
sort_order: "10"
generated: { by: "mece-context/0.1.0", at: "2026-11-29T00:00:00Z" }
---

Id: US

The country identified by ISO 3166-1 alpha-2 US in this sample.
```

```markdown
---
type: Reference
title: "United States"
description: "Strict-compat fallback. Primary type is Code list value."
tags: [country, iso-3166-sample]
status: stable
code_list: iso-3166-sample
sort_order: "10"
generated: { by: "mece-context/0.1.0", at: "2026-11-29T00:00:00Z" }
---

Id: US

Fallback concept for a consumer that rejects unknown types. The primary export uses type Code list value.
```

Bundle root:

```markdown
---
okf_version: "0.3"
title: "ISO 3166 sample"
description: "Observed country literals conformed to a five-code sample plus UNMAPPED."
license: Apache-2.0
---
```

## Paste-into-enum

Only when they are loading a screen. Emit a header and rows, nothing else.

- Columns are the ones the screen has. Default when they say "the code and the name": `code`, `name`, taken from `id` and `label`.
- Active rows, plus `UNMAPPED`, unless they said the screen cannot store a residue.
- Omit `deprecated`.
- Order by `sort_order` ascending.
- Do not add a definition column they did not ask for.

## Not built

SKOS and JSON-LD are a planned adapter. v0.1 does not emit them. When it exists, the indicative map is: `id` as notation, `label` as preferred label, `definition` as definition, `parent_id` as broader. Match types: `exact` exact match, `synonym` close match, `narrower` narrow match, `broader` broad match, `related` related match. `many-to-one`, `one-to-many`, and `unmapped` have no single SKOS match object; the note stays in the contract row.
