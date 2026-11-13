SELECT
playlist_title,
playlist_role,
game,
genshin_region,
use_for_label,
note
FROM {{ source('manual_data', 'playlist_game_map') }}