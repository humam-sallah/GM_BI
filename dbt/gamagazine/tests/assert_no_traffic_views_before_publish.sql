-- Guard for the day-0 rule (days since publish count from the UTC publish date).
-- Reads STAGING, because the facts drop every day before the public publish date (Dec 2026 rule:
-- views before going public are the owner's own checks while private/unlisted; YouTube resets the
-- publish date when a video goes public, e.g. an Uncharted video from Jan 2023 made public on 10 Dec 2026).
-- Warn = lists the excluded pre-publish rows; error above 10 video-days = likely a clock bug
-- (Berlin vs UTC, Session 26), which hits many videos at once.
{{ config(severity='error', warn_if='>0', error_if='>10') }}

SELECT s.video_id, s.day, DATE_DIFF(s.day, v.publish_date_utc, DAY) AS days_since_publish, s.views
FROM {{ ref('stg_video_traffic_source_daily') }} AS s
JOIN {{ ref('stg_videos') }} AS v USING (video_id)
WHERE s.day < v.publish_date_utc
