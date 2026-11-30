SELECT station_key, obs_date
FROM {{ ref('stg_rainfall') }}
WHERE station_key IS NULL OR obs_date IS NULL