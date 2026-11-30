# Censo 2024 por hexágono: cuánta gente vive en cada barrio de Santa Cruz, y cuánto se equivoca quien la estima sin el censo

[![CI](https://github.com/nicolas-miranda-b/censo-h3-bolivia/actions/workflows/ci.yml/badge.svg)](https://github.com/nicolas-miranda-b/censo-h3-bolivia/actions/workflows/ci.yml)

Un caso de datos, no solo una descarga: el Censo de Población y Vivienda 2024 del INE de Bolivia, bajado
del geoportal público **por hexágono H3** en los seis municipios del área metropolitana de Santa Cruz de la
Sierra, **sin romper el secreto estadístico**, validado contra el total oficial y convertido en una tabla
lista para un modelo de ubicación (población, hogares, 11 indicadores y un índice de nivel socioeconómico).
Con esa tabla se mide algo que casi nunca se mide: **cuánta gente queda en el hexágono equivocado** cuando la
población se reparte con una regla barata, como la que usa la ciudad simulada del
[geomodelo-retail](https://github.com/nicolas-miranda-b/geomodelo-retail).

> **Datos reales.** Todas las cifras salen de las fichas resumen del
> [geoportal del Censo 2024](https://geoportal.ine.gob.bo) (Instituto Nacional de Estadística de Bolivia),
> agregadas por hexágono. Es una **elaboración propia, no oficial**: para un uso institucional, validar con
> las plataformas del INE. Los hexágonos que el INE no publica (por tener muy poca gente) **no se
> reconstruyen**: se suman hacia arriba o quedan sin dato (ver [Método](docs/metodo.md#2-el-secreto-estadístico-se-respeta-extraerpy)).

**Unidades.** Personas, hogares y km²; hexágonos H3 de **resolución 8** (~0,74 km², unos 460 m de lado).
Hogar = vivienda particular con personas presentes, como en la ficha del INE.

**In English.** Bolivia's 2024 census (INE) pulled from the public geoportal one H3 hexagon at a time for the six
municipalities of the Santa Cruz de la Sierra metro area, without breaking statistical disclosure control:
hexagons the INE will not publish are only ever merged upwards with other unpublished hexagons, never
differenced against published ones. The table is reconciled with the official totals, checked for internal
consistency and turned into population, households, eleven indicators and a socioeconomic index per hexagon.
It then measures how many people end up in the wrong hexagon when population is spread with a cheap rule
instead of block-level census data. `make reproducir` regenerates every number and figure below offline;
`make extraer` re-downloads from the geoportal.

<!-- cifras-ingles:inicio -->
**Result** (real data, INE Bolivia 2024 census): 2,062,326 people in 6 municipalities, 1,933 resolution-8 hexagons; the table covers 99.90 % of the official total and reconciles with it. Without block-level census data, the best cheap rule (allocating by the number of city blocks) puts 27 % of people in the wrong hexagon and finds 1 of the 20 most populated ones; the distance-decay rule behind geomodelo-retail's simulated city misplaces 35 % and finds 0. A five-indicator socioeconomic index (Cronbach's alpha 0.73) is cut into population quintiles.
<!-- cifras-ingles:fin -->

## La pregunta

Un modelo de ubicación (dónde abrir una farmacia, un supermercado o una sucursal) reparte la demanda por
hexágono. La demanda empieza por cuánta gente vive en cada uno. El INE publica el total de cada municipio,
pero la población por manzano está detrás de un geoportal que entrega una ficha en Excel por consulta. Lo
habitual es saltearlo y repartir el total con una regla: por área, por cantidad de manzanos o con una
densidad que cae con la distancia al centro. **¿Cuánta gente queda en el hexágono equivocado con cada
regla, y cambia eso cuáles parecen los barrios más poblados?**

## Respuesta

<!-- cifras:inicio -->
**2.062.326 personas** en los 6 municipios del área metropolitana, en 35.279 manzanos y 1.933 hexágonos H3 de resolución 8. La tabla cubre al **99,90 %** de esa gente: 1.583 hexágonos con su propia ficha del INE, 113 estimados a partir de un grupo y 237 sin dato (2.163 personas que el INE no publica a esa escala).

**Sin el censo por manzano, la mejor regla barata deja al 27 % de la gente en el hexágono equivocado.** Es «por cantidad de manzanos», y de los 20 hexágonos más poblados acierta 1. La regla de la ciudad simulada del [geomodelo-retail](https://github.com/nicolas-miranda-b/geomodelo-retail) (densidad que cae con la distancia al centro) mueve al 35 % y acierta 0 de 20. Sumando a hexágonos de ~5 km² el error de la mejor regla baja a 25 %: sirve para comparar distritos, no para elegir una esquina.

**Dónde falla.** La regla no ve la densidad: pone gente de más en la periferia, donde hay loteos con muchos manzanos y pocas casas, y de menos en los barrios consolidados. Los tres hexágonos donde más se queda corta: sur, a 10,1 km del centro, con 11.430 personas según el censo y 2.147 según la regla; sureste, a 8,2 km del centro, con 7.871 personas según el censo y 2.802 según la regla; sureste, a 6,5 km del centro, con 7.966 personas según el censo y 3.041 según la regla.

**Para un modelo de ubicación** (como el de geomodelo-retail), la población por hexágono tiene que salir del censo: con la mejor regla, la mitad de los hexágonos tiene un error de población de más de 73 %. La tabla `outputs/hexagonos.csv` trae la población, los hogares, 11 indicadores y el nivel socioeconómico de cada hexágono, lista para cruzar con cualquier capa H3.
<!-- cifras:fin -->

![Habitantes por km² en el área metropolitana](docs/img/poblacion.png)

## Datos

<!-- cifras-datos:inicio -->
| Municipio | Personas (total oficial) | Manzanos | Hexágonos | De borde |
|---|---:|---:|---:|---:|
| Santa Cruz de la Sierra | 1.606.498 | 21.406 | 830 | 40 |
| Cotoca | 101.549 | 3.868 | 326 | 27 |
| Porongo | 15.247 | 573 | 74 | 0 |
| La Guardia | 143.803 | 3.538 | 237 | 15 |
| El Torno | 47.579 | 1.263 | 101 | 3 |
| Warnes | 147.650 | 4.631 | 408 | 1 |
| **Total** | **2.062.326** | **35.279** | **1.933** | |

| De dónde sale cada hexágono | Hexágonos | Personas |
|---|---:|---:|
| Su propia ficha del INE | 1.583 | 2.059.285 |
| Ficha de un grupo de hexágonos no publicados (estimado) | 113 | 878 |
| Sin dato (el INE no lo publica ni agrupado) | 237 | 2.163 |
| **Total** | **1.933** | **2.062.326** |

«De borde»: hexágonos con manzanos de dos municipios; su ficha incluye a los dos y cuenta en ambas filas.
<!-- cifras-datos:fin -->

`data/` trae las dos tablas que salen del geoportal, versionadas:

| Archivo | Qué es |
|---|---|
| `data/manzanos.csv` | Un manzano por fila: código del INE, nombre, municipio, centroide, área en m² y hexágono H3 de resolución 8. |
| `data/censo_h3r8.csv` | Un hexágono por fila: de dónde sale (`hexagono`, `grupo_r7` o `sin_dato`), cuántos manzanos tiene y las 111 variables de la ficha resumen (`<tabla>__<fila>`, por ejemplo `edad__de_0_a_19`). |
| `data/totales_municipio.json` | Total de personas y viviendas de cada municipio según el geoportal, para conciliar. |

Las respuestas crudas del geoportal (polígonos y fichas en Excel, unos 200 MB) no se versionan: quedan en
`data/crudo/` al correr `make extraer`.

## Validación

<!-- cifras-validacion:inicio -->
* **Conciliación.** La tabla suma 2.060.163 personas; el geoportal da 2.062.326 para todos los manzanos de los 6 municipios. Faltan 2.163 (0,10 %): la gente de los hexágonos sin dato.
* **Personas.** En los 1.583 hexágonos con ficha propia, las tablas de edad, a dónde acude, lugar de nacimiento y residencia habitual cuentan a las mismas personas en 1.583 de 1.583.
* **Hogares.** Las ocho tablas de hogares (tenencia, electricidad, agua, desagüe, cocina, basura, TIC y viviendas con personas presentes) coinciden en 1.583 de 1.583.
* **Seguro de salud.** Su tabla no cuenta a quienes residen habitualmente en el exterior (nota 1 de la ficha): nunca supera al total de edad y en conjunto tiene 0,92 % menos personas. Por eso el indicador de seguro se calcula sobre su propio total.
<!-- cifras-validacion:fin -->

## Línea base: repartir la población sin el censo

Cada regla usa solo lo que se tiene sin el censo por manzano (la grilla, los polígonos de los manzanos, que
son públicos en el mismo geoportal, y la distancia al centro) y reparte **el mismo total** entre **los
mismos hexágonos**: el error es solo de ubicación. «Población mal ubicada» es la fracción de la gente que
habría que mover de hexágono para que el mapa de la regla coincida con el censo.

<!-- cifras-linea-base:inicio -->
| Regla | Población mal ubicada (res 8) | Acierto en los 20 más poblados | Correlación de rangos | Mal ubicada (res 7) | Mal ubicada (res 6) |
|---|---:|---:|---:|---:|---:|
| Igual en cada hexágono habitado | 52 % | 0 de 20 | 0,03 | 47 % | 41 % |
| Densidad que cae con la distancia al centro | 35 % | 0 de 20 | 0,61 | 29 % | 21 % |
| **Por cantidad de manzanos** | 27 % | 1 de 20 | 0,88 | 25 % | 21 % |
| Por área de los manzanos | 46 % | 0 de 20 | 0,55 | 40 % | 35 % |
| Área de los manzanos × distancia al centro | 34 % | 0 de 20 | 0,68 | 28 % | 21 % |

Comparación en los 1.583 hexágonos con ficha propia (368 a resolución 7, 99 a resolución 6). Cada regla reparte el mismo total que el censo entre esos hexágonos.
<!-- cifras-linea-base:fin -->

![Población mal ubicada por regla y resolución](docs/img/linea_base.png)

Las reglas se equivocan siempre del mismo lado: ponen gente de más en la periferia (loteos nuevos con muchos
manzanos y pocas casas) y de menos en los barrios consolidados y densos. Sumar hexágonos ayuda, pero no
alcanza: ver las dos últimas columnas de la tabla.

![Dónde se equivoca la mejor regla](docs/img/error_regla.png)

## Nivel socioeconómico

Un índice con nombre y fórmula, no una caja negra: el promedio de cinco indicadores estandarizados (medias y
desvíos ponderados por población), cortado en quintiles de población. NSE 1 es el 20 % de la gente que vive
en los hexágonos de índice más bajo. Es una medida relativa dentro del área metropolitana, no un ingreso.

<!-- cifras-nse:inicio -->
Componentes: educación superior, caja de salud o seguro privado, internet en el hogar, gas por cañería, alcantarillado. Alfa de Cronbach 0,73; la menor correlación entre dos componentes es 0,21. Sacando cualquiera de los cinco, el orden de los hexágonos casi no cambia (correlación de rangos con el índice completo de 0,89 o más).

| NSE | Personas | Educación superior | Caja o seguro privado | Internet | Gas por cañería | Alcantarillado | Se automedica o va a la farmacia sin receta |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | 410.192 | 18 % | 10 % | 79 % | 9 % | 11 % | 47 % |
| 2 | 413.277 | 27 % | 13 % | 85 % | 28 % | 28 % | 50 % |
| 3 | 412.006 | 31 % | 15 % | 86 % | 31 % | 76 % | 51 % |
| 4 | 409.927 | 43 % | 20 % | 88 % | 35 % | 84 % | 46 % |
| 5 | 414.761 | 62 % | 33 % | 91 % | 48 % | 92 % | 39 % |

Cada celda es el cociente de las sumas del quintil (no el promedio de los hexágonos).
<!-- cifras-nse:fin -->

![Nivel socioeconómico por hexágono](docs/img/nse.png)

## Cómo usar la tabla en otro proyecto

`outputs/hexagonos.csv` tiene una fila por hexágono con `h3`, `municipios`, `fuente`, `zona`, `lat`, `lon`,
`poblacion`, `hogares`, `viviendas`, `densidad_hab_km2`, los indicadores en porcentaje (`pct_superior`,
`pct_internet`, `pct_automedica`...), `nse_indice` y `nse_quintil`. Se cruza con cualquier capa H3 de
resolución 8 por la columna `h3`:

```python
import csv

with open("outputs/hexagonos.csv", encoding="utf-8") as f:
    censo = {fila["h3"]: fila for fila in csv.DictReader(f)}

poblacion = float(censo["888b2219a5fffff"]["poblacion"] or 0)  # vacío = sin dato
```

Para otra resolución, sumar `poblacion`, `hogares` y `viviendas` por padre H3 (`h3.cell_to_parent`) y
recalcular los porcentajes desde `data/censo_h3r8.csv` (numerador y denominador), no promediarlos.

## Límites

* **Centroide, no área.** Un manzano entero va al hexágono que contiene su centroide. Un manzano grande que
  cruza el borde de un hexágono queda de un solo lado.
* **Los grupos son estimaciones.** Los hexágonos `grupo_r7` reparten la ficha de su grupo según el área de
  sus manzanos: suman bien, pero cada uno por separado es una estimación.
* **Sin dato no es cero.** Los hexágonos `sin_dato` tienen gente que el INE no publica a esa escala; su
  total está en la conciliación, no en el mapa.
* **Indicadores de una ficha pequeña.** Un porcentaje de un hexágono con 60 personas es ruidoso. Para
  ordenar zonas conviene filtrar por población o sumar a resolución 7.
* **Corte de la descarga.** El geoportal puede corregir sus datos. `make extraer` vuelve a bajar lo que no
  está en `data/crudo/`; para rehacer todo, borrar esa carpeta.

## Cómo reproducir

```bash
python -m venv .venv && source .venv/bin/activate   # Python 3.12
make instalar
make check        # ruff, formato, mypy estricto y pytest
make reproducir   # build + report + export-web desde data/: cifras, figuras y README (sin red)
make extraer      # opcional: baja del geoportal lo que falte (~30 min la primera vez, 1 consulta por segundo)
```

El CI corre `make check` y `make reproducir` en cada cambio y falla si `outputs/` o el README no salen
iguales a los versionados.

## Estructura

| Dónde | Qué |
|---|---|
| `src/censo/ine.py` | Cliente del geoportal: sesión anónima, polígonos, ficha y validación, con pausa y reintentos |
| `src/censo/extraer.py` | Manzanos → hexágonos, una ficha por hexágono, grupos de no publicados, caché con huella y totales |
| `src/censo/ficha.py` | Lector de la ficha por etiqueta (111 variables) |
| `src/censo/geometria.py` | Centroide y área de polígonos GeoJSON, sin dependencias geoespaciales |
| `src/censo/validacion.py` | Cobertura, conciliación con el total oficial y coherencia interna |
| `src/censo/indicadores.py` | Indicadores por hexágono y NSE |
| `src/censo/linea_base.py` | Reglas de reparto y sus errores contra el censo |
| `src/censo/figuras.py`, `reporte.py`, `salidas.py`, `web.py` | Figuras, bloques del README, tablas y JSON para la página |
| `docs/metodo.md` | El método completo |
| `tests/` | Pruebas, incluida una con un geoportal falso que verifica que nunca se resta lo publicado |

## Licencia

El código es MIT ([LICENSE](LICENSE)). Los datos son del Instituto Nacional de Estadística de Bolivia, Censo
de Población y Vivienda 2024; las tablas de `data/` y `outputs/` son una elaboración propia a partir de ellos,
no una publicación oficial del INE. Al reutilizarlas, citar: «Fuente: INE, Censo de Población y Vivienda
2024. Elaboración propia por hexágono H3».
