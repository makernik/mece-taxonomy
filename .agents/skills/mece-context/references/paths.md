# Paths and layers

The skill names the layer. The team picks the physical object. Do not invent a hub, a satellite, a notebook, or a catalog product in this run.

## Choose

| Path | You are doing this | You are not doing this |
|---|---|---|
| Upstream | Writing a change request the source system owner and the source data owner can accept. | Loading a table. Editing the source yourself. |
| Source-aligned | Formatting and synonym hygiene. Loading the crosswalk as data next to the raw feed. | Applying business judgment that a steward has not confirmed. |
| Business-rules | Applying the crosswalk in the conformed layer, with a named steward who owns it. | Inventing a person's name when they gave you a role only. |

Upstream is the default when they have not said they will load data.

## Architecture names

Use this table in the reply. One row is the path you chose.

| This skill | Data Vault | Medallion | Data mesh or data product | Plain warehouse |
|---|---|---|---|---|
| Upstream | Not loaded. The change sits in the source system. | Not loaded. | Not loaded. | Not loaded. |
| Source-aligned | Raw vault | Bronze | Source-aligned data product | Staging or raw |
| Business-rules | Business vault | silver or gold | Consumer data product | Conformed dimension or mart |

## Upstream ticket

Fill [../assets/ticket.md](../assets/ticket.md). The mapping attachment is the crosswalk seed, not a second table written in prose. Acceptance criteria include 100 percent coverage, unique ids, and an active `UNMAPPED`. Rollback is how the source owner restores the previous values.

Add [../assets/agenda.md](../assets/agenda.md) when two owners must agree a lossy match (gender, a split industry code, a status that mixes two dimensions). Skip the agenda when the match is mechanical.

## Source-aligned load

Emit the seeds before the DDL. Fill [../assets/ddl.sql](../assets/ddl.sql) with this list's table names and the layer sentence. Fill the load from [../assets/ingest.py](../assets/ingest.py). The ingest script does not remap values. The crosswalk already did.

## Business-rules load

Same seeds, DDL, and ingest. Add a steward line: role, and a person only if the user named one. The steward confirms the crosswalk and owns later splits, merges, and deprecations. A role without a person is an open gap, not a sign-off.

## What stays local

- File format of the raw feed, and the tool that lands it.
- Whether a data-quality event fails the build.
- Names of hubs, satellites, pipelines, and catalogs.
- Privileges, environments, and production change windows.
