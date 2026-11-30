WITH monthly_flow AS (
    SELECT
        station_key,
        station_name,
        station_code,
        hydro_year,
        DATE_TRUNC(obs_date, MONTH) AS month_date,
        EXTRACT(MONTH FROM obs_date) AS month_num,
        COUNTIF(value_status = 'mesure') AS days_measured,
        AVG(CASE WHEN value_status = 'mesure' THEN flow_m3s END) AS avg_flow_m3s
    FROM {{ ref('stg_river_flow') }}
    GROUP BY 1, 2, 3, 4, 5, 6
),

normals_flow AS (
    SELECT
        station_key,
        month_num,
        AVG(avg_flow_m3s) AS normal_flow_m3s
    FROM monthly_flow
    WHERE avg_flow_m3s IS NOT NULL
    GROUP BY 1, 2
)

SELECT
    m.station_key,
    m.station_name,
    m.station_code,
    m.hydro_year,
    m.month_date,
    m.avg_flow_m3s,
    m.days_measured,
    n.normal_flow_m3s,
    SAFE_DIVIDE(m.avg_flow_m3s - n.normal_flow_m3s, n.normal_flow_m3s) * 100.0 AS anomaly_pct
FROM monthly_flow m
LEFT JOIN normals_flow n
    ON m.station_key = n.station_key
   AND m.month_num = n.month_num