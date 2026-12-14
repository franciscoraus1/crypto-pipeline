# Decisiones de diseño

Para cada decisión: qué se eligió, por qué, y qué alternativa se descartó.

## 1. Fuente de datos y ventana incremental

**Elegido:** CoinGecko, con dos endpoints de la misma API: `market_chart/range`
(precio, capitalización y volumen en un rango de fechas) y `coins/markets`
(nombre, símbolo y ranking de hoy). Es una fuente temporal: cada día hay datos
nuevos.

**Ventana:** el DAG corre a las 03:00 UTC y cada corrida pide solo su ventana
(`data_interval_start` a `data_interval_end`). La ventana es **semiabierta**:
incluye el inicio y excluye el final. CoinGecko devuelve también el punto de la
hora final, que pertenece a la ventana siguiente; sin el filtro quedaría
duplicado.

**Consecuencia:** el primer y el último día cargados pueden tener menos de 24
horas. Es esperable y no un error.

## 2. Idempotencia

**Elegido:** en cada capa se borra la ventana y se inserta de nuevo, en una sola
transacción.

| Capa | Cómo se logra |
|---|---|
| Staging | El archivo `fecha=AAAA-MM-DD/<moneda>.parquet` se sobrescribe |
| `raw_precios`, `fact_precios` | Borrar la ventana + insertar |
| `raw_monedas` | Borrar la foto de esa fecha + insertar |
| `dim_moneda` | Si el grupo no cambió, no hace nada |
| `dim_fecha`, `dim_hora` | Se reconstruyen enteras con el mismo resultado |

**Descartado:** apoyarse en claves primarias para evitar duplicados. En
Redshift son solo informativas y no se hacen cumplir.

## 3. Capas y carga (ELT)

**Elegido:** primero el dato crudo a Redshift (`raw_*`), sin transformar; después
se transforma dentro del warehouse con SQL, hacia el modelo en estrella y
luego hacia una vista de consumo. Si una transformación cambia, se recalcula
desde lo crudo sin volver a llamar a la API.

## 4. Grano de los hechos y medidas

**Elegido:** una fila de `fact_precios` es **una moneda en una hora (UTC)**, con
tres medidas: precio, capitalización y volumen. Si la API trae más de una
medición en la misma hora, se promedian y se guarda `n_mediciones`.

**Descartado:** guardar solo el precio. Capitalización y volumen ya estaban
disponibles en la misma respuesta de la API y enriquecen el análisis.

## 5. La hora como dimensión aparte

**Elegido:** `dim_fecha` (un día por fila) y `dim_hora` (24 filas, con franja:
madrugada, mañana, tarde, noche). El hecho apunta a las dos. Las horas están en
UTC, igual que los datos crudos.

**Descartado:** una sola dimensión de fecha y hora. Tendría una fila por cada
hora de cada día, mucho más grande, para algo que cabe en 24 filas.

`fecha_key` es un entero con forma de fecha (`20261209`): se lee a simple vista
y es la clave habitual en una dimensión de fechas.

## 6. SCD2 en `dim_moneda`

**Elegido:** historial sobre el **grupo de ranking** (Top 3, Top 10, Top 50,
Top 100). Nombre y símbolo se copian sin historial.

**Descartado:** guardar el puesto exacto. Cambia casi todos los días y llenaría
la tabla de versiones sin valor; con grupos solo hay versión nueva cuando la
moneda cambia de grupo.

Reglas:
- Cada versión tiene `valido_desde`, `valido_hasta` y `es_actual`. La vigente
  termina en `9999-12-31`.
- Si la moneda cambia de grupo el día D, la versión vieja se cierra el día D-1
  y la nueva empieza el día D.
- La primera versión de una moneda empieza en `1900-01-01` ("desde siempre").
  **Descartado:** empezar en la fecha de la primera foto, porque los precios
  anteriores no encontrarían su moneda.
- Los hechos apuntan a una clave sustituta (`moneda_key`), así cada hecho queda
  atado a la versión vigente en su fecha.
- La decisión (`calcular_scd2`) está separada de la escritura en la base, para
  testearla sin infraestructura.

Con solo Bitcoin y Ethereum, ambas en el Top 3, no hay cambios reales; la
lógica se prueba con datos simulados en los tests.

## 7. `LEFT JOIN` entre hechos y `dim_moneda`

**Elegido:** `LEFT JOIN`. Si una hora no encuentra su moneda, `moneda_key` queda
vacío, la restricción `NOT NULL` rechaza la fila y la carga se deshace con un
error.

**Descartado:** `INNER JOIN`, que perdería esas filas **en silencio**.

## 8. Foto diaria de las monedas

**Elegido:** `coins/markets` solo informa el estado de hoy, así que se guarda una
foto por moneda y por día en `raw_monedas`. Con los días, esas fotos permiten
reconstruir cuándo cambió el ranking.

**Limitación:** la fecha de la foto es el día en que corre el DAG; un backfill
de fechas pasadas la guardaría con el ranking de hoy.

## 9. Vista de consumo

**Elegido:** `mart_precio_diario` agrupa por moneda y por día, no por versión de
`dim_moneda`. Así hay una fila por moneda y día aunque cambie de grupo a mitad
del día.

## 10. El DAG se prepara solo

**Elegido:** la primera tarea (`preparar_warehouse`) aplica los archivos de
`sql/` en orden y llena `dim_fecha` y `dim_hora`. Todos usan `CREATE ... IF NOT
EXISTS` (o `CREATE OR REPLACE` en la vista), así que correrla a diario es
seguro. Con esto, el repositorio se levanta desde cero sin pasos manuales en la
base.

## 11. Detalles de Redshift

- El nombre del schema empieza con un número, así que se escribe entre comillas
  dobles.
- Todas las tablas viven en un solo schema, con prefijos (`raw_`, `dim_`,
  `fact_`, `mart_`).
- Las claves primarias y foráneas se declaran como documentación del modelo.

## 12. Entorno

- **Airflow 3.3** con LocalExecutor, en una imagen propia con las
  dependencias.
- **uv** para manejar el entorno de Python y el lockfile.
- Se quitó el Postgres local del compose: el pipeline guarda todo en Redshift y
  ese servicio no se usaba.
