from datetime import date

from crypto_pipeline.monedas import COLUMNAS, armar_monedas

HOY = date(2026, 12, 7)


def test_arma_una_fila_por_moneda_con_simbolo_en_mayusculas():
    lista = [
        {"id": "bitcoin", "symbol": "btc", "name": "Bitcoin", "market_cap_rank": 1},
        {"id": "ethereum", "symbol": "eth", "name": "Ethereum", "market_cap_rank": 2},
    ]

    df = armar_monedas(lista, HOY)

    assert list(df["simbolo"]) == ["BTC", "ETH"]
    assert list(df["ranking"]) == [1, 2]
    assert (df["fecha_snapshot"] == HOY).all()


def test_ranking_ausente_queda_vacio():
    lista = [{"id": "x", "symbol": "x", "name": "X"}]

    df = armar_monedas(lista, HOY)

    assert len(df) == 1
    assert df["ranking"].isna().all()


def test_lista_vacia_devuelve_tabla_vacia_con_columnas():
    df = armar_monedas([], HOY)

    assert df.empty
    assert list(df.columns) == COLUMNAS
