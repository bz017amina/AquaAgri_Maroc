import os
from datetime import datetime, timedelta

from airflow import DAG
from airflow.operators.bash import BashOperator
from airflow.operators.empty import EmptyOperator
from airflow.operators.python import BranchPythonOperator

PROJECT_ID = os.environ.get("AQUAAGRI_PROJECT", "aquaagri-maroc")
BRONZE_BUCKET = os.environ.get(
    "AQUAAGRI_BRONZE_BUCKET",
    "aquaagri-maroc-bronze-dev-aquaagrimaroc-516021",
)

COMPOSER_DATA_DIR = "/home/airflow/gcs/data"
PARSER_SCRIPT = f"{COMPOSER_DATA_DIR}/parser/parse_bronze_to_raw.py"
DBT_PROJECT_DIR = f"{COMPOSER_DATA_DIR}/dbt_aquaagri"


def choose_next_step(**context) -> str:
    dag_run = context.get("dag_run")
    if dag_run and dag_run.external_trigger:
        return "parse_bronze_to_raw"

    new_files = context["ti"].xcom_pull(
        dag_id="aquaagri_ingestion",
        task_ids="fetch_ckan_to_bronze",
        key="new_bronze_files",
    )
    if new_files:
        return "parse_bronze_to_raw"
    return "skip_transformation"


default_args = {
    "owner": "aquaagri",
    "retries": 1,
    "retry_delay": timedelta(minutes=5),
}

with DAG(
    dag_id="aquaagri_transformation",
    default_args=default_args,
    description="Parse Bronze vers aquaagri_raw puis exécute dbt build (Silver & Gold)",
    schedule_interval=None,
    start_date=datetime(2026, 11, 1),
    catchup=False,
    tags=["aquaagri", "transformation", "dbt"],
) as dag:
    branch_new_files = BranchPythonOperator(
        task_id="check_new_bronze_files",
        python_callable=choose_next_step,
    )

    skip_transformation = EmptyOperator(task_id="skip_transformation")

    parse_bronze_to_raw = BashOperator(
        task_id="parse_bronze_to_raw",
        bash_command=(
            f"python3 {PARSER_SCRIPT} "
            f"--project {PROJECT_ID} "
            f"--bucket {BRONZE_BUCKET}"
        ),
    )

    dbt_build = BashOperator(
        task_id="dbt_build_silver_gold",
        bash_command=(
            f"cd {DBT_PROJECT_DIR} && "
            f"dbt build --profiles-dir {DBT_PROJECT_DIR} --target dev"
        ),
    )

    branch_new_files >> [skip_transformation, parse_bronze_to_raw]
    parse_bronze_to_raw >> dbt_build