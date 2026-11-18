{{ config(materialized='table') }}

-- dim_date: the calendar. One row per day, from the channel start to the last data day,
-- including days with zero views (a "date spine"). Dashboards slice every fact by these labels.

WITH days AS (                  -- 1. generate one row per calendar day (Excel: Fill -> Series)
    SELECT day
    FROM UNNEST(GENERATE_DATE_ARRAY(
        DATE '2018-07-01',
        (SELECT MAX(day) FROM {{ ref('stg_channel_daily') }})
    )) AS day
)

SELECT                          -- 2. add the labels
    day,
    EXTRACT(YEAR FROM day)                              AS year,
    EXTRACT(QUARTER FROM day)                           AS quarter,
    EXTRACT(MONTH FROM day)                             AS month,
    FORMAT_DATE('%B', day)                              AS month_name,       -- "July"
    DATE_TRUNC(day, MONTH)                              AS month_start,      -- 2018-07-01
    EXTRACT(ISOWEEK FROM day)                           AS iso_week,
    DATE_TRUNC(day, ISOWEEK)                            AS week_start,       -- the Monday
    MOD(EXTRACT(DAYOFWEEK FROM day) + 5, 7) + 1         AS weekday_number,   -- Mon = 1 ... Sun = 7
    FORMAT_DATE('%A', day)                              AS weekday_name,     -- "Monday"
    MOD(EXTRACT(DAYOFWEEK FROM day) + 5, 7) + 1 >= 6    AS is_weekend        -- Sat or Sun
FROM days
