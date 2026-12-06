-- ============================================================================
-- LAYER 3 (DM): Role, Position Level & Work Format Overview Data Mart
-- ============================================================================

DROP TABLE IF EXISTS dm.mart_yearly_trends;
CREATE TABLE dm.mart_yearly_trends AS
WITH yearly AS (
    SELECT
        posting_year,
        job_title,
        COUNT(*) AS vacancies_count,
        ROUND(COUNT(*) FILTER (WHERE work_format = 'Remote') * 100.0 / COUNT(*), 2) AS remote_share_pct,
        ROUND(PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY mid_annual_pay)::NUMERIC, 0) AS median_salary,
        ROUND(AVG(applicants_count), 1) AS avg_applicants
    FROM dds.vacancies
    GROUP BY posting_year, job_title
)
SELECT
    *,
    LAG(vacancies_count) OVER (PARTITION BY job_title ORDER BY posting_year) AS prev_year_vacancies,
    ROUND(
        (vacancies_count - LAG(vacancies_count) OVER (PARTITION BY job_title ORDER BY posting_year)) * 100.0
        / NULLIF(LAG(vacancies_count) OVER (PARTITION BY job_title ORDER BY posting_year), 0),
        2
    ) AS yoy_demand_growth_pct
FROM yearly
ORDER BY job_title, posting_year;