import argparse
from datetime import datetime, timezone
import io
import os
import re
from typing import Dict, List, Optional

from google.cloud import bigquery, storage
import openpyxl

MONTH_MAP: Dict[str, int] = {
    "SEP": 9, "SEPT": 9, "SEPTEMBRE": 9,
    "OCT": 10, "OCTOBRE": 10,
    "NOV": 11, "NOVEMBRE": 11,
    "DEC": 12, "DECEMBRE": 12, "DÉCEMBRE": 12,
    "JAN": 1, "JANV": 1, "JANVIER": 1,
    "FEV": 2, "FÉV": 2, "FEVR": 2, "FEVRIER": 2, "FÉVRIER": 2,
    "MAR": 3, "MARS": 3,
    "AVR": 4, "AVRIL": 4,
    "MAI": 5,
    "JUN": 6, "JUIN": 6,
    "JUL": 7, "JUI": 7, "JUIL": 7, "JUILLET": 7,
    "AOU": 8, "AOUT": 8, "AOÛT": 8,
}

IGNORED_SUFFIXES = ("tabc", "sdata", "precip")


def parse_blob_path(blob_name: str) -> Optional[Dict[str, str]]:
    parts = blob_name.split("/")
    if len(parts) < 5 or parts[0] != "ckan":
        return None

    folder = parts[1]
    dt_raw = parts[2]
    res_raw = parts[3]
    filename = "/".join(parts[4:])

    if filename == "manifest.json" or filename.lower().endswith(".shp"):
        return None
    if any(filename.lower().endswith(sfx) for sfx in IGNORED_SUFFIXES):
        return None
    if not filename.lower().endswith((".xlsx", ".xls")):
        return None

    return {
        "folder": folder,
        "dt": dt_raw.removeprefix("dt="),
        "resource_id": res_raw.removeprefix("resource_id="),
        "filename": filename,
    }


def extract_hydro_year(filename: str) -> str:
    match_range = re.search(r"(19\d{2}|20\d{2})[-_/. ]+(19\d{2}|20\d{2})", filename)
    if match_range:
        return f"{match_range.group(1)}/{match_range.group(2)}"

    match_single = re.search(r"(19\d{2}|20\d{2})", filename)
    if match_single:
        start_year = int(match_single.group(1))
        return f"{start_year}/{start_year + 1}"

    return "UNKNOWN"


def _parse_day_number(cell: object) -> Optional[int]:
    if cell is None or isinstance(cell, bool):
        return None
    if isinstance(cell, (int, float)):
        if float(cell).is_integer():
            val = int(cell)
            return val if 1 <= val <= 31 else None
        return None
    token = str(cell).strip()
    if token.isdigit():
        val = int(token)
        return val if 1 <= val <= 31 else None
    return None


def to_iso_date(hydro_year: str, month_num: int, day_num: int) -> Optional[str]:
    match = re.match(r"^(19\d{2}|20\d{2})/(19\d{2}|20\d{2})$", hydro_year)
    if not match:
        return None

    year_start, year_end = int(match.group(1)), int(match.group(2))
    year = year_start if month_num >= 9 else year_end
    try:
        return datetime(year, month_num, day_num).strftime("%Y-%m-%d")
    except ValueError:
        return None


def parse_station_grid(
    wb: openpyxl.Workbook,
    station_key: str,
    station_name: str,
    station_code: str,
    hydro_year: str,
    meta: Dict[str, str],
    loaded_at: str,
) -> List[Dict[str, str]]:
    records: List[Dict[str, str]] = []

    for sheet_name in wb.sheetnames:
        ws = wb[sheet_name]
        rows = list(ws.iter_rows(values_only=True))

        header_idx: Optional[int] = None
        day_col_idx: int = 1
        month_cols: Dict[int, int] = {}

        for idx, row in enumerate(rows):
            detected: Dict[int, int] = {}
            found_day_col: Optional[int] = None
            for col_idx, cell in enumerate(row):
                if cell is None:
                    continue
                token = str(cell).strip().upper()
                if token in {"JOUR", "JOURS", "DAY"}:
                    found_day_col = col_idx
                if token in MONTH_MAP:
                    detected[col_idx] = MONTH_MAP[token]
            if len(detected) >= 6:
                header_idx = idx
                month_cols = detected
                if found_day_col is not None:
                    day_col_idx = found_day_col
                break

        if header_idx is None:
            continue

        seen_days = False
        for row in rows[header_idx + 1:]:
            if not row or day_col_idx >= len(row):
                if seen_days:
                    break
                continue

            day_num = _parse_day_number(row[day_col_idx])
            if day_num is None:
                if seen_days:
                    break
                continue

            seen_days = True

            for col_idx, month_num in month_cols.items():
                if col_idx >= len(row):
                    continue
                obs_date = to_iso_date(hydro_year, month_num, day_num)
                if not obs_date:
                    continue

                raw_val = row[col_idx]
                records.append({
                    "station_key": station_key,
                    "station_name": station_name,
                    "station_code": station_code,
                    "hydro_year": hydro_year,
                    "obs_date": obs_date,
                    "valeur_brute": "" if raw_val is None else str(raw_val).strip(),
                    "source_file": meta["filename"],
                    "resource_id": meta["resource_id"],
                    "dt": meta["dt"],
                    "loaded_at": loaded_at,
                })

    return records


def load_raw_table(
    bq_client: bigquery.Client,
    project_id: str,
    table_name: str,
    rows: List[Dict[str, str]],
) -> None:
    if not rows:
        return

    table_id = f"{project_id}.aquaagri_raw.{table_name}"
    job_config = bigquery.LoadJobConfig(
        write_disposition=bigquery.WriteDisposition.WRITE_APPEND,
        source_format=bigquery.SourceFormat.NEWLINE_DELIMITED_JSON,
    )
    bq_client.load_table_from_json(rows, table_id, job_config=job_config).result()


def main() -> None:
    parser = argparse.ArgumentParser(description="Parse GCS Bronze Excel files into BigQuery aquaagri_raw")
    parser.add_argument("--project", default=os.environ.get("AQUAAGRI_PROJECT", "aquaagri-maroc-516021"))
    parser.add_argument("--bucket", default=os.environ.get("AQUAAGRI_BRONZE_BUCKET", "aquaagri-maroc-bronze-dev-aquaagrimaroc-516021"))
    parser.add_argument("--dry-run", action="store_true", help="Count rows without writing to BigQuery")
    args = parser.parse_args()

    storage_client = storage.Client(project=args.project)
    bucket = storage_client.bucket(args.bucket)
    loaded_at = datetime.now(timezone.utc).isoformat()

    rainfall_rows: List[Dict[str, str]] = []
    flow_rows: List[Dict[str, str]] = []

    for blob in bucket.list_blobs(prefix="ckan/"):
        meta = parse_blob_path(blob.name)
        if not meta:
            continue

        folder = meta["folder"]
        hydro_year = extract_hydro_year(meta["filename"])
        raw_bytes = blob.download_as_bytes()

        try:
            wb = openpyxl.load_workbook(io.BytesIO(raw_bytes), data_only=True)
        except Exception:
            continue

        if folder.startswith("pluie_"):
            station_name = folder.removeprefix("pluie_").replace("_", " ").title()
            rainfall_rows.extend(
                parse_station_grid(wb, folder, station_name, folder, hydro_year, meta, loaded_at)
            )
        elif folder.startswith("debit_"):
            station_name = folder.removeprefix("debit_").replace("_", " ").title()
            flow_rows.extend(
                parse_station_grid(wb, folder, station_name, folder, hydro_year, meta, loaded_at)
            )

    print(f"rainfall_daily rows: {len(rainfall_rows)}")
    print(f"river_flow rows: {len(flow_rows)}")

    if args.dry_run:
        return

    bq_client = bigquery.Client(project=args.project)
    load_raw_table(bq_client, args.project, "rainfall_daily", rainfall_rows)
    load_raw_table(bq_client, args.project, "river_flow", flow_rows)


if __name__ == "__main__":
    main()