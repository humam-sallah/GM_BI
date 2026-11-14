SELECT
    video_id,
    version_release_date,
    source_file
FROM {{ source('manual_data', 'video_version') }}
