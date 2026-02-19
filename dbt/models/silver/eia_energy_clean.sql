{{ config(materialized='table') }}

WITH raw_data AS (
    SELECT
        ((raw_json->>'period') || '-01')::date AS period,
        raw_json->>'msn' AS msn,
        raw_json->>'seriesDescription' AS seriesDescription,
        raw_json->>'value' AS value,
        raw_json->>'unit' AS unit
    FROM {{ source('raw', 'raw_eia_energy') }}
)
SELECT *
FROM raw_data
