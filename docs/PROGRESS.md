# Gamagazine BI: Progress Checklist

_Updated: 14 Nov 2026 (session 19 wrap-up: staging complete + first intermediate model; 11 models, 54 tests: 52 pass, 2 warnings from the 5 missing videos). Read this first at the start of every session._

## ▶ Next session starts with: Phase 3 (dbt), rest of staging

0. **Working rules:** metric specs, data checks and the SQL cheat sheet live in `docs/private/` (`METRICS.md`, `checks.sql`, `SQL_CHEATSHEET.md`). Run `checks.sql` after every data reload (all rows PASS). Publish day/hour = Berlin time. Nothing new goes into public folders without agreement. Every query/model in the build log gets a "Business use" block and recap Q&As are logged. Advanced work starts with thinking stages in plain words (one stage = one CTE/model), agreed before any code. **Phase 3:** explain every dbt step in plain words; log it as what → why → command → output → error/fix; the build log gets **everything** discussed (explanations, questions, check queries + results). Small steps, new words explained the first time.
1. **Recap (10 min):** why gluing extra columns into a key weakens `unique` · in a relationships test, what are the tested column, `to` and `field`? · what a parity check (EXCEPT DISTINCT both ways) proves.
2. **First mart:** `game performance` (one row per game: videos, views, revenue, RPM, € per video mean + median; long videos, game ≠ 'Unknown'; RPM cut at the last day both views and revenue have). Thinking stages first; builds on `int_video_game_label`, `stg_video_daily`, `stg_video_revenue_daily`.
3. **Freshness:** first source freshness check (views end 24 Oct, revenue 29 Oct).
4. Later (Phase 1): pipeline fix for the 5 missing videos + reload, then set the two warn tests back to error.
4b. Optional: "the pipeline in plain words" walkthrough (what each Python file does, no coding).
5. Metadata to do: a `free_from` date for Destiny 2 (free-to-play since 1 Oct 2019). CV: Option 1 vs Option 2 (still open).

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
- [ ] **Video list incomplete (found Session 19):** Studio 880 videos vs 875 loaded; 5 public videos missing from the API upload list (`n1Ce2Jf-LUI`, `duKASIy_KHU`, `qOORQQ0gWx8`, `1l2pmoRGB14`, `-gwC-U5VFfY`). Fix `youtube_data.py`: upload list + video IDs from own playlists, keep only our channel's videos (videos.list `snippet.channelId`); then reload and set the dbt warn tests back to error.
- [ ] Daily incremental run tested (`--mode daily`). Needed now: data ends 24 Oct (daily) / 29 Oct (revenue); re-login (token expired) and reload so all tables end on the same day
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
- [x] Engagement mix vs reach → moved to Phase 7 (feature table)
- [x] Shorts → long-form traffic (Q22): practically none
- [x] Title lab → moved to Phase 7 (feature table)
- [x] Release-to-publish timing (Q23): weeks 2–4 after release/patch best; Destiny (flash) best in week 1
- [x] Free vs paid (Q24): free/live = more € per video (volume), paid = higher RPM; effects can't be separated
- [x] Genshin by region/version → skipped (uneven coverage); region/version become Phase 7 features
- [x] Ad prices (CPM) by viewing weekday (Q25): flat, so the weekend-upload gap is not an ad-price effect
- [x] **Phase 2 closed** (top findings summarised in the private build log for the README)

## Phase 3 – dbt

- [x] Decisions: dbt Core v1 in `.venv` · service-account key · new dataset `analytics` (EU)
- [x] Install dbt-bigquery, create project, connect (dbt-core 1.12.6 + dbt-bigquery 1.12.2 pinned stable; project `dbt/gamagazine/`; `profiles.yml` outside the repo; `dbt debug` all checks passed)
- [x] Starter project cleaned (demo models removed; default materialization = view)
- [x] Cost guard `maximum_bytes_billed` (1 GB) in `profiles.yml` (`dbt debug` passed)
- [x] `sources.yml`: 2 sources (`raw_youtube`, `manual_data`), 10 tables
- [x] Staging: `stg_videos`, `stg_video_daily`, `stg_video_revenue_daily`, `stg_video_traffic_source_daily` (views in `analytics`)
- [x] Generic tests (unique, not_null, accepted_values, relationships): 20 passing
- [x] First custom test `tests/assert_traffic_views_match_daily.sql` (traffic views = daily views, tolerance 10/video-day): passing
- [x] Leftover beta plug-in `dbt-state` uninstalled (it asked for a dbt account login)
- [x] Staging: `stg_channel_daily`, `stg_channel_revenue_daily` (your first own test files; G1 views 2025 and G3 revenue 2025 match Studio on the models)
- [x] Staging: `stg_playlist_items` (WARN 174: other creators' videos in your private research playlists, mapped as `not_ours`), `stg_playlist_game_map` (title link to playlists tested), `stg_game_metadata` (free/paid confirmed)
- [x] Code Vein DLC: game label stays "Code Vein DLC"; `meta_game` = DLC 1/2/3 from the title (tested: every labelled video's meta_game exists in game_metadata)
- [x] Staging: `stg_video_version` (relationships on warn: pipeline gap, see Phase 1)
- [x] Intermediate: `int_video_game_label` (your view moved into dbt; parity check EXCEPT DISTINCT both ways = 0 rows; old view `analysis.video_game_label` can retire)
- [ ] Source freshness checks
- [ ] Move `checks.sql` golden questions into dbt tests
- [ ] Seeds (`playlist_game_map`, `game_metadata`, release dates)
- [ ] Marts: game performance, video lifecycle, funnel, geo revenue, seasonality
- [ ] Tests (incl. reconciliation) + docs/lineage
- [ ] Later: check dbt v2 once the project runs cleanly on v1 (no deprecation warnings)

## Phase 4 – BI

- [ ] Power BI connected to BigQuery marts
- [ ] Pages: overview, game 2×2, funnel, lifecycle, title lab, seasonality, format test
- [ ] Looker Studio public version (anonymised where needed)

## Phase 5 – Automation

- [ ] GitHub Actions: daily ingest → dbt build → alert on failure
- [ ] Pin `dbt-core==1.12.6` and `dbt-bigquery==1.12.2` in `requirements.txt` (decided: add when automation needs it)
- [ ] Separate service account for dbt (read `raw_youtube`/`manual_data`, write `analytics` only)
- [ ] Pre-publish cleanup (before the first push):
  - [ ] Merge the two identical "Set up dbt project…" commits into one
  - [ ] Replace dbt's starter text in `dbt/gamagazine/README.md`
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

- [ ] Feature table (one row per video): days after release, price model, live service, flash/evergreen, publish hour/weekday, cadence, length, vidIQ scores, early engagement, Genshin region/version → target first-year views/revenue
- [ ] BigQuery ML: regression, clustering, classification, forecast
- [ ] Local LLM: comment sentiment, search-intent clusters, thumbnail features

## Later

- [ ] Friend's channel ("Channel B"): written permission → separate dataset → rerun pipeline from the build log
