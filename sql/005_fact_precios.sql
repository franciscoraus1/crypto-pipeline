CREATE TABLE IF NOT EXISTS {schema}.fact_precios (
    fecha_key       INTEGER          NOT NULL,
    hora            SMALLINT         NOT NULL,
    moneda_key      BIGINT           NOT NULL,
    fecha_hora      TIMESTAMPTZ      NOT NULL,
    precio_usd      DOUBLE PRECISION NOT NULL,
    market_cap_usd  DOUBLE PRECISION,
    volumen_usd     DOUBLE PRECISION,
    n_mediciones    INTEGER          NOT NULL,
    cargado_en      TIMESTAMPTZ      DEFAULT GETDATE() NOT NULL,
    PRIMARY KEY (fecha_key, hora, moneda_key),
    FOREIGN KEY (fecha_key)  REFERENCES {schema}.dim_fecha (fecha_key),
    FOREIGN KEY (hora)       REFERENCES {schema}.dim_hora (hora),
    FOREIGN KEY (moneda_key) REFERENCES {schema}.dim_moneda (moneda_key)
);
