-- ============================================================================
-- LAYER 3 (DM): Role, Position Level & Work Format Overview Data Mart
-- ============================================================================

DROP TABLE IF EXISTS dm.mart_role_overview;
CREATE TABLE dm.mart_role_overview AS
WITH role_agg AS (
    SELECT
        job_title,
        position_level,
        work_format,
        COUNT(*) AS vacancies_count,
        COUNT(mid_annual_pay) AS vacancies_with_pay,
        ROUND(PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY mid_annual_pay)::NUMERIC, 0) AS median_salary,
        ROUND(PERCENTILE_CONT(0.75) WITHIN GROUP (ORDER BY mid_annual_pay)::NUMERIC, 0) AS p75_salary,
        ROUND(AVG(applicants_count), 1) AS avg_applicants,
        ROUND(AVG(years_of_experience), 1) AS avg_exp_required
    FROM dds.vacancies
    GROUP BY job_title, position_level, work_format
)
SELECT
    *,
    ROUND(vacancies_count * 100.0 / SUM(vacancies_count) OVER (), 2) AS market_share_pct,
    RANK() OVER (PARTITION BY job_title ORDER BY vacancies_count DESC) AS level_rank_in_role
FROM role_agg
ORDER BY vacancies_count DESC;
