Hand-kept data that YouTube cannot give us. The files themselves are private (git-ignored); this README documents their structure and size.

| File | Rows | Columns | What it is |
|---|---|---|---|
| `playlist_game_map.csv` | 35 | 6 | Maps every playlist to a game label (playlist_title, playlist_role, game, genshin_region, use_for_label, note) |
| `Geo_exports/` (17 files) | 1,839 | – | YouTube Studio playlist geography exports: views and revenue by country, one file per game |
| `external/vidiq_scores.csv` | 764 | 8 | Title and thumbnail scores for every public video |
| `external/market/keywords.csv` | 940 | 12 | Keyword research for 19 games |
| `external/market/competitor_videos.csv` | 566 | 22 | Competitor videos for the same games |
| `external/market/video_top_terms.csv` | 500 | 3 | Top search term per video |
| `external/market/term_metrics.csv` | 452 | 9 | Search volume and competition for those terms |
| `external/market/rising_keywords.csv` | 100 | 12 | Rising keywords |
| `game_metadata.csv` | 18 | 9 | One row per game (DLCs separate): release_date, price_model (paid/free), art_style, live_service, nostalgia_ip, platforms |
| `<game> versions release dates.csv` | 477 | 2+ | One row per video: release date of the game version/expansion it covers (Genshin Impact, Destiny 2) |
| `effort_log.csv` (planned, not created yet) | per video | 8 | Hours of research, recording, editing and packaging, plus a `format` value (guide, verdict, lore, short, ranking) |

The playlist map and game metadata feed the game label and game attributes in the dbt models. The planned effort log would make a "revenue per hour of work" KPI possible.
