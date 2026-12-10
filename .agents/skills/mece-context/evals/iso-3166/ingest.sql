-- Inserts for iso3166. Generated from the seed CSVs.
-- This script does not remap values.
INSERT INTO iso3166_code (id, label, sort_order, definition, parent_id, status) VALUES ('US', 'United States', 10, 'The country identified by ISO 3166-1 alpha-2 US in this observed sample.', NULL, 'active');
INSERT INTO iso3166_code (id, label, sort_order, definition, parent_id, status) VALUES ('DE', 'Germany', 20, 'The country identified by ISO 3166-1 alpha-2 DE in this observed sample.', NULL, 'active');
INSERT INTO iso3166_code (id, label, sort_order, definition, parent_id, status) VALUES ('GB', 'United Kingdom', 30, 'The country identified by ISO 3166-1 alpha-2 GB in this observed sample. UK is not this id.', NULL, 'active');
INSERT INTO iso3166_code (id, label, sort_order, definition, parent_id, status) VALUES ('FR', 'France', 40, 'The country identified by ISO 3166-1 alpha-2 FR in this observed sample.', NULL, 'active');
INSERT INTO iso3166_code (id, label, sort_order, definition, parent_id, status) VALUES ('NL', 'Netherlands', 50, 'The country identified by ISO 3166-1 alpha-2 NL in this observed sample.', NULL, 'active');
INSERT INTO iso3166_code (id, label, sort_order, definition, parent_id, status) VALUES ('UNMAPPED', 'Unmapped', 9000, 'No target in this list. Do not guess.', NULL, 'active');
INSERT INTO iso3166_crosswalk (source_system, source_value, target_id, match_type, note) VALUES ('crm', 'USA', 'US', 'synonym', 'Common abbreviation. The id is the alpha-2.');
INSERT INTO iso3166_crosswalk (source_system, source_value, target_id, match_type, note) VALUES ('crm', 'U.S.', 'US', 'synonym', 'Punctuated abbreviation.');
INSERT INTO iso3166_crosswalk (source_system, source_value, target_id, match_type, note) VALUES ('crm', 'United States', 'US', 'exact', NULL);
INSERT INTO iso3166_crosswalk (source_system, source_value, target_id, match_type, note) VALUES ('crm', 'United States of America', 'US', 'synonym', 'Long name.');
INSERT INTO iso3166_crosswalk (source_system, source_value, target_id, match_type, note) VALUES ('crm', 'us', 'US', 'synonym', 'Letter case.');
INSERT INTO iso3166_crosswalk (source_system, source_value, target_id, match_type, note) VALUES ('erp', 'DE', 'DE', 'exact', NULL);
INSERT INTO iso3166_crosswalk (source_system, source_value, target_id, match_type, note) VALUES ('erp', 'Germany', 'DE', 'synonym', NULL);
INSERT INTO iso3166_crosswalk (source_system, source_value, target_id, match_type, note) VALUES ('erp', 'Deutschland', 'DE', 'synonym', 'German name.');
INSERT INTO iso3166_crosswalk (source_system, source_value, target_id, match_type, note) VALUES ('erp', 'Ger', 'DE', 'synonym', 'Abbreviation. Confirm it is not a city name.');
INSERT INTO iso3166_crosswalk (source_system, source_value, target_id, match_type, note) VALUES ('web', 'UK', 'GB', 'synonym', 'UK is exceptionally reserved. The alpha-2 id is GB.');
INSERT INTO iso3166_crosswalk (source_system, source_value, target_id, match_type, note) VALUES ('web', 'United Kingdom', 'GB', 'exact', NULL);
INSERT INTO iso3166_crosswalk (source_system, source_value, target_id, match_type, note) VALUES ('web', 'Great Britain', 'GB', 'narrower', 'Great Britain omits Northern Ireland. This sample has no finer id.');
INSERT INTO iso3166_crosswalk (source_system, source_value, target_id, match_type, note) VALUES ('web', 'England', 'GB', 'narrower', 'England is one country of the United Kingdom. This sample has no finer id.');
INSERT INTO iso3166_crosswalk (source_system, source_value, target_id, match_type, note) VALUES ('file', 'FR', 'FR', 'exact', NULL);
INSERT INTO iso3166_crosswalk (source_system, source_value, target_id, match_type, note) VALUES ('file', 'France', 'FR', 'synonym', NULL);
INSERT INTO iso3166_crosswalk (source_system, source_value, target_id, match_type, note) VALUES ('file', 'Holland', 'NL', 'narrower', 'Holland is a region. The country id in this sample is NL.');
INSERT INTO iso3166_crosswalk (source_system, source_value, target_id, match_type, note) VALUES ('file', 'N/A', 'UNMAPPED', 'unmapped', 'Not a country.');
INSERT INTO iso3166_crosswalk (source_system, source_value, target_id, match_type, note) VALUES ('file', 'XX', 'UNMAPPED', 'unmapped', 'Not an assigned alpha-2 in this sample.');
INSERT INTO iso3166_crosswalk (source_system, source_value, target_id, match_type, note) VALUES ('file', 'Europa', 'UNMAPPED', 'unmapped', 'A region, not a country in this list.');
INSERT INTO iso3166_crosswalk (source_system, source_value, target_id, match_type, note) VALUES ('file', NULL, 'UNMAPPED', 'unmapped', 'Missing.');
