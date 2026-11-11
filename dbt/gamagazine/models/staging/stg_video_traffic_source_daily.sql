SELECT
    video_id,
    day,
    views,
    insightTrafficSourceType AS traffic_source,
    estimatedMinutesWatched  AS watch_minutes,
    CONCAT(video_id, '_', CAST(day AS STRING), '_', insightTrafficSourceType) AS video_day_source_key
FROM {{ source('raw_youtube', 'video_traffic_source_daily') }}