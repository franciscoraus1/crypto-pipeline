"""Muestra el estado de los datos y la lógica del SCD2, para la demo.

Uso:
    PYTHONPATH=src uv run python scripts/demo.py          # todo
    PYTHONPATH=src uv run python scripts/demo.py datos    # solo lo que hay en Redshift
    PYTHONPATH=src uv run python scripts/demo.py scd2     # solo la simulación del SCD2
"""
import sys
from datetime import date, timedelta

import pandas as pd
from dotenv import load_dotenv

from crypto_pipeline.dim_moneda import calcular_scd2
from crypto_pipeline.load import conectar, schema


def consulta(cur, sql: str) -> pd.DataFrame:
    """Ejecuta un SELECT y devuelve el resultado como tabla."""
    cur.execute(sql)
    columnas = [c[0] for c in cur.description]
    return pd.DataFrame(cur.fetchall(), columns=columnas)


def titulo(texto: str) -> None:
    print("\n" + "=" * 60)
    print(texto)
    print("=" * 60)


def mostrar_datos() -> None:
    """Recorre las capas del pipeline en Redshift y hace controles."""
    s = schema()
    conn = conectar()
    try:
        cur = conn.cursor()

        titulo("1. Capa raw: lo que llegó de la API")
        print(
            consulta(
                cur,
                f"SELECT coin_id, COUNT(*) AS mediciones, MIN(fecha_hora) AS desde, "
                f"MAX(fecha_hora) AS hasta FROM {s}.raw_precios GROUP BY 1 ORDER BY 1",
            ).to_string(index=False)
        )
        print()
        print(
            consulta(
                cur,
                f"SELECT coin_id, simbolo, nombre, ranking, fecha_snapshot "
                f"FROM {s}.raw_monedas ORDER BY fecha_snapshot, coin_id",
            ).to_string(index=False)
        )

        titulo("2. Capa de modelo: cantidad de filas")
        for tabla in ("dim_fecha", "dim_hora", "dim_moneda", "fact_precios"):
            n = consulta(cur, f"SELECT COUNT(*) AS n FROM {s}.{tabla}")["n"][0]
            print(f"{tabla:<14} {n} filas")

        titulo("3. Controles de calidad")
        raw = consulta(cur, f"SELECT COUNT(*) AS n FROM {s}.raw_precios")["n"][0]
        resumidas = consulta(
            cur, f"SELECT SUM(n_mediciones) AS n FROM {s}.fact_precios"
        )["n"][0]
        estado = "OK" if raw == resumidas else "REVISAR"
        print(f"Mediciones en raw_precios: {raw} | resumidas en fact_precios: {resumidas} -> {estado}")

        total = consulta(cur, f"SELECT COUNT(*) AS n FROM {s}.fact_precios")["n"][0]
        unidos = consulta(
            cur,
            f"SELECT COUNT(*) AS n FROM {s}.fact_precios f "
            f"JOIN {s}.dim_fecha d ON d.fecha_key = f.fecha_key "
            f"JOIN {s}.dim_hora h ON h.hora = f.hora "
            f"JOIN {s}.dim_moneda m ON m.moneda_key = f.moneda_key",
        )["n"][0]
        estado = "OK" if total == unidos else "REVISAR"
        print(f"Hechos que encuentran sus 3 dimensiones: {unidos} de {total} -> {estado}")

        titulo("4. dim_moneda: versiones con historial (SCD2)")
        print(
            consulta(
                cur,
                f"SELECT moneda_key, coin_id, grupo_ranking, valido_desde, valido_hasta, "
                f"es_actual FROM {s}.dim_moneda ORDER BY coin_id, valido_desde",
            ).to_string(index=False)
        )

        titulo("5. Data mart: precio diario por moneda")
        print(
            consulta(
                cur,
                f"SELECT fecha, simbolo, precio_promedio, precio_minimo, precio_maximo, "
                f"horas_medidas FROM {s}.mart_precio_diario ORDER BY fecha, simbolo",
            ).to_string(index=False)
        )
    finally:
        conn.close()


def simular_scd2() -> None:
    """Simula tres días de una moneda para ver cómo se arma el historial.

    No toca la base: usa la misma función que usa el pipeline.
    """
    titulo("Simulación del SCD2 (no toca la base)")
    vigentes = pd.DataFrame(columns=["coin_id", "grupo_ranking"])
    dias = [(date(2026, 12, 10), 2), (date(2026, 12, 11), 3), (date(2026, 12, 12), 6)]

    for dia, ranking in dias:
        foto = pd.DataFrame(
            [{"coin_id": "ethereum", "simbolo": "ETH", "nombre": "Ethereum", "ranking": ranking}]
        )
        a_cerrar, nuevas = calcular_scd2(vigentes, foto, dia)

        print(f"\nDía {dia} | ranking de ETH: {ranking}")
        if not a_cerrar and nuevas.empty:
            print("  Sin cambios: sigue en el mismo grupo.")
        for moneda in a_cerrar:
            print(f"  Se cierra la versión anterior de {moneda} (valido_hasta = {dia - timedelta(days=1)}).")
        if not nuevas.empty:
            print("  Se abre una versión nueva:")
            print(
                nuevas[["coin_id", "grupo_ranking", "valido_desde", "valido_hasta"]]
                .to_string(index=False)
            )

        partes = [
            p
            for p in (
                vigentes[~vigentes["coin_id"].isin(a_cerrar)],
                nuevas[["coin_id", "grupo_ranking"]],
            )
            if not p.empty
        ]
        vigentes = pd.concat(partes, ignore_index=True) if partes else vigentes.iloc[0:0]


def main() -> None:
    load_dotenv()
    modo = sys.argv[1] if len(sys.argv) > 1 else "todo"
    if modo not in ("todo", "datos", "scd2"):
        print("Uso: demo.py [datos|scd2]")
        return
    if modo in ("datos", "todo"):
        mostrar_datos()
    if modo in ("scd2", "todo"):
        simular_scd2()


if __name__ == "__main__":
    main()
