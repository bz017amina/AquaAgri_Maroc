import datetime
import decimal
import os

import pandas as pd
import streamlit as st
from google.cloud import bigquery

PROJECT_ID = os.getenv("BQ_PROJECT_ID", "aquaagri-maroc-516021")
DATASET = os.getenv("BQ_DATASET", "aquaagri_marts")

LABELS = {
    "rpt_dam_latest": "Barrages : dernier état",
    "mart_dam_status": "Barrages : historique",
    "rpt_annual_rainfall": "Pluviométrie annuelle",
    "mart_rainfall_anomaly": "Anomalies pluviométriques",
    "rpt_station_deficit": "Déficits par station",
    "mart_river_flow_monthly": "Débits mensuels des rivières",
    "dim_station": "Référentiel des stations",
}
TABLES = list(LABELS)


@st.cache_resource
def _client() -> bigquery.Client:
    return bigquery.Client(project=PROJECT_ID)


def _clean(df: pd.DataFrame) -> pd.DataFrame:
    """Convertit les types BigQuery (Decimal, date) en types pandas exploitables."""
    for col in df.columns:
        if df[col].dtype != object:
            continue
        sample = df[col].dropna()
        if sample.empty:
            continue
        first = sample.iloc[0]
        if isinstance(first, decimal.Decimal):
            df[col] = pd.to_numeric(df[col], errors="coerce")
        elif isinstance(first, (datetime.date, datetime.datetime)):
            df[col] = pd.to_datetime(df[col], errors="coerce")
    return df


@st.cache_data(ttl=600, show_spinner=False)
def load_table(table: str, limit: int = 5000) -> pd.DataFrame:
    if table not in TABLES:
        raise ValueError(f"Table non autorisée : {table}")
    sql = f"SELECT * FROM `{PROJECT_ID}.{DATASET}.{table}` LIMIT {int(limit)}"
    rows = _client().query(sql).result()
    return _clean(pd.DataFrame([dict(r.items()) for r in rows]))