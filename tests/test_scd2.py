from datetime import date

import pandas as pd

from crypto_pipeline.dim_moneda import FIN, INICIO, calcular_scd2, grupo_ranking

HOY = date(2026, 12, 12)


def _foto(ranking):
    return pd.DataFrame(
        [{"coin_id": "bitcoin", "simbolo": "BTC", "nombre": "Bitcoin", "ranking": ranking}]
    )


def _vigentes(grupo):
    return pd.DataFrame({"coin_id": ["bitcoin"], "grupo_ranking": [grupo]})


def test_grupo_ranking_respeta_los_limites():
    assert grupo_ranking(1) == "Top 3"
    assert grupo_ranking(3) == "Top 3"
    assert grupo_ranking(4) == "Top 10"
    assert grupo_ranking(50) == "Top 50"
    assert grupo_ranking(101) == "Fuera del top 100"
    assert grupo_ranking(None) == "Sin ranking"


def test_moneda_nueva_abre_primera_version_desde_siempre():
    vigentes = pd.DataFrame(columns=["coin_id", "grupo_ranking"])

    a_cerrar, nuevas = calcular_scd2(vigentes, _foto(1), HOY)

    assert a_cerrar == []
    assert len(nuevas) == 1
    fila = nuevas.iloc[0]
    assert fila["valido_desde"] == INICIO
    assert fila["valido_hasta"] == FIN
    assert bool(fila["es_actual"]) is True


def test_mismo_grupo_no_genera_version_nueva():
    # el ranking pasó de 1 a 2, pero sigue en el grupo "Top 3"
    a_cerrar, nuevas = calcular_scd2(_vigentes("Top 3"), _foto(2), HOY)

    assert a_cerrar == []
    assert nuevas.empty


def test_cambio_de_grupo_cierra_la_version_vieja_y_abre_otra():
    a_cerrar, nuevas = calcular_scd2(_vigentes("Top 3"), _foto(5), HOY)

    assert a_cerrar == ["bitcoin"]
    assert len(nuevas) == 1
    fila = nuevas.iloc[0]
    assert fila["grupo_ranking"] == "Top 10"
    assert fila["valido_desde"] == HOY
    assert fila["valido_hasta"] == FIN
