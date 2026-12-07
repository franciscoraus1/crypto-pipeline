import os
from pathlib import Path

import pandas as pd


def filtrar_ventana(df: pd.DataFrame, desde, hasta) -> pd.DataFrame:
    """Deja solo las filas con desde <= fecha_hora < hasta.

    CoinGecko incluye el punto de la hora final. Ese punto pertenece a la
    ventana siguiente, así que acá se descarta.
    """
    desde = pd.Timestamp(desde)
    hasta = pd.Timestamp(hasta)
    mascara = (df["fecha_hora"] >= desde) & (df["fecha_hora"] < hasta)
    return df[mascara].reset_index(drop=True)


def schema() -> str:
    """Nombre del schema entre comillas (el nuestro empieza con un número)."""
    return '"' + os.environ["REDSHIFT_SCHEMA"] + '"'


def conectar():
    """Abre una conexión a Redshift con los datos del entorno (.env)."""
    import psycopg2

    return psycopg2.connect(
        host=os.environ["REDSHIFT_HOST"],
        port=os.environ["REDSHIFT_PORT"],
        dbname=os.environ["REDSHIFT_DB"],
        user=os.environ["REDSHIFT_USER"],
        password=os.environ["REDSHIFT_PASSWORD"],
        sslmode="require",
        connect_timeout=30,
    )


def aplicar_sql(conn, ruta) -> None:
    """Ejecuta un archivo .sql reemplazando {schema} por el schema real."""
    texto = Path(ruta).read_text().replace("{schema}", schema())
    with conn:
        with conn.cursor() as cur:
            cur.execute(texto)


def _numero(valor):
    """Convierte a float, o a None si el valor está vacío."""
    return None if pd.isna(valor) else float(valor)


def cargar_raw(df: pd.DataFrame, desde, hasta, conn) -> int:
    """Reemplaza en raw_precios las filas de la ventana por las de df.

    Es idempotente: correr dos veces la misma ventana deja el mismo
    resultado. Todo pasa en una transacción: o entra todo o no entra nada.
    """
    from psycopg2.extras import execute_values

    tabla = schema() + ".raw_precios"
    filas = [
        (
            r.coin_id,
            int(r.ts_ms),
            float(r.precio_usd),
            _numero(r.market_cap_usd),
            _numero(r.volumen_usd),
            r.fecha_hora.to_pydatetime(),
        )
        for r in df.itertuples(index=False)
    ]
    with conn:
        with conn.cursor() as cur:
            cur.execute(
                "DELETE FROM " + tabla + " WHERE fecha_hora >= %s AND fecha_hora < %s",
                (desde, hasta),
            )
            if filas:
                execute_values(
                    cur,
                    "INSERT INTO " + tabla
                    + " (coin_id, ts_ms, precio_usd, market_cap_usd, volumen_usd, fecha_hora)"
                    " VALUES %s",
                    filas,
                )
    return len(filas)
