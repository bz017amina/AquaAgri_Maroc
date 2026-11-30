SELECT
    COALESCE(NULLIF(TRIM(bassin), ''), 'Tensift') AS bassin_hydrologique,
    LOWER(REGEXP_REPLACE(TRIM(barrage_nom), r'[^a-zA-Z0-9]+', '_')) AS barrage_id,
    TRIM(barrage_nom) AS barrage_nom,
    SAFE.PARSE_DATE('%Y-%m-%d', TRIM(obs_date)) AS date_observation,
    SAFE_CAST(REPLACE(TRIM(reserve_mm3), ',', '.') AS FLOAT64) AS volume_mcm,
    SAFE_CAST(REPLACE(TRIM(taux_remplissage_pct), ',', '.') AS FLOAT64) AS taux_remplissage_pct,
    SAFE_CAST(REPLACE(TRIM(capacite_mm3), ',', '.') AS FLOAT64) AS capacite_mcm,
    TRIM(source_file) AS source_dataset,
    TRIM(resource_id) AS source_resource_id,
    TRIM(dt) AS dt,
    loaded_at
FROM {{ source('aquaagri_raw', 'dam_storage') }}
WHERE SAFE.PARSE_DATE('%Y-%m-%d', TRIM(obs_date)) IS NOT NULL