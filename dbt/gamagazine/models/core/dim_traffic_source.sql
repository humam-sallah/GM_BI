{{ config(materialized='table') }}

SELECT
    traffic_source,
    source_group
FROM {{ ref('traffic_source_map') }}