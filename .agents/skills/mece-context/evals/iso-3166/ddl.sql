-- Source-aligned layer. Raw vault, medallion bronze, a source-aligned data product, or warehouse staging.
-- Physical hubs, files, and load tools are local practice.
-- Rollback for a new load: drop these tables or reload the previous seed.

CREATE TABLE iso3166_code (
  id VARCHAR(64),
  label VARCHAR(256) NOT NULL,
  sort_order INTEGER NOT NULL,
  definition VARCHAR(2000) NOT NULL,
  parent_id VARCHAR(64),
  status VARCHAR(16) NOT NULL
);

CREATE TABLE iso3166_crosswalk (
  source_system VARCHAR(128) NOT NULL,
  source_value VARCHAR(512) NOT NULL,
  target_id VARCHAR(64) NOT NULL,
  match_type VARCHAR(32) NOT NULL,
  note VARCHAR(2000)
);
