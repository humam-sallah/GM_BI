-- Rule: total views in the mart_traffic_mix_yearly.sql = total views in fct_video_traffic_daily
-- (tolerance 0). 

WITH fct AS (
    SELECT SUM(views) AS views_fct
    FROM {{ ref('fct_video_traffic_daily') }}
),
mart AS (
    SELECT SUM(views) AS views_mart
    FROM {{ ref('mart_traffic_mix_yearly') }}
)

SELECT
    views_fct,
    views_mart,
    views_fct - views_mart AS difference
FROM fct
CROSS JOIN mart
WHERE views_fct != views_mart