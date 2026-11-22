{{ config(materialized='table') }}

SELECT
    d.video_id,
    d.day,
    CONCAT(video_id, '_', CAST(day AS STRING)) AS video_day_key,
    d.views,
    d.watch_minutes,
    d.subs_gained,
    d.subs_lost,
    d.net_subs,
    d.likes,
    d.comments,
    d.shares,
    IFNULL(r.revenue_eur, 0)    AS revenue_eur,
    IFNULL(r.ad_revenue_eur, 0)    AS ad_revenue_eur,
    IFNULL(r.gross_revenue_eur, 0)    AS gross_revenue_eur,
    IFNULL(r.monetized_playbacks, 0)    AS monetized_playbacks,
    IFNULL(r.ad_impressions, 0)    AS ad_impressions,
    DATE_DIFF(d.day, v.publish_date_berlin, DAY) AS days_since_publish,
    d.avg_view_pct * d.views AS avg_view_pct_x_views
FROM {{ ref('stg_video_daily') }} AS d
LEFT JOIN {{ ref('stg_video_revenue_daily') }} AS r USING (video_id, day)
JOIN {{ ref('dim_video') }} AS v USING (video_id)