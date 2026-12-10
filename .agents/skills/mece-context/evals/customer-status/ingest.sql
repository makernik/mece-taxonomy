-- Inserts for customer_status. Generated from the seed CSVs.
-- This script does not remap values.
INSERT INTO customer_status_code (id, label, sort_order, definition, parent_id, status) VALUES ('prospect', 'Prospect', 10, 'A party that has not placed an order.', NULL, 'active');
INSERT INTO customer_status_code (id, label, sort_order, definition, parent_id, status) VALUES ('active', 'Active', 20, 'A party we currently sell to.', NULL, 'active');
INSERT INTO customer_status_code (id, label, sort_order, definition, parent_id, status) VALUES ('on-hold', 'On hold', 30, 'The commercial relationship is paused and expected to resume.', NULL, 'active');
INSERT INTO customer_status_code (id, label, sort_order, definition, parent_id, status) VALUES ('closed', 'Closed', 40, 'The commercial relationship has ended.', NULL, 'active');
INSERT INTO customer_status_code (id, label, sort_order, definition, parent_id, status) VALUES ('inactive', 'Inactive', 50, 'Retired id. Use closed. Do not reuse this id.', NULL, 'deprecated');
INSERT INTO customer_status_code (id, label, sort_order, definition, parent_id, status) VALUES ('UNMAPPED', 'Unmapped', 9000, 'No target in this list. Do not guess.', NULL, 'active');
INSERT INTO customer_status_crosswalk (source_system, source_value, target_id, match_type, note) VALUES ('crm', 'Lead', 'prospect', 'many-to-one', 'Lead and prospect are different marketing stages. This list keeps one pre-customer value.');
INSERT INTO customer_status_crosswalk (source_system, source_value, target_id, match_type, note) VALUES ('crm', 'Prospect', 'prospect', 'exact', NULL);
INSERT INTO customer_status_crosswalk (source_system, source_value, target_id, match_type, note) VALUES ('crm', 'Customer', 'active', 'synonym', NULL);
INSERT INTO customer_status_crosswalk (source_system, source_value, target_id, match_type, note) VALUES ('crm', 'Former Customer', 'closed', 'synonym', NULL);
INSERT INTO customer_status_crosswalk (source_system, source_value, target_id, match_type, note) VALUES ('crm', 'Inactive', 'UNMAPPED', 'one-to-many', 'Could be on hold or closed. The deprecated id inactive is not a target.');
INSERT INTO customer_status_crosswalk (source_system, source_value, target_id, match_type, note) VALUES ('crm', 'Do Not Contact', 'UNMAPPED', 'unmapped', 'Consent is a second list.');
INSERT INTO customer_status_crosswalk (source_system, source_value, target_id, match_type, note) VALUES ('crm', NULL, 'UNMAPPED', 'unmapped', 'Missing.');
INSERT INTO customer_status_crosswalk (source_system, source_value, target_id, match_type, note) VALUES ('erp', 'Active', 'active', 'exact', NULL);
INSERT INTO customer_status_crosswalk (source_system, source_value, target_id, match_type, note) VALUES ('erp', 'On Hold', 'on-hold', 'synonym', NULL);
INSERT INTO customer_status_crosswalk (source_system, source_value, target_id, match_type, note) VALUES ('erp', 'Closed', 'closed', 'exact', NULL);
INSERT INTO customer_status_crosswalk (source_system, source_value, target_id, match_type, note) VALUES ('erp', 'Blocked', 'UNMAPPED', 'unmapped', 'A credit block is a second list.');
INSERT INTO customer_status_crosswalk (source_system, source_value, target_id, match_type, note) VALUES ('erp', '01', 'active', 'synonym', 'Local ERP code in this synthetic extract.');
INSERT INTO customer_status_crosswalk (source_system, source_value, target_id, match_type, note) VALUES ('erp', '02', 'closed', 'synonym', 'Local ERP code in this synthetic extract.');
INSERT INTO customer_status_crosswalk (source_system, source_value, target_id, match_type, note) VALUES ('erp', '99', 'UNMAPPED', 'unmapped', 'Unknown local code.');
