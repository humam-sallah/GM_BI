{{ config(materialized='table') }}

-- Game performance: one row per game (long, labelled videos).
-- Answers "which games are worth covering?" (game 2x2 page: total money vs efficiency).
-- Lifetime columns reward old games; the 30-day and 90-day columns compare every game
-- over the same window after publishing (age-fair).

WITH cutoff AS (                -- 1. last day BOTH views and revenue have (views end earlier)
    SELECT LEAST(
        (SELECT MAX(day) FROM {{ ref('stg_video_daily') }}),
        (SELECT MAX(day) FROM {{ ref('stg_video_revenue_daily') }})
    ) AS last_day
),

videos AS (                     -- 2. long, labelled videos only
    SELECT
        g.video_id,
        g.game,
        v.publish_date_berlin
    FROM {{ ref('int_video_game_label') }} AS g
    JOIN {{ ref('stg_videos') }} AS v USING (video_id)
    WHERE v.is_short = FALSE
      AND g.game != 'Other games'
),

views_per_video AS (            -- 3. per video: lifetime views + views in the first 30 / 90 days
    SELECT
        d.video_id,
        SUM(d.views)         AS views,
        SUM(d.watch_minutes) AS watch_minutes,
        SUM(d.net_subs)      AS net_subs,
        SUM(IF(DATE_DIFF(d.day, x.publish_date_berlin, DAY) BETWEEN 0 AND 29, d.views, 0)) AS views_30d,
        SUM(IF(DATE_DIFF(d.day, x.publish_date_berlin, DAY) BETWEEN 0 AND 89, d.views, 0)) AS views_90d
    FROM {{ ref('stg_video_daily') }} AS d
    JOIN videos AS x USING (video_id)
    WHERE d.day <= (SELECT last_day FROM cutoff)
    GROUP BY d.video_id
),

revenue_per_video AS (          -- 4. per video: lifetime revenue + revenue in the first 30 / 90 days
    SELECT
        r.video_id,
        SUM(r.revenue_eur) AS revenue_eur,
        SUM(IF(DATE_DIFF(r.day, x.publish_date_berlin, DAY) BETWEEN 0 AND 29, r.revenue_eur, 0)) AS revenue_30d,
        SUM(IF(DATE_DIFF(r.day, x.publish_date_berlin, DAY) BETWEEN 0 AND 89, r.revenue_eur, 0)) AS revenue_90d
    FROM {{ ref('stg_video_revenue_daily') }} AS r
    JOIN videos AS x USING (video_id)
    WHERE r.day <= (SELECT last_day FROM cutoff)
    GROUP BY r.video_id
),

per_video AS (                  -- 5. one row per video; no views/revenue = 0, not excluded
    SELECT
        x.video_id,
        x.game,
        x.publish_date_berlin,
        IFNULL(pv.views, 0)          AS views,
        IFNULL(pv.watch_minutes, 0)  AS watch_minutes,
        IFNULL(pv.net_subs, 0)       AS net_subs,
        IFNULL(rv.revenue_eur, 0)    AS revenue_eur,
        IFNULL(pv.views_30d, 0)      AS views_30d,
        IFNULL(pv.views_90d, 0)      AS views_90d,
        IFNULL(rv.revenue_30d, 0)    AS revenue_30d,
        IFNULL(rv.revenue_90d, 0)    AS revenue_90d,
        -- a window only counts if the video is old enough to have lived through all of it
        x.publish_date_berlin <= DATE_SUB((SELECT last_day FROM cutoff), INTERVAL 29 DAY) AS has_30d,
        x.publish_date_berlin <= DATE_SUB((SELECT last_day FROM cutoff), INTERVAL 89 DAY) AS has_90d
    FROM videos AS x
    LEFT JOIN views_per_video   AS pv USING (video_id)
    LEFT JOIN revenue_per_video AS rv USING (video_id)
)

SELECT                          -- 6. one row per game
    game,
    COUNT(*)                                                    AS videos,
    MIN(publish_date_berlin)                                    AS first_video_date,
    MAX(publish_date_berlin)                                    AS last_video_date,

    -- lifetime (rewards old games)
    SUM(views)                                                  AS views,
    ROUND(SUM(watch_minutes) / 60, 0)                           AS watch_hours,
    SUM(net_subs)                                               AS net_subs,
    ROUND(SUM(revenue_eur), 2)                                  AS revenue_eur,
    ROUND(1000 * SAFE_DIVIDE(SUM(revenue_eur), SUM(views)), 2)  AS rpm_eur,
    ROUND(AVG(revenue_eur), 2)                                  AS revenue_per_video_mean,
    ROUND(APPROX_QUANTILES(revenue_eur, 2)[OFFSET(1)], 2)       AS revenue_per_video_median,
    ROUND(SUM(views) / COUNT(*), 0)                             AS views_per_video,
    ROUND(1000 * SAFE_DIVIDE(SUM(net_subs), SUM(views)), 2)     AS net_subs_per_1000_views,

    -- first 30 days after publishing (age-fair; only videos at least 30 days old)
    COUNTIF(has_30d)                                                            AS videos_30d,
    ROUND(AVG(IF(has_30d, revenue_30d, NULL)), 2)                               AS revenue_per_video_30d_mean,
    ROUND(APPROX_QUANTILES(IF(has_30d, revenue_30d, NULL), 2)[OFFSET(1)], 2)    AS revenue_per_video_30d_median,
    ROUND(1000 * SAFE_DIVIDE(SUM(IF(has_30d, revenue_30d, 0)),
                             SUM(IF(has_30d, views_30d, 0))), 2)                AS rpm_30d_eur,

    -- first 90 days after publishing (age-fair; only videos at least 90 days old)
    COUNTIF(has_90d)                                                            AS videos_90d,
    ROUND(AVG(IF(has_90d, revenue_90d, NULL)), 2)                               AS revenue_per_video_90d_mean,
    ROUND(APPROX_QUANTILES(IF(has_90d, revenue_90d, NULL), 2)[OFFSET(1)], 2)    AS revenue_per_video_90d_median,
    ROUND(1000 * SAFE_DIVIDE(SUM(IF(has_90d, revenue_90d, 0)),
                             SUM(IF(has_90d, views_90d, 0))), 2)                AS rpm_90d_eur,

    COUNT(*) < 10                                               AS is_small_sample,
    (SELECT last_day FROM cutoff)                               AS data_until
FROM per_video
GROUP BY game
