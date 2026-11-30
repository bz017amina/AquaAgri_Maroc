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
    FROM {{ source('aquaagri_raw', 'rainfall_daily') }}
),

classified AS (
    SELECT
        station_key,
        station_name,
        station_code,
        hydro_year,
        obs_date,
        raw_val,
        SAFE_CAST(REPLACE(raw_val, ',', '.') AS FLOAT64) AS parsed_num,
        CASE
            WHEN raw_val IN ('', 'M', 'MANQUANT', 'NA', 'N/A', 'NULL') THEN 'manquant'
            WHEN raw_val IN ('T', 'TR', 'TRACE', 'TRACES') THEN 'traces'
            WHEN raw_val IN ('G', 'GOUTTE', 'GOUTTES') THEN 'gouttes'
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
)

SELECT
    station_key,
    station_name,
    station_code,
    hydro_year,
    obs_date,
    CASE
        WHEN value_status IN ('traces', 'gouttes') THEN 0.0
        WHEN value_status = 'mesure' THEN parsed_num
        ELSE NULL
    END AS rain_mm,
    value_status,
    resource_id,
    source_file,
    dt,
    loaded_at
FROM classified