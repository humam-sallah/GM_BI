{{ config(materialized='table') }}

SELECT
    g.video_id,
    g.title,
    g.game,
    g.meta_game,
    g.label_source,
    g.genshin_region,
    v.published_at,
    v.publish_date_berlin,
    v.publish_date_utc,
    v.publish_hour_berlin,
    v.publish_date_utc >= DATE('{{ var("monetization_start_date") }}') AS published_after_monetization,
    v.duration_seconds,
    v.is_short,
    v.privacy_status,
    vv.version_release_date,
    COALESCE(vv.version_release_date, dg.release_date) AS release_anchor_date,
    CASE
    WHEN vv.version_release_date IS NOT NULL THEN 'version'
    WHEN dg.release_date IS NOT NULL THEN 'game'
    ELSE 'none'
    END AS release_anchor_source,
    MOD(EXTRACT(DAYOFWEEK FROM v.publish_date_berlin) + 5, 7) + 1 AS publish_weekday_number,
    CASE
     WHEN v.is_short THEN 'Short'
     WHEN v.duration_seconds <= 180 THEN '01-03 min'
     WHEN v.duration_seconds <= 480 THEN '03-08 min'
     WHEN v.duration_seconds <= 900 THEN '08-15 min'
     WHEN v.duration_seconds <= 1800 THEN '15-30 min'
              ELSE '30+ min'
     END AS duration_bucket
FROM {{ ref('int_video_game_label') }} AS g
JOIN {{ ref('stg_videos') }} AS v USING (video_id)
LEFT JOIN {{ ref('stg_video_version') }} AS vv USING (video_id)
LEFT JOIN {{ ref('dim_game') }} AS dg USING (meta_game)