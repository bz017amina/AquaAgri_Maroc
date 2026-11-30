WITH ranked AS (
    SELECT
        bassin_hydrologique,
        barrage_id,
        barrage_nom,
        date_observation AS last_obs_date,
        volume_mcm AS last_volume_mcm,
        capacite_mcm,
        taux_remplissage_pct AS last_fill_pct,
        ROW_NUMBER() OVER (PARTITION BY barrage_id ORDER BY date_observation DESC) AS rn
    FROM {{ ref('stg_barrages_suivi') }}
)

SELECT
    bassin_hydrologique,
    barrage_id,
    barrage_nom,
    last_obs_date,
    last_volume_mcm,
    capacite_mcm,
    last_fill_pct
FROM ranked
WHERE rn = 1