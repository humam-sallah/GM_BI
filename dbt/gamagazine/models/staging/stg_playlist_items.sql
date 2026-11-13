SELECT
    playlist_id,
    playlist_title,
    playlist_privacy,
    playlist_item_count,
    video_id,
    position,
    added_at,
    CONCAT(playlist_id, '_', video_id) AS playlist_video_key
FROM {{ source('raw_youtube', 'playlist_items') }}

