SELECT
    video_id,
    day,
    estimatedRevenue     AS revenue_eur,
    estimatedAdRevenue   AS ad_revenue_eur,
    grossRevenue         AS gross_revenue_eur,
    monetizedPlaybacks   AS monetized_playbacks,
    adImpressions        AS ad_impressions,
    cpm                  AS cpm_eur,
    playbackBasedCpm     AS playback_cpm_eur,
    CONCAT(video_id, '_', CAST(day AS STRING)) AS video_day_key
FROM {{ source('raw_youtube', 'video_revenue_daily') }}