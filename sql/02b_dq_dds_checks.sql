-- ============================================================================
-- DATA QUALITY GATE (PRE-MART): DDS layer validation before building data marts
-- ============================================================================

SELECT
    '1. Unique job_posting_id in DDS' AS check_name,
    CASE WHEN COUNT(*) = COUNT(DISTINCT job_posting_id) THEN 'PASS' ELSE 'FAIL' END AS status,
    COUNT(*) - COUNT(DISTINCT job_posting_id) AS anomalies_found
FROM dds.vacancies

UNION ALL

SELECT
    '2. Valid salary bounds (min <= max)' AS check_name,
    CASE WHEN COUNT(*) FILTER (WHERE min_annual_pay > max_annual_pay) = 0 THEN 'PASS' ELSE 'FAIL' END AS status,
    COUNT(*) FILTER (WHERE min_annual_pay > max_annual_pay) AS anomalies_found
FROM dds.vacancies

UNION ALL

SELECT
    '3. Non-negative applicants count' AS check_name,
    CASE WHEN COUNT(*) FILTER (WHERE applicants_count < 0) = 0 THEN 'PASS' ELSE 'FAIL' END AS status,
    COUNT(*) FILTER (WHERE applicants_count < 0) AS anomalies_found
FROM dds.vacancies;
