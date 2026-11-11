SELECT
    video_id,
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
    subscribersGained - subscribersLost     AS net_subs,
    CONCAT(video_id, '_', CAST(day AS STRING)) AS video_day_key
FROM {{ source('raw_youtube', 'video_daily') }}