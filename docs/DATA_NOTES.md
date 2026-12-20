# Data notes: known limitations

What the data can and cannot say, and the rules the models follow because of it. Status: 20 Dec 2026 (data up to 16 Dec 2026).

## Coverage

- **Deleted videos (survivorship bias).** Many videos, live streams and Shorts were deleted over the years. Channel totals (`channel_daily`) include them; per-video tables cover the videos the pipeline has seen since Oct 2026 (880): videos deleted after that stay in the tables with their last known metadata and `privacy_status = deleted`, so deleting a video never rewrites past totals. Video-level views cover about 95% of lifetime channel views (98.3% in 2025). Per-video averages describe kept videos only.
- **Video list = three sources.** YouTube's upload list silently leaves videos out (5 of 880 in Nov 2026, 82 of 870 in Dec 2026). The pipeline adds them from the channel's own playlists, filtered by channel ID ("Recovered N"), and re-checks every video it has stored before, so tidying playlists can't make a video disappear (Dec 2026: merging two playlists briefly dropped 25 unlisted videos; caught by dbt tests). The live count is compared with YouTube Studio (870 = 835 long + 30 Shorts + 5 live, Dec 2026).
- **Revenue starts at monetization** (20 Feb 2019). Videos published before that earned nothing in their first days; windowed metrics (first 30/90 days after publishing) for those videos are not comparable and will be excluded.
- **Privacy thresholds.** YouTube hides small slices: demographics exist only for videos above a threshold, per-video country data covers far less than channel-level country data, and a single month of per-video demographics can return 0 rows. Regional KPIs use the channel-level country reports.
- **Not available through this API:** thumbnail impressions and click-through rate per video; view duration by age group (YouTube Studio only).
- **Search terms** are capped at the top 25 per video.

## Definitions and rules

- **Shorts** are approximated as `duration_seconds <= 60` until YouTube's content-type dimension is loaded; long videos shorter than 60 s are rare.
- **Publish day/hour** use Berlin time (`Europe/Berlin`); `published_at` is stored in UTC.
- **Days since publish** are counted from the UTC publish date (`publish_date_utc`), because the daily numbers behave as if their day starts no earlier than the UTC date: none of the 802 videos with daily data has views before its UTC publish date, while 15 videos had views on the Berlin day before (published at Berlin hours 0–1). Google's documentation describes report days in Pacific time; this data does not follow that, and the difference is not explained. A dbt test (`assert_no_views_before_publish`) guards the rule.
- **Public performance only:** views and revenue before a video's public publish date are excluded from the fact tables. They are the owner's own checks while a video was private or unlisted; YouTube resets the publish date when a video goes public, and counts those views, so video-level totals can sit a few views below YouTube's. A dbt test lists the excluded rows.
- **Ratios are rebuilt, never averaged:** RPM = 1000 × SUM(revenue) / SUM(views); averages of daily ratios (CPM, % watched) are weighted by views.
- **Small samples:** games with fewer than 10 videos are flagged, not ranked on ratios.
- **Game label** comes from the playlist map (main playlist → sub-playlist → title rule → 'Other games'). The map is joined by playlist title, so renaming a playlist on YouTube breaks the link; a dbt relationships test catches it.
- **Game attributes are one value per game** (e.g. Destiny 2 was paid until 1 Oct 2019 and free afterwards); changes over time are not tracked yet.
- **Price model and live service overlap completely** in this data (all free games are live service), so their effects can't be separated.

## Loading behaviour

- **YouTube revises recent numbers** (spam views removed, revenue finalised), so the daily run reloads the last 30 days; data arrives about 3 days late.
- **Small differences between reports are expected:** traffic-source views match daily views within a few views out of 7.3M (YouTube corrections between loads); a dbt test allows 10 views per video-day.
- **Duplicates inside one playlist** are dropped at load; positions after a duplicate may shift by one.
