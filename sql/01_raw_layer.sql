-- ============================================================================
-- LAYER 1 (RAW): DWH SCHEMAS & RAW CSV INGESTION
-- ============================================================================

-- 1. Create 3 classic enterprise DWH layers
CREATE SCHEMA IF NOT EXISTS raw;  -- Raw data from the source without transformations
CREATE SCHEMA IF NOT EXISTS dds;  -- Cleaned and normalized layer (Detailed Data Store)
CREATE SCHEMA IF NOT EXISTS dm;   -- Ready-made analytical marts (Data Marts)

-- 2. Raw layer table
DROP TABLE IF EXISTS raw.job_postings_raw;
CREATE TABLE raw.job_postings_raw (
    row_idx INT,
    job_posting_id BIGINT,
    job_posting_date DATE,
    job_title TEXT,
    job_title_full TEXT,
    job_title_additional_info TEXT,
    job_position_type TEXT,
    job_position_level TEXT,
    years_of_experience NUMERIC(6, 2),
    job_skills TEXT,
    job_location TEXT,
    minimum_pay NUMERIC(14, 2),
    maximum_pay NUMERIC(14, 2),
    pay_rate TEXT,
    number_of_applicants NUMERIC(10, 2),
    company_name TEXT,
    company_industry TEXT,
    company_size TEXT,
    loaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 3. Load raw file (idempotent)
TRUNCATE TABLE raw.job_postings_raw;
COPY raw.job_postings_raw (
    row_idx, job_posting_id, job_posting_date, job_title, job_title_full,
    job_title_additional_info, job_position_type, job_position_level,
    years_of_experience, job_skills, job_location, minimum_pay, maximum_pay,
    pay_rate, number_of_applicants, company_name, company_industry, company_size
)
FROM '/data/job_postings.csv'
WITH (FORMAT csv, HEADER true);

-- Quick ingestion check
SELECT COUNT(*) AS total_raw_rows, MIN(job_posting_date) AS min_date, MAX(job_posting_date) AS max_date
FROM raw.job_postings_raw;
