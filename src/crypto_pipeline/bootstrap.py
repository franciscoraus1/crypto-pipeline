from datetime import date
from pathlib import Path

from crypto_pipeline.dimensiones import cargar_dimensiones
from crypto_pipeline.load import aplicar_sql

# La carpeta sql/ está al lado de src/, tanto en la compu como en Docker.
RUTA_SQL = Path(__file__).resolve().parents[2] / "sql"


def crear_estructura(conn, desde=date(2026, 1, 1), hasta=date(2028, 12, 31)) -> tuple:
    """Crea las tablas y vistas que falten, y llena dim_fecha y dim_hora.

    Aplica los archivos de sql/ en orden numérico (001, 002, ...), así
    cada tabla ya tiene lo que necesita de las anteriores. Todos usan
    CREATE ... IF NOT EXISTS (o CREATE OR REPLACE), por lo que correrlo
    de nuevo no rompe ni pierde nada.
    """
    for ruta in sorted(RUTA_SQL.glob("*.sql")):
        aplicar_sql(conn, ruta)
    return cargar_dimensiones(conn, desde, hasta)
