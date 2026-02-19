{{ config(materialized='table', schema='analytics') }}


WITH base AS (
    SELECT
        period::date,
        msn,
        CASE 
            WHEN value ~ '^[0-9.]+$' THEN value::numeric
            ELSE NULL
        END AS value
    FROM {{ ref('eia_energy_clean') }} 
),

-- Month-over-Month calculation
mom_calc AS (
    SELECT
        *,
        LAG(value) OVER (PARTITION BY msn ORDER BY period) AS prev_month_value
    FROM base
),

-- Year-over-Year calculation
yoy_calc AS (
    SELECT
        *,
        LAG(value, 12) OVER (PARTITION BY msn ORDER BY period) AS prev_year_value
    FROM mom_calc
)

SELECT
    period,
    msn,
    value,
    prev_month_value,
    prev_year_value,

CASE 
    WHEN prev_month_value IS NULL THEN NULL
    WHEN prev_month_value = 0 THEN NULL  
    ELSE ROUND((value - prev_month_value)/prev_month_value * 100, 2)
END AS mom_pct_change,

-- Year-over-Year %
CASE 
    WHEN prev_year_value IS NULL THEN NULL
    WHEN prev_year_value = 0 THEN NULL  
    ELSE ROUND((value - prev_year_value)/prev_year_value * 100, 2)
END AS yoy_pct_change

FROM yoy_calc
ORDER BY msn, period