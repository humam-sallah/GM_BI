# dbt project: gamagazine

Transforms the raw YouTube data in BigQuery (`raw_youtube`, `manual_data`) into tested models in the `analytics` dataset.

## Layers

| Layer | Folder | Job | Materialization |
|---|---|---|---|
| Sources | `models/staging/sources.yml` | the raw tables, listed once | – |
| Staging | `models/staging/` | one clean copy per raw table: renamed columns, types, simple per-row labels; no joins | view |
| Intermediate | `models/intermediate/` | reusable business logic (e.g. which game a video belongs to) | view |
| Core (star schema) | `models/core/` | dimensions (descriptions to slice by) and facts (numbers at a fixed grain) | table |
| Marts | `models/marts/` | tables that answer a business question, read by dashboards | table |

## Models

- **Staging:** `stg_videos`, `stg_video_daily`, `stg_video_revenue_daily`, `stg_video_traffic_source_daily`, `stg_channel_daily`, `stg_channel_revenue_daily`, `stg_playlist_items`, `stg_playlist_game_map`, `stg_game_metadata`, `stg_video_version`
- **Intermediate:** `int_video_game_label` (game per video: main playlist → sub-playlist → title rule → 'Other games'; `meta_game` links to game facts)
- **Core (star schema):** `dim_date` (one row per calendar day), `dim_video` (one row per video: game, length group, publish date/hour/weekday, release anchor date), `dim_game` (one row per game, incl. an 'Other games' member), `fct_video_daily` (one row per video per day: views, watch time, subscribers, engagement, revenue)
- **Marts:** `mart_game_performance` (one row per game: totals, RPM, mean and median revenue per video, first-30/90-day age-fair columns, small-sample flag)

## Tests

Every model is tested on its grain (`unique` + `not_null` on the key), required columns, allowed values and links between models (`relationships`). A custom test (`tests/assert_traffic_views_match_daily.sql`) reconciles traffic-source views with daily views. One warning is permanent by design: playlist rows that point to other creators' videos.

## Run

```powershell
cd dbt\gamagazine
dbt build                           # build all models and run all tests
dbt build --select stg_videos+      # one model and everything downstream of it
```

The connection (`profiles.yml`) lives outside the repository and uses a service account.
