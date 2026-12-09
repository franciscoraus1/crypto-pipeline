CREATE TABLE IF NOT EXISTS {schema}.dim_moneda (
    moneda_key     BIGINT IDENTITY(1,1),
    coin_id        VARCHAR(50)  NOT NULL,
    simbolo        VARCHAR(20)  NOT NULL,
    nombre         VARCHAR(100) NOT NULL,
    grupo_ranking  VARCHAR(30)  NOT NULL,
    valido_desde   DATE         NOT NULL,
    valido_hasta   DATE         NOT NULL,
    es_actual      BOOLEAN      NOT NULL,
    PRIMARY KEY (moneda_key)
);
