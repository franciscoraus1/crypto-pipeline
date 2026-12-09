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
    def preparar_warehouse():
        """Crea las tablas que falten y llena dim_fecha y dim_hora."""
        from crypto_pipeline.bootstrap import crear_estructura
        from crypto_pipeline.load import conectar

        conn = conectar()
        try:
            fechas, horas = crear_estructura(conn)
            return {"filas_dim_fecha": fechas, "filas_dim_hora": horas}
        finally:
            conn.close()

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

    @task
    def cargar_a_raw(rutas, data_interval_start=None, data_interval_end=None):
        """Lee los Parquet de la ventana y los carga a raw_precios sin duplicar."""
        import pandas as pd

        from crypto_pipeline.load import cargar_raw, conectar, filtrar_ventana

        df = pd.concat([pd.read_parquet(r) for r in rutas], ignore_index=True)
        df = filtrar_ventana(df, data_interval_start, data_interval_end)

        conn = conectar()
        try:
            return cargar_raw(df, data_interval_start, data_interval_end, conn)
        finally:
            conn.close()

    @task
    def cargar_monedas_raw(data_interval_end=None):
        """Guarda en raw_monedas la foto diaria de nombre, simbolo y ranking.

        La API solo informa el estado actual, asi que la fecha de la foto
        es el dia en que corre el DAG (el fin de la ventana).
        """
        from crypto_pipeline.load import conectar
        from crypto_pipeline.monedas import cargar_monedas, extraer_monedas

        fecha = data_interval_end.date()
        df = extraer_monedas(COINS, fecha)

        conn = conectar()
        try:
            return cargar_monedas(df, fecha, conn)
        finally:
            conn.close()

    @task
    def transformar_modelo(data_interval_start=None, data_interval_end=None):
        """Actualiza dim_moneda (SCD2) y recalcula fact_precios de la ventana.

        Primero la dimension y despues los hechos: los hechos necesitan la
        version de la moneda que estaba vigente.
        """
        from crypto_pipeline.dim_moneda import actualizar_dim_moneda
        from crypto_pipeline.load import conectar
        from crypto_pipeline.transformar import cargar_fact_precios

        conn = conectar()
        try:
            cerradas, nuevas = actualizar_dim_moneda(conn, data_interval_end.date())
            filas = cargar_fact_precios(conn, data_interval_start, data_interval_end)
            return {
                "versiones_cerradas": cerradas,
                "versiones_nuevas": nuevas,
                "filas_fact": filas,
            }
        finally:
            conn.close()

    preparar = preparar_warehouse()
    precios = cargar_a_raw(extraer_a_staging())
    monedas = cargar_monedas_raw()
    preparar >> [precios, monedas]
    [precios, monedas] >> transformar_modelo()


crypto_prices()
