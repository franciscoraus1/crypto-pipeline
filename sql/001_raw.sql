CREATE SCHEMA IF NOT EXISTS raw;
CREATE SCHEMA IF NOT EXISTS dwh;
CREATE SCHEMA IF NOT EXISTS marts;

CREATE TABLE IF NOT EXISTS raw.precios (
    coin_id     TEXT             NOT NULL,
    ts_ms       BIGINT           NOT NULL,
    precio_usd  DOUBLE PRECISION NOT NULL,
    fecha_hora  TIMESTAMPTZ      NOT NULL,
    cargado_en  TIMESTAMPTZ      NOT NULL DEFAULT now(),
    PRIMARY KEY (coin_id, ts_ms)
);
