from pathlib import Path

import pendulum
from airflow.sdk import CronDataIntervalTimetable, dag, task

STAGING = Path("/opt/airflow/data/staging")
COINS = ["bitcoin", "ethereum"]


@dag(
    dag_id="crypto_prices",
    schedule=CronDataIntervalTimetable("0 3 * * *", timezone="UTC"),
    start_date=pendulum.datetime(2026, 11, 20, tz="UTC"),
    catchup=False,
    default_args={"retries": 2, "retry_delay": pendulum.duration(minutes=2)},
)
def crypto_prices():
    @task
    def extraer_a_staging(data_interval_start=None, data_interval_end=None):
        """Pide a CoinGecko los precios de la ventana del run y los guarda en Parquet."""
        from crypto_pipeline.extract import extraer_precios

        dia = data_interval_start.date()
        carpeta = STAGING / f"fecha={dia}"
        carpeta.mkdir(parents=True, exist_ok=True)

        rutas = []
        for coin_id in COINS:
            df = extraer_precios(coin_id, data_interval_start, data_interval_end)
            ruta = carpeta / f"{coin_id}.parquet"
            df.to_parquet(ruta, index=False)
            rutas.append(str(ruta))
        return rutas

    extraer_a_staging()


crypto_prices()
