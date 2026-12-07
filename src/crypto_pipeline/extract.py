import os
from datetime import datetime

import pandas as pd
import requests
from dotenv import load_dotenv

URL = "https://api.coingecko.com/api/v3/coins/{coin_id}/market_chart/range"

# Listas extra que devuelve la API, y el nombre de columna que les damos.
METRICAS_EXTRA = {"market_caps": "market_cap_usd", "total_volumes": "volumen_usd"}


def armar_dataframe(datos: dict, coin_id: str) -> pd.DataFrame:
    """Convierte la respuesta de CoinGecko en un DataFrame limpio.

    Une precio, capitalización y volumen por el momento de la medición.
    Descarta precios nulos o no positivos y mediciones repetidas.
    """
    df = pd.DataFrame(datos["prices"], columns=["ts_ms", "precio_usd"])
    for clave, columna in METRICAS_EXTRA.items():
        if datos.get(clave):
            extra = pd.DataFrame(datos[clave], columns=["ts_ms", columna])
            extra = extra.drop_duplicates(subset="ts_ms")
            df = df.merge(extra, on="ts_ms", how="left")
        else:
            df[columna] = float("nan")
    df = df.dropna(subset=["precio_usd"])
    df = df[df["precio_usd"] > 0]
    df = df.drop_duplicates(subset="ts_ms")
    df["fecha_hora"] = pd.to_datetime(df["ts_ms"], unit="ms", utc=True)
    df["coin_id"] = coin_id
    return df.reset_index(drop=True)


def extraer_precios(coin_id: str, desde: datetime, hasta: datetime) -> pd.DataFrame:
    """Pide a CoinGecko precio, capitalización y volumen entre dos fechas.

    Devuelve un DataFrame con una fila por cada medición.
    """
    load_dotenv()  # lee el .env

    respuesta = requests.get(
        URL.format(coin_id=coin_id),
        params={
            "vs_currency": "usd",
            "from": int(desde.timestamp()),
            "to": int(hasta.timestamp()),
        },
        headers={"x-cg-demo-api-key": os.environ["COINGECKO_API_KEY"]},
        timeout=30,
    )
    respuesta.raise_for_status()  # si hay error, corta y avisa
    return armar_dataframe(respuesta.json(), coin_id)


if __name__ == "__main__":
    from datetime import timedelta, timezone

    hasta = datetime.now(timezone.utc)
    desde = hasta - timedelta(days=1)
    df = extraer_precios("bitcoin", desde, hasta)
    print(df.head())
    print(df.dtypes)
    print("filas:", len(df))
