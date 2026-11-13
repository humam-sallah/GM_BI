SELECT
    game,
    franchise,
    release_date,
    price_model,
    art_style,
    live_service,
    nostalgia_ip,
    platforms,
    notes
FROM {{ source('manual_data', 'game_metadata') }}
