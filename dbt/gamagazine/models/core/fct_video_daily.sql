{{ config(materialized='table') }}

WITH keys AS (          -- 1. every video-day that has views OR revenue
    SELECT video_id, day FROM {{ ref('stg_video_daily') }}
    UNION DISTINCT
    SELECT video_id, day FROM {{ ref('stg_video_revenue_daily') }}
)
SELECT
    video_id,
    day,
    CONCAT(video_id, '_', CAST(day AS STRING)) AS video_day_key,
    IFNULL(d.views, 0)         AS views,
    IFNULL(d.watch_minutes, 0)           AS watch_minutes,
    IFNULL(d.subs_gained, 0)           AS subs_gained,
    IFNULL(d.subs_lost, 0)           AS subs_lost,
    IFNULL(d.net_subs, 0)           AS net_subs,
    IFNULL(d.likes, 0)           AS likes,
    IFNULL(d.comments, 0)           AS comments,
    IFNULL(d.shares, 0)           AS shares,
    IFNULL(r.revenue_eur, 0)   AS revenue_eur,
    IFNULL(r.ad_revenue_eur, 0)    AS ad_revenue_eur,
    IFNULL(r.gross_revenue_eur, 0)    AS gross_revenue_eur,
    IFNULL(r.monetized_playbacks, 0)    AS monetized_playbacks,
    IFNULL(r.ad_impressions, 0)    AS ad_impressions,
    DATE_DIFF(day, v.publish_date_utc, DAY) AS days_since_publish,
    IFNULL(d.avg_view_pct * d.views, 0) AS avg_view_pct_x_views
FROM keys AS k
LEFT JOIN {{ ref('stg_video_daily') }}         AS d USING (video_id, day)
LEFT JOIN {{ ref('stg_video_revenue_daily') }} AS r USING (video_id, day)
JOIN {{ ref('dim_video') }}                    AS v USING (video_id)
-- Public performance only: views before a video's public publish date are the owner's own
-- checks while it was private/unlisted (YouTube resets the publish date when it goes public).
WHERE DATE_DIFF(day, v.publish_date_utc, DAY) >= 0