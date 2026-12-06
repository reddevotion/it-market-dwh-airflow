import ast
import pandas as pd
from sqlalchemy import create_engine, text
import os
from pathlib import Path

DDS_DDL_PATH = Path(__file__).resolve().parent.parent / "sql" / "02a_dds_ddl.sql"

DB_URL = os.getenv(
    "DB_URL",
    "postgresql+psycopg2://postgres:password@postgres:5432/it_market_dwh"
)
engine = create_engine(DB_URL)

# Skill synonym standardization mapping
SKILL_MAP = {
    "node": "node.js",
    "nodejs": "node.js",
    "js": "javascript",
    "postgres": "postgresql",
    "ms sql": "sql server",
    "t-sql": "sql",
    "amazon web services": "aws",
    "google cloud": "gcp",
}

def extract_work_format(row: pd.Series) -> str:
    combined = f"{row['job_title_full'] or ''} {row['job_title_additional_info'] or ''} {row['job_location'] or ''}".lower()
    if "remote" in combined:
        return "Remote"
    if "hybrid" in combined:
        return "Hybrid"
    return "Onsite"

def normalize_annual_pay(val: float, rate: str) -> float | None:
    if pd.isna(val) or val <= 0:
        return None
    rate_clean = str(rate or "").strip().lower()
    if "hour" in rate_clean:
        return round(val * 2080, 2)  # 40 hrs/week * 52 weeks
    if "month" in rate_clean:
        return round(val * 12, 2)
    return round(val, 2)

def run_dds_etl():
    print("1. Reading raw data from raw.job_postings_raw...")
    df = pd.read_sql("SELECT * FROM raw.job_postings_raw", engine)

    # Deduplicate by job_posting_id (keep the latest record)
    df = df.sort_values("row_idx").drop_duplicates(subset=["job_posting_id"], keep="last").copy()

    # Clean and enrich job posting fields
    df["posting_date"] = pd.to_datetime(df["job_posting_date"]).dt.date
    df["posting_year"] = pd.to_datetime(df["job_posting_date"]).dt.year
    df["posting_month"] = pd.to_datetime(df["job_posting_date"]).dt.to_period("M").dt.to_timestamp().dt.date
    df["job_title"] = df["job_title"].fillna("Unknown").str.strip()
    df["work_format"] = df.apply(extract_work_format, axis=1)
    df["position_type"] = df["job_position_type"].fillna("Not Specified").str.strip()
    df["position_level"] = df["job_position_level"].fillna("Not Specified").str.strip()
    df["location"] = df["job_location"].fillna("Unknown").str.strip()

    # Normalize compensation to a unified annual baseline and fix inverted salary bounds
    df["min_annual_pay"] = df.apply(lambda r: normalize_annual_pay(r["minimum_pay"], r["pay_rate"]), axis=1)
    df["max_annual_pay"] = df.apply(lambda r: normalize_annual_pay(r["maximum_pay"], r["pay_rate"]), axis=1)
    swapped_mask = (
            df["min_annual_pay"].notna()
            & df["max_annual_pay"].notna()
            & (df["min_annual_pay"] > df["max_annual_pay"])
    )
    df.loc[swapped_mask, ["min_annual_pay", "max_annual_pay"]] = (
        df.loc[swapped_mask, ["max_annual_pay", "min_annual_pay"]].values
    )
    df["mid_annual_pay"] = df[["min_annual_pay", "max_annual_pay"]].mean(axis=1)
    df["pay_rate_orig"] = df["pay_rate"].fillna("Unknown").str.strip()
    df["applicants_count"] = df["number_of_applicants"].fillna(0).astype(int)
    df["company_name"] = df["company_name"].fillna("Unknown").str.strip()
    df["company_industry"] = df["company_industry"].fillna("Other").str.strip()
    df["company_size"] = df["company_size"].fillna("Unknown").str.strip()

    vacancies_cols = [
        "job_posting_id", "posting_date", "posting_year", "posting_month",
        "job_title", "job_title_full", "work_format", "position_type",
        "position_level", "years_of_experience", "location",
        "min_annual_pay", "max_annual_pay", "mid_annual_pay", "pay_rate_orig",
        "applicants_count", "company_name", "company_industry", "company_size"
    ]

    # Parse skill lists into a normalized 1:N table
    print("2. Parsing and standardizing job skills...")
    skill_rows = []
    for row in df[["job_posting_id", "job_skills"]].itertuples(index=False):
        if not row.job_skills:
            continue
        try:
            parsed = ast.literal_eval(row.job_skills)
            if isinstance(parsed, list):
                unique_skills = set()
                for s in parsed:
                    clean_s = str(s).strip().lower()
                    clean_s = SKILL_MAP.get(clean_s, clean_s)
                    if clean_s:
                        unique_skills.add(clean_s)
                for s in unique_skills:
                    skill_rows.append({"job_posting_id": row.job_posting_id, "skill_name": s})
        except (ValueError, SyntaxError):
            continue

    df_skills = pd.DataFrame(skill_rows)

    print("3. Initializing DDS tables and loading cleaned records (PostgreSQL)...")
    ddl_sql = DDS_DDL_PATH.read_text(encoding="utf-8")
    with engine.begin() as conn:
        conn.execute(text(ddl_sql))
        conn.execute(text("TRUNCATE TABLE dds.vacancy_skills, dds.vacancies CASCADE;"))

    df[vacancies_cols].to_sql("vacancies", engine, schema="dds", if_exists="append", index=False, chunksize=2000)
    df_skills.to_sql("vacancy_skills", engine, schema="dds", if_exists="append", index=False, chunksize=5000)

    print(f"Done! Loaded {len(df):,} vacancies and {len(df_skills):,} skill mappings into DDS.")

if __name__ == "__main__":
    run_dds_etl()
