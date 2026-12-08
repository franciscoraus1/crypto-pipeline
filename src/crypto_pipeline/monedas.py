import os

import pandas as pd
import requests
from dotenv import load_dotenv

from crypto_pipeline.load import schema

URL = "https://api.coingecko.com/api/v3/coins/markets"
COLUMNAS = ["coin_id", "simbolo", "nombre", "ranking", "fecha_snapshot"]


def armar_monedas(lista: list, fecha) -> pd.DataFrame:
    """Convierte la respuesta de /coins/markets en un DataFrame.

    Una fila por moneda, con la fecha de la foto. El símbolo va en
    mayúsculas (btc -> BTC).
    """
    filas = [
        {
            "coin_id": m["id"],
            "simbolo": m["symbol"].upper(),
            "nombre": m["name"],
            "ranking": m.get("market_cap_rank"),
            "fecha_snapshot": fecha,
        }
        for m in lista
    ]
    return pd.DataFrame(filas, columns=COLUMNAS)


def extraer_monedas(coin_ids: list, fecha) -> pd.DataFrame:
    """Pide a CoinGecko nombre, símbolo y ranking de las monedas dadas."""
    load_dotenv()

    respuesta = requests.get(
        URL,
        params={"vs_currency": "usd", "ids": ",".join(coin_ids)},
        headers={"x-cg-demo-api-key": os.environ["COINGECKO_API_KEY"]},
        timeout=30,
    )
    respuesta.raise_for_status()
    return armar_monedas(respuesta.json(), fecha)


def cargar_monedas(df: pd.DataFrame, fecha, conn) -> int:
    """Reemplaza en raw_monedas la foto de esa fecha por la de df.

    Es idempotente: correrlo dos veces el mismo día deja lo mismo.
    Todo pasa en una transacción.
    """
    from psycopg2.extras import execute_values

    tabla = schema() + ".raw_monedas"
    filas = [
        (
            r.coin_id,
            r.simbolo,
            r.nombre,
            None if pd.isna(r.ranking) else int(r.ranking),
            r.fecha_snapshot,
        )
        for r in df.itertuples(index=False)
    ]
    with conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM " + tabla + " WHERE fecha_snapshot = %s", (fecha,))
            if filas:
                execute_values(
                    cur,
                    "INSERT INTO " + tabla
                    + " (coin_id, simbolo, nombre, ranking, fecha_snapshot)"
                    " VALUES %s",
                    filas,
                )
    return len(filas)
