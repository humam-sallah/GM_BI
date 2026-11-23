SELECT
video_id,
title,
published_at,
duration_seconds,
privacy_status,
view_count_snapshot,
DATE(published_at, 'Europe/Berlin') AS publish_date_berlin,
EXTRACT(HOUR FROM DATETIME(published_at, 'Europe/Berlin')) AS publish_hour_berlin,
DATE(published_at, 'UTC') AS publish_date_utc,
duration_seconds <= 60 AS is_short
FROM {{ source('raw_youtube', 'videos') }}
