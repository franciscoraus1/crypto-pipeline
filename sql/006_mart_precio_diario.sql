CREATE OR REPLACE VIEW {schema}.mart_precio_diario AS
SELECT
    d.fecha,
    m.simbolo,
    m.nombre,
    ROUND(AVG(f.precio_usd), 2)  AS precio_promedio,
    MIN(f.precio_usd)            AS precio_minimo,
    MAX(f.precio_usd)            AS precio_maximo,
    AVG(f.market_cap_usd)        AS market_cap_promedio,
    AVG(f.volumen_usd)           AS volumen_promedio,
    COUNT(*)                     AS horas_medidas
FROM {schema}.fact_precios f
JOIN {schema}.dim_fecha  d ON d.fecha_key  = f.fecha_key
JOIN {schema}.dim_moneda m ON m.moneda_key = f.moneda_key
GROUP BY d.fecha, m.coin_id, m.simbolo, m.nombre;
