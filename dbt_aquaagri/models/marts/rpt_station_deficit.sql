SELECT
    station_key,
    station_name,
    station_code,
    AVG(anomaly_pct) AS avg_anomaly_pct,
    COUNTIF(anomaly_pct < -30.0) AS months_deficit_30pct,
    COUNT(anomaly_pct) AS months_compared
FROM {{ ref('mart_rainfall_anomaly') }}
GROUP BY 1, 2, 3