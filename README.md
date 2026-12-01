# Gamagazine BI: YouTube Content Analytics Pipeline

An end-to-end BI project on real data from the YouTube channel **Gamagazine** (gaming guides since 2018: 880 videos, 7.8M views). Python loads eight years of YouTube data into BigQuery, dbt turns it into a tested star schema, and a public dashboard shows which games' videos earned the most, in their first 30 days and over their lifetime.

**▶ Live dashboard (Looker Studio):** [Which games' videos earned the most?](https://datastudio.google.com/reporting/0a7aeaaf-08d3-4f2e-b325-710a0830142f)

![Game page of the dashboard](docs/dashboard_games.png)

## What the data says (and the decision each finding supports)

| Finding | Decision it supports |
|---|---|
| **~88% of video views come from search:** 45% YouTube search, 43% external links (mostly Google). YouTube's recommendations bring 1.6%. | Optimise titles and descriptions for search-intent queries (Google and YouTube), not for the recommendation feed. |
| **US viewers are 33% of views but 62% of revenue** (channel-level RPM €2.78 for the US). | Prefer games and topics with a strong US audience; English-first titles. |
| **The first 30 days and the lifetime tell different stories:** a typical Destiny 2 video earned €2.56 in its first 30 days and about €7 over its life; Bless Unleashed €0.98 vs €18.10. | Judge a game on fast payback *and* staying power; don't chase short-lived hits. |
| **8–15-minute videos earn the best RPM, 15–30 minutes the most € per video.** | Aim long-form guides at 8–30 minutes. |

Every number above comes from a query on the modelled tables, and the warehouse is reconciled to YouTube Studio (video count and lifetime views match).

## How it is built

- **Ingestion (Python):** YouTube Analytics + Data API → BigQuery; full history plus daily and monthly runs; read-only API scopes.
- **Modelling (dbt):** staging → intermediate → star schema (dimensions for date, video, game and traffic source; daily facts) → a game mart. 18 models, 90+ automated tests.
- **Quality:** reconciled to YouTube Studio; tests caught and fixed silent data gaps along the way.
- **Dashboard (Looker Studio):** one page, one decision; ratios rebuilt from sums; a default view that hides games with too few videos.

![dbt lineage](docs/lineage.png)

**Status (Dec 2026):** ingestion, modelling and the first dashboard page are done (data up to 12 Nov 2026). In progress: dashboard pages for traffic mix and video lifecycle, daily automation with GitHub Actions, a Power BI version. Known limitations: [`docs/DATA_NOTES.md`](docs/DATA_NOTES.md).

## Architecture

```
 SOURCES                      INGESTION                 WAREHOUSE (BigQuery, EU)          BI
 ───────                      ─────────                 ────────────────────────          ──
 YouTube Analytics API v2 ─┐                            raw_youtube   (bronze)
 YouTube Data API v3 ──────┼─► Python (this repo) ───►     │  dbt: staging → core (star schema) → marts
 manual_data/*.csv ────────┘                               │                               ─►  Looker Studio (public live link)
 (playlist → game map,                                     └─ dbt tests                    ─►  Power BI (planned)
  game metadata)                Planned: GitHub Actions daily run + alert on failure
```

<details>
<summary><b>How to run</b> (for developers)</summary>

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

</details>

## Privacy and ownership

Credentials stay local (`secrets/` and `.env` are git-ignored), and every API scope is read-only. The data model, metric definitions, validation and every business conclusion are my own.
