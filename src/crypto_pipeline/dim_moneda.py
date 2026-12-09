from datetime import date, timedelta

import pandas as pd

from crypto_pipeline.load import schema

INICIO = date(1900, 1, 1)  # "desde siempre": primera versión de una moneda
FIN = date(9999, 12, 31)  # "sin fin": versión vigente
COLUMNAS_NUEVAS = [
    "coin_id", "simbolo", "nombre", "grupo_ranking",
    "valido_desde", "valido_hasta", "es_actual",
]


def grupo_ranking(ranking) -> str:
    """Convierte el puesto del ranking en un grupo."""
    if pd.isna(ranking):
        return "Sin ranking"
    if ranking <= 3:
        return "Top 3"
    if ranking <= 10:
        return "Top 10"
    if ranking <= 50:
        return "Top 50"
    if ranking <= 100:
        return "Top 100"
    return "Fuera del top 100"


def calcular_scd2(vigentes: pd.DataFrame, snapshot: pd.DataFrame, fecha):
    """Decide qué versiones cerrar y cuáles abrir, sin tocar la base.

    vigentes: versiones actuales (coin_id, grupo_ranking).
    snapshot: foto del día (coin_id, simbolo, nombre, ranking).
    Devuelve (monedas a cerrar, DataFrame con las versiones nuevas).
    """
    actual = dict(zip(vigentes["coin_id"], vigentes["grupo_ranking"]))

    a_cerrar = []
    filas = []
    for r in snapshot.itertuples(index=False):
        grupo = grupo_ranking(r.ranking)
        previo = actual.get(r.coin_id)
        if previo == grupo:
            continue  # mismo grupo: no hay versión nueva
        if previo is not None:
            a_cerrar.append(r.coin_id)
        filas.append(
            {
                "coin_id": r.coin_id,
                "simbolo": r.simbolo,
                "nombre": r.nombre,
                "grupo_ranking": grupo,
                "valido_desde": fecha if previo is not None else INICIO,
                "valido_hasta": FIN,
                "es_actual": True,
            }
        )
    return a_cerrar, pd.DataFrame(filas, columns=COLUMNAS_NUEVAS)


def actualizar_dim_moneda(conn, fecha) -> tuple:
    """Aplica en dim_moneda la foto de raw_monedas de esa fecha.

    Es idempotente: si el grupo no cambió, no hace nada. Correrlo dos
    veces el mismo día deja la tabla igual. Todo pasa en una transacción.
    """
    from psycopg2.extras import execute_values

    dim = schema() + ".dim_moneda"
    raw = schema() + ".raw_monedas"

    with conn:
        with conn.cursor() as cur:
            cur.execute("SELECT coin_id, grupo_ranking FROM " + dim + " WHERE es_actual")
            vigentes = pd.DataFrame(cur.fetchall(), columns=["coin_id", "grupo_ranking"])

            cur.execute(
                "SELECT coin_id, simbolo, nombre, ranking FROM " + raw
                + " WHERE fecha_snapshot = %s",
                (fecha,),
            )
            snapshot = pd.DataFrame(
                cur.fetchall(), columns=["coin_id", "simbolo", "nombre", "ranking"]
            )

            a_cerrar, nuevas = calcular_scd2(vigentes, snapshot, fecha)

            if a_cerrar:
                cur.execute(
                    "UPDATE " + dim + " SET valido_hasta = %s, es_actual = FALSE"
                    " WHERE es_actual AND coin_id IN %s",
                    (fecha - timedelta(days=1), tuple(a_cerrar)),
                )
            if not nuevas.empty:
                filas = [
                    (
                        r.coin_id, r.simbolo, r.nombre, r.grupo_ranking,
                        r.valido_desde, r.valido_hasta, bool(r.es_actual),
                    )
                    for r in nuevas.itertuples(index=False)
                ]
                execute_values(
                    cur,
                    "INSERT INTO " + dim
                    + " (" + ", ".join(COLUMNAS_NUEVAS) + ") VALUES %s",
                    filas,
                )
    return len(a_cerrar), len(nuevas)
