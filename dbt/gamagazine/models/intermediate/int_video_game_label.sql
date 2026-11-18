WITH playlist_label AS (
  SELECT p.video_id,
         ANY_VALUE(m.game) AS game,
         COUNT(DISTINCT m.game) AS game_count
  FROM {{ ref('stg_playlist_items') }} AS p
  JOIN {{ ref('stg_playlist_game_map') }} AS m
    ON p.playlist_title = m.playlist_title
  WHERE m.use_for_label = TRUE
  GROUP BY p.video_id
),
backup_label AS (
  SELECT p.video_id, ANY_VALUE(m.game) AS game
  FROM {{ ref('stg_playlist_items') }} AS p
  JOIN {{ ref('stg_playlist_game_map') }} AS m
    ON p.playlist_title = m.playlist_title
  WHERE m.playlist_role IN ('genshin_region', 'format_shorts') AND m.game IS NOT NULL
  GROUP BY p.video_id
),
region AS (
  SELECT p.video_id, ANY_VALUE(m.genshin_region) AS genshin_region
  FROM {{ ref('stg_playlist_items') }} AS p
  JOIN {{ ref('stg_playlist_game_map') }} AS m
    ON p.playlist_title = m.playlist_title
  WHERE m.playlist_role = 'genshin_region' AND m.genshin_region != 'farming'
  GROUP BY p.video_id
),
title_label AS (
  SELECT video_id,
    CASE
      WHEN LOWER(title) LIKE '%genshin%' THEN 'Genshin Impact'
      WHEN LOWER(title) LIKE '%destiny%' OR LOWER(title) LIKE '%reckoning%' THEN 'Destiny 2'
      WHEN LOWER(title) LIKE '%bless%' THEN 'Bless Unleashed'
      WHEN LOWER(title) LIKE '%code vein%' THEN 'Code Vein'
      WHEN LOWER(title) LIKE '%spellbreak%' THEN 'Spellbreak'
      WHEN LOWER(title) LIKE '%it takes two%' THEN 'It Takes Two'
      WHEN LOWER(title) LIKE '%rdr2%' OR LOWER(title) LIKE '%red dead%' THEN 'RDR2'
      WHEN LOWER(title) LIKE '%halo%' THEN 'Halo'
      WHEN LOWER(title) LIKE '%mortal shell%' THEN 'Mortal Shell 2'
      WHEN LOWER(title) LIKE '%operation tango%' THEN 'Operation Tango'
      WHEN LOWER(title) LIKE '%first descendant%' THEN 'The First Descendant'
      WHEN LOWER(title) LIKE '%gears of war%' THEN 'Gears of War E-Day'
      WHEN LOWER(title) LIKE '%plague tale%' THEN 'A Plague Tale: Resonance'
    END AS game
  FROM {{ ref('stg_videos') }}
),
labelled AS (
    SELECT
  v.video_id,
  v.title,
  COALESCE(IF(pl.game_count = 1, pl.game, NULL), bl.game, tl.game, 'Other games') AS game,
  CASE
    WHEN pl.game_count = 1 THEN 'playlist'
    WHEN pl.game_count > 1 THEN 'playlist_conflict'
    WHEN bl.game IS NOT NULL THEN 'sub_playlist'
    WHEN tl.game IS NOT NULL THEN 'title_rule'
    ELSE 'unknown'
  END AS label_source,
  r.genshin_region
FROM {{ ref('stg_videos') }} AS v
LEFT JOIN playlist_label AS pl ON v.video_id = pl.video_id
LEFT JOIN backup_label   AS bl ON v.video_id = bl.video_id
LEFT JOIN region         AS r  ON v.video_id = r.video_id
LEFT JOIN title_label    AS tl ON v.video_id = tl.video_id
)
SELECT
    *,
    CASE
        WHEN game = 'Code Vein DLC' AND LOWER(title) LIKE '%hellfire knight%' THEN 'Code Vein DLC 1'
        WHEN game = 'Code Vein DLC' AND LOWER(title) LIKE '%frozen empress%' THEN 'Code Vein DLC 2'
        WHEN game = 'Code Vein DLC' AND LOWER(title) LIKE '%lord of thunder%' THEN 'Code Vein DLC 3'        ELSE game
    END AS meta_game
FROM labelled
