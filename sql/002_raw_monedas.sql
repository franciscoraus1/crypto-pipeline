CREATE TABLE IF NOT EXISTS {schema}.raw_monedas (
    coin_id         VARCHAR(50)  NOT NULL,
    simbolo         VARCHAR(20)  NOT NULL,
    nombre          VARCHAR(100) NOT NULL,
    ranking         INTEGER,
    fecha_snapshot  DATE         NOT NULL,
    cargado_en      TIMESTAMPTZ  DEFAULT GETDATE() NOT NULL,
    PRIMARY KEY (coin_id, fecha_snapshot)
);
