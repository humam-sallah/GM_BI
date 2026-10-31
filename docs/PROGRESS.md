# Gamagazine BI: Progress Checklist

_Updated: 31 Oct 2026 (session 4). Read this first at the start of every session._

## ▶ Next session starts with

1. After you bulk-add the 26 videos to the main Genshin playlist on YouTube: `python -m gamagazine_bi.ingest --mode metadata`.
2. Re-run the "missing from main list" query → expect 0 rows.
3. Build the final **game label** per video: playlist → title rules → manual fix.
4. Continue the SQL roadmap (Part I of the build log): Q5 geo × game RPM → Q6 duration → Q8 timing → Q9 lifecycle → Q12/Q21 catalog lift → Q15 engagement → Q22 Shorts → title lab.

## Phase 0 – Setup

- [x] Google Cloud project, billing, €1 budget alert
- [x] APIs: YouTube Analytics, YouTube Data v3, BigQuery
- [x] OAuth consent screen (read-only scopes, test user)
- [x] OAuth Desktop client → `secrets/client_secret.json`
- [x] Python venv, Git, VS Code, GitHub account
- [x] `.env` configured
- [x] BigQuery service account → `secrets/bq_service_account.json`
- [ ] OAuth consent screen → **Publish app** (needed before automation)
- [ ] Move build log to a private, git-ignored folder (`docs/private/`)

## Phase 1 – Ingestion

- [x] Test load (3 videos)
- [x] Full backfill: 9 raw tables, about 2.4M rows
- [x] Playlists table (with timeout, 404, loop and quota guards)
- [x] Manual mapping `manual_data.playlist_game_map` uploaded
- [ ] Daily incremental run tested (`--mode daily`)
- [ ] Monthly window run tested (`--mode monthly`)

## Phase 1b – Extra data (planned)

- [ ] Audience retention curve per video
- [ ] Device type
- [ ] Subscribed vs not-subscribed views
- [ ] Sharing service
- [ ] Traffic-source detail (related videos, end screens, playlists, external)
- [ ] Playlist reports (playlist starts, views per start)
- [ ] Comments (for local-LLM sentiment)
- [ ] Impressions and CTR (YouTube Reporting API)
- [ ] Release-date file (title → date) matched to video IDs
- [ ] `game_metadata.csv`: release date, paid/free, live service, shutdown date

## Phase 2 – SQL exploration

- [x] Q1 load check · Q2 reconciliation (94.6%)
- [x] Q3–Q4 top videos (+ titles via JOIN)
- [x] Q5 revenue per game + concentration
- [x] Q6 "Other" investigation (Destiny/reckoning fix)
- [x] Q7 RPM per game (lifetime) · Q8 RPM per year
- [x] Q9 RPM per game, same 12 months (+ HAVING)
- [x] Q10 Destiny monthly RPM · Q11 seasonality · Q12 seasonal index (detrended)
- [x] Playlist audit (own vs other-channel videos)
- [ ] Final game label (playlist → title → manual)
- [ ] Geo × game RPM, revenue per 1,000 watch hours
- [ ] Video duration sweet spot
- [ ] Publish weekday/hour
- [ ] Lifecycle / half-life curves
- [ ] Catalog lift vs cannibalization
- [ ] Engagement mix vs reach
- [ ] Shorts → long-form traffic
- [ ] Title lab
- [ ] Free vs paid · release-to-publish delay · Genshin by region/version

## Phase 3 – dbt

- [ ] Install dbt-bigquery, create project, connect
- [ ] Sources + staging models
- [ ] Seeds (`playlist_game_map`, `game_metadata`, release dates)
- [ ] Marts: game performance, video lifecycle, funnel, geo revenue, seasonality
- [ ] Tests (incl. reconciliation) + docs/lineage

## Phase 4 – BI

- [ ] Power BI connected to BigQuery marts
- [ ] Pages: overview, game 2×2, funnel, lifecycle, title lab, seasonality, format test
- [ ] Looker Studio public version (anonymised where needed)

## Phase 5 – Automation

- [ ] GitHub Actions: daily ingest → dbt build → alert on failure
- [ ] Push repository to GitHub (public, without private docs)

## Phase 6 – Quality and documentation

- [ ] Data dictionary, KPI glossary, known limitations
- [ ] README story + architecture diagram + 3-minute walkthrough

## Phase 7 – ML / AI

- [ ] Feature table (one row per video)
- [ ] BigQuery ML: regression, clustering, classification, forecast
- [ ] Local LLM: comment sentiment, search-intent clusters, thumbnail features

## Later

- [ ] Friend's channel ("Channel B"): written permission → separate dataset → rerun pipeline from the build log
