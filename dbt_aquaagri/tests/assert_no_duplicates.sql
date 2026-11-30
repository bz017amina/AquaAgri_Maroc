SELECT 'rainfall' AS source_type, CONCAT(station_key, '_', CAST(obs_date AS STRING)) AS cle, COUNT(*) AS nb
FROM {{ ref('stg_rainfall') }}
GROUP BY 1, 2
HAVING COUNT(*) > 1

UNION ALL

SELECT 'dam_storage', CONCAT(barrage_id, '_', CAST(date_observation AS STRING)), COUNT(*)
FROM {{ ref('stg_barrages_suivi') }}
GROUP BY 1, 2
HAVING COUNT(*) > 1