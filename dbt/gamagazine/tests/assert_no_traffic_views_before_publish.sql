SELECT video_id, day, days_since_publish
FROM {{ ref('fct_video_traffic_daily') }}
WHERE days_since_publish < 0