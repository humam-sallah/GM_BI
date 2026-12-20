# Gamagazine BI: YouTube Content Analytics Pipeline

[![Daily data refresh](https://github.com/humam-sallah/GM_BI/actions/workflows/daily-refresh.yml/badge.svg)](https://github.com/humam-sallah/GM_BI/actions/workflows/daily-refresh.yml)

An end-to-end BI project on real data from the YouTube channel **Gamagazine** (gaming guides since 2018: 880 videos, 7.8M views). Python loads eight years of YouTube data into BigQuery, dbt turns it into a tested star schema, and a public four-page dashboard answers three questions: which games' videos earned the most, where the views come from, and how fast a game's videos peak and fade.

**▶ Live dashboard (Looker Studio, 4 pages):** [open the dashboard](https://datastudio.google.com/reporting/0a7aeaaf-08d3-4f2e-b325-710a0830142f)

![Game page of the dashboard](docs/dashboard_games.png)

<details>
<summary><b>More dashboard pages</b> (traffic sources, search vs internal traffic, video lifecycle)</summary>

![Traffic sources by year](docs/dashboard_traffic.png)

![Search engines vs YouTube search, and internal traffic](docs/dashboard_traffic_vs.png)

![Video lifecycle: flash vs evergreen](docs/dashboard_lifecycle.png)

</details>

## What the data says (and the decision each finding supports)

| Finding | Decision it supports |
|---|---|
| **~88% of video views come from search:** 45% YouTube search, 43% external links (mostly Google). YouTube's recommendations bring 1.6%. | Optimise titles and descriptions for search-intent queries (Google and YouTube), not for the recommendation feed. |
| **US viewers are 33% of views but 62% of revenue** (channel-level RPM €2.78 for the US). | Prefer games and topics with a strong US audience; English-first titles. |
| **The first 30 days and the lifetime tell different stories:** a typical Destiny 2 video earned €2.56 in its first 30 days and about €7 over its life; Bless Unleashed €0.98 vs €18.10. | Judge a game on fast payback *and* staying power; don't chase short-lived hits. |
| **Since 2022, search engines send far fewer viewers than YouTube search:** Google and other external links fell from 45% to 26% of views, while YouTube search held up. Consistent with AI answers on search engines; the cause isn't proven. | Don't rely on Google for discovery; optimise for YouTube's own search. |
| **Videos of some games peak fast and fade, others keep getting views:** half of a game's first-year views arrived by day 19 (Spellbreak) but only by day 306 (It Takes Two). | Plan flash games around launch; evergreen games repay longer, series-style coverage. |
| **An old game can come back:** after Red Dead Redemption 2 joined PlayStation Plus (May 2024), its 2018–19 guides got a second life, mostly through playlists. | Watch subscription catalogues; refresh old guides and playlists when a game is added. |
| **8–15-minute videos earn the best RPM, 15–30 minutes the most € per video.** | Aim long-form guides at 8–30 minutes. |

Every number above comes from a query on the modelled tables, and the warehouse is reconciled to YouTube Studio (video count and lifetime views match).

## The same patterns in a business

| Dashboard page | Same pattern elsewhere |
|---|---|
| Games: value per video, first 30 days vs lifetime | Product or campaign portfolio: revenue per product vs efficiency (margin, ROAS); new launches compared with old ones over the same first 30 days |
| Traffic sources by year | Channel mix: share of sessions or revenue by channel over time, e.g. fewer clicks from Google since AI answers appeared |
| Search engines vs YouTube search; internal traffic | Dependence on one acquisition platform (e.g. Google) vs owned channels: returning customers, newsletter or CRM (≈ subscribers) and cross-selling to the next product (≈ playlists) |
| Lifecycle (flash vs evergreen) | Cohort and retention curves: cumulative revenue by days since first purchase; how fast a campaign or product launch fades |

## How it is built

- **Ingestion (Python):** YouTube Analytics + Data API → BigQuery; full history, then refreshed automatically every day by GitHub Actions (load → dbt build → tests, email alert on failure); read-only API scopes.
- **Modelling (dbt):** staging → intermediate → star schema (dimensions for date, video, game and traffic source; daily facts) → marts for games, traffic mix and lifecycle. 20 models, 100+ automated tests.
- **Quality:** reconciled to YouTube Studio; tests caught and fixed silent data gaps along the way; the video list keeps every video it has seen, so deleting or reorganising videos never rewrites past totals.
- **Dashboard (Looker Studio):** one question per page; ratios rebuilt from sums; default views that hide games with too few videos; curves measured per game (shape, not size).

![dbt lineage](docs/lineage.png)

**Status (Dec 2026):** ingestion, modelling, daily automation (GitHub Actions) and the Looker Studio dashboard are done; the data refreshes every morning (YouTube's numbers arrive about 3 days late). In progress: a Power BI version. Known limitations: [`docs/DATA_NOTES.md`](docs/DATA_NOTES.md).

## Architecture

```
 SOURCES                      INGESTION                 WAREHOUSE (BigQuery, EU)          BI
 ───────                      ─────────                 ────────────────────────          ──
 YouTube Analytics API v2 ─┐                            raw_youtube   (bronze)
 YouTube Data API v3 ──────┼─► Python (this repo) ───►     │  dbt: staging → core (star schema) → marts
 manual_data/*.csv ────────┘                               │                               ─►  Looker Studio (public live link)
 (playlist → game map,                                     └─ dbt tests                    ─►  Power BI (planned)
  game metadata)                GitHub Actions: daily run + email alert on failure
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
