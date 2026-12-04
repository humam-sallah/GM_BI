{{ config(materialized='table') }}

SELECT
    EXTRACT(YEAR FROM f.day) AS year,
    IFNULL(s.source_group, 'unmapped') AS source_group,
    CONCAT(CAST(EXTRACT(YEAR FROM f.day) AS STRING), '_',
           IFNULL(s.source_group, 'unmapped')) AS year_group_key,
    SUM(f.views)                 AS views,
    SUM(f.watch_minutes)                 AS watch_minutes,
    COUNT(DISTINCT f.video_id) AS videos
FROM {{ ref('fct_video_traffic_daily') }} AS f
LEFT JOIN {{ ref('dim_traffic_source') }} AS s USING (traffic_source)
GROUP BY year, source_group, year_group_key