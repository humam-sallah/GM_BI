{{ config(materialized='table') }}

-- Video lifecycle: one row per game per day since publish (day 0 to 364).
-- Answers "do a game's videos peak fast and fade (flash) or keep earning views (evergreen)?"
-- Dashboard page 3: cumulative share of first-year views by day, one line per game.
-- Only long, labelled videos that have lived through a full first year.

WITH cutoff AS (
    SELECT MAX(day) AS last_day FROM {{ ref('fct_video_daily') }}
),

videos AS (                     -- long, labelled videos with a complete first year
    SELECT video_id, game
    FROM {{ ref('dim_video') }}
    WHERE is_short = FALSE
      AND game != 'Other games'
      AND publish_date_utc <= DATE_SUB((SELECT last_day FROM cutoff), INTERVAL 365 DAY)
),

videos_per_game AS (
    SELECT game, COUNT(*) AS videos FROM videos GROUP BY game
),

daily_raw AS (                  -- views per game per day since publish, first year only
    SELECT
        v.game,
        f.days_since_publish AS day_number,
        SUM(f.views)         AS views
    FROM {{ ref('fct_video_daily') }} AS f
    JOIN videos AS v USING (video_id)
    WHERE f.days_since_publish BETWEEN 0 AND 364
    GROUP BY v.game, f.days_since_publish
),

day_spine AS (                  -- every game gets all 365 days, so days without views still exist
    SELECT g.game, day_number
    FROM videos_per_game AS g
    CROSS JOIN UNNEST(GENERATE_ARRAY(0, 364)) AS day_number
),

daily AS (                      -- 0 views on days without any (continuous lines on the dashboard)
    SELECT
        s.game,
        s.day_number,
        IFNULL(r.views, 0) AS views
    FROM day_spine AS s
    LEFT JOIN daily_raw AS r USING (game, day_number)
),

shares AS (                     -- running total and share of the game's first-year views
    SELECT
        game,
        day_number,
        views,
        SUM(views) OVER (PARTITION BY game ORDER BY day_number) AS cumulative_views,
        SUM(views) OVER (PARTITION BY game)                     AS first_year_views
    FROM daily
),

half_life AS (                  -- first day on which half of the first-year views were reached
    SELECT game, MIN(day_number) AS half_life_days
    FROM shares
    WHERE cumulative_views >= 0.5 * first_year_views
    GROUP BY game
)

SELECT
    s.game,
    s.day_number,
    CONCAT(s.game, '_', CAST(s.day_number AS STRING))        AS game_day_key,
    s.views,
    s.cumulative_views,
    s.first_year_views,
    SAFE_DIVIDE(s.cumulative_views, s.first_year_views)      AS cumulative_share,
    SAFE_DIVIDE(SUM(IF(s.day_number < 30, s.views, 0)) OVER (PARTITION BY s.game),
                s.first_year_views)                          AS share_first_30_days,
    h.half_life_days,
    g.videos
FROM shares AS s
JOIN half_life       AS h USING (game)
JOIN videos_per_game AS g USING (game)
