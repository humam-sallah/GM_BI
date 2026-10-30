# Phase plan (8 weeks at 20–25 h/week)

This replaces months 1–2 of the career plan (file 1). The project now covers that plan's biggest gap: a BI tool connected to a real warehouse, plus SQL modeling.

| Week | Phase | You will learn by doing | Done when |
|---|---|---|---|
| 1 | 0–1 Setup + ingestion | APIs, OAuth, Python environments, BigQuery basics, idempotent loads | Full history in `raw_youtube`; `_load_log` all green; first GitHub commit |
| 2 | 1 Explore raw data in SQL | Grain, joins, date logic, window functions, reconciliation | 10 exploration queries saved; known data quirks written in `docs/DATA_NOTES.md` |
| 3 | 2 dbt staging | dbt models, sources, `ref()`, tests, seeds (manual_data) | `stg_*` models with tests pass |
| 4 | 2 dbt marts | Star schema (facts + dimensions), business KPIs | `fct_*`, `dim_*` and KPI marts; lineage graph screenshot |
| 5 | 3 Power BI | Connect to BigQuery, semantic model, relationships, DAX, time intelligence | 4 pages: overview, game selection 2×2, title lab, format test |
| 6 | 3–4 Looker Studio + automation | GitHub Actions, secrets, scheduled runs, failure alerts | Pipeline runs every morning without your laptop |
| 7 | 5–6 Quality + docs | Freshness, reconciliation tests, data dictionary, KPI glossary | Data-health page; README complete; 3-min walkthrough recorded |
| 8 | 7 AI layer (needs the new PC) | BigQuery ML forecast; local LLM labelling search intents + weekly summary with human review | AI outputs land in BigQuery as tested tables |

## KPIs the marts will produce

- Revenue, RPM, CTR, views and subscribers per 1,000 views by video, game, format and month
- **Revenue per hour of work** (needs `manual_data/effort_log.csv`)
- **Subscribers per 1,000 views by format** (guide vs verdict vs lore): your live format test
- RPM vs share of viewers aged 25+, and by Western vs other geographies
- Lifecycle curves: views and revenue on days 0–7, 8–14, 15–30, 31–90 and 90+ after publishing
- Title lab: performance by hook word (hidden / missable / how to / location), slash vs single-part titles, title length
- Search-term coverage: does the title contain the top search term?
- Traffic mix per video (search vs suggested vs external vs browse)

## CV line (draft, finalise at the end)

"Built an end-to-end BI pipeline on 8 years of my YouTube channel's data (500+ videos): Python ingestion from the YouTube Analytics/Data APIs into BigQuery, dbt models with automated tests, Power BI and Looker Studio dashboards, daily GitHub Actions orchestration, and a privacy-first local-LLM labelling layer. The analysis drove a content strategy that doubled RPM on new uploads (€1.13 → €2.48) and tripled CTR (3.9% → 11.5%)."
