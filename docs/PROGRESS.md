# Gamagazine BI: Progress Checklist

_Updated: 8 Nov 2026 (session 13 wrap-up). Read this first at the start of every session._

## ▶ Next session starts with

0. **Working rules:** metric specs, data checks and the SQL cheat sheet live in `docs/private/` (`METRICS.md`, `checks.sql`, `SQL_CHEATSHEET.md`). Run `checks.sql` after every data reload (all rows PASS). Publish day/hour = Berlin time. Nothing new goes into public folders without agreement. Every query in the build log gets a "Business use" block. Advanced queries start with the thinking stages in plain words (one stage = one CTE), agreed before any SQL.
1. **Recap first (10 min):** COALESCE, CASE order, confounding (free vs live service), the weeks 2–4 rule and the Destiny exception; answers go into the build log.
2. **Optional quick check:** `playbackBasedCpm` per viewing weekday (your advertiser view: weekend ads cost more).
3. **Plan the end of Phase 2:** pick the last 1–2 SQL questions (engagement mix early vs later growth, title lab), then move to dbt + the public README / showcase queries.
4. Metadata to do: a `free_from` date for Destiny 2 (free-to-play since 1 Oct 2019). CV: Option 1 vs Option 2 (still open).

## Phase 0 – Setup

- [x] Google Cloud project, billing, €1 budget alert
- [x] APIs: YouTube Analytics, YouTube Data v3, BigQuery
- [x] OAuth consent screen (read-only scopes, test user)
- [x] OAuth Desktop client → `secrets/client_secret.json`
- [x] Python venv, Git, VS Code, GitHub account
- [x] `.env` configured
- [x] BigQuery service account → `secrets/bq_service_account.json`
- [ ] OAuth consent screen → **Publish app** (needed before automation)
- [x] Build log moved to private, git-ignored folder (`docs/private/`)

## Phase 1 – Ingestion

- [x] Test load (3 videos)
- [x] Full backfill: 9 raw tables, about 2.4M rows
- [x] Playlists table (with timeout, 404, loop and quota guards)
- [x] Manual mapping `manual_data.playlist_game_map` uploaded (with playlist_role)
- [x] Upload list de-duplicated + loop guard
- [x] Country reports split; channel-level country reports added
- [x] Revenue requested in EUR (`currency=EUR`) and all revenue reports reloaded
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
- [ ] Proper `is_short` flag from the Analytics dimension `creatorContentType` (duration ≤ 60 s is a guess; Shorts playlists undercount)
- [x] vidIQ: title + thumbnail scores for all 764 public videos (external_vidiq.video_scores)
- [x] vidIQ market: keywords (940), competitor videos (566), rising keywords (100) for 19 games
- [x] vidIQ term metrics: 452 top search terms, 93% below the measurement floor (long tail)
- [x] vidIQ topic research (keywords, questions, rising, outliers, comments)
- [x] Channel-level yearly demographics + country (`--mode yearly`)
- [x] View duration by age: NOT available via API (Studio-only), documented
- [x] Version/expansion dates per video (Genshin, Destiny 2) → `manual_data.video_version` (generic loader)
- [x] `game_metadata.csv`: release date, paid/free, live service, platforms (shutdown date still open)

## Phase 2 – SQL exploration

- [x] Q1 load check · Q2 reconciliation (94.6%)
- [x] Q3–Q4 top videos (+ titles via JOIN)
- [x] Q5 revenue per game + concentration
- [x] Q6 "Other" investigation (Destiny/reckoning fix)
- [x] Q7 RPM per game (lifetime) · Q8 RPM per year
- [x] Q9 RPM per game, same 12 months (+ HAVING)
- [x] Q10 Destiny monthly RPM · Q11 seasonality · Q12 seasonal index (detrended)
- [x] Playlist audit (own vs other-channel videos)
- [x] Final game label: view `analysis.video_game_label` (99.4% of views labelled)
- [x] Data-quality fixes: duplicates (5), country coverage (privacy restriction; channel-level reports added), revenue currency USD → EUR
- [x] Ground truth: Halo playlist geography from Studio matches the pipeline (€121.75)
- [x] Step A: region RPM (channel-level): USA 33% of views → 62% of revenue, RPM €2.78 (matches Studio)
- [x] Step B: game × region RPM: only Halo/Spellbreak pass ≥60% coverage; Genshin "why" inconclusive
- [x] Age mix by year (channel_demographics, yearly): 25+ share rose to ~68% in 2026 (strategy shift visible)
- [x] Attention span: % watched fell in every length bucket 2019→2026 (e.g. 3–8 min 43.8% → 22.0%); alternative explanation: chapters
- [x] Video duration sweet spot: 8–15 min best RPM, 15–30 min best € per video
- [x] Viewing weekday: weekends +15–20% views, RPM flat
- [x] Publish weekday (Q18): Fri best average (€18.85), Tue best median (€3.71), weekend uploads lowest RPM
- [x] Publish weekday × game/year (Q18b): weekend RPM lower within every game and year; 2026 "flip" = one Halo video (€115)
- [x] Upload cadence (Q18c): 2–3 uploads/week best € per video; burst-week RPM drop was mostly Genshin
- [x] Metric specs (six lines per metric) + golden questions and standard checks, all passing (private)
- [x] Reconciled Shorts and deleted videos against Studio's content-type export (survivorship bias documented)
- [x] Publish hour (Q20): evening uploader; 17:00 best typical video, 21:00 biggest hits
- [x] Half-life (Q19): window functions; median half-life per game
- [x] Lifecycle (Q9): flash (Destiny, Halo) vs evergreen (It Takes Two, Genshin, Bless); 365- and 60-day versions
- [x] 21:00 hits check (Q20b): Genshin puzzle guides, not an hour effect
- [x] Traffic-source mix (Q21a): search-driven channel (YouTube + Google), internal sources small
- [x] Catalog lift vs cannibalization (Q21), long-running games: no lift (Genshin), weak cannibalization hint (Destiny)
- [x] Q21 robustness (7-day rule) + launch games + Code Vein DLC cross-game lift: no-lift result robust; launch "lifts" = hype
- [x] Google vs YouTube search share per year (Q21c)
- [ ] Engagement mix vs reach
- [x] Shorts → long-form traffic (Q22): practically none
- [ ] Title lab
- [x] Release-to-publish timing (Q23): weeks 2–4 after release/patch best; Destiny (flash) best in week 1
- [x] Free vs paid (Q24): free/live = more € per video (volume), paid = higher RPM; effects can't be separated
- [ ] Genshin by region/version (optional)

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
- [ ] Pre-publish cleanup (before the first push):
  - [x] Old build-log copy removed from git history (`git filter-repo`)
  - [x] `manual_data/` git-ignored (only its README public) and removed from history
  - [x] Commit messages and public docs cleaned ("new chat", "AI makes games")
  - [ ] Decide which channel results to show recruiters (PROGRESS.md has real € figures and RPMs): keep, round, or move to a README summary
  - [ ] README "Privacy and AI use" line: keep or reword (kept for now)
  - [ ] Delete `C:\projects\gamagazine-bi-backup` once everything checks out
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
