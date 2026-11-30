# Método

Cómo se pasa del geoportal del Censo 2024 a una tabla por hexágono, qué se valida y cómo se mide
el error de repartir la población sin el censo. Cada sección dice en qué módulo está.

## 1. La fuente: el geoportal del INE (`ine.py`)

El [geoportal del Censo de Población y Vivienda 2024](https://geoportal.ine.gob.bo) es público y
no pide registro. Abre una sesión anónima y ofrece, para cualquier municipio:

| Consulta | Qué devuelve |
|---|---|
| `mapa/buscarDepMun` | departamentos y municipios por nombre, con su código |
| `selecccion/depMunSeleccionadoPoligono` | los manzanos (y comunidades) del municipio: código, nombre y polígono GeoJSON |
| `generar-excel` | la **ficha resumen** en Excel de un conjunto de manzanos: 16 tablas (edad, educación, salud, seguro, ocupación, actividad, vivienda, servicios, TIC) |
| `ficha-tecnica/verificar-validar` | si el conjunto llega a la cantidad mínima de personas que fija el INE, y cuántas personas y viviendas tiene |

El cliente hace una consulta por vez con una pausa de 1 segundo, renueva la sesión cuando vence y
reintenta con espera creciente (5, 10, 20 s) si el servidor falla. La primera descarga completa
del área metropolitana son unas 1.500 consultas.

## 2. El secreto estadístico se respeta (`extraer.py`)

El geoportal no publica la ficha de un conjunto con muy poca gente: en ese caso contesta con un
mensaje en vez del Excel. El cliente lo registra como «no publicado» y **no guarda nada de lo que
diga el mensaje**.

Para los hexágonos no publicados hay una sola operación permitida: **sumar hacia arriba**. Los
hexágonos no publicados de un mismo padre H3 de resolución 7 (~5 km²) se piden juntos, como un
conjunto nuevo. Si el INE publica ese grupo, su total se reparte entre sus hexágonos según el área
de sus manzanos, y esos hexágonos quedan marcados `fuente = grupo_r7`: son una estimación, no un
dato. Si tampoco se publica, quedan `sin_dato`.

Lo que **no** se hace: pedir un conjunto que mezcle manzanos publicados y no publicados y restarle
lo publicado. Esa resta reconstruiría exactamente lo que el INE decidió no publicar. Un grupo de
este repositorio solo contiene hexágonos no publicados, así que ninguna combinación de fichas
publicadas aquí permite despejar uno de ellos. `tests/test_extraer.py` lo verifica con un
geoportal falso.

## 3. Del manzano al hexágono (`geometria.py`, `extraer.py`)

Cada manzano va al hexágono H3 de **resolución 8** (~0,74 km², unos 460 m de lado) que contiene
su centroide. El centroide y el área salen del polígono con la fórmula del área de Gauss
(*shoelace*) en una proyección equirectangular local: a la escala de un manzano el error de área es
de orden 0,01 %. Los agujeros restan y la orientación de los anillos no importa.

La ficha se pide **por hexágono**, con todos los manzanos cuyo centroide cae adentro, aunque sean de
municipios distintos (los hexágonos de borde). Así:

* son unas 1.400 consultas en vez de las 37.000 que haría falta manzano por manzano;
* casi todos los hexágonos superan solos el mínimo del INE;
* cada valor de la tabla es **una ficha del INE**, no una suma hecha aquí.

Las respuestas quedan en `data/crudo/` con el nombre del hexágono y una huella (SHA-1 de los
códigos ordenados) del conjunto exacto pedido. Si la descarga se corta, `make extraer` sigue donde
quedó; si un hexágono gana manzanos (porque se agregó un municipio), se vuelve a pedir.

## 4. La ficha se lee por etiqueta (`ficha.py`)

La ficha es una hoja con dos columnas de tablas. El lector no usa celdas fijas: recorre cada
columna, reconoce el encabezado de cada tabla por su texto normalizado (sin tildes, sin notas al
pie) y cada fila por su etiqueta. La variable se llama `<tabla>__<fila>`, por ejemplo
`edad__de_0_a_19` o `tenencia__alquilada`: 111 variables por ficha. Si el INE agrega una tabla que
el lector no conoce, falla en vez de inventar un nombre.

## 5. Validación (`validacion.py`)

* **Cobertura**: hexágonos y personas con ficha propia, de un grupo o sin dato. Las personas sin dato
  no se estiman: son la diferencia contra el total oficial.
* **Conciliación**: la suma de la tabla contra el total que el geoportal da para *todos* los
  manzanos de cada municipio (consulta `verificar-validar`).
* **Coherencia interna**: cada ficha cuenta a las mismas personas en cinco tablas (edad, seguro,
  a dónde acude, nacimiento, residencia) y a los mismos hogares en ocho (tenencia, electricidad,
  agua, desagüe, cocina, basura, TIC y viviendas con personas presentes). En cada hexágono con
  ficha propia esos totales tienen que ser iguales.

## 6. Indicadores y nivel socioeconómico (`indicadores.py`)

Cada indicador es un cociente de dos variables de la misma ficha, así que no depende del tamaño
del hexágono (por ejemplo, hogares con internet / hogares).

El **índice de nivel socioeconómico (NSE)** es el promedio de cinco indicadores estandarizados:

| Componente | Numerador / denominador |
|---|---|
| Educación superior | personas de 19 años o más con educación superior / personas de 19 años o más |
| Caja de salud o seguro privado | personas con caja o seguro privado / personas |
| Internet | hogares con internet fijo o móvil / hogares |
| Gas por cañería | hogares que cocinan con gas por cañería / hogares |
| Alcantarillado | hogares con desagüe a la red / hogares |

La media y el desvío de cada componente se ponderan por población (un hexágono de 5.000 personas
pesa más que uno de 50). El índice se corta en **quintiles de población**: NSE 1 es el 20 % de la
gente que vive en los hexágonos de índice más bajo. No es un ingreso: es una medida relativa dentro
del área metropolitana.

Para saber si el índice mide una sola cosa se informan el **alfa de Cronbach** de los cinco
componentes, la menor correlación entre dos de ellos y la **estabilidad**: la correlación de rangos
(Spearman) entre el índice completo y el índice sin cada componente. Si sacar uno cambia mucho el
orden, ese componente manda demasiado.

## 7. Línea base: repartir la población sin el censo (`linea_base.py`)

Sin las fichas por hexágono, lo habitual es tomar el total del municipio y repartirlo con una
regla. Se comparan cinco, todas con datos que se tienen sin el censo por manzano:

| Regla | Peso de cada hexágono |
|---|---|
| Igual en cada hexágono habitado | 1 si tiene al menos un manzano |
| Densidad que cae con la distancia al centro | exp(−d / 6 km), la regla de la ciudad simulada del geomodelo-retail |
| Por cantidad de manzanos | número de manzanos |
| Por área de los manzanos | m² amanzanados |
| Área de los manzanos × distancia al centro | m² amanzanados × exp(−d / 6 km) |

Cada regla reparte **el mismo total** que el censo entre los **mismos hexágonos** (los que tienen
ficha propia), así que el error es solo de ubicación. Se mide con:

* **población mal ubicada** = ½ Σ |estimada − censo| / Σ censo: la fracción de la gente que habría
  que mover de hexágono para que el mapa estimado coincida con el censo (índice de disimilitud);
* **acierto en los 20 más poblados**: de los 20 hexágonos con más gente según el censo, cuántos
  están entre los 20 primeros de la regla;
* **correlación de rangos** (Spearman) y **error mediano** por hexágono.

La **sensibilidad a la escala** repite todo sumando los hexágonos a resolución 7 (~5 km²) y 6
(~36 km²): un distrito entero se estima mejor que un barrio.

## 8. Reproducibilidad

`make extraer` es lo único que usa la red. `make reproducir` (build + report + export-web) lee las
tablas versionadas de `data/` y no tiene azar: el CI lo corre en cada cambio y verifica que
`outputs/` y el README salgan iguales (`git diff --exit-code`).
