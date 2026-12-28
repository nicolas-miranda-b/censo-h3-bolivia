# Censo 2024 por hexágono: cuánta gente queda en el hexágono equivocado sin el censo, y dónde

[![CI](https://github.com/nicolas-miranda-b/censo-h3-bolivia/actions/workflows/ci.yml/badge.svg)](https://github.com/nicolas-miranda-b/censo-h3-bolivia/actions/workflows/ci.yml)

**La pregunta.** Sin el censo por manzano, la población de cada barrio se estima repartiendo el total del
municipio con una regla barata. ¿Cuánta gente queda en el hexágono equivocado, y falla al azar o en zonas
enteras? Respondido con el Censo 2024 del INE de Bolivia, por hexágono H3, en el área metropolitana de Santa Cruz.

<!-- cifras-titular:inicio -->
| Qué se midió | Resultado | Contra qué |
|---|---|---|
| Personas y hexágonos | **2.062.326** personas en **1.933** hexágonos H3 de resolución 8 (6 municipios, 35.279 manzanos) | Total oficial del geoportal |
| Cobertura | **99,90 %** del total oficial; 2.163 personas en 237 hexágonos que el INE no publica | Sin reconstruir nada que el INE reserva |
| Gente en el hexágono equivocado, mejor regla («por cantidad de manzanos») | **21 %** (unas 439.000 personas) | Peor regla («igual en cada hexágono habitado»): 42 % |
| I de Moran del error de la mejor regla | **0,62** (p = 0,001, 999 permutaciones) | Sin patrón: −0,0006; peor regla: 0,72 |
| Dónde se concentra | Le **falta** gente en **204** hexágonos agrupados a 6,9 km de la plaza (mediana): 882.488 personas, la regla pone 595.703. Le **sobra** en **237** a 15,3 km | Con los mismos errores al azar: 30 y 49 hexágonos |
| Gente en hexágonos con indicadores ruidosos | **53.887** personas (2,6 %) en **678** de 1.696 hexágonos con dato | Ruidoso = intervalo de Wilson al 95 % de más de 20 puntos; sin ellos la tabla por quintil se mueve 1,3 puntos como mucho |
<!-- cifras-titular:fin -->

![Clústeres del error de la mejor regla: le falta gente en el centro y le sobra en la periferia](docs/img/lisa.png)

**In English.** Bolivia's 2024 census (INE) pulled from the public geoportal one H3 hexagon at a time for the six
municipalities of the Santa Cruz de la Sierra metro area, without breaking statistical disclosure control:
hexagons the INE will not publish are only ever merged upwards with other unpublished hexagons, never
differenced against published ones. The question: how many people end up in the wrong hexagon when population
is spread with a cheap rule instead of block-level census data, and does the rule fail at random or in whole
areas? `make reproducir` regenerates every number and figure below offline; `make extraer` re-downloads from
the geoportal.

<!-- cifras-ingles:inicio -->
**Result** (real data, INE Bolivia 2024 census): 2,062,326 people in 6 municipalities, 1,933 resolution-8 hexagons; the table covers 99.90 % of the official total and reconciles with it. Without block-level census data, the best cheap rule (allocating each municipality's official total by the number of city blocks) puts 21 % of people in the wrong hexagon and finds 2 of the 20 most populated ones; the distance-decay rule behind geomodelo-retail's simulated city misplaces 33 % and finds 0; the worst rule (an equal share per inhabited hexagon) misplaces 42 %. **The error is spatially clustered, not noise**: Moran's I of the best rule's error is 0.62 (p = 0.001, 999 permutations; -0.0006 expected with no pattern). It misses people in 204 clustered hexagons around the centre (median 6.9 km from the main square; 882,488 residents, the rule puts 595,703) and over-allocates in 237 on the fringe (median 15.3 km); shuffling the same errors yields 30 and 49. Small denominators make some percentages noisy: 53,887 people (2.6 %) live in the 678 hexagons where at least one 95 % Wilson interval is wider than 20 points, and dropping them moves the socioeconomic quintile table by at most 1.3 points. A five-indicator socioeconomic index (Cronbach's alpha 0.73) is cut into population quintiles.
<!-- cifras-ingles:fin -->

> **Datos reales.** Todas las cifras salen de las fichas resumen del
> [geoportal del Censo 2024](https://geoportal.ine.gob.bo) (Instituto Nacional de Estadística de Bolivia),
> agregadas por hexágono. Es una **elaboración propia, no oficial**: para un uso institucional, validar con
> las plataformas del INE. Los hexágonos que el INE no publica (por tener muy poca gente) **no se
> reconstruyen**: se suman hacia arriba o quedan sin dato (ver [Método](docs/metodo.md#2-el-secreto-estadístico-se-respeta-extraerpy)).

**Unidades.** Personas, hogares y km²; hexágonos H3 de **resolución 8** (~0,74 km², unos 460 m de lado).
Hogar = vivienda particular con personas presentes, como en la ficha del INE.

## El caso

Un modelo de ubicación (dónde abrir una farmacia, un supermercado o una sucursal) reparte la demanda por
hexágono, y la demanda empieza por cuánta gente vive en cada uno. El INE publica el total de cada municipio,
pero la población por manzano está detrás de un geoportal que entrega una ficha en Excel por consulta. Lo
habitual es saltearlo y repartir el total con una regla: por área, por cantidad de manzanos o con una
densidad que cae con la distancia al centro, como la ciudad simulada del
[geomodelo-retail](https://github.com/nicolas-miranda-b/geomodelo-retail).

Este repositorio baja el censo **por hexágono H3** en los seis municipios del área metropolitana, **sin
romper el secreto estadístico**, lo valida contra el total oficial y lo convierte en una tabla lista para un
modelo de ubicación (población, hogares, 11 indicadores y un índice de nivel socioeconómico). Con esa tabla
mide tres cosas: **cuánta gente queda en el hexágono equivocado** con cada regla, **dónde** se concentra el
error (I de Moran y LISA) y **qué porcentajes por hexágono son demasiado ruidosos** para usarlos solos.

## Respuesta

<!-- cifras:inicio -->
**2.062.326 personas** en los 6 municipios del área metropolitana, en 35.279 manzanos y 1.933 hexágonos H3 de resolución 8. La tabla cubre al **99,90 %** de esa gente: 1.583 hexágonos con su propia ficha del INE, 113 estimados a partir de un grupo y 237 sin dato (2.163 personas que el INE no publica a esa escala).

**Sin el censo por manzano, la mejor regla barata deja al 21 % de la gente en el hexágono equivocado.** Es «por cantidad de manzanos»: el total oficial de cada municipio, repartido entre sus hexágonos según sus manzanos. De los 20 hexágonos más poblados acierta 2. Si en vez del total de cada municipio se reparte uno solo para los 6, el error sube a 27 %. La regla de la ciudad simulada del [geomodelo-retail](https://github.com/nicolas-miranda-b/geomodelo-retail) (densidad que cae con la distancia al centro) mueve al 33 % y acierta 0 de 20. Sumando a hexágonos de ~5 km² el error de la mejor regla baja a 18 %: sirve para comparar distritos, no para elegir una esquina.

**Dónde falla.** La regla no ve la densidad: pone gente de más en la periferia, donde hay loteos con muchos manzanos y pocas casas, y de menos en los barrios consolidados. Los tres hexágonos donde más se queda corta: sur, a 10,1 km del centro, con 11.430 personas según el censo y 2.716 según la regla; sureste, a 8,2 km del centro, con 7.871 personas según el censo y 3.546 según la regla; sureste, a 6,5 km del centro, con 7.966 personas según el censo y 3.848 según la regla.

**Para un modelo de ubicación** (como el de geomodelo-retail), la población por hexágono tiene que salir del censo: con la mejor regla, la mitad de los hexágonos tiene un error de población de más de 51 %. La tabla `outputs/hexagonos.csv` trae la población, los hogares, 11 indicadores y el nivel socioeconómico de cada hexágono, lista para cruzar con cualquier capa H3.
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
son públicos en el mismo geoportal, y la distancia al centro). El total oficial de **cada municipio** se
reparte entre **sus** hexágonos; un hexágono de borde recibe una parte de cada uno. Todas las reglas suman lo
mismo que el censo en los mismos hexágonos: el error es solo de ubicación. «Población mal ubicada» es la fracción de la gente que
habría que mover de hexágono para que el mapa de la regla coincida con el censo.

<!-- cifras-linea-base:inicio -->
| Regla | Población mal ubicada (res 8) | Acierto en los 20 más poblados | Correlación de rangos | Mal ubicada (res 7) | Mal ubicada (res 6) | Con un solo total (res 8) |
|---|---:|---:|---:|---:|---:|---:|
| Igual en cada hexágono habitado | 42 % | 1 de 20 | 0,40 | 36 % | 29 % | 52 % |
| Densidad que cae con la distancia al centro | 33 % | 0 de 20 | 0,67 | 27 % | 18 % | 35 % |
| **Por cantidad de manzanos** | 21 % | 2 de 20 | 0,87 | 18 % | 15 % | 27 % |
| Por área de los manzanos | 38 % | 0 de 20 | 0,64 | 31 % | 23 % | 46 % |
| Área de los manzanos × distancia al centro | 32 % | 0 de 20 | 0,75 | 25 % | 17 % | 34 % |

Comparación en los 1.583 hexágonos con ficha propia (368 a resolución 7, 99 a resolución 6). Cada municipio reparte su total oficial entre esos hexágonos (todos los totales por un mismo factor, para que sumen lo mismo que el censo ahí). La última columna es la referencia más floja: un solo total para los 6 municipios juntos.
<!-- cifras-linea-base:fin -->

![Población mal ubicada por regla y resolución](docs/img/linea_base.png)

De qué lado se equivoca cada regla depende de si usa la distancia al centro:

<!-- cifras-sesgo:inicio -->
| Personas de más (+) o de menos (−), por distancia a la plaza | 0 a 3 km | 3 a 6 km | 6 a 10 km | 10 a 15 km | 15 km o más |
|---|---:|---:|---:|---:|---:|
| Igual en cada hexágono habitado | −74.580 | −147.199 | −255.943 | +105.524 | +372.199 |
| Densidad que cae con la distancia al centro | +108.538 | +112.077 | −171.879 | −44.679 | −4.057 |
| **Por cantidad de manzanos** | −25.167 | −98.844 | −135.836 | +93.573 | +166.274 |
| Por área de los manzanos | −64.216 | −113.993 | −211.266 | +109.944 | +279.531 |
| Área de los manzanos × distancia al centro | +119.707 | +132.416 | −160.808 | −57.413 | −33.902 |

Las reglas no se equivocan todas del mismo lado. «Igual en cada hexágono habitado», «Por cantidad de manzanos» y «Por área de los manzanos» ponen gente de menos cerca del centro y de más lejos (el signo cambia a 10 km de la plaza). «Densidad que cae con la distancia al centro» y «Área de los manzanos × distancia al centro» ponen gente de más cerca del centro y de menos lejos (el signo cambia a 6 km de la plaza).
<!-- cifras-sesgo:fin -->

Sumar hexágonos ayuda, pero no alcanza: ver las columnas de resolución 7 y 6 de la primera tabla.

![Dónde se equivoca la mejor regla](docs/img/error_regla.png)

## Dónde falla la regla: el error se agrupa

Si el error de una regla fuera ruido, un hexágono donde sobra gente tendría vecinos donde sobra o falta por
igual. El **I de Moran** mide si los errores del mismo signo se juntan (≈ 0 sin patrón, cerca de 1 todo
agrupado) y el **I de Moran local (LISA)** dice dónde. Error = personas que pone la regla − personas del censo
(lo mismo que suma la «población mal ubicada»), en los hexágonos con ficha propia; vecinos = los hexágonos H3
que se tocan, con pesos estandarizados por fila; significancia por 999 permutaciones con semilla fija, al 5 %.
Implementación propia con numpy, probada contra un caso calculado a mano y contra datos al azar
([Método](docs/metodo.md#8-dónde-falla-la-regla-i-de-moran-y-lisa-espacialpy)). El mapa está al
[principio](#censo-2024-por-hexágono-cuánta-gente-queda-en-el-hexágono-equivocado-sin-el-censo-y-dónde).

<!-- cifras-autocorrelacion:inicio -->
| Regla | Mal ubicada (res 8) | I de Moran del error | z | Le sobra, agrupado (alto-alto) | Le falta, agrupado (bajo-bajo) |
|---|---:|---:|---:|---:|---:|
| Igual en cada hexágono habitado | 42 % | 0,72 | 42,1 | 266 | 264 |
| Densidad que cae con la distancia al centro | 33 % | 0,64 | 37,9 | 139 | 199 |
| **Por cantidad de manzanos** | 21 % | 0,62 | 36,3 | 237 | 204 |
| Por área de los manzanos | 38 % | 0,52 | 30,8 | 213 | 230 |
| Área de los manzanos × distancia al centro | 32 % | 0,50 | 29,5 | 126 | 194 |
| Sin patrón (los errores de la mejor regla, barajados) | | −0,0006 | 0 | 49 | 30 |

En los 1.570 hexágonos con ficha propia que tienen al menos un vecino (13 islas quedan fuera). Todas las reglas dan p = 0,001, el mínimo posible con 999 permutaciones: ninguna permutación se acerca al I observado. La última fila es la línea base de los clústeres: con una prueba por hexágono al 5 %, el azar solo ya marca algunos (promedio de 20 barajadas).

| Distancia a la plaza | Hexágonos | Le falta gente, agrupado | Le sobra, agrupado | Atípicos | No significativos |
|---|---:|---:|---:|---:|---:|
| 0 a 3 km | 37 | 16 | 0 | 3 | 18 |
| 3 a 6 km | 113 | 57 | 0 | 5 | 51 |
| 6 a 10 km | 219 | 88 | 3 | 5 | 123 |
| 10 a 15 km | 322 | 10 | 107 | 9 | 196 |
| 15 km o más | 879 | 33 | 127 | 4 | 715 |

Los 441 hexágonos de los dos clústeres juntan el 59 % del error absoluto de la regla. En el bajo-bajo viven 882.488 personas y la regla pone 595.703; en el alto-alto viven 167.500 y pone 400.039. A 15 km o más hay 33 hexágonos con falta agrupada, 33 de ellos en los otros municipios, que tienen su propio centro. Con el error relativo ((estimada − censo) / max(censo, 500)) en vez del error en personas, el I es 0,64 (p = 0,001): la conclusión no depende de la medida.
<!-- cifras-autocorrelacion:fin -->

«Le sobra, agrupado» (alto-alto): la regla pone gente de más en el hexágono y en sus vecinos. «Le falta,
agrupado» (bajo-bajo): pone de menos en los dos. «Atípicos»: un hexágono al revés que sus vecinos. Con una
prueba por hexágono al 5 %, algunos clústeres salen por azar: por eso la tabla trae la línea base de los mismos
errores barajados. Las distancias son a la plaza 24 de Septiembre en línea recta (no son los anillos viales).

## Nivel socioeconómico

Un índice con nombre y fórmula, no una caja negra: el promedio de cinco indicadores estandarizados (medias y
desvíos ponderados por población), cortado en quintiles de población. NSE 1 es el 20 % de la gente que vive
en los hexágonos de índice más bajo. Es una medida relativa dentro del área metropolitana, no un ingreso.

<!-- cifras-nse:inicio -->
Componentes: educación superior, caja de salud o seguro privado, internet en el hogar, gas por cañería, alcantarillado. Alfa de Cronbach 0,73; la menor correlación entre dos componentes es 0,21. Sacando cualquiera de los cinco, el orden de los hexágonos casi no cambia (correlación de rangos con el índice completo de 0,89 o más).

| NSE | Hexágonos | Personas | Educación superior | Caja o seguro privado | Internet | Gas por cañería | Alcantarillado | Se automedica o va a la farmacia sin receta |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 1.020 | 410.192 | 18 % | 10 % | 79 % | 9 % | 11 % | 47 % |
| 2 | 251 | 413.277 | 27 % | 13 % | 85 % | 28 % | 28 % | 50 % |
| 3 | 138 | 412.006 | 31 % | 15 % | 86 % | 31 % | 76 % | 51 % |
| 4 | 125 | 409.927 | 43 % | 20 % | 88 % | 35 % | 84 % | 46 % |
| 5 | 162 | 414.761 | 62 % | 33 % | 91 % | 48 % | 92 % | 39 % |

Cada celda es el cociente de las sumas del quintil (no el promedio de los hexágonos). La misma tabla, con numerador y denominador, está en `outputs/web/censo.json` (clave `quintiles`).
<!-- cifras-nse:fin -->

![Nivel socioeconómico por hexágono](docs/img/nse.png)

## Indicadores ruidosos

El censo cuenta a todos, así que no hay error de muestreo; pero un porcentaje sobre 40 personas se mueve
mucho con pocos casos. Para cada hexágono y cada uno de los cuatro porcentajes que muestra la página
(educación superior, caja o seguro privado, internet y automedicación) se calcula el **intervalo de Wilson al
95 %** con el numerador y el denominador de la ficha, y el indicador es **ruidoso** si el intervalo mide más
de 20 puntos. Solo se usan sumas que el INE publica: en los hexágonos estimados a partir de un grupo, el
intervalo es el del grupo ([Método](docs/metodo.md#9-indicadores-ruidosos-ruidopy)).

<!-- cifras-ruido:inicio -->
| Indicador | Denominador | Ancho mediano del intervalo | 1 de cada 10 hexágonos, más de | Hexágonos con más de 20 puntos |
|---|---|---:|---:|---:|
| Educación superior | personas de 19 años o más | 9,5 puntos | 27,3 puntos | 383 |
| Caja o seguro privado | personas | 6,0 puntos | 18,4 puntos | 146 |
| Internet | hogares | 14,8 puntos | 48,6 puntos | 671 |
| Se automedica | personas | 9,5 puntos | 28,8 puntos | 359 |

**678 de los 1.696 hexágonos con dato tienen al menos uno de los cuatro porcentajes ruidosos, pero ahí vive poca gente: 53.887 personas, el 2,6 %.** Incluye a los 113 de 113 hexágonos estimados a partir de un grupo: su intervalo es el del grupo entero (la ficha que el INE publica), no el de cada hexágono.

**Umbral: 20 puntos.** El salto más grande entre dos quintiles de NSE vecinos en estos cuatro indicadores es de 19,0 puntos: un intervalo más ancho que eso no deja saber ni en qué quintil está el hexágono.

**Sensibilidad.** Sacando los hexágonos ruidosos de las sumas (sin cambiar el quintil de nadie), la tabla por quintil se mueve como mucho 1,26 puntos (internet, NSE 1); 3 de sus 30 celdas cambian al redondear al entero. La tabla no depende de ellos: pesan poco en sumas de 410.000 personas o más.
<!-- cifras-ruido:fin -->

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

## Para quien hace la página: `outputs/web/censo.json`

Un solo JSON, compacto (sin espacios), que `make reproducir` regenera. Es un contrato: las claves de la
primera versión no cambian de tipo (`version` sigue en 1) y todo lo nuevo es aditivo. Los valores de `est`,
`cl`, `linea_base` y `autocorrelacion` sí cambiaron una vez, por una corrección: salían de repartir un solo
total entre los seis municipios y ahora cada municipio reparte el suyo. Los
porcentajes van en puntos (0 a 100) y `null` es «sin dato».

| Clave | Tipo | Qué es |
|---|---|---|
| `version`, `aviso`, `centro`, `resolucion`, `regla_mapa` | `number`, `string`, `[lat, lon]`, `number`, `string` | Como antes |
| `reglas` | `{clave, nombre, descripcion}[]` | Las cinco reglas de reparto |
| `resumen` | objeto | Lo mismo que `outputs/resumen.json`: cobertura, coherencia, NSE, línea base (con `mal_ubicada_un_total`, la referencia de un solo total, y `sesgo_por_banda`, las personas de más o de menos por distancia) y, **nuevo**, `autocorrelacion` y `ruido` (abajo) |
| `hexagonos[]` | objeto | Un hexágono por fila: `h3`, `f` (`"h"` ficha propia, `"g"` grupo, `"s"` sin dato), `pob`, `dens`, `nse` (1 a 5), `sup`, `seg`, `int`, `auto` (%), `est` (población según la regla del mapa) |
| `hexagonos[].ic` | `number[8] \| null` | **Nuevo.** Intervalo de Wilson al 95 %, en % entero: `[sup_bajo, sup_alto, seg_bajo, seg_alto, int_bajo, int_alto, auto_bajo, auto_alto]`. `null` en `sin_dato`; en `"g"` es el del grupo |
| `hexagonos[].r` | `0 \| 1 \| null` | **Nuevo.** 1 si alguno de los cuatro intervalos mide más que `resumen.ruido.umbral_pp` (decidido sin redondear) |
| `hexagonos[].cl` | `"AA" \| "BB" \| "AB" \| "BA" \| "ns" \| null` | **Nuevo.** Clúster LISA del error de `regla_mapa`; `null` fuera del análisis (sin ficha propia o sin vecinos) |
| `clusteres` | `{[código]: string}` | **Nuevo.** Qué quiere decir cada código de `cl` |
| `quintiles.indicadores[]` | `{clave, nombre, descripcion, numerador: string[], denominador, definicion_denominador}` | **Nuevo.** Las seis columnas de la tabla por quintil del README, en orden |
| `quintiles.filas[]` | `{nse, hexagonos, personas, valores: {[clave]: {pct, num, den}}}` | **Nuevo.** La tabla del README: `pct` = 100 × `num` / `den`, con las sumas del quintil (no promediar hexágonos) |
| `quintiles.nota` | `string` | Cómo se calcula |
| `resumen.autocorrelacion` | objeto | **Nuevo.** `regla`, `moran_i`, `esperado`, `p`, `z`, `permutaciones`, `semilla`, `hexagonos`, `islas`, `clusteres.{AA,BB,AB,BA}.{hexagonos, personas_censo, personas_regla, distancia_mediana_km}`, `bb_lejos_otros_municipios`, `clusteres_azar`, `bandas[]` (`desde_km`, `hasta_km`, `hexagonos`, `AA`, `BB`, `AB`, `BA`, `ns`), `relativo`, `por_regla[]` (`clave`, `moran_i`, `p`, `z`, `aa`, `bb`) |
| `resumen.ruido` | objeto | **Nuevo.** `umbral_pp`, `hexagonos`, `personas`, `hexagonos_ruidosos`, `personas_ruidosos`, `por_indicador.{sup,seg,int,auto}.{ruidosos, ancho_mediano_pp, ancho_p90_pp}`, `salto_max_quintiles_pp`, `sensibilidad_quintiles` |

Gráficas sugeridas: el mapa LISA como **capa** del mapa del censo (color por `cl`, gris para `"ns"`, tooltip con
`pob` y `est`), y la tabla por quintil **leída de `quintiles`** en vez de recalcularla en el navegador. En el
tooltip de un porcentaje, el intervalo de `ic` y una marca si `r` es 1.

## Condiciones de uso del INE

El [aviso legal del portal del Censo 2024](https://cpv2024.ine.gob.bo/index.php/aviso-legal-y-terminos-de-uso/)
(actualizado el 25-ago-2025, leído el 28-dic-2026) alcanza a cualquier sistema del dominio `*.ine.gob.bo`,
incluido el geoportal de donde salen estos datos. Lo que importa para este repositorio:

* **Descarga automática.** Prohíbe interferir con el funcionamiento del sitio, «incluyendo, entre otros, hackeo,
  introducción de virus o scraping no autorizado». Qué cuenta como «no autorizado» lo define el INE. `make extraer`
  hace consultas automáticas: antes de correrlo, consultar al INE. Las cifras de este repositorio se reproducen sin
  ese paso.
* **Uso comercial.** No permite usar los datos con fines comerciales «sin autorización previa del INE o sin
  respetar la fuente y contexto originales».
* **Dato por manzano.** Los datos son oficiales hasta el nivel de municipio; «a nivel comunidad o manzana tienen
  carácter referencial». Las cifras por hexágono se arman con manzanos, así que también son referenciales.
* **Cita.** Pide mencionar la fuente e identificar qué son cálculos propios (ver [Licencia](#licencia)).

## Límites

* **Dato referencial.** El INE da por oficial el dato hasta el municipio; por manzano es referencial. Lo mismo
  vale para estas cifras por hexágono: sirven para comparar zonas, no para certificar una población.
* **Centroide, no área.** Un manzano entero va al hexágono que contiene su centroide. Un manzano grande que
  cruza el borde de un hexágono queda de un solo lado.
* **Los grupos son estimaciones.** Los hexágonos `grupo_r7` reparten la ficha de su grupo según el área de
  sus manzanos: suman bien, pero cada uno por separado es una estimación.
* **Sin dato no es cero.** Los hexágonos `sin_dato` tienen gente que el INE no publica a esa escala; su
  total está en la conciliación, no en el mapa.
* **Indicadores de una ficha pequeña.** Un porcentaje de un hexágono con 60 personas es ruidoso (ver
  [Indicadores ruidosos](#indicadores-ruidosos)). Para ordenar zonas conviene descartar los marcados como
  ruidosos o sumar a resolución 7. El intervalo de Wilson es optimista: supone personas independientes, y
  las de un mismo hogar se parecen.
* **Clústeres con muchas pruebas.** LISA hace una prueba por hexágono; al 5 % algunos salen por azar (la
  tabla trae cuántos). El I global es una sola prueba y no tiene ese problema.
* **Corte de la descarga.** El geoportal puede corregir sus datos. `make extraer` vuelve a bajar lo que no
  está en `data/crudo/`; para rehacer todo, borrar esa carpeta.

## Cómo reproducir

```bash
python -m venv .venv && source .venv/bin/activate   # Python 3.12
make instalar
make check        # ruff, formato, mypy estricto y pytest
make reproducir   # build + report + export-web desde data/: cifras, figuras y README (sin red)
make extraer      # opcional, con red: leer antes «Condiciones de uso del INE» (~30 min, 1 consulta por segundo)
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
| `src/censo/indicadores.py` | Indicadores por hexágono, NSE y la tabla por quintil (una sola función para el README y la web) |
| `src/censo/linea_base.py` | Reglas de reparto y sus errores contra el censo |
| `src/censo/espacial.py` | Vecinos H3, I de Moran global y local (LISA) con permutaciones, en numpy |
| `src/censo/ruido.py` | Intervalo de Wilson por hexágono y la marca de indicador ruidoso |
| `src/censo/figuras.py`, `reporte.py`, `salidas.py`, `web.py` | Figuras, bloques del README, tablas y JSON para la página |
| `docs/metodo.md` | El método completo |
| `tests/` | Pruebas, incluida una con un geoportal falso que verifica que nunca se resta lo publicado |

## Licencia

El código es MIT ([LICENSE](LICENSE)). Los datos son del Instituto Nacional de Estadística de Bolivia, Censo
de Población y Vivienda 2024; las tablas de `data/` y `outputs/` son una elaboración propia a partir de ellos,
no una publicación oficial del INE, y la licencia MIT no se extiende a ellos: valen las
[condiciones del INE](#condiciones-de-uso-del-ine). Al reutilizarlas, citar: «Fuente: INE, Censo de Población y Vivienda
2024. Elaboración propia por hexágono H3».
