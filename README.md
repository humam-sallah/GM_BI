# Gamagazine BI: YouTube Content Analytics Pipeline

An end-to-end BI project on real data from my own YouTube channel, **Gamagazine** (gaming guides since 2018, 500+ videos, 7.5M+ views, ~99% of traffic from search).

The analysis behind this pipeline changed the channel's content strategy. Choosing games by audience age and geography and rewriting titles from search-term data lifted RPM on new uploads from **€1.13 to €2.48** and CTR from **3.9% to 11.5%**. This project turns that manual, CSV-based analysis into an automated, tested and documented BI system.

## Architecture

```
 SOURCES                      INGESTION                 WAREHOUSE (BigQuery, EU)          BI
 ───────                      ─────────                 ────────────────────────          ──
 YouTube Analytics API v2 ─┐                            raw_youtube   (bronze)
 YouTube Data API v3 ──────┼─► Python (this repo) ───►     │  dbt: staging   (silver)  ─►  Power BI (semantic model, DAX)
 manual_data/*.csv ────────┘   GitHub Actions daily        │  dbt: marts     (gold)    ─►  Looker Studio (public live link)
 (game metadata, effort log)                               └─ dbt tests + freshness  ─►  alerts on failure
                                                         Phase 7: BigQuery ML forecast + local-LLM labelling/summaries
```

## Phases

| # | Phase | Output | Status |
|---|---|---|---|
| 0 | Setup | Google Cloud project, APIs, OAuth, Python/Git/VS Code | ✅ |
| 1 | **Ingestion** | Python loader: full history backfill + daily/monthly incremental, idempotent loads, load log | ← **now** |
| 2 | Modeling (dbt) | staging → intermediate → marts; star schema; tests; docs | |
| 3 | BI | Power BI report on BigQuery + Looker Studio public dashboard | |
| 4 | Automation | GitHub Actions: ingest → `dbt build` → alert on failure | |
| 5 | Data quality & observability | freshness checks, reconciliation (video sums vs channel totals), data-health page | |
| 6 | Documentation | data dictionary, KPI glossary, decision log, 3-min video walkthrough | |
| 7 | AI layer | BigQuery ML views forecast/anomalies; local LLM to label titles & search intents and write a weekly summary (reviewed by a human) | |

## Raw tables (Phase 1)

| Table | Grain | Source |
|---|---|---|
| `videos` | 1 row per video (latest snapshot) | Data API |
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
