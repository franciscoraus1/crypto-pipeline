import pandas as pd

from crypto_pipeline.load import schema

MESES = [
    "enero", "febrero", "marzo", "abril", "mayo", "junio",
    "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre",
]
DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]


def generar_dim_fecha(desde, hasta) -> pd.DataFrame:
    """Arma una fila por día entre dos fechas (ambas incluidas)."""
    fechas = pd.date_range(desde, hasta, freq="D")
    return pd.DataFrame(
        {
            "fecha_key": fechas.strftime("%Y%m%d").astype(int),
            "fecha": fechas.date,
            "anio": fechas.year,
            "trimestre": fechas.quarter,
            "mes": fechas.month,
            "nombre_mes": [MESES[m - 1] for m in fechas.month],
            "dia": fechas.day,
            "dia_semana": fechas.weekday + 1,  # 1 = lunes ... 7 = domingo
            "nombre_dia": [DIAS[d] for d in fechas.weekday],
            "es_fin_de_semana": fechas.weekday >= 5,
        }
    )


def _franja(hora: int) -> str:
    if hora < 6:
        return "madrugada"
    if hora < 12:
        return "mañana"
    if hora < 20:
        return "tarde"
    return "noche"


def generar_dim_hora() -> pd.DataFrame:
    """Arma las 24 horas del día con su franja. Las horas son UTC."""
    horas = list(range(24))
    return pd.DataFrame({"hora": horas, "franja": [_franja(h) for h in horas]})


def _reemplazar(cur, tabla: str, columnas: list, filas: list) -> None:
    """Vacía la tabla y la vuelve a llenar con las filas dadas."""
    from psycopg2.extras import execute_values

    cur.execute("DELETE FROM " + tabla)
    execute_values(
        cur,
        "INSERT INTO " + tabla + " (" + ", ".join(columnas) + ") VALUES %s",
        filas,
    )


def cargar_dimensiones(conn, desde, hasta) -> tuple:
    """Reconstruye dim_fecha y dim_hora. Es idempotente.

    Son tablas chicas y fijas, así que se borran y se vuelven a llenar
    enteras, en una sola transacción.
    """
    fechas = generar_dim_fecha(desde, hasta)
    horas = generar_dim_hora()

    filas_fecha = [
        (
            int(r.fecha_key), r.fecha, int(r.anio), int(r.trimestre), int(r.mes),
            r.nombre_mes, int(r.dia), int(r.dia_semana), r.nombre_dia,
            bool(r.es_fin_de_semana),
        )
        for r in fechas.itertuples(index=False)
    ]
    filas_hora = [(int(r.hora), r.franja) for r in horas.itertuples(index=False)]

    with conn:
        with conn.cursor() as cur:
            _reemplazar(
                cur,
                schema() + ".dim_fecha",
                [
                    "fecha_key", "fecha", "anio", "trimestre", "mes", "nombre_mes",
                    "dia", "dia_semana", "nombre_dia", "es_fin_de_semana",
                ],
                filas_fecha,
            )
            _reemplazar(cur, schema() + ".dim_hora", ["hora", "franja"], filas_hora)
    return len(filas_fecha), len(filas_hora)
