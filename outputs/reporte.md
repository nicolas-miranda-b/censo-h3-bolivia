# Censo 2024 por hexágono: reporte

## En cifras

| Qué se midió | Resultado | Contra qué |
|---|---|---|
| Personas y hexágonos | **2.062.326** personas en **1.933** hexágonos H3 de resolución 8 (6 municipios, 35.279 manzanos) | Total oficial del geoportal |
| Cobertura | **99,90 %** del total oficial; 2.163 personas en 237 hexágonos que el INE no publica | Sin reconstruir nada que el INE reserva |
| Gente en el hexágono equivocado, mejor regla («por cantidad de manzanos») | **27 %** (unas 552.000 personas) | Peor regla («igual en cada hexágono habitado»): 52 % |
| I de Moran del error de la mejor regla | **0,72** (p = 0,001, 999 permutaciones) | Sin patrón: −0,0006; peor regla: 0,80 |
| Dónde se concentra | Le **falta** gente en **257** hexágonos agrupados a 6,4 km de la plaza (mediana): 1.124.803 personas, la regla pone 660.531. Le **sobra** en **290** a 17,9 km | Con los mismos errores al azar: 22 y 54 hexágonos |
| Gente en hexágonos con indicadores ruidosos | **53.887** personas (2,6 %) en **678** de 1.696 hexágonos con dato | Ruidoso = intervalo de Wilson al 95 % de más de 20 puntos; sin ellos la tabla por quintil se mueve 1,3 puntos como mucho |

## Respuesta

**2.062.326 personas** en los 6 municipios del área metropolitana, en 35.279 manzanos y 1.933 hexágonos H3 de resolución 8. La tabla cubre al **99,90 %** de esa gente: 1.583 hexágonos con su propia ficha del INE, 113 estimados a partir de un grupo y 237 sin dato (2.163 personas que el INE no publica a esa escala).

**Sin el censo por manzano, la mejor regla barata deja al 27 % de la gente en el hexágono equivocado.** Es «por cantidad de manzanos», y de los 20 hexágonos más poblados acierta 1. La regla de la ciudad simulada del [geomodelo-retail](https://github.com/nicolas-miranda-b/geomodelo-retail) (densidad que cae con la distancia al centro) mueve al 35 % y acierta 0 de 20. Sumando a hexágonos de ~5 km² el error de la mejor regla baja a 25 %: sirve para comparar distritos, no para elegir una esquina.

**Dónde falla.** La regla no ve la densidad: pone gente de más en la periferia, donde hay loteos con muchos manzanos y pocas casas, y de menos en los barrios consolidados. Los tres hexágonos donde más se queda corta: sur, a 10,1 km del centro, con 11.430 personas según el censo y 2.147 según la regla; sureste, a 8,2 km del centro, con 7.871 personas según el censo y 2.802 según la regla; sureste, a 6,5 km del centro, con 7.966 personas según el censo y 3.041 según la regla.

**Para un modelo de ubicación** (como el de geomodelo-retail), la población por hexágono tiene que salir del censo: con la mejor regla, la mitad de los hexágonos tiene un error de población de más de 73 %. La tabla `outputs/hexagonos.csv` trae la población, los hogares, 11 indicadores y el nivel socioeconómico de cada hexágono, lista para cruzar con cualquier capa H3.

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

| Regla | Población mal ubicada (res 8) | Acierto en los 20 más poblados | Correlación de rangos | Mal ubicada (res 7) | Mal ubicada (res 6) |
|---|---:|---:|---:|---:|---:|
| Igual en cada hexágono habitado | 52 % | 0 de 20 | 0,03 | 47 % | 41 % |
| Densidad que cae con la distancia al centro | 35 % | 0 de 20 | 0,61 | 29 % | 21 % |
| **Por cantidad de manzanos** | 27 % | 1 de 20 | 0,88 | 25 % | 21 % |
| Por área de los manzanos | 46 % | 0 de 20 | 0,55 | 40 % | 35 % |
| Área de los manzanos × distancia al centro | 34 % | 0 de 20 | 0,68 | 28 % | 21 % |

Comparación en los 1.583 hexágonos con ficha propia (368 a resolución 7, 99 a resolución 6). Cada regla reparte el mismo total que el censo entre esos hexágonos.

## Dónde falla la regla: autocorrelación espacial del error

| Regla | Mal ubicada (res 8) | I de Moran del error | z | Le sobra, agrupado (alto-alto) | Le falta, agrupado (bajo-bajo) |
|---|---:|---:|---:|---:|---:|
| Igual en cada hexágono habitado | 52 % | 0,80 | 45,0 | 319 | 292 |
| Densidad que cae con la distancia al centro | 35 % | 0,70 | 42,1 | 158 | 222 |
| **Por cantidad de manzanos** | 27 % | 0,72 | 41,5 | 290 | 257 |
| Por área de los manzanos | 46 % | 0,64 | 37,2 | 168 | 279 |
| Área de los manzanos × distancia al centro | 34 % | 0,56 | 32,7 | 150 | 217 |
| Sin patrón (los errores de la mejor regla, barajados) | | −0,0006 | 0 | 54 | 22 |

En los 1.570 hexágonos con ficha propia que tienen al menos un vecino (13 islas quedan fuera). Todas las reglas dan p = 0,001, el mínimo posible con 999 permutaciones: ninguna permutación se acerca al I observado. La última fila es la línea base de los clústeres: con una prueba por hexágono al 5 %, el azar solo ya marca algunos (promedio de 20 barajadas).

| Distancia a la plaza | Hexágonos | Le falta gente, agrupado | Le sobra, agrupado | Atípicos | No significativos |
|---|---:|---:|---:|---:|---:|
| 0 a 3 km | 37 | 34 | 0 | 1 | 2 |
| 3 a 6 km | 113 | 83 | 0 | 5 | 25 |
| 6 a 10 km | 219 | 118 | 3 | 5 | 93 |
| 10 a 15 km | 322 | 22 | 54 | 2 | 244 |
| 15 km o más | 879 | 0 | 233 | 1 | 645 |

Los 547 hexágonos de los dos clústeres juntan el 63 % del error absoluto de la regla. En el bajo-bajo viven 1.124.803 personas y la regla pone 660.531; en el alto-alto viven 135.634 y pone 362.463. Con el error relativo ((estimada − censo) / max(censo, 500)) en vez del error en personas, el I es 0,60 (p = 0,001): la conclusión no depende de la medida.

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
