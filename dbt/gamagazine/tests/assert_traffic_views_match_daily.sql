-- Rule: for every video and day, views summed over all traffic sources
-- must match the views in stg_video_daily (tolerance: 10 views).
-- A test returns the BAD rows. 0 rows = PASS.
-- Session 16 check: 5 views different on 3 of 603,383 video-days (YouTube corrections).

WITH traffic AS (
    SELECT
        video_id,
        day,
        SUM(views) AS views_traffic
    FROM {{ ref('stg_video_traffic_source_daily') }}
    GROUP BY video_id, day
)

SELECT
    d.video_id,
    d.day,
    d.views          AS views_daily,
    t.views_traffic,
    d.views - t.views_traffic AS difference
FROM {{ ref('stg_video_daily') }} AS d
JOIN traffic AS t
    USING (video_id, day)
WHERE ABS(d.views - t.views_traffic) > 10
