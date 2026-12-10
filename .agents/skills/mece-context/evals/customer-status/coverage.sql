-- Scenario: customer-status
-- Tool-neutral coverage and uniqueness checks for one code list.
-- Bind these names in the local engine:
--   observed_value(source_system, source_value)
--   code_list_value(id, label, sort_order, definition, parent_id, status)
--   crosswalk_mapping(source_system, source_value, target_id, match_type, note)
-- A non-empty result is a data-quality event:
--   list_id, source_system, source_value, target_id, reason, detail
-- reason is unmapped, one-to-many, or failed-check.
-- This script does not raise, roll back, or delete.
-- Whether a non-empty result fails the build is local policy.
-- BigQuery spells the set difference EXCEPT DISTINCT, and it uses STRING rather than VARCHAR.
-- Oracle needs FROM dual on a SELECT that has no table.

-- 1. Observed literal with no crosswalk row, or a crosswalk row that was not observed.
SELECT
  missing.source_system,
  missing.source_value,
  'UNMAPPED' AS target_id,
  'failed-check' AS reason,
  'missing crosswalk row' AS detail
FROM (
  SELECT source_system, source_value FROM observed_value
  EXCEPT
  SELECT source_system, source_value FROM crosswalk_mapping
) AS missing

UNION ALL

SELECT
  extra.source_system,
  extra.source_value,
  'UNMAPPED' AS target_id,
  'failed-check' AS reason,
  'crosswalk row was not observed' AS detail
FROM (
  SELECT source_system, source_value FROM crosswalk_mapping
  EXCEPT
  SELECT source_system, source_value FROM observed_value
) AS extra

UNION ALL

-- 2. Source pair that does not appear exactly once.
SELECT
  c.source_system,
  c.source_value,
  MAX(c.target_id) AS target_id,
  'failed-check' AS reason,
  'source value is not unique' AS detail
FROM crosswalk_mapping AS c
GROUP BY c.source_system, c.source_value
HAVING COUNT(*) <> 1

UNION ALL

-- 3. Duplicate non-blank id.
SELECT
  CAST(NULL AS VARCHAR(128)) AS source_system,
  CAST(NULL AS VARCHAR(512)) AS source_value,
  v.id AS target_id,
  'failed-check' AS reason,
  'duplicate id' AS detail
FROM code_list_value AS v
WHERE v.id IS NOT NULL
  AND v.id <> ''
GROUP BY v.id
HAVING COUNT(*) > 1

UNION ALL

-- 4. Missing active UNMAPPED sentinel.
SELECT
  CAST(NULL AS VARCHAR(128)) AS source_system,
  CAST(NULL AS VARCHAR(512)) AS source_value,
  'UNMAPPED' AS target_id,
  'failed-check' AS reason,
  'UNMAPPED value is missing' AS detail
FROM (SELECT 1 AS sentinel) AS seed
WHERE (
  SELECT COUNT(*)
  FROM code_list_value AS v
  WHERE v.id = 'UNMAPPED'
    AND v.status = 'active'
) <> 1

UNION ALL

-- 5. Target id that is not in the list. Blank targets are reported in query 6.
SELECT
  c.source_system,
  c.source_value,
  c.target_id,
  'failed-check' AS reason,
  'target id is not in the code list' AS detail
FROM crosswalk_mapping AS c
LEFT JOIN code_list_value AS v
  ON v.id = c.target_id
WHERE c.target_id IS NOT NULL
  AND c.target_id <> ''
  AND v.id IS NULL

UNION ALL

-- 6. Blank target. Expected only when id mode is blank. UNMAPPED itself is never blank.
SELECT
  c.source_system,
  c.source_value,
  c.target_id,
  'failed-check' AS reason,
  'blank target id' AS detail
FROM crosswalk_mapping AS c
WHERE c.target_id IS NULL
   OR c.target_id = ''

UNION ALL

-- 7. Residue must point at UNMAPPED. Any other target is a failed check.
SELECT
  c.source_system,
  c.source_value,
  c.target_id,
  'failed-check' AS reason,
  'residue target is not UNMAPPED' AS detail
FROM crosswalk_mapping AS c
WHERE c.match_type IN ('unmapped', 'one-to-many')
  AND c.target_id <> 'UNMAPPED'

UNION ALL

-- 8. Parent that is not an id in this list.
SELECT
  CAST(NULL AS VARCHAR(128)) AS source_system,
  child.label AS source_value,
  child.parent_id AS target_id,
  'failed-check' AS reason,
  'parent id is not in the code list' AS detail
FROM code_list_value AS child
LEFT JOIN code_list_value AS parent
  ON parent.id = child.parent_id
WHERE child.parent_id IS NOT NULL
  AND child.parent_id <> ''
  AND parent.id IS NULL

UNION ALL

-- 9. Residue events. These are expected rows, not failed checks.
SELECT
  c.source_system,
  c.source_value,
  c.target_id,
  c.match_type AS reason,
  COALESCE(c.note, '') AS detail
FROM crosswalk_mapping AS c
WHERE c.match_type IN ('unmapped', 'one-to-many')
   OR c.target_id = 'UNMAPPED';
