CREATE TABLE IF NOT EXISTS {schema}.raw_precios (
    coin_id     VARCHAR(50)      NOT NULL,
    ts_ms       BIGINT           NOT NULL,
    precio_usd  DOUBLE PRECISION NOT NULL,
    fecha_hora  TIMESTAMPTZ      NOT NULL,
    cargado_en  TIMESTAMPTZ      DEFAULT GETDATE() NOT NULL,
    PRIMARY KEY (coin_id, ts_ms)
);
