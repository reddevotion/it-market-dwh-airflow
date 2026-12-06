-- ============================================================================
-- LAYER 3 (DM): Skill Demand & Salary Premium Data Mart
-- ============================================================================

DROP TABLE IF EXISTS dm.mart_skill_premium;
CREATE TABLE dm.mart_skill_premium AS
WITH role_baseline AS (
    SELECT
        job_title,
        COUNT(*) AS total_role_vacancies,
        PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY mid_annual_pay) AS baseline_median_salary
    FROM dds.vacancies
    GROUP BY job_title
),
skill_stats AS (
    SELECT
        v.job_title,
        s.skill_name,
        COUNT(DISTINCT v.job_posting_id) AS skill_vacancies,
        PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY v.mid_annual_pay) AS skill_median_salary,
        ROUND(AVG(v.applicants_count), 1) AS avg_applicants_with_skill
    FROM dds.vacancies v
    JOIN dds.vacancy_skills s USING (job_posting_id)
    GROUP BY v.job_title, s.skill_name
    HAVING COUNT(DISTINCT v.job_posting_id) >= 15  -- filter out rare outliers
)
SELECT
    ss.job_title,
    ss.skill_name,
    ss.skill_vacancies,
    rb.total_role_vacancies,
    ROUND(ss.skill_vacancies * 100.0 / rb.total_role_vacancies, 2) AS skill_penetration_pct,
    ROUND(ss.skill_median_salary::NUMERIC, 0) AS skill_median_salary,
    ROUND(rb.baseline_median_salary::NUMERIC, 0) AS role_baseline_salary,
    ROUND(((ss.skill_median_salary - rb.baseline_median_salary) * 100.0 / NULLIF(rb.baseline_median_salary, 0))::NUMERIC, 2) AS salary_premium_pct,
    ss.avg_applicants_with_skill,
    RANK() OVER (PARTITION BY ss.job_title ORDER BY ss.skill_vacancies DESC) AS skill_rank_in_role
FROM skill_stats ss
JOIN role_baseline rb USING (job_title)
ORDER BY ss.job_title, skill_rank_in_role;
