-- Rule: total revenue in fct_video_daily must equal stg_video_revenue_daily
-- (tolerance 0.01 EUR for rounding). Session 28: the fact once dropped
-- 5,885 revenue-only days (EUR 19.94); fixed with the union of keys.
-- Since Dec 2026 the fact keeps only days on/after the public publish date, so the
-- staging side is cut the same way.
-- A test returns the BAD rows. 0 rows = PASS.

WITH fct AS (
    SELECT SUM(revenue_eur) AS revenue_fct
    FROM {{ ref('fct_video_daily') }}
),
stg AS (
    SELECT SUM(r.revenue_eur) AS revenue_stg
    FROM {{ ref('stg_video_revenue_daily') }} AS r
    JOIN {{ ref('stg_videos') }} AS v USING (video_id)
    WHERE r.day >= v.publish_date_utc
)

SELECT
    revenue_fct,
    revenue_stg,
    revenue_fct - revenue_stg AS difference
FROM fct
CROSS JOIN stg
WHERE ABS(revenue_fct - revenue_stg) > 0.01