SELECT DISTINCT
    station_key,
    station_name,
    station_code,
    'rainfall' AS measure_type
FROM {{ ref('stg_rainfall') }}

UNION ALL

SELECT DISTINCT
    station_key,
    station_name,
    station_code,
    'river_flow' AS measure_type
FROM {{ ref('stg_river_flow') }}