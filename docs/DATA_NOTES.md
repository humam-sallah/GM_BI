# Data notes: known limitations

What the data can and cannot say, and the rules the models follow because of it. Status: 23 Nov 2026 (data up to 12 Nov 2026).

## Coverage

- **Deleted videos (survivorship bias).** Many videos, live streams and Shorts were deleted over the years. Channel totals (`channel_daily`) include them; per-video tables only cover the 880 videos that still exist. Video-level views cover about 95% of lifetime channel views (98.3% in 2025). Per-video averages describe kept videos only.
- **Video list = two sources.** YouTube's upload list silently leaves some videos out (5 of 880 in Nov 2026). The pipeline adds them from the channel's own playlists, filtered by channel ID, and prints "Recovered N" on every run. A video missing from the upload list *and* from every playlist would still be invisible, so the count is compared with YouTube Studio from time to time.
- **Revenue starts at monetization** (20 Feb 2019). Videos published before that earned nothing in their first days; windowed metrics (first 30/90 days after publishing) for those videos are not comparable and will be excluded.
- **Privacy thresholds.** YouTube hides small slices: demographics exist only for videos above a threshold, per-video country data covers far less than channel-level country data, and a single month of per-video demographics can return 0 rows. Regional KPIs use the channel-level country reports.
- **Not available through this API:** thumbnail impressions and click-through rate per video; view duration by age group (YouTube Studio only).
- **Search terms** are capped at the top 25 per video.

## Definitions and rules

- **Shorts** are approximated as `duration_seconds <= 60` until YouTube's content-type dimension is loaded; long videos shorter than 60 s are rare.
- **Publish day/hour** use Berlin time (`Europe/Berlin`); `published_at` is stored in UTC.
- **Days since publish** are counted from the UTC publish date (`publish_date_utc`), because the daily numbers behave as if their day starts no earlier than the UTC date: none of the 802 videos with daily data has views before its UTC publish date, while 15 videos had views on the Berlin day before (published at Berlin hours 0–1). Google's documentation describes report days in Pacific time; this data does not follow that, and the difference is not explained. A dbt test (`assert_no_views_before_publish`) guards the rule.
- **Ratios are rebuilt, never averaged:** RPM = 1000 × SUM(revenue) / SUM(views); averages of daily ratios (CPM, % watched) are weighted by views.
- **Small samples:** games with fewer than 10 videos are flagged, not ranked on ratios.
- **Game label** comes from the playlist map (main playlist → sub-playlist → title rule → 'Other games'). The map is joined by playlist title, so renaming a playlist on YouTube breaks the link; a dbt relationships test catches it.
- **Game attributes are one value per game** (e.g. Destiny 2 was paid until 1 Oct 2019 and free afterwards); changes over time are not tracked yet.
- **Price model and live service overlap completely** in this data (all free games are live service), so their effects can't be separated.

## Loading behaviour

- **YouTube revises recent numbers** (spam views removed, revenue finalised), so the daily run reloads the last 30 days; data arrives about 3 days late.
- **Small differences between reports are expected:** traffic-source views match daily views within a few views out of 7.3M (YouTube corrections between loads); a dbt test allows 10 views per video-day.
- **Duplicates inside one playlist** are dropped at load; positions after a duplicate may shift by one.
