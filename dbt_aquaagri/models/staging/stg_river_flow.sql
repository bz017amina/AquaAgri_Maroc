WITH source_data AS (
    SELECT
        TRIM(station_key) AS station_key,
        TRIM(station_name) AS station_name,
        TRIM(station_code) AS station_code,
        TRIM(hydro_year) AS hydro_year,
        SAFE.PARSE_DATE('%Y-%m-%d', TRIM(obs_date)) AS obs_date,
        UPPER(TRIM(COALESCE(valeur_brute, ''))) AS raw_val,
        TRIM(source_file) AS source_file,
        TRIM(resource_id) AS resource_id,
        TRIM(dt) AS dt,
        loaded_at
    FROM {{ source('aquaagri_raw', 'river_flow') }}
)

SELECT
    station_key,
    station_name,
    station_code,
    hydro_year,
    obs_date,
    CASE
        WHEN raw_val IN ('', 'M', 'MANQUANT', 'NA', 'N/A', 'NULL') THEN NULL
        ELSE SAFE_CAST(REPLACE(raw_val, ',', '.') AS FLOAT64)
    END AS flow_m3s,
    CASE
        WHEN raw_val IN ('', 'M', 'MANQUANT', 'NA', 'N/A', 'NULL') THEN 'manquant'
        WHEN SAFE_CAST(REPLACE(raw_val, ',', '.') AS FLOAT64) IS NOT NULL
             AND SAFE_CAST(REPLACE(raw_val, ',', '.') AS FLOAT64) >= 0 THEN 'mesure'
        ELSE 'invalide'
    END AS value_status,
    resource_id,
    source_file,
    dt,
    loaded_at
FROM source_data
WHERE obs_date IS NOT NULL