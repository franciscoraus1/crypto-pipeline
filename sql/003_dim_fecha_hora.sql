CREATE TABLE IF NOT EXISTS {schema}.dim_fecha (
    fecha_key         INTEGER     NOT NULL,
    fecha             DATE        NOT NULL,
    anio              SMALLINT    NOT NULL,
    trimestre         SMALLINT    NOT NULL,
    mes               SMALLINT    NOT NULL,
    nombre_mes        VARCHAR(20) NOT NULL,
    dia               SMALLINT    NOT NULL,
    dia_semana        SMALLINT    NOT NULL,
    nombre_dia        VARCHAR(20) NOT NULL,
    es_fin_de_semana  BOOLEAN     NOT NULL,
    PRIMARY KEY (fecha_key)
);

CREATE TABLE IF NOT EXISTS {schema}.dim_hora (
    hora    SMALLINT    NOT NULL,
    franja  VARCHAR(20) NOT NULL,
    PRIMARY KEY (hora)
);
