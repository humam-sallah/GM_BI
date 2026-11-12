SELECT
    day,
    views,
    estimatedMinutesWatched                 AS watch_minutes,
    averageViewDuration                     AS avg_view_duration_sec,
    averageViewPercentage                   AS avg_view_pct,
    subscribersGained                       AS subs_gained,
    subscribersLost                         AS subs_lost,
    likes,
    comments,
    shares,
    subscribersGained - subscribersLost     AS net_subs
FROM {{ source('raw_youtube', 'channel_daily') }}
