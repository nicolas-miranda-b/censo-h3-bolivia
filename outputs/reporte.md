# Censo 2024 por hexágono: reporte

## En cifras

| Qué se midió | Resultado | Contra qué |
|---|---|---|
| Personas y hexágonos | **2.062.326** personas en **1.933** hexágonos H3 de resolución 8 (6 municipios, 35.279 manzanos) | Total oficial del geoportal |
| Cobertura | **99,90 %** del total oficial; 2.163 personas en 237 hexágonos que el INE no publica | Sin reconstruir nada que el INE reserva |
| Gente en el hexágono equivocado, mejor regla («por cantidad de manzanos») | **21 %** (unas 439.000 personas) | Peor regla («igual en cada hexágono habitado»): 42 % |
| I de Moran del error de la mejor regla | **0,62** (p = 0,001, 999 permutaciones) | Sin patrón: −0,0006; peor regla: 0,72 |
| Dónde se concentra | Le **falta** gente en **204** hexágonos agrupados a 6,9 km de la plaza (mediana): 882.488 personas, la regla pone 595.703. Le **sobra** en **237** a 15,3 km | Con los mismos errores al azar: 30 y 49 hexágonos |
| Gente en hexágonos con indicadores ruidosos | **53.887** personas (2,6 %) en **678** de 1.696 hexágonos con dato | Ruidoso = intervalo de Wilson al 95 % de más de 20 puntos; sin ellos la tabla por quintil se mueve 1,3 puntos como mucho |

## Respuesta

**2.062.326 personas** en los 6 municipios del área metropolitana, en 35.279 manzanos y 1.933 hexágonos H3 de resolución 8. La tabla cubre al **99,90 %** de esa gente: 1.583 hexágonos con su propia ficha del INE, 113 estimados a partir de un grupo y 237 sin dato (2.163 personas que el INE no publica a esa escala).

**Sin el censo por manzano, la mejor regla barata deja al 21 % de la gente en el hexágono equivocado.** Es «por cantidad de manzanos»: el total oficial de cada municipio, repartido entre sus hexágonos según sus manzanos. De los 20 hexágonos más poblados acierta 2. Si en vez del total de cada municipio se reparte uno solo para los 6, el error sube a 27 %. La regla de la ciudad simulada del [geomodelo-retail](https://github.com/nicolas-miranda-b/geomodelo-retail) (densidad que cae con la distancia al centro) mueve al 33 % y acierta 0 de 20. Sumando a hexágonos de ~5 km² el error de la mejor regla baja a 18 %: sirve para comparar distritos, no para elegir una esquina.

**Dónde falla.** La regla no ve la densidad: pone gente de más en la periferia, donde hay loteos con muchos manzanos y pocas casas, y de menos en los barrios consolidados. Los tres hexágonos donde más se queda corta: sur, a 10,1 km del centro, con 11.430 personas según el censo y 2.716 según la regla; sureste, a 8,2 km del centro, con 7.871 personas según el censo y 3.546 según la regla; sureste, a 6,5 km del centro, con 7.966 personas según el censo y 3.848 según la regla.

**Para un modelo de ubicación** (como el de geomodelo-retail), la población por hexágono tiene que salir del censo: con la mejor regla, la mitad de los hexágonos tiene un error de población de más de 51 %. La tabla `outputs/hexagonos.csv` trae la población, los hogares, 11 indicadores y el nivel socioeconómico de cada hexágono, lista para cruzar con cualquier capa H3.

## Datos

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

## Validación

* **Conciliación.** La tabla suma 2.060.163 personas; el geoportal da 2.062.326 para todos los manzanos de los 6 municipios. Faltan 2.163 (0,10 %): la gente de los hexágonos sin dato.
* **Personas.** En los 1.583 hexágonos con ficha propia, las tablas de edad, a dónde acude, lugar de nacimiento y residencia habitual cuentan a las mismas personas en 1.583 de 1.583.
* **Hogares.** Las ocho tablas de hogares (tenencia, electricidad, agua, desagüe, cocina, basura, TIC y viviendas con personas presentes) coinciden en 1.583 de 1.583.
* **Seguro de salud.** Su tabla no cuenta a quienes residen habitualmente en el exterior (nota 1 de la ficha): nunca supera al total de edad y en conjunto tiene 0,92 % menos personas. Por eso el indicador de seguro se calcula sobre su propio total.

## Línea base

| Regla | Población mal ubicada (res 8) | Acierto en los 20 más poblados | Correlación de rangos | Mal ubicada (res 7) | Mal ubicada (res 6) | Con un solo total (res 8) |
|---|---:|---:|---:|---:|---:|---:|
| Igual en cada hexágono habitado | 42 % | 1 de 20 | 0,40 | 36 % | 29 % | 52 % |
| Densidad que cae con la distancia al centro | 33 % | 0 de 20 | 0,67 | 27 % | 18 % | 35 % |
| **Por cantidad de manzanos** | 21 % | 2 de 20 | 0,87 | 18 % | 15 % | 27 % |
| Por área de los manzanos | 38 % | 0 de 20 | 0,64 | 31 % | 23 % | 46 % |
| Área de los manzanos × distancia al centro | 32 % | 0 de 20 | 0,75 | 25 % | 17 % | 34 % |

Comparación en los 1.583 hexágonos con ficha propia (368 a resolución 7, 99 a resolución 6). Cada municipio reparte su total oficial entre esos hexágonos (todos los totales por un mismo factor, para que sumen lo mismo que el censo ahí). La última columna es la referencia más floja: un solo total para los 6 municipios juntos.

| Personas de más (+) o de menos (−), por distancia a la plaza | 0 a 3 km | 3 a 6 km | 6 a 10 km | 10 a 15 km | 15 km o más |
|---|---:|---:|---:|---:|---:|
| Igual en cada hexágono habitado | −74.580 | −147.199 | −255.943 | +105.524 | +372.199 |
| Densidad que cae con la distancia al centro | +108.538 | +112.077 | −171.879 | −44.679 | −4.057 |
| **Por cantidad de manzanos** | −25.167 | −98.844 | −135.836 | +93.573 | +166.274 |
| Por área de los manzanos | −64.216 | −113.993 | −211.266 | +109.944 | +279.531 |
| Área de los manzanos × distancia al centro | +119.707 | +132.416 | −160.808 | −57.413 | −33.902 |

Las reglas no se equivocan todas del mismo lado. «Igual en cada hexágono habitado», «Por cantidad de manzanos» y «Por área de los manzanos» ponen gente de menos cerca del centro y de más lejos (el signo cambia a 10 km de la plaza). «Densidad que cae con la distancia al centro» y «Área de los manzanos × distancia al centro» ponen gente de más cerca del centro y de menos lejos (el signo cambia a 6 km de la plaza).

## Dónde falla la regla: autocorrelación espacial del error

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

## Nivel socioeconómico

Componentes: educación superior, caja de salud o seguro privado, internet en el hogar, gas por cañería, alcantarillado. Alfa de Cronbach 0,73; la menor correlación entre dos componentes es 0,21. Sacando cualquiera de los cinco, el orden de los hexágonos casi no cambia (correlación de rangos con el índice completo de 0,89 o más).

| NSE | Hexágonos | Personas | Educación superior | Caja o seguro privado | Internet | Gas por cañería | Alcantarillado | Se automedica o va a la farmacia sin receta |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 1.020 | 410.192 | 18 % | 10 % | 79 % | 9 % | 11 % | 47 % |
| 2 | 251 | 413.277 | 27 % | 13 % | 85 % | 28 % | 28 % | 50 % |
| 3 | 138 | 412.006 | 31 % | 15 % | 86 % | 31 % | 76 % | 51 % |
| 4 | 125 | 409.927 | 43 % | 20 % | 88 % | 35 % | 84 % | 46 % |
| 5 | 162 | 414.761 | 62 % | 33 % | 91 % | 48 % | 92 % | 39 % |

Cada celda es el cociente de las sumas del quintil (no el promedio de los hexágonos). La misma tabla, con numerador y denominador, está en `outputs/web/censo.json` (clave `quintiles`).

## Indicadores ruidosos

| Indicador | Denominador | Ancho mediano del intervalo | 1 de cada 10 hexágonos, más de | Hexágonos con más de 20 puntos |
|---|---|---:|---:|---:|
| Educación superior | personas de 19 años o más | 9,5 puntos | 27,3 puntos | 383 |
| Caja o seguro privado | personas | 6,0 puntos | 18,4 puntos | 146 |
| Internet | hogares | 14,8 puntos | 48,6 puntos | 671 |
| Se automedica | personas | 9,5 puntos | 28,8 puntos | 359 |

**678 de los 1.696 hexágonos con dato tienen al menos uno de los cuatro porcentajes ruidosos, pero ahí vive poca gente: 53.887 personas, el 2,6 %.** Incluye a los 113 de 113 hexágonos estimados a partir de un grupo: su intervalo es el del grupo entero (la ficha que el INE publica), no el de cada hexágono.

**Umbral: 20 puntos.** El salto más grande entre dos quintiles de NSE vecinos en estos cuatro indicadores es de 19,0 puntos: un intervalo más ancho que eso no deja saber ni en qué quintil está el hexágono.

**Sensibilidad.** Sacando los hexágonos ruidosos de las sumas (sin cambiar el quintil de nadie), la tabla por quintil se mueve como mucho 1,26 puntos (internet, NSE 1); 3 de sus 30 celdas cambian al redondear al entero. La tabla no depende de ellos: pesan poco en sumas de 410.000 personas o más.
