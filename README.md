# IT Job Market & Skill Salary Premium DWH Pipeline (PostgreSQL + Apache Airflow + Streamlit)

🌐 **Language:** **English** | [Русский](README_RU.md)

---

### Executive Summary
An end-to-end Data Engineering & Analytics project analyzing **25,114 IT job postings** and **160,632 skill mentions** (2017–2021) to uncover skill demand, salary premiums (`PERCENTILE_CONT`), remote work adoption, and applicant competition across tech roles. The pipeline implements a **3-layer Data Warehouse (`raw` → `dds` → `dm`)** in **PostgreSQL 16**, automated orchestration with parallel Data Mart builds, Data Quality gates, and automated snapshot exports in **Apache Airflow**, and an interactive web dashboard deployed on **Streamlit Community Cloud**.

* **Live Interactive Dashboard:** [Open Streamlit Web App](https://it-market-dwh-airflow.streamlit.app/)
* **Dataset Scale:** **25,114** deduplicated job postings | **160,632** normalized `1:N` skill records

---

### Key Analytical Findings
1. **Market Demand Concentration:** **Software Engineer** (`8,112` postings; `32.3%` share), **Data Engineer** (`3,462` postings; `13.8%`), **Business Analyst** (`2,009`), and **Data Scientist** (`1,999`) account for over **62% of all IT job demand**.
2. **Baseline Skills vs. High-Premium Stacks (Data Engineering Benchmark):**
   * Core table-stakes skills like **AWS** (`68.5%` penetration), **Python** (`52.7%`), and **SQL** (`52.5%`) are required in over half of Data Engineer roles (**`$126,500`** baseline median salary) but carry near-zero or slightly negative salary premiums (`-4.4%` to `+4.0%`).
   * Specialized production and ML-adjacent skills command substantial pay premiums above the **`$126.5k`** role median: **CI/CD** (`+28.3%`), **DataOps** (`+22.1%`), **Kotlin** (`+21.0%`), and **ML libraries (`scikit-learn` / `Keras`)** (`+31.2%`).
3. **Post-2019 Hiring Surge:** Annual IT job postings grew **2.7×** across the observation window—rising from `3,001` in 2017 and `3,877` in 2019 to **`6,305` in 2020** (`+62.6% YoY`) and **`8,174` in 2021** (`+29.6% YoY`).

---

### Architecture & Fan-Out / Fan-In DAG Flow

```text
[Raw CSV: 25,114 Postings]
        │
        ▼  (Task 1: load_raw_layer)
[PostgreSQL: raw.job_postings_raw]
        │
        ▼  (Task 2: load_dds_layer — Python ETL)
[PostgreSQL: dds.vacancies & dds.vacancy_skills]
        │
        ▼  (Task 3: check_dds_quality — Pre-Mart DQ Gate)
        ├──────────────────────────┬──────────────────────────┐
        ▼                          ▼                          ▼
[build_dm_role_overview]   [build_dm_skill_premium]   [build_dm_yearly_trends]
        │                          │                          │
        └──────────────────────────┼──────────────────────────┘
                                   ▼  (Task 7: validate_dm_layer — Post-Mart DQ)
                       [export_marts_snapshot] (Task 8)
                                   │
                                   ▼
                [Streamlit + Plotly Interactive Web App]
             (Live PostgreSQL DWH with CSV Cloud Fallback)
```

### Pipeline & Dashboard Previews

#### Apache Airflow Orchestration (8-Task Fan-Out / Fan-In DAG)
![Apache Airflow DAG](images/airflow_dag_success.png)

#### Streamlit Community Cloud Interactive Dashboard

| Top View: Role KPIs & Skill Salary Premium | Bottom View: Yearly Demand & Remote Work Trend |
| :---: | :---: |
| ![Streamlit KPIs & Skills](images/streamlit_dashboard_top.png) | ![Streamlit Yearly Trends](images/streamlit_dashboard_bottom.png) |

---

### Engineering & Analytical Highlights
1. **3-Layer DWH Modeling (`PostgreSQL 16`):**
   * **`raw` Layer:** Schema-resilient staging table ingesting raw CSV records without type-casting failures (`sql/01_raw_layer.sql`).
   * **`dds` (Detailed Data Store):** Deduplicated postings (`PK`), normalized `1:N` skill table (`dds.vacancy_skills`), unified annual compensation (converting hourly/monthly rates to a standard annual baseline), and extracted work formats (`Remote` / `Hybrid` / `Onsite`) (`etl/load_dds.py`).
   * **`dm` (Data Marts):** Analytical tables built in parallel with **CTEs**, **Window Functions** (`RANK() OVER`, `LAG() OVER`, `SUM() OVER`), and exact medians/75th percentiles (`PERCENTILE_CONT`) (`sql/03a_dm_role_overview.sql`, `sql/03b_dm_skill_premium.sql`, `sql/03c_dm_yearly_trends.sql`).
2. **Two-Stage Data Quality (DQ) Gates:**
   * **Pre-Mart Gate (`sql/02b_dq_dds_checks.sql`):** Blocks Data Mart builds if duplicates, negative applicant counts, or invalid salary bounds exist in `dds`. During initial auditing, this gate caught **143 postings with inverted salary bounds (`min_pay > max_pay`)**, which were resolved via an automated boundary-swap rule in `etl/load_dds.py`.
   * **Post-Mart Validation (`sql/04_dq_dm_checks.sql`):** Verifies all three Data Marts are populated and valid before triggering `export_marts_snapshot` (`etl/export_marts.py`).
3. **Zero-Config Docker & Apache Airflow Setup (`docker-compose.yaml`):**
   * Uses `LocalExecutor` backed by PostgreSQL for true parallel execution of the 3 Data Mart tasks, automatically provisioning the `admin` user and `it_market_postgres` connection on startup.
4. **Hybrid Interactive BI Product (`Streamlit` + `Plotly`):**
   * Connects directly to live PostgreSQL (`dm.*`) when `DB_URL` is configured locally, and seamlessly falls back to Airflow-exported Data Mart snapshots (`marts_data/`) when hosted on Streamlit Community Cloud (`app.py`).

---

### Repository Structure
```text
it-market-dwh-airflow/
├── docker-compose.yaml            # PostgreSQL 16 + Airflow 2.10 (LocalExecutor + auto-conn)
├── .env.example                   # Environment variables template
├── dags/
│   └── it_market_dwh_dag.py       # 8-task Fan-out/Fan-in DAG with pre/post DQ & export
├── datasets/
│   └── job_postings.csv           # Source dataset (25,114 IT job postings)
├── etl/
│   ├── load_dds.py                # Python ETL: skill parsing, salary normalization & DQ fixes
│   └── export_marts.py            # Exports dm.* tables for lightweight cloud deployment
├── sql/
│   ├── 01_raw_layer.sql           # DWH schemas (raw, dds, dm) & raw CSV ingestion
│   ├── 02b_dq_dds_checks.sql      # Pre-mart Data Quality assertions
│   ├── 03a_dm_role_overview.sql   # Data Mart: role, level & work-format metrics
│   ├── 03b_dm_skill_premium.sql   # Data Mart: skill penetration & salary premium (%)
│   ├── 03c_dm_yearly_trends.sql   # Data Mart: YoY demand & remote share trends (LAG)
│   └── 04_dq_dm_checks.sql        # Post-mart Data Quality validation
├── images/                        # Airflow DAG & Streamlit dashboard screenshots
├── marts_data/                    # Pre-aggregated Data Marts powering cloud fallback
├── app.py                         # Interactive Streamlit + Plotly dashboard
├── requirements.txt               # Production dependencies
├── README.md                      # English documentation
└── README_RU.md                   # Russian documentation
```

---

### How to Run Locally
1. **Configure environment variables:**
   ```bash
   cp .env.example .env
   ```
2. **Start PostgreSQL & Apache Airflow via Docker Compose:**
   ```bash
   docker compose up -d
   ```
3. **Trigger the ETL Pipeline in Airflow:**
   * Open `http://localhost:8080` (login: `admin` / `admin` — the `it_market_postgres` connection is pre-configured automatically) and trigger **`it_market_dwh_pipeline`**.
4. **Launch the Streamlit Dashboard Locally:**
   ```bash
   pip install -r requirements.txt
   streamlit run app.py
   ```
