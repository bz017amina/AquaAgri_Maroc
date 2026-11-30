import json
import os
import subprocess
import sys
import urllib.request
from datetime import datetime, timedelta

from airflow import DAG
from airflow.operators.python import PythonOperator
from google.cloud import storage

PROJECT_ID = os.environ.get("AQUAAGRI_PROJECT", "aquaagri-maroc")
BRONZE_BUCKET = os.environ.get(
    "AQUAAGRI_BRONZE_BUCKET",
    "aquaagri-maroc-bronze-dev-aquaagrimaroc-516021",
)
CKAN_URL = os.environ.get("CKAN_URL", "https://data.gov.ma/data/api/3/action")
PARSER_SCRIPT = "/home/airflow/gcs/data/parser/parse_bronze_to_raw.py"

CKAN_DATASETS = [
    {
        "package_id": "pluie-journaliere-de-la-station-talaint-2007-2024",
        "folder": "pluie_talaint",
    },
]


def ingest_ckan_to_bronze(**context) -> int:
    run_date = context["ds"]
    storage_client = storage.Client(project=PROJECT_ID)
    bucket = storage_client.bucket(BRONZE_BUCKET)
    downloaded_blobs = []

    for item in CKAN_DATASETS:
        endpoint = f"{CKAN_URL}/package_show?id={item['package_id']}"
        with urllib.request.urlopen(endpoint, timeout=30) as response:
            payload = json.loads(response.read().decode("utf-8"))

        for resource in payload.get("result", {}).get("resources", []):
            res_id = resource.get("id")
            res_url = resource.get("url")
            res_format = (resource.get("format") or "").strip().lower()

            if not res_id or not res_url or res_format not in ("xlsx", "xls"):
                continue

            filename = res_url.split("/")[-1].split("?")[0] or f"{res_id}.{res_format}"
            blob_path = f"ckan/{item['folder']}/dt={run_date}/resource_id={res_id}/{filename}"
            blob = bucket.blob(blob_path)

            if blob.exists():
                continue

            with urllib.request.urlopen(res_url, timeout=60) as file_response:
                blob.upload_from_string(file_response.read())

            downloaded_blobs.append(blob_path)

    context["ti"].xcom_push(key="new_bronze_files", value=downloaded_blobs)
    return len(downloaded_blobs)


def run_bronze_to_raw_parser() -> None:
    cmd = [
        sys.executable,
        PARSER_SCRIPT,
        "--project",
        PROJECT_ID,
        "--bucket",
        BRONZE_BUCKET,
    ]
    result = subprocess.run(cmd,check=False, capture_output=True, text=True)
    if result.stdout:
        print(result.stdout)
    if result.stderr:
        print(result.stderr)
    if result.returncode != 0:
        raise RuntimeError(
            f"parse_bronze_to_raw.py a échoué avec le code {result.returncode}"
        )


default_args = {
    "owner": "aquaagri",
    "retries": 2,
    "retry_delay": timedelta(minutes=5),
}

with DAG(
    dag_id="aquaagri_ingestion",
    default_args=default_args,
    description="Ingestion CKAN vers GCS Bronze puis chargement vers BigQuery aquaagri_raw",
    schedule_interval="@weekly",
    start_date=datetime(2026, 11, 1),
    catchup=False,
    tags=["aquaagri", "ingestion", "bronze"],
) as dag:
    t_fetch = PythonOperator(
        task_id="fetch_ckan_to_bronze",
        python_callable=ingest_ckan_to_bronze,
    )
    t_parse = PythonOperator(
        task_id="parse_bronze_to_raw",
        python_callable=run_bronze_to_raw_parser,
    )

    t_fetch >> t_parse