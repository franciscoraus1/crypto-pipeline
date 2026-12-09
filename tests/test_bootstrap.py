from crypto_pipeline.bootstrap import RUTA_SQL


def test_los_archivos_sql_estan_numerados_en_orden():
    nombres = [p.name for p in sorted(RUTA_SQL.glob("*.sql"))]

    assert len(nombres) >= 6
    prefijos = [n[:3] for n in nombres]
    assert prefijos == [f"{i:03d}" for i in range(1, len(nombres) + 1)]


def test_los_archivos_sql_usan_el_schema_como_variable():
    for ruta in RUTA_SQL.glob("*.sql"):
        assert "{schema}" in ruta.read_text(), ruta.name
