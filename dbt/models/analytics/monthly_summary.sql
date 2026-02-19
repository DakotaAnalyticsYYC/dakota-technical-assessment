{{ config(materialized='table', schema='analytics') }}

WITH eia_clean AS (
    SELECT
       
        EXTRACT(MONTH FROM period) AS month,
        m.fastapi_msn as msn,
        min(m.eia_msn) as eia_msn,
        AVG(CASE WHEN e.value ~ '^[0-9\.]+$' THEN e.value::FLOAT ELSE NULL END) AS avg_eia_values
    FROM {{ ref('eia_energy_clean') }} e
    LEFT JOIN {{ ref('msn_mapping') }} m
    ON e.msn = m.eia_msn GROUP BY     EXTRACT(MONTH FROM period) , m.fastapi_msn, m.eia_msn
),

api_clean AS (
    SELECT
        msn,
        sector,
        energy_category,
         EXTRACT(MONTH FROM period) AS month
    FROM {{ ref('api_energy_clean') }}
)

select  a.sector,
    min(e.eia_msn) as eia_msn,
    a.energy_category,
    e.month,
    AVG(e.avg_eia_values) AS avg_eia_energy
FROM eia_clean e
INNER JOIN api_clean a
 
   ON e.msn = a.msn
   and e.month = a.month
GROUP BY a.sector, a.energy_category, e.month

