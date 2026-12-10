-- Skeleton DDL for one code list.
-- Replace the table names. Do not add transforms here.
-- Source-aligned layer: Data Vault raw vault, medallion bronze,
-- a source-aligned data product, or a warehouse staging table.
-- Business-rules layer: Data Vault business vault, medallion silver or gold,
-- a consumer data product, or a conformed dimension.
-- Physical hubs, files, and load tools are local practice.
-- Rollback for a new load is to drop these tables or reload the previous seed.

CREATE TABLE code_list_value (
  id VARCHAR(64),
  label VARCHAR(256) NOT NULL,
  sort_order INTEGER NOT NULL,
  definition VARCHAR(2000) NOT NULL,
  parent_id VARCHAR(64),
  status VARCHAR(16) NOT NULL
);

CREATE TABLE crosswalk_mapping (
  source_system VARCHAR(128) NOT NULL,
  source_value VARCHAR(512) NOT NULL,
  target_id VARCHAR(64) NOT NULL,
  match_type VARCHAR(32) NOT NULL,
  note VARCHAR(2000)
);
