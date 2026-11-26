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
        video_id,
        game,
        publish_date_utc,
        published_after_monetization
    FROM {{ ref('dim_video') }}
    WHERE is_short = FALSE
      AND game != 'Other games'
),
sums_per_video AS (     -- 3. per video, from the fact: lifetime + first 30 / 90 days
    SELECT
        f.video_id,
        SUM(f.views)         AS views,
        SUM(f.watch_minutes)           AS watch_minutes,
        SUM(f.net_subs)           AS net_subs,
        SUM(f.revenue_eur)   AS revenue_eur,
        SUM(IF(f.days_since_publish BETWEEN 0 AND 29, f.views, 0))       AS views_30d,
        SUM(IF(f.days_since_publish BETWEEN 0 AND 89, f.views, 0))      AS views_90d,
        SUM(IF(f.days_since_publish BETWEEN 0 AND 29, f.revenue_eur, 0))         AS revenue_30d,
        SUM(IF(f.days_since_publish BETWEEN 0 AND 89, f.revenue_eur, 0))         AS revenue_90d
    FROM {{ ref('fct_video_daily') }} AS f
    JOIN videos AS x USING (video_id)
    WHERE f.day <= (SELECT last_day FROM cutoff)
    GROUP BY f.video_id
),
per_video AS (                  -- 4. one row per video; no views/revenue = 0, not excluded
    SELECT
        x.video_id,
        x.game,
        x.publish_date_utc,
        IFNULL(s.views, 0)          AS views,
        IFNULL(s.watch_minutes, 0)  AS watch_minutes,
        IFNULL(s.net_subs, 0)       AS net_subs,
        IFNULL(s.revenue_eur, 0)    AS revenue_eur,
        IFNULL(s.views_30d, 0)      AS views_30d,
        IFNULL(s.views_90d, 0)      AS views_90d,
        IFNULL(s.revenue_30d, 0)    AS revenue_30d,
        IFNULL(s.revenue_90d, 0)    AS revenue_90d,
        -- a window only counts if the video is old enough to have lived through all of it and published after monetization started (var monetization_start_date).
        x.publish_date_utc <= DATE_SUB((SELECT last_day FROM cutoff), INTERVAL 29 DAY) AND x.published_after_monetization AS has_30d,
        x.publish_date_utc <= DATE_SUB((SELECT last_day FROM cutoff), INTERVAL 89 DAY) AND x.published_after_monetization AS has_90d
    FROM videos AS x
    LEFT JOIN sums_per_video   AS s USING (video_id)
)

SELECT                          -- 5. one row per game
    game,
    COUNT(*)                                                    AS videos,
    MIN(publish_date_utc)                                    AS first_video_date,
    MAX(publish_date_utc)                                    AS last_video_date,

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
