from datetime import date

from crypto_pipeline.dimensiones import generar_dim_fecha, generar_dim_hora


def test_dim_fecha_tiene_una_fila_por_dia_con_clave_numerica():
    df = generar_dim_fecha(date(2026, 12, 1), date(2026, 12, 31))

    assert len(df) == 31
    assert df["fecha_key"].iloc[0] == 20261201
    assert df["fecha_key"].is_unique


def test_dim_fecha_marca_fines_de_semana_y_nombres():
    df = generar_dim_fecha(date(2026, 12, 1), date(2026, 12, 31))

    sabado = df[df["fecha_key"] == 20261212].iloc[0]
    miercoles = df[df["fecha_key"] == 20261209].iloc[0]

    assert bool(sabado["es_fin_de_semana"]) is True
    assert sabado["nombre_dia"] == "sábado"
    assert bool(miercoles["es_fin_de_semana"]) is False
    assert miercoles["nombre_dia"] == "miércoles"
    assert miercoles["nombre_mes"] == "diciembre"


def test_dim_hora_tiene_24_horas_sin_repetir():
    df = generar_dim_hora()

    assert len(df) == 24
    assert df["hora"].is_unique


def test_dim_hora_asigna_la_franja_correcta():
    df = generar_dim_hora().set_index("hora")

    assert df.loc[3, "franja"] == "madrugada"
    assert df.loc[8, "franja"] == "mañana"
    assert df.loc[15, "franja"] == "tarde"
    assert df.loc[22, "franja"] == "noche"
