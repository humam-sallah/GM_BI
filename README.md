# Gamagazine BI: YouTube Content Analytics Pipeline

An end-to-end BI project on real data from the YouTube channel **Gamagazine** (gaming guides since 2018: 880 videos, 7.8M views, ~88% of video views from search: 45% YouTube search, 43% external links, mostly Google).

The analysis behind this pipeline shapes the channel's content strategy: which games to cover, video length, publish timing and search-led titles. This project turns that manual, CSV-based analysis into an automated, tested and documented BI system.

**Status (18 Nov 2026):** ingestion done (full history + daily/monthly runs, data up to 12 Nov 2026); dbt modeling in progress (staging layer, game label, first mart; 12 models and 57 tests in one `dbt build`). Known limitations: [`docs/DATA_NOTES.md`](docs/DATA_NOTES.md).

## Architecture

```
 SOURCES                      INGESTION                 WAREHOUSE (BigQuery, EU)          BI
 ───────                      ─────────                 ────────────────────────          ──
 YouTube Analytics API v2 ─┐                            raw_youtube   (bronze)
 YouTube Data API v3 ──────┼─► Python (this repo) ───►     │  dbt: staging   (silver)  ─►  Power BI (semantic model, DAX)
 manual_data/*.csv ────────┘   GitHub Actions daily        │  dbt: marts     (gold)    ─►  Looker Studio (public live link)
 (playlist → game map,                                     └─ dbt tests + freshness  ─►  alerts on failure
  game metadata)                                         Later (Phase 7): BigQuery ML forecast
```

## Phases

| # | Phase | Output | Status |
|---|---|---|---|
| 0 | Setup | Google Cloud project, APIs, OAuth, Python/Git/VS Code | ✅ |
| 1 | Ingestion | Python loader: full history backfill + daily/monthly runs, idempotent loads, load log | ✅ |
| 2 | SQL exploration | reconciliation against YouTube Studio, then business questions (game value, timing, lifecycle, traffic) | ✅ |
| 3 | **Modeling (dbt)** | staging → intermediate → marts; star schema; tests; docs + lineage | ← **now** |
| 4 | BI | Looker Studio public dashboard + Power BI report on the marts | |
| 5 | Automation | GitHub Actions: ingest → `dbt build` → alert on failure | |
| 6 | Quality & documentation | freshness checks, reconciliation tests, data dictionary, KPI glossary, walkthrough video | |
| 7 | ML / AI | later: BigQuery ML forecast | |

## Raw tables (Phase 1)

| Table | Grain | Source |
|---|---|---|
| `videos` | 1 row per video (latest snapshot) | Data API (upload list + own playlists) |
| `playlist_items` | playlist × video (latest snapshot) | Data API |
| `channel_daily`, `channel_revenue_daily` | day | Analytics API |
| `video_daily` | video × day | views, watch time, avg view duration/%, subs gained/lost, likes, comments, shares |
| `video_revenue_daily` | video × day | estimated revenue, ad revenue, monetized playbacks, playback-based CPM |
| `video_impressions_daily` | video × day | thumbnail impressions & CTR (optional; skipped if the API refuses) |
| `video_traffic_source_daily` | video × day × traffic source | |
| `video_country` | video × country × period | |
| `video_demographics` | video × age group × gender × period | viewer percentages, not counts |
| `video_search_terms` | video × search term × period | top 25 YouTube search terms |
| `_load_log` | run × report | audit trail: rows, fallbacks, failures |

Design choices worth explaining in an interview:

- **Idempotent loads:** each run deletes the exact slice it is about to write (same days or period, same videos) and then appends. Re-running never duplicates data. The daily job re-pulls the last 30 days because YouTube revises recent numbers.
- **Explicit schemas:** column types are declared, not guessed by autodetect.
- **Monthly partitioning and clustering by `video_id`:** queries only scan what they need, which keeps cost at about €0.
- **Graceful degradation:** if YouTube rejects a metric combination, the query retries with a smaller fallback list. Optional reports are skipped and everything is recorded in `_load_log`.
- **Raw layer keeps YouTube's own column names;** renaming happens in dbt staging.

## KPIs the marts produce

- Revenue, RPM, views and subscribers per 1,000 views by game, video and month (RPM always rebuilt as sum ÷ sum)
- Revenue per video, mean and median, lifetime and over the first 30/90 days after publishing (age-fair)
- Lifecycle: share of first-year views in week 1 / month 1, half-life per game
- Publish timing: weekday, hour (Berlin) and days after a game's release
- Traffic mix per video and game (search vs suggested vs external vs browse)

## How to run

See `docs/SETUP_WINDOWS.md` for the full first-time setup. Short version:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env      # then edit GCP_PROJECT_ID
python -m gamagazine_bi.check_setup
python -m gamagazine_bi.ingest --mode backfill --limit-videos 3
python -m gamagazine_bi.ingest --mode backfill
```

## Privacy and AI use

Credentials stay local (`secrets/` and `.env` are git-ignored), and every scope is read-only. AI assistance was used for drafting code. The schema, metric definitions, validation and every business conclusion are my own. The Phase 7 AI step runs on a local model so that the same pipeline pattern could handle sensitive customer data without sending it to a cloud provider.
