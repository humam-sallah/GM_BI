Hand-kept data that YouTube cannot give us. The files themselves are private (git-ignored); this README documents their structure.

- `playlist_game_map.csv`: playlist_title, playlist_role, game, genshin_region, use_for_label, note. Maps playlists to a game label.
- `game_metadata.csv`: one row per game. release_date, price_model (paid/free), art_style (anime/western/other), live_service, nostalgia_ip.
- `effort_log.csv`: one row per video. hours of research, recording, editing and packaging, plus a `format` value (e.g. guide_flagship, guide_stuck_point, short, verdict, lore, ranking).
- `Geo_exports/`: YouTube Studio playlist geography exports (views and revenue by country).
- `external/`: third-party keyword and score data.

These files make the "revenue per hour of work" and "subscribers per 1,000 views by format" KPIs possible.
