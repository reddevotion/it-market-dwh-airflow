-- ============================================================================
-- LAYER 2 (DDS): DETAILED DATA STORE SCHEMA & CONSTRAINTS
-- ============================================================================

CREATE TABLE IF NOT EXISTS dds.vacancies (
    job_posting_id BIGINT PRIMARY KEY,
    posting_date DATE,
    posting_year INT,
    posting_month DATE,
    job_title TEXT,
    job_title_full TEXT,
    work_format TEXT,
    position_type TEXT,
    position_level TEXT,
    years_of_experience NUMERIC(6, 2),
    location TEXT,
    min_annual_pay NUMERIC(14, 2),
    max_annual_pay NUMERIC(14, 2),
    mid_annual_pay NUMERIC(14, 2),
    pay_rate_orig TEXT,
    applicants_count INT,
    company_name TEXT,
    company_industry TEXT,
    company_size TEXT
);

CREATE TABLE IF NOT EXISTS dds.vacancy_skills (
    job_posting_id BIGINT REFERENCES dds.vacancies(job_posting_id) ON DELETE CASCADE,
    skill_name TEXT,
    PRIMARY KEY (job_posting_id, skill_name)
);
