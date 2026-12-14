# Crypto Pipeline

Data Application que, todos los días, trae cotizaciones de criptomonedas desde
CoinGecko, las guarda en Parquet y las carga a Amazon Redshift, donde se
transforman en un modelo dimensional listo para consultar. Todo corre con
Airflow dentro de Docker.

## Qué hace

Cada día a las 03:00 UTC, Airflow ejecuta un DAG que:

1. **Prepara** el warehouse: crea las tablas que falten y llena las dimensiones
   de fecha y hora.
2. **Extrae** de CoinGecko precio, capitalización y volumen de Bitcoin y
   Ethereum para la ventana del día, y los guarda en Parquet.
3. **Carga** esos datos crudos a Redshift (`raw_precios`) y guarda una foto
   diaria del nombre, símbolo y ranking de cada moneda (`raw_monedas`).
4. **Transforma** lo crudo en un esquema en estrella: actualiza la dimensión de
   monedas con historial y recalcula la tabla de hechos.

## Arquitectura

```
CoinGecko API
     |
     v
 Extraer (Python + pandas)
     |
     v
 Staging: Parquet en volumen local   (data/staging/fecha=AAAA-MM-DD/)
     |
     v
 Capa raw en Redshift:   raw_precios, raw_monedas
     |
     v
 Capa de modelo:         dim_fecha, dim_hora, dim_moneda (SCD2), fact_precios
     |
     v
 Capa de consumo (mart): mart_precio_diario

 Orquestación: Airflow 3 (LocalExecutor) en Docker Compose
 Calidad:      pytest + GitHub Actions
```

Grafo del DAG `crypto_prices`:

```
                     ┌─► extraer_a_staging ─► cargar_a_raw ─┐
preparar_warehouse ──┤                                      ├─► transformar_modelo
                     └─► cargar_monedas_raw ────────────────┘
```

## Cómo correrlo

### Qué necesitás
- Docker Desktop y Git.
- Una API key gratuita (demo) de [CoinGecko](https://www.coingecko.com/en/api).
- Acceso a un warehouse Amazon Redshift, con un schema donde puedas crear
  tablas. El schema debe existir; el pipeline crea las tablas.

### Pasos

```
git clone https://github.com/franciscoraus1/crypto-pipeline.git
cd crypto-pipeline

mkdir -p logs plugins config data
cp .env.example .env
# Completá .env con tus credenciales (ver tabla más abajo)

docker compose up airflow-init
docker compose up -d
```

1. Esperá un par de minutos y abrí http://localhost:8080.
2. Entrá con usuario `airflow` y contraseña `airflow` (credenciales por defecto
   de un Airflow local, que no queda expuesto a internet).
3. Activá el DAG `crypto_prices` si aparece pausado y tocá **Trigger**.
4. Las cinco tareas tienen que terminar en verde.

Las carpetas `logs`, `plugins`, `config` y `data` no viajan en git; Docker las
necesita para montar volúmenes, por eso se crean a mano.

### Variables del `.env`

| Variable | Para qué sirve |
|---|---|
| `COINGECKO_API_KEY` | Clave demo de CoinGecko |
| `AIRFLOW_UID` | Usuario con el que corre Airflow en Docker (50000) |
| `REDSHIFT_HOST`, `REDSHIFT_PORT`, `REDSHIFT_DB` | Dónde está el warehouse |
| `REDSHIFT_USER`, `REDSHIFT_PASSWORD` | Credenciales |
| `REDSHIFT_SCHEMA` | Schema donde se crean las tablas |

El archivo `.env` está en `.gitignore` y nunca se versiona. El repo solo incluye
`.env.example`, con valores de relleno.

### Ver el resultado

Una vez que el DAG terminó, desde cualquier cliente SQL conectado a Redshift:

```sql
SELECT * FROM "<tu_schema>".mart_precio_diario ORDER BY fecha, simbolo;
```

## Tests y CI

```
uv sync
uv run pytest
```

Los tests cubren las transformaciones puras (limpieza y unión de métricas,
filtrado de ventana, armado de dimensiones, lógica del SCD2 y orden de los
archivos SQL). No usan red ni base de datos, así que corren rápido y sin
credenciales. GitHub Actions los ejecuta en cada Pull Request.

## Qué hace cada archivo

| Archivo | Qué hace |
|---|---|
| `dags/crypto_prices.py` | Define el DAG y sus 5 tareas |
| `src/crypto_pipeline/extract.py` | Pide precio, capitalización y volumen a CoinGecko y arma el DataFrame |
| `src/crypto_pipeline/monedas.py` | Trae nombre, símbolo y ranking, y los carga a `raw_monedas` |
| `src/crypto_pipeline/load.py` | Conexión a Redshift, filtro de ventana y carga a `raw_precios` |
| `src/crypto_pipeline/dimensiones.py` | Genera y carga `dim_fecha` y `dim_hora` |
| `src/crypto_pipeline/dim_moneda.py` | Lógica del SCD2 de `dim_moneda` |
| `src/crypto_pipeline/transformar.py` | SQL que calcula `fact_precios` desde `raw_precios` |
| `src/crypto_pipeline/bootstrap.py` | Crea las tablas y llena las dimensiones fijas |
| `sql/001` a `sql/006` | Definición de tablas y de la vista de consumo |
| `tests/` | Tests unitarios |
| `Dockerfile`, `docker-compose.yaml` | Imagen de Airflow y servicios |
| `.github/workflows/ci.yml` | CI: corre los tests en cada Pull Request |
| `docs/DECISIONS.md` | Decisiones de diseño, con las alternativas descartadas |

## Modelo de datos

| Tabla | Rol |
|---|---|
| `fact_precios` | Hechos. **Grano:** una fila por moneda y por hora (UTC) |
| `dim_fecha` | Una fila por día, con año, mes, día de la semana y fin de semana |
| `dim_hora` | Las 24 horas, con su franja, en UTC |
| `dim_moneda` | Moneda con historial (SCD2) |
| `mart_precio_diario` | Vista de consumo: precio promedio, mínimo y máximo por moneda y día |

## Decisiones clave

El detalle y las alternativas descartadas están en
[`docs/DECISIONS.md`](docs/DECISIONS.md). En resumen:

- **Ventana incremental semiabierta**, de 03:00 a 03:00 UTC: cada corrida pide
  solo su día y descarta el punto de la hora final, que pertenece al siguiente.
- **Idempotencia** en todas las capas: se borra la ventana y se inserta de
  nuevo en una transacción. Redshift no hace cumplir claves, así que no se
  depende de ellas.
- **ELT en capas:** primero el dato crudo a Redshift, después la
  transformación con SQL dentro del warehouse.
- **Grano de los hechos:** una fila por moneda y hora. La hora es una dimensión
  aparte de la fecha.
- **SCD2 sobre el grupo de ranking** (Top 3, Top 10, ...) y no sobre el puesto
  exacto, que cambiaría casi a diario.
- **`LEFT JOIN` a propósito** entre hechos y `dim_moneda`: si falta una moneda,
  la carga falla en vez de perder filas en silencio.
- **El DAG se prepara solo:** su primera tarea crea lo que falte, así el
  repositorio se levanta desde cero.

## Extras implementados

| Extra | Puntos | Dónde está |
|---|---|---|
| Tabla SCD2 | +5 | `sql/004_dim_moneda.sql`, `src/crypto_pipeline/dim_moneda.py`, `tests/test_scd2.py` |
| Esquema estrella | +3 | `sql/003`, `sql/004`, `sql/005`; grano definido arriba |
| ELT en capas | +3 | raw → modelo → mart, con SQL dentro de Redshift |
| Data marts | +2 | `sql/006_mart_precio_diario.sql` |
| Múltiples Pull Requests | +2 | Cada paso se desarrolló en su propio PR, con descripción y tests en verde |

## Limitaciones conocidas

- `coins/markets` solo informa el estado actual. La fecha de cada foto es el día
  en que corre el DAG; un backfill de fechas viejas guardaría el ranking de hoy
  con fechas pasadas.
- El SCD2 procesa un día por vez y en orden; no está pensado para reprocesar
  fechas pasadas.
- Solo se siguen dos monedas (lista `COINS` en el DAG).
- El primer y el último día cargados pueden tener menos de 24 horas, porque la
  ventana va de 03:00 a 03:00 UTC.
- El SQL de hechos y del mart se verifica con consultas de control y no con
  tests automáticos.

## Video de defensa

COMPLETAR (link al video no listado).
