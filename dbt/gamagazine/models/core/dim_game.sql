{{ config(materialized='table') }}

SELECT
 game AS meta_game,
    CASE
        WHEN game LIKE 'Code Vein DLC%' THEN 'Code Vein DLC'
        ELSE game
    END AS game_group,
franchise,
release_date,
price_model, 
art_style,
live_service,
nostalgia_ip,
platforms,
notes
FROM {{ ref('stg_game_metadata') }}

UNION ALL

SELECT                                  -- stage 2: the "Other games" bucket (unknown member)
    'Other games'            AS meta_game,
    'Other games'            AS game_group,
    CAST(NULL AS STRING)     AS franchise,
    CAST(NULL AS DATE)       AS release_date,
    CAST(NULL AS STRING)     AS price_model,
    CAST(NULL AS STRING)     AS art_style,
    CAST(NULL AS BOOL)       AS live_service,
    CAST(NULL AS BOOL)       AS nostalgia_ip,
    CAST(NULL AS STRING)     AS platforms,
    'Bucket for videos of games without a playlist' AS notes