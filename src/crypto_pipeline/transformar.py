from crypto_pipeline.load import schema

# Convierte raw_precios (crudo) en hechos: una fila por moneda y hora.
SQL_FACT = """
INSERT INTO {fact}
    (fecha_key, hora, moneda_key, fecha_hora,
     precio_usd, market_cap_usd, volumen_usd, n_mediciones)
SELECT
    CAST(TO_CHAR(h.hora_ts AT TIME ZONE 'UTC', 'YYYYMMDD') AS INTEGER),
    CAST(EXTRACT(hour FROM h.hora_ts AT TIME ZONE 'UTC') AS SMALLINT),
    m.moneda_key,
    h.hora_ts,
    h.precio_usd,
    h.market_cap_usd,
    h.volumen_usd,
    h.n_mediciones
FROM (
    SELECT
        coin_id,
        DATE_TRUNC('hour', fecha_hora) AS hora_ts,
        AVG(precio_usd)                AS precio_usd,
        AVG(market_cap_usd)            AS market_cap_usd,
        AVG(volumen_usd)               AS volumen_usd,
        COUNT(*)                       AS n_mediciones
    FROM {raw}
    WHERE fecha_hora >= %s AND fecha_hora < %s
    GROUP BY 1, 2
) h
LEFT JOIN {dim_moneda} m
       ON m.coin_id = h.coin_id
      AND CAST(h.hora_ts AT TIME ZONE 'UTC' AS DATE)
          BETWEEN m.valido_desde AND m.valido_hasta
"""


def cargar_fact_precios(conn, desde, hasta) -> int:
    """Reemplaza en fact_precios las horas de la ventana [desde, hasta).

    Es idempotente: borra la ventana y la vuelve a calcular desde raw,
    todo en una transacción. Si alguna hora no encuentra su moneda en
    dim_moneda, la carga falla y se deshace, en vez de perder datos.
    """
    fact = schema() + ".fact_precios"
    sql = SQL_FACT.format(
        fact=fact,
        raw=schema() + ".raw_precios",
        dim_moneda=schema() + ".dim_moneda",
    )
    with conn:
        with conn.cursor() as cur:
            cur.execute(
                "DELETE FROM " + fact + " WHERE fecha_hora >= %s AND fecha_hora < %s",
                (desde, hasta),
            )
            cur.execute(sql, (desde, hasta))
            return cur.rowcount
