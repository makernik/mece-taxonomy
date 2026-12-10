-- Business-rules layer. Business vault, medallion silver or gold, a consumer data product, or a conformed dimension.
-- Physical hubs, files, and load tools are local practice.
-- Rollback for a new load: drop these tables or reload the previous seed.

CREATE TABLE customer_status_code (
  id VARCHAR(64),
  label VARCHAR(256) NOT NULL,
  sort_order INTEGER NOT NULL,
  definition VARCHAR(2000) NOT NULL,
  parent_id VARCHAR(64),
  status VARCHAR(16) NOT NULL
);

CREATE TABLE customer_status_crosswalk (
  source_system VARCHAR(128) NOT NULL,
  source_value VARCHAR(512) NOT NULL,
  target_id VARCHAR(64) NOT NULL,
  match_type VARCHAR(32) NOT NULL,
  note VARCHAR(2000)
);
