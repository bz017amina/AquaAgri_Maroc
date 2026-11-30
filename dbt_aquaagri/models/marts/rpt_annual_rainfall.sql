SELECT
    station_key,
    station_name,
    station_code,
    hydro_year,
    SUM(CASE WHEN value_status IN ('mesure', 'traces', 'gouttes') THEN rain_mm ELSE 0 END) AS annual_rain_mm,
    COUNTIF(value_status IN ('mesure', 'traces', 'gouttes')) AS days_measured,
    365 AS days_in_year,
    SAFE_DIVIDE(COUNTIF(value_status IN ('mesure', 'traces', 'gouttes')), 365.0) AS completeness
FROM {{ ref('stg_rainfall') }}
GROUP BY 1, 2, 3, 4