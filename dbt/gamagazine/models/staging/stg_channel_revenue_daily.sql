SELECT
    day,
    estimatedRevenue     AS revenue_eur,
    estimatedAdRevenue   AS ad_revenue_eur,
    grossRevenue         AS gross_revenue_eur,
    monetizedPlaybacks   AS monetized_playbacks,
    adImpressions        AS ad_impressions,
    cpm                  AS cpm_eur,
    playbackBasedCpm     AS playback_cpm_eur
FROM {{ source('raw_youtube', 'channel_revenue_daily') }}
