from crypto_pipeline.extract import armar_dataframe


def test_incluye_capitalizacion_y_volumen():
    datos = {
        "prices": [[1000, 50.0], [2000, 51.0]],
        "market_caps": [[1000, 900.0], [2000, 910.0]],
        "total_volumes": [[1000, 30.0], [2000, 31.0]],
    }

    df = armar_dataframe(datos, "bitcoin")

    assert list(df["market_cap_usd"]) == [900.0, 910.0]
    assert list(df["volumen_usd"]) == [30.0, 31.0]


def test_sin_capitalizacion_ni_volumen_deja_nulos():
    datos = {"prices": [[1000, 50.0]]}

    df = armar_dataframe(datos, "bitcoin")

    assert len(df) == 1
    assert df["market_cap_usd"].isna().all()
    assert df["volumen_usd"].isna().all()


def test_unir_metricas_no_duplica_filas():
    datos = {
        "prices": [[1000, 50.0], [2000, 51.0]],
        "market_caps": [[1000, 900.0], [1000, 900.0], [2000, 910.0]],
        "total_volumes": [[1000, 30.0], [2000, 31.0]],
    }

    df = armar_dataframe(datos, "bitcoin")

    assert len(df) == 2
