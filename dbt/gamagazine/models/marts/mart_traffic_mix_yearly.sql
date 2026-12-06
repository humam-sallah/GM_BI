{{ config(materialized='table') }}

-- Traffic mix: one row per year per traffic source (with its business group).
-- Answers "where do the channel's views come from, and how has that changed?"
-- Dashboard page 2: stacked shares by source_group, lines for single sources.

SELECT
    EXTRACT(YEAR FROM f.day)                AS year,
    f.traffic_source,
    IFNULL(s.source_group, 'unmapped')      AS source_group,
    CONCAT(CAST(EXTRACT(YEAR FROM f.day) AS STRING), '_', f.traffic_source) AS year_source_key,
    SUM(f.views)                            AS views,
    SUM(f.watch_minutes)                    AS watch_minutes,
    COUNT(DISTINCT f.video_id)              AS videos
FROM {{ ref('fct_video_traffic_daily') }} AS f
LEFT JOIN {{ ref('dim_traffic_source') }} AS s USING (traffic_source)
GROUP BY year, traffic_source, source_group, year_source_key
