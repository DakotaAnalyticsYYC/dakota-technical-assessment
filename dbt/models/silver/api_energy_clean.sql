{{ config(materialized='table') }}

WITH raw_data AS (
    SELECT
        raw_json->>'energy' AS energy,
        raw_json->>'msn' AS msn,
        raw_json->>'sector' AS sector,
        raw_json->>'energy_category' AS energy_category,
        ((raw_json->>'period') || '-01')::date AS period,
        (raw_json->>'user_id')::TEXT AS user_id,
        (raw_json->>'created_at')::timestamp AS created_at
    FROM {{ source('raw', 'raw_api_energy') }}
)
SELECT *
FROM raw_data
