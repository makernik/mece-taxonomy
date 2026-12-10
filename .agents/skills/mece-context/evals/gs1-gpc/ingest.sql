-- Inserts for gpc. Generated from the seed CSVs.
-- This script does not remap values.
INSERT INTO gpc_code (id, label, sort_order, definition, parent_id, status) VALUES ('50240100', 'Meat and poultry, prepared or processed', 10, 'GPC class 50240100, parent of the pork brick in this observed sample.', NULL, 'active');
INSERT INTO gpc_code (id, label, sort_order, definition, parent_id, status) VALUES ('10005781', 'Pork, prepared or processed', 20, 'GPC brick 10005781 for prepared or processed pork.', '50240100', 'active');
INSERT INTO gpc_code (id, label, sort_order, definition, parent_id, status) VALUES ('10000025', 'Milk (perishable)', 30, 'GPC brick 10000025. Shelf-stable milk is a different brick and is not in this sample.', NULL, 'active');
INSERT INTO gpc_code (id, label, sort_order, definition, parent_id, status) VALUES ('10000217', 'Jams, jellies, and preserves', 40, 'GPC brick 10000217. The published jam example uses this brick.', NULL, 'active');
INSERT INTO gpc_code (id, label, sort_order, definition, parent_id, status) VALUES ('72010300', 'Major cooking appliances', 50, 'GPC class 72010300. The published example sits under segment 72000000 and family 72010000.', NULL, 'active');
INSERT INTO gpc_code (id, label, sort_order, definition, parent_id, status) VALUES ('10001950', 'Ovens', 60, 'GPC brick 10001950, child of class 72010300.', '72010300', 'active');
INSERT INTO gpc_code (id, label, sort_order, definition, parent_id, status) VALUES ('UNMAPPED', 'Unmapped', 9000, 'No target in this list. Do not guess.', NULL, 'active');
INSERT INTO gpc_crosswalk (source_system, source_value, target_id, match_type, note) VALUES ('catalog', 'strawberry jam', '10000217', 'synonym', 'The published example for this brick is a shelf-stable jam.');
INSERT INTO gpc_crosswalk (source_system, source_value, target_id, match_type, note) VALUES ('catalog', 'jam', '10000217', 'synonym', NULL);
INSERT INTO gpc_crosswalk (source_system, source_value, target_id, match_type, note) VALUES ('catalog', 'marmalade', '10000217', 'narrower', 'Often this brick. Confirm against the brick definition before a production load.');
INSERT INTO gpc_crosswalk (source_system, source_value, target_id, match_type, note) VALUES ('catalog', 'fresh milk', '10000025', 'synonym', NULL);
INSERT INTO gpc_crosswalk (source_system, source_value, target_id, match_type, note) VALUES ('catalog', 'whole milk', '10000025', 'narrower', 'Perishable whole milk. Shelf-stable milk is outside this sample.');
INSERT INTO gpc_crosswalk (source_system, source_value, target_id, match_type, note) VALUES ('catalog', 'milk', 'UNMAPPED', 'one-to-many', 'Perishable and shelf-stable milk are different bricks. Only 10000025 is in this sample.');
INSERT INTO gpc_crosswalk (source_system, source_value, target_id, match_type, note) VALUES ('catalog', 'cooked ham', '10005781', 'narrower', 'The published cured-ham example lands on this prepared-meat brick. Unprepared pork is a different brick.');
INSERT INTO gpc_crosswalk (source_system, source_value, target_id, match_type, note) VALUES ('catalog', 'ham', 'UNMAPPED', 'one-to-many', 'Prepared and unprepared pork are different bricks. Only 10005781 is in this sample.');
INSERT INTO gpc_crosswalk (source_system, source_value, target_id, match_type, note) VALUES ('catalog', 'electric oven', '10001950', 'synonym', NULL);
INSERT INTO gpc_crosswalk (source_system, source_value, target_id, match_type, note) VALUES ('catalog', 'oven', '10001950', 'synonym', NULL);
INSERT INTO gpc_crosswalk (source_system, source_value, target_id, match_type, note) VALUES ('catalog', '01234567890512', 'UNMAPPED', 'unmapped', 'A GTIN identifies one trade item, not a brick.');
INSERT INTO gpc_crosswalk (source_system, source_value, target_id, match_type, note) VALUES ('catalog', 'misc product', 'UNMAPPED', 'unmapped', 'No brick in this sample.');
