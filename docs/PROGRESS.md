# Gamagazine BI: Progress Checklist

_Updated: 24 Dec 2026 (Power BI Overview page started; 20 Dec: M6 live: daily GitHub Actions refresh; data refreshed to 16 Dec; video list remembers every video, deleted videos kept; public-performance rule; 8 Dec: Power BI: totals reconciled with Studio, DAX measures incl. YoY, YTD, rolling 12 months; 7 Dec: Power BI started: star schema imported from BigQuery, 6 relationships, date table; 6 Dec: Looker dashboard done, 4 pages; portfolio-update points marked; README rewritten as the project page; M5 page 1 live; M4 done: public repo GM_BI, OAuth app published; M3 essentials done: dim_date, dim_video, dim_game, dim_traffic_source, fct_video_daily, fct_video_traffic_daily built; game mart moved onto the star; days since publish counted from the UTC publish date, with a test; 5 missing videos fixed, daily + monthly modes tested, full dbt build 23 Nov: 107 passed, 1 permanent warning, checks.sql 9/9)._

## ▶ Milestones (decided 15 Nov 2026): ship a thin end-to-end slice. M1–M7 in order; don't start a milestone before the previous one is done. Order from 25 Nov: M3 essentials → M4 → M5 (Looker Studio) → M7 README; then M6, Power BI and M3b. (Milestones are separate from the phase numbers 0–7 below.)

**M1.** **Pipeline health:** ~~publish the OAuth app~~ moved to M4 (Branding page needs a public home page + privacy policy; decided 15 Nov) · ✅ 5 missing videos fixed (upload list + own playlists filtered by channelId; "Recovered 5" every run; 880 = Studio) · ✅ 5 videos backfilled (`--video-ids`) · ✅ `--mode daily` and `--mode monthly` tested · ✅ video_version test back to error; playlist_items stays warn (167 = other creators' videos, permanent by design) · ✅ checks.sql 9/9 PASS (G5 now 98.3%) · ✅ all 4 daily tables end on 12 Nov · ⏭ pipeline documentation review (`auth.py`, `bq.py`, `ingest.py`), then M2.
**M2.** **Consistency pass on public files:** ✅ one phase numbering (0 Setup · 1 Ingestion · 2 SQL exploration · 3 dbt · 4 BI · 5 Automation · 6 Quality & docs · 7 ML/AI) in README, PROGRESS, dbt README; milestones renamed M1–M7 · ✅ `PHASE_PLAN.md` merged into README (KPI list) and deleted · ✅ one number each, checked with a query on 18 Nov: **880 videos (770 public), 7.8M lifetime views (7,797,261), ~88% of video views from search (45.3% YouTube search + 42.8% external links, mostly Google)** · ✅ CTR 3.9% → 11.5% claim and the €1.13 → €2.48 / "doubled RPM" claims removed; the "2.2× the RPM of the back catalog" line stays out until it is reproduced with a query (definition + query in M7) · ✅ dbt starter README and `dbt_project.yml` starter comments replaced · ✅ `docs/DATA_NOTES.md` created from the known limitations · ✅ `manual_data/README.md`: effort log marked as planned · ⏭ your review of the changed public files, then commit.
**M3.** **Star schema in dbt:** ✅ design agreed (Kimball; `dim_game` keyed by meta_game + game_group; unlabelled bucket = 'Other games') · ✅ `dim_date` (3,057 days) · ✅ `dim_video` (880 videos, duration buckets) · ✅ `dim_game` (19 rows incl. 'Other games' unknown member; dim_video.meta_game → dim_game tested) · ✅ `release_anchor_date` + `release_anchor_source` in dim_video (version 477 / game 268 / none 135) · ✅ `fct_video_daily` (video × day; links to dim_video and dim_date tested) · ✅ negative days-since-publish check: 15 videos had views on the Berlin day before their publish date; `days_since_publish` now counts from the UTC publish date (`publish_date_utc`), guarded by the test `assert_no_views_before_publish` · ✅ `fct_video_traffic_daily` (1,362,140 rows = staging) + `dim_traffic_source` from the first seed `traffic_source_map.csv` (16 sources → 5 groups; reproduces 88.1% of video views from search and websites) · ✅ `mart_game_performance` rebuilt on `dim_video` + `fct_video_daily` (16 games) · ✅ revenue fix: `fct_video_daily` built from the union of video-day keys of both reports (+5,885 revenue-only days, €19.94); parity vs the old mart passes (remaining differences = the UTC shift and 1 cent rounding); test `assert_fct_revenue_matches_staging` · ✅ monetization rule: 30/90-day revenue columns only for videos published on or after 20 Feb 2019 (dbt variable `monetization_start_date`, column `published_after_monetization` in dim_video) · ✅ dbt docs + lineage screenshot (`docs/lineage.png`) · **M3 essentials done (26 Nov).** ⏭ next: M4.
**M3b (robustness extras, after M7; decided 25 Nov: ship first):** partitioning + clustering of the fact tables with a measured before/after (bytes processed, cost) · join the playlist map on playlist_id · title rules → seed · dbt_utils (`unique_combination_of_columns` instead of CONCAT keys) · source freshness · golden questions → dbt tests.
**M4.** **First push to GitHub: ✅ done 29 Nov 2026.** Public repo **`GM_BI`** (github.com/humam-sallah/GM_BI; no channel name or topic keywords in the repo name) · ✅ secret scan of the full history (file names + contents: clean) · ✅ commit messages reworded, duplicate merged, original commit dates kept · ✅ real EUR figures stay public · ✅ `PRIVACY.md` · ✅ YouTube login reduced to read-only scopes (BigQuery only via the service account) · ✅ OAuth app published (In production) · ✅ no weekly re-login any more (checked 19 Dec: last login 6 Dec, no browser prompt).
**M5.** **Dashboard:** ✅ **Looker Studio done (6 Dec 2026), 4 pages, public link** (https://datastudio.google.com/reporting/0a7aeaaf-08d3-4f2e-b325-710a0830142f): (1) game earnings: 2×2 + table, 30 days vs lifetime; (2) traffic sources by year (100% stacked, `mart_traffic_mix_yearly`); (3) search engines vs YouTube search + internal traffic (annotated); (4) video lifecycle, flash vs evergreen (`mart_video_lifecycle`, cumulative share of first-year views per game, day spine) · ✅ 🔄 portfolio update done (README findings + screenshots, CVs "4-page dashboard") · 🔄 **Power BI in progress** (7 Dec: 6 tables imported from BigQuery in Import mode (fct_video_daily 617k rows, fct_video_traffic_daily 1,362k = dbt), 6 relationships on the dbt-tested keys (1 → many, single direction; dim_game → dim_video), dim_date marked as date table, auto date/time off; 8 Dec: summarization settings, 2025 totals reconciled with Studio (98.3% of views, 98.4% of revenue = the deleted-video gap), DAX measures: totals, RPM, LY, YoY %, YTD, rolling 12 months; checks pages; 24 Dec: Overview page started (title, 5 KPI cards on a year slicer, rolling-12-month trend lines for views and revenue); next: YoY by year, game slicer, then the games page) · planned: 4 pages: executive overview with DAX time intelligence; game 2×2 + drill-through; traffic & lifecycle from the star schema; video detail page; no new dbt work) → 🔄 portfolio update after Power BI.
**M6.** **GitHub Actions: ✅ live (20 Dec 2026).** Workflow `daily-refresh.yml`: every day 05:17 UTC → ingest (`--mode daily`, last 30 days; `--mode monthly` on the 5th) → `dbt build` (models + tests) → GitHub email on failure; logins from encrypted repository secrets; dbt CI profile `dbt/gamagazine/ci/profiles.yml`; dbt pinned in requirements.txt; guard: a run that would mark more than 5 videos deleted writes nothing and fails. First run green (manual, 18 min). Planned before: daily ingest → dbt build → alert on failure; separate service account for dbt; status badge. **🔄 Portfolio update after M6** (README status + badge; CV: "automated daily with GitHub Actions").
**M7.** **README as the recruiter page:** ✅ light version (1 Dec 2026): short project page with live dashboard link + screenshot, 4 findings with the decision each supports, how it is built, lineage, status, collapsed setup guide · ⏭ later: walkthrough video; dashboard pages 2–3 in the README once live. **🔄 Portfolio update after the walkthrough video** (link in README and CV).

**Parked until M1–M7 are done (don't suggest):** Phase 1b extra reports, local LLM, BigQuery ML, more vidIQ, dbt v2. Friend's channel: cancelled (videos deleted). After shipping, pick ONE: revenue per effort hour, or a single forecast.

Open small items: Destiny 2 `free_from` date (snapshot idea, M3).

## Phase 0 – Setup

- [x] Google Cloud project, billing, €1 budget alert
- [x] APIs: YouTube Analytics, YouTube Data v3, BigQuery
- [x] OAuth consent screen (read-only scopes, test user)
- [x] OAuth Desktop client → `secrets/client_secret.json`
- [x] Python venv, Git, VS Code, GitHub account
- [x] `.env` configured
- [x] BigQuery service account → `secrets/bq_service_account.json`
- [x] OAuth consent screen → **Publish app** (29 Nov 2026; verify on or after 6 Dec)
- [x] Build log moved to private, git-ignored folder (`docs/private/`)

## Phase 1 – Ingestion

- [x] Test load (3 videos)
- [x] Full backfill: 9 raw tables, about 2.4M rows
- [x] Playlists table (with timeout, 404, loop and quota guards)
- [x] Manual mapping `manual_data.playlist_game_map` uploaded (with playlist_role)
- [x] Upload list de-duplicated + loop guard
- [x] Country reports split; channel-level country reports added
- [x] Revenue requested in EUR (`currency=EUR`) and all revenue reports reloaded
- [x] Video list fixed (Session 20): second source = own playlists filtered by channel; 5 videos recovered and backfilled; `--mode daily` and `--mode monthly` tested (data now to 12 Nov)
- [x] ~~**Video list incomplete (found Session 19):**~~ Studio 880 videos vs 875 loaded; 5 public videos missing from the API upload list (`n1Ce2Jf-LUI`, `duKASIy_KHU`, `qOORQQ0gWx8`, `1l2pmoRGB14`, `-gwC-U5VFfY`). Fix `youtube_data.py`: upload list + video IDs from own playlists, keep only our channel's videos (videos.list `snippet.channelId`); then reload and set the dbt warn tests back to error.
- [x] Daily incremental run tested (`--mode daily`, 15 Nov: 14 Oct → 12 Nov, all daily reports)
- [x] Monthly window run tested (`--mode monthly`, 15 Nov: October; video_demographics 0 rows = privacy threshold)
- [x] Data refreshed to 16 Dec 2026 (20 Dec: `--mode daily --days 45` to close a 34-day gap + `--mode monthly` for November); dbt build 139 PASS, 3 WARN, 0 ERROR; checks.sql 9/9 PASS
- [x] Video list never forgets (20 Dec): merging two playlists dropped 25 unlisted videos from both sources (caught by dbt tests); third source = every stored video re-checked with YouTube; videos YouTube no longer returns are kept with their last metadata as `privacy_status = deleted` (10 restored from a BigQuery time-travel copy); live list 870 = YouTube Studio (835 long + 30 Shorts + 5 live)
- [x] Public-performance rule (20 Dec): fact tables exclude days before a video's public publish date (owner's checks while private/unlisted; YouTube resets the publish date on going public); tests list the excluded rows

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
- [x] First seed: `traffic_source_map.csv` → `dim_traffic_source` (16 traffic sources → 5 groups)
- [ ] Seeds (`playlist_game_map`, `game_metadata`, release dates)
- [x] First mart `mart_game_performance` (table): lifetime totals + RPM + mean/median per video, 30/90-day age-fair columns, small-sample flag, cut at the last common day (to be rebuilt on the star schema in M3)
- [ ] Further marts: lifecycle/timing (for the dashboard pages in M5)
- [x] Docs + lineage (`dbt docs generate/serve`, `docs/lineage.png`); reconciliation test fact revenue = staging revenue
- [ ] More tests (golden questions → dbt tests, M3b)
- [ ] **Revenue per hour of effort (your idea, Session 20):** classify each video's format (guide vs walkthrough…) from its title; seed `effort_assumptions.csv` (format → hours = multiplier × video length, e.g. guide 3×, walkthrough 1×); real days/hours from an effort log for new games; mart column `revenue_per_effort_hour` (+ a sensitivity check of the multipliers)
- [ ] Later: check dbt v2 once the project runs cleanly on v1 (no deprecation warnings)

## Phase 4 – BI

- [x] Power BI connected to the BigQuery star schema (6 tables, Import; relationships + date table, 7 Dec 2026)
- [ ] Pages: overview, game 2×2, funnel, lifecycle, title lab, seasonality, format test
- [ ] Looker Studio public version (anonymised where needed)

## Phase 5 – Automation

- [x] GitHub Actions: daily ingest → dbt build → alert on failure (live 20 Dec 2026)
- [x] Pin `dbt-core==1.12.6` and `dbt-bigquery==1.12.2` in `requirements.txt` (20 Dec 2026)
- [ ] Separate service account for dbt (read `raw_youtube`/`manual_data`, write `analytics` only)
- [ ] Pre-publish cleanup (before the first push):
  - [x] Merge the two identical "Set up dbt project…" commits into one
  - [ ] Replace dbt's starter text in `dbt/gamagazine/README.md`
  - [x] Old build-log copy removed from git history (`git filter-repo`)
  - [x] `manual_data/` git-ignored (only its README public) and removed from history
  - [x] Commit messages and public docs cleaned ("new chat", "AI makes games")
  - [x] Decide which channel results to show recruiters: real figures kept (29 Nov) (PROGRESS.md has real € figures and RPMs): keep, round, or move to a README summary
  - [x] README privacy line reworded ("Privacy and ownership", 29 Nov)
  - [x] Delete `C:\projects\gamagazine-bi-backup` (29 Nov)
- [x] Push repository to GitHub (public, without private docs): github.com/humam-sallah/GM_BI, 29 Nov 2026

## Phase 6 – Quality and documentation

- [ ] Data dictionary, KPI glossary, known limitations
- [ ] README story + architecture diagram + 3-minute walkthrough

## Phase 7 – ML / AI

- [ ] Feature table (one row per video): days after release, price model, live service, flash/evergreen, publish hour/weekday, cadence, length, vidIQ scores, early engagement, Genshin region/version → target first-year views/revenue
- [ ] BigQuery ML: regression, clustering, classification, forecast
- [ ] Local LLM: comment sentiment, search-intent clusters, thumbnail features

## Later

- [ ] Friend's channel ("Channel B"): written permission → separate dataset → rerun pipeline from the build log
