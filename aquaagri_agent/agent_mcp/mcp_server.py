import os
from typing import Optional

from google.cloud import bigquery
from mcp.server.mcpserver import MCPServer

PROJECT_ID = os.getenv("BQ_PROJECT_ID", "aquaagri-maroc-516021")
DATASET = os.getenv("BQ_DATASET", "aquaagri_marts")

mcp = MCPServer("aquaagri-marts-mcp")
bq_client = bigquery.Client(project=PROJECT_ID)


def _run_query(sql: str, params: list[bigquery.ScalarQueryParameter] | None = None) -> list[dict]:
    job_config = bigquery.QueryJobConfig(query_parameters=params or [])
    rows = bq_client.query(sql, job_config=job_config).result()
    return [dict(row.items()) for row in rows]


@mcp.tool()
def list_gold_tables() -> list[dict]:
    """Liste les tables et vues disponibles dans le dataset Gold aquaagri_marts."""
    sql = f"""
    SELECT table_name, table_type
    FROM `{PROJECT_ID}.{DATASET}.INFORMATION_SCHEMA.TABLES`
    ORDER BY table_name
    """
    return _run_query(sql)


@mcp.tool()
def inspect_table_schema(table_name: str) -> list[dict]:
    """Retourne les colonnes et types d'une table ou vue de aquaagri_marts."""
    sql = f"""
    SELECT column_name, data_type
    FROM `{PROJECT_ID}.{DATASET}.INFORMATION_SCHEMA.COLUMNS`
    WHERE table_name = @table_name
    ORDER BY ordinal_position
    """
    params = [bigquery.ScalarQueryParameter("table_name", "STRING", table_name)]
    return _run_query(sql, params)


@mcp.tool()
def query_gold_preview(table_name: str, limit: int = 20) -> list[dict]:
    """Lit les premières lignes d'une table autorisée du dataset aquaagri_marts."""
    allowed_tables = {
        "dim_station",
        "mart_dam_status",
        "mart_rainfall_anomaly",
        "mart_river_flow_monthly",
        "rpt_dam_latest",
        "rpt_annual_rainfall",
        "rpt_station_deficit",
    }
    if table_name not in allowed_tables:
        raise ValueError(f"Table non autorisée : {table_name}")

    safe_limit = max(1, min(limit, 100))
    sql = f"SELECT * FROM `{PROJECT_ID}.{DATASET}.{table_name}` LIMIT @lim"
    params = [bigquery.ScalarQueryParameter("lim", "INT64", safe_limit)]
    return _run_query(sql, params)


if __name__ == "__main__":
    mcp.run(transport="stdio")