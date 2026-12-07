import pandas as pd

from crypto_pipeline.load import filtrar_ventana


def _df(horas):
    return pd.DataFrame(
        {
            "fecha_hora": pd.to_datetime(horas, utc=True),
            "precio_usd": range(len(horas)),
        }
    )


def _ts(texto):
    return pd.Timestamp(texto, tz="UTC")


def test_incluye_el_inicio_y_excluye_el_fin():
    df = _df(["2026-11-30 03:00", "2026-11-30 12:00", "2026-12-01 03:00"])

    res = filtrar_ventana(df, _ts("2026-11-30 03:00"), _ts("2026-12-01 03:00"))

    assert len(res) == 2
    assert res["fecha_hora"].max() < _ts("2026-12-01 03:00")


def test_descarta_filas_de_otras_ventanas():
    df = _df(["2026-11-29 20:00", "2026-11-30 10:00", "2026-12-02 01:00"])

    res = filtrar_ventana(df, _ts("2026-11-30 03:00"), _ts("2026-12-01 03:00"))

    assert len(res) == 1


def test_ventana_sin_datos_devuelve_tabla_vacia():
    df = _df(["2026-11-29 20:00"])

    res = filtrar_ventana(df, _ts("2026-11-30 03:00"), _ts("2026-12-01 03:00"))

    assert len(res) == 0
