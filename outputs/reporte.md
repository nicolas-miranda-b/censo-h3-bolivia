# Censo 2024 por hexágono: reporte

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

## Nivel socioeconómico

Componentes: educación superior, caja de salud o seguro privado, internet en el hogar, gas por cañería, alcantarillado. Alfa de Cronbach 0,73; la menor correlación entre dos componentes es 0,21. Sacando cualquiera de los cinco, el orden de los hexágonos casi no cambia (correlación de rangos con el índice completo de 0,89 o más).

| NSE | Personas | Educación superior | Caja o seguro privado | Internet | Gas por cañería | Alcantarillado | Se automedica o va a la farmacia sin receta |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | 410.192 | 18 % | 10 % | 79 % | 9 % | 11 % | 47 % |
| 2 | 413.277 | 27 % | 13 % | 85 % | 28 % | 28 % | 50 % |
| 3 | 412.006 | 31 % | 15 % | 86 % | 31 % | 76 % | 51 % |
| 4 | 409.927 | 43 % | 20 % | 88 % | 35 % | 84 % | 46 % |
| 5 | 414.761 | 62 % | 33 % | 91 % | 48 % | 92 % | 39 % |

Cada celda es el cociente de las sumas del quintil (no el promedio de los hexágonos).
