from datetime import datetime, timedelta
from pathlib import Path
from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.providers.postgres.hooks.postgres import PostgresHook
from etl.load_dds import run_dds_etl
from etl.export_marts import export_marts

SQL_DIR = Path(__file__).resolve().parent.parent / "sql"

default_args = {
    "owner": "data_analyst",
    "depends_on_past": False,
    "retries": 1,
    "retry_delay": timedelta(minutes=2),
}

def execute_sql_file(filename: str):
    hook = PostgresHook(postgres_conn_id="it_market_postgres")
    sql_script = (SQL_DIR / filename).read_text(encoding="utf-8")
    hook.run(sql_script)

def run_dq_checks(filename: str):
    """Executes SQL Data Quality assertions and fails the task if any check is not PASS."""
    hook = PostgresHook(postgres_conn_id="it_market_postgres")
    dq_sql = (SQL_DIR / filename).read_text(encoding="utf-8")
    records = hook.get_records(dq_sql)
    failed = [row for row in records if row[1] != "PASS"]
    if failed:
        raise ValueError(f"Data Quality checks FAILED ({filename}): {failed}")
    print(f"All Data Quality checks PASSED ({filename})!")

with DAG(
    dag_id="it_market_dwh_pipeline",
    default_args=default_args,
    description="End-to-End DWH ETL (Raw -> DDS -> DQ Gate -> Parallel DM -> Validation)",
    schedule="@daily",
    start_date=datetime(2025, 1, 1),
    catchup=False,
    tags=["dwh", "etl", "data-quality", "it-market"], # type: ignore[arg-type]
) as dag:

    t1_load_raw = PythonOperator(
        task_id="load_raw_layer",
        python_callable=execute_sql_file,
        op_args=["01_raw_layer.sql"],
    )

    t2_load_dds = PythonOperator(
        task_id="load_dds_layer",
        python_callable=run_dds_etl,
    )

    t3_check_dds = PythonOperator(
        task_id="check_dds_quality",
        python_callable=run_dq_checks,
        op_args=["02b_dq_dds_checks.sql"],
    )

    t4_dm_roles = PythonOperator(
        task_id="build_dm_role_overview",
        python_callable=execute_sql_file,
        op_args=["03a_dm_role_overview.sql"],
    )

    t4_dm_skills = PythonOperator(
        task_id="build_dm_skill_premium",
        python_callable=execute_sql_file,
        op_args=["03b_dm_skill_premium.sql"],
    )

    t4_dm_trends = PythonOperator(
        task_id="build_dm_yearly_trends",
        python_callable=execute_sql_file,
        op_args=["03c_dm_yearly_trends.sql"],
    )

    t5_validate_dm = PythonOperator(
        task_id="validate_dm_layer",
        python_callable=run_dq_checks,
        op_args=["04_dq_dm_checks.sql"],
    )

    t6_export_marts = PythonOperator(
        task_id="export_marts",
        python_callable=export_marts,
    )

    t1_load_raw >> t2_load_dds >> t3_check_dds >> [t4_dm_roles, t4_dm_skills, t4_dm_trends] >> t5_validate_dm >> t6_export_marts
