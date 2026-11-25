{{ config(materialized='table') }}

SELECT
    t.video_id,
    t.day,
    t.traffic_source,
    t.video_day_source_key,
    t.watch_minutes,
    t.views,
    DATE_DIFF(t.day, v.publish_date_utc, DAY) AS days_since_publish
FROM {{ ref('stg_video_traffic_source_daily') }} AS t
JOIN {{ ref('dim_video') }} AS v USING (video_id)
