WITH monthly AS (
    SELECT
        station_key,
        station_name,
        station_code,
        hydro_year,
        DATE_TRUNC(obs_date, MONTH) AS month_date,
        EXTRACT(MONTH FROM obs_date) AS month_num,
        EXTRACT(DAY FROM LAST_DAY(obs_date, MONTH)) AS days_in_month,
        COUNTIF(value_status IN ('mesure', 'traces', 'gouttes')) AS days_measured,
        SUM(CASE WHEN value_status IN ('mesure', 'traces', 'gouttes') THEN rain_mm ELSE 0 END) AS rain_mm
    FROM {{ ref('stg_rainfall') }}
    GROUP BY 1, 2, 3, 4, 5, 6, 7
),

valid_months_for_normal AS (
    SELECT *
    FROM monthly
    WHERE SAFE_DIVIDE(days_measured, days_in_month) >= 0.90
),

normals AS (
    SELECT
        station_key,
        month_num,
        AVG(rain_mm) AS normal_mm,
        COUNT(*) AS n_years
    FROM valid_months_for_normal
    GROUP BY 1, 2
)

SELECT
    m.station_key,
    m.station_name,
    m.station_code,
    m.hydro_year,
    m.month_date,
    m.rain_mm,
    m.days_measured,
    m.days_in_month,
    n.normal_mm,
    n.n_years,
    SAFE_DIVIDE(m.rain_mm - n.normal_mm, n.normal_mm) * 100.0 AS anomaly_pct
FROM monthly m
LEFT JOIN normals n
    ON m.station_key = n.station_key
   AND m.month_num = n.month_num