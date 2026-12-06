-- ============================================================================
-- DATA QUALITY VALIDATION (POST-MART): Verify DM Layer Population
-- ============================================================================

SELECT
    '1. dm.mart_role_overview is populated' AS check_name,
    CASE WHEN COUNT(*) > 0 THEN 'PASS' ELSE 'FAIL' END AS status,
    CASE WHEN COUNT(*) > 0 THEN 0 ELSE 1 END AS anomalies_found
FROM dm.mart_role_overview

UNION ALL

SELECT
    '2. dm.mart_skill_premium is populated' AS check_name,
    CASE WHEN COUNT(*) > 0 THEN 'PASS' ELSE 'FAIL' END AS status,
    CASE WHEN COUNT(*) > 0 THEN 0 ELSE 1 END AS anomalies_found
FROM dm.mart_skill_premium

UNION ALL

SELECT
    '3. dm.mart_yearly_trends is populated' AS check_name,
    CASE WHEN COUNT(*) > 0 THEN 'PASS' ELSE 'FAIL' END AS status,
    CASE WHEN COUNT(*) > 0 THEN 0 ELSE 1 END AS anomalies_found
FROM dm.mart_yearly_trends;
