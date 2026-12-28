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
reintenta con espera creciente (5, 10, 20 s) si el servidor falla o pide bajar el ritmo. La primera
descarga completa del área metropolitana son unas 2.030 consultas, más una de validación por cada
conjunto que no se publica.

**Condiciones de uso.** El
[aviso legal del INE](https://cpv2024.ine.gob.bo/index.php/aviso-legal-y-terminos-de-uso/) alcanza a todo
`*.ine.gob.bo`: prohíbe el «scraping no autorizado», pide autorización previa para el uso comercial de los
datos y aclara que el dato por comunidad o manzana «tiene carácter referencial» (es oficial hasta el
municipio). Qué cuenta como «no autorizado» lo define el INE: hay que consultarlo antes de correr
`make extraer`. El resto del repositorio trabaja sin red, desde las tablas versionadas.

## 2. El secreto estadístico se respeta (`extraer.py`)

El geoportal no publica la ficha de un conjunto con muy poca gente: en ese caso contesta con un
mensaje en vez del Excel. Como un error cualquiera también llega sin Excel, el cliente pregunta en la
consulta de validación si ese conjunto se publica. Solo si la respuesta es que no, lo registra como «no
publicado», y **no guarda nada de lo que diga del conjunto**. Un límite de ritmo se espera y se reintenta;
cualquier otra respuesta corta la descarga sin dejar nada guardado de ese conjunto.

La tabla versionada se bajó con una versión anterior del cliente, sin esa confirmación: tomaba como «no
publicado» cualquier mensaje. No se puede descartar que alguno de los 350 hexágonos sin ficha propia haya sido
un error. El efecto es chico: entre todos juntan 3.041 personas de 2.062.326.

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

* son 1.933 fichas en vez de las 35.279 que haría falta manzano por manzano;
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

Sin las fichas por hexágono, lo habitual es tomar el total de cada municipio y repartirlo
entre sus hexágonos con una regla. Se comparan cinco, todas con datos que se tienen sin el censo por manzano:

| Regla | Peso de cada hexágono |
|---|---|
| Igual en cada hexágono habitado | 1 si tiene al menos un manzano del municipio |
| Densidad que cae con la distancia al centro | exp(−d / 6 km), la regla de la ciudad simulada del geomodelo-retail |
| Por cantidad de manzanos | número de manzanos del municipio |
| Por área de los manzanos | m² amanzanados del municipio |
| Área de los manzanos × distancia al centro | m² amanzanados × exp(−d / 6 km) |

Cada municipio reparte **su propio total** oficial entre sus hexágonos con ficha propia. Los totales se
escalan por un mismo factor (gente en esos hexágonos / total oficial, 0,9985) para que cada regla sume lo
mismo que el censo: así el error es solo de ubicación. Un hexágono de borde recibe de cada uno de sus
municipios: en las reglas de manzanos y de área, según los manzanos o los m² de cada uno; en las otras
dos, su peso se divide según la parte de sus manzanos que es de cada municipio.

Como referencia se calcula también el reparto de **un solo total** para los seis municipios juntos. Es una
regla más floja, porque no usa que el INE publica el total de cada uno, y con ella todas las reglas se
equivocan más (última columna de la tabla del README).

El error se mide con:

* **población mal ubicada** = ½ Σ |estimada − censo| / Σ censo: la fracción de la gente que habría
  que mover de hexágono para que el mapa estimado coincida con el censo (índice de disimilitud);
* **acierto en los 20 más poblados**: de los 20 hexágonos con más gente según el censo, cuántos
  están entre los 20 primeros de la regla;
* **correlación de rangos** (Spearman) y **error mediano** por hexágono.

El **lado del error** se mide con el sesgo por distancia: la suma de (estimada − censo) en cada banda de
distancia a la plaza (0, 3, 6, 10 y 15 km). La frase del README («de menos cerca del centro y de más lejos» o
al revés) la escribe `reporte.frase_sesgo` según el signo de cada banda, regla por regla.

La **sensibilidad a la escala** repite todo sumando los hexágonos a resolución 7 (~5 km²) y 6
(~36 km²): un distrito entero se estima mejor que un barrio.

## 8. Dónde falla la regla: I de Moran y LISA (`espacial.py`)

La «población mal ubicada» dice cuánto se equivoca una regla, no dónde. Para saber si falla al azar
o en zonas enteras se mide la **autocorrelación espacial de su error**.

* **Error.** e = personas que pone la regla − personas del censo, en cada hexágono con ficha propia
  (resolución 8). Es la cantidad que suma el índice de disimilitud (½ Σ |e| / Σ censo), así que el
  mapa de clústeres explica directamente la cifra principal. Un error relativo daría el mismo peso a
  un hexágono de 20 personas que a uno de 8.000; se informa como sensibilidad con un piso:
  e / max(censo, 500).
* **Vecinos.** Contigüidad H3: los hasta 6 hexágonos de `h3.grid_disk(h, 1)` que también están en el
  análisis. Pesos estandarizados por fila (cada vecino pesa 1/k). Un hexágono sin vecinos (isla) queda
  fuera.
* **I global.** Con z = e − media(e): I = Σᵢ zᵢ (Wz)ᵢ / Σᵢ zᵢ². Bajo aleatoriedad, E[I] = −1/(n − 1).
* **I local (LISA).** Iᵢ = zᵢ (Wz)ᵢ / m₂, con m₂ = Σ z² / n. «Alto-alto» (AA): zᵢ > 0 y (Wz)ᵢ > 0, la
  regla pone gente de más en el hexágono y en sus vecinos; «bajo-bajo» (BB): los dos negativos;
  «AB» y «BA», atípicos.
* **Inferencia.** 999 permutaciones con semilla fija. Para el global se permutan los errores entre los
  hexágonos. Para el local, permutación condicional: con zᵢ fijo, sus k vecinos se sortean entre los
  otros n − 1 (las mismas posiciones sorteadas para todos los hexágonos, como hace `esda`). El p es
  el pseudo p de una cola en la dirección de lo observado: (simulaciones al menos tan extremas + 1) /
  (999 + 1). La significancia se decide contando simulaciones (enteros) y comparando flotantes con
  una tolerancia de 10⁻⁹ desvíos, para que un último bit distinto entre Windows y Linux no cambie un
  hexágono de clúster.
* **Líneas base.** El I esperado sin patrón; el mismo análisis con las otras cuatro reglas; y, para
  los clústeres, los mismos errores barajados 20 veces entre los hexágonos (con una prueba por
  hexágono al 5 %, el azar solo ya marca algunos).
* **Pruebas.** `tests/test_espacial.py` compara el I global y local con un caso de 4 celdas en línea
  calculado a mano, verifica que con datos al azar el I promedio queda en −1/(n − 1) y que el
  resultado no depende de la semilla en lo que importa.

Implementación propia con numpy en vez de `pysal`/`esda`: el análisis necesita una sola matriz de
pesos y dos estadísticos, y así no entra una dependencia pesada.

## 9. Indicadores ruidosos (`ruido.py`)

El censo cuenta a todos: no hay error de muestreo. Pero si un porcentaje por hexágono se usa como la
propensión del barrio (para ordenar zonas o alimentar un modelo), uno calculado sobre 40 personas
cambia mucho con dos casos más o menos. Se mide con el **intervalo de Wilson al 95 %** de la
proporción x / n, con x y n de la ficha: no se sale de [0, 1] y no colapsa cuando x = 0 o x = n.

* **Qué indicadores.** Los cuatro que muestra la página: educación superior (sobre personas de 19
  años o más), caja o seguro privado (sobre personas), internet (sobre hogares) y automedicación
  (sobre personas).
* **Umbral.** Un indicador es ruidoso si el intervalo mide más de 20 puntos; un hexágono, si alguno
  de los cuatro lo es. 20 puntos es más que el salto más grande entre dos quintiles de NSE vecinos
  en esos cuatro indicadores (el README da la cifra): con un intervalo así, el hexágono no se puede
  ubicar ni en su quintil. El ancho se compara redondeado a centésimas de punto.
* **Grupos.** Un hexágono `grupo_r7` tiene valores repartidos desde la ficha de su grupo. Su
  intervalo es el del grupo: se suman los valores de los hexágonos del grupo, que devuelven el conteo
  publicado de la ficha del grupo. No se desagrega nada.
* **Secreto estadístico.** Solo numeradores y denominadores que el INE publica en una ficha; nada
  se resta ni se combina para despejar un valor que el INE no publica.
* **Supuestos.** El intervalo es optimista: supone personas independientes, y las de un mismo hogar
  se parecen (el denominador efectivo es menor).
* **Sensibilidad.** La tabla por quintil se recalcula sin los hexágonos ruidosos (sin cambiar el
  quintil de nadie) y se informa el cambio máximo.

## 10. Reproducibilidad

`make extraer` es lo único que usa la red. `make reproducir` (build + report + export-web) lee las
tablas versionadas de `data/`. El único azar son las permutaciones del I de Moran, con semilla fija
(`espacial.SEMILLA`) y un generador de numpy (PCG64) que da la misma secuencia en todas las
plataformas. El CI lo corre en cada cambio y verifica que `outputs/` y el README salgan iguales
(`git diff --exit-code`).
