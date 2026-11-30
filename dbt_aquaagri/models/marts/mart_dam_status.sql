SELECT
    bassin_hydrologique,
    barrage_id,
    barrage_nom,
    DATE_TRUNC(date_observation, MONTH) AS month_date,
    MAX(capacite_mcm) AS capacite_mcm,
    AVG(volume_mcm) AS avg_volume_mcm,
    AVG(taux_remplissage_pct) AS avg_fill_pct,
    MIN(taux_remplissage_pct) AS min_fill_pct,
    CASE
        WHEN MIN(taux_remplissage_pct) < 30.0 THEN 'critique_provisoire'
        WHEN MIN(taux_remplissage_pct) < 50.0 THEN 'vigilance_elevee_provisoire'
        WHEN MIN(taux_remplissage_pct) < 70.0 THEN 'vigilance_moderee_provisoire'
        ELSE 'normal_provisoire'
    END AS vigilance_level
FROM {{ ref('stg_barrages_suivi') }}
GROUP BY 1, 2, 3, 4