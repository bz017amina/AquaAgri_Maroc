SELECT 'rainfall' AS source_type, station_key AS id_elem, CAST(rain_mm AS STRING) AS val
FROM {{ ref('stg_rainfall') }}
WHERE rain_mm IS NOT NULL AND rain_mm < 0

UNION ALL

SELECT 'river_flow', station_key, CAST(flow_m3s AS STRING)
FROM {{ ref('stg_river_flow') }}
WHERE flow_m3s IS NOT NULL AND flow_m3s < 0

UNION ALL

SELECT 'dam_fill', barrage_id, CAST(taux_remplissage_pct AS STRING)
FROM {{ ref('stg_barrages_suivi') }}
WHERE taux_remplissage_pct IS NOT NULL AND (taux_remplissage_pct < 0 OR taux_remplissage_pct > 100)