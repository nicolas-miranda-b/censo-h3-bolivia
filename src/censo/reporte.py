"""Los bloques de cifras del README y `outputs/reporte.md`, escritos desde el resultado.

Cada bloque va entre marcas ``<!-- cifras-<nombre>:inicio -->`` y ``<!-- cifras-<nombre>:fin -->``
(el principal, sin nombre). Ninguna cifra del README se escribe a mano.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np

from censo import config
from censo.formato import decimal, miles, pct
from censo.geo import zona
from censo.indicadores import COMPONENTES_NSE, INDICADORES
from censo.linea_base import N_MAS_POBLADOS, REGLAS, regla, repartir
from censo.pipeline import RESOLUCIONES_LINEA_BASE, Resultado

BLOQUES = ("", "ingles", "datos", "validacion", "linea-base", "nse")
NOMBRE_COMPONENTE = {
    "superior": "educación superior",
    "seguro": "caja de salud o seguro privado",
    "internet": "internet en el hogar",
    "gas_red": "gas por cañería",
    "alcantarillado": "alcantarillado",
}
LADO = {8: "~0,7 km²", 7: "~5 km²", 6: "~36 km²"}


def marcas(nombre: str) -> tuple[str, str]:
    sufijo = f"-{nombre}" if nombre else ""
    return f"<!-- cifras{sufijo}:inicio -->", f"<!-- cifras{sufijo}:fin -->"


def _zona(res: Resultado, i: int) -> str:
    return zona(float(res.censo.lat[i]), float(res.censo.lon[i]), config.CENTRO)


def _estimada(res: Resultado, clave: str) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    c = res.censo
    propia = c.mascara("hexagono")
    idx = np.nonzero(propia)[0]
    real = c.poblacion[propia]
    est = repartir(float(real.sum()), regla(clave).peso(c)[propia])
    return idx, real, est


def bloque_principal(res: Resultado) -> str:
    cob = res.cobertura
    mejor = res.mejor_regla()
    centro = res.error("centro")
    m7 = res.error(mejor.clave, 7)
    n_mun = len(res.totales.nombre)
    idx, real, est = _estimada(res, mejor.clave)
    dif = est - real
    menos = idx[np.argsort(dif)[:3]]
    pob_menos = [int(real[np.nonzero(idx == i)[0][0]]) for i in menos]
    est_menos = [round(float(est[np.nonzero(idx == i)[0][0]])) for i in menos]
    lineas = [
        f"**{miles(cob.total_oficial)} personas** en los {n_mun} municipios del área metropolitana, en "
        f"{miles(cob.manzanos)} manzanos y {miles(len(res.censo))} hexágonos H3 de resolución "
        f"{config.RESOLUCION}. La tabla cubre al **{pct(cob.suma_tabla / cob.total_oficial, 2)}** de esa "
        f"gente: {miles(cob.hexagonos['hexagono'])} hexágonos con su propia ficha del INE, "
        f"{miles(cob.hexagonos['grupo_r7'])} estimados a partir de un grupo y "
        f"{miles(cob.hexagonos['sin_dato'])} sin dato ({miles(cob.poblacion['sin_dato'])} personas que el INE "
        "no publica a esa escala).",
        "",
        f"**Sin el censo por manzano, la mejor regla barata deja al {pct(mejor.mal_ubicada, 0)} de la gente en el "
        f"hexágono equivocado.** Es «{regla(mejor.clave).nombre.lower()}», y de los {N_MAS_POBLADOS} hexágonos "
        f"más poblados acierta {mejor.acierto_top}. La regla de la ciudad simulada del "
        f"[geomodelo-retail](https://github.com/nicolas-miranda-b/geomodelo-retail) (densidad que cae con la distancia "
        f"al centro) mueve al {pct(centro.mal_ubicada, 0)} y acierta {centro.acierto_top} de "
        f"{N_MAS_POBLADOS}. Sumando a hexágonos de {LADO[7]} el error de la mejor regla baja a "
        f"{pct(m7.mal_ubicada, 0)}: sirve para comparar distritos, no para elegir una esquina.",
        "",
        "**Dónde falla.** La regla no ve la densidad: pone gente de más en la periferia, donde hay loteos con "
        "muchos manzanos y pocas casas, y de menos en los barrios consolidados. Los tres hexágonos donde más "
        "se queda corta: "
        + "; ".join(
            f"{_zona(res, int(i)).lower()}, con {miles(p)} personas según el censo y {miles(e)} según la regla"
            for i, p, e in zip(menos, pob_menos, est_menos, strict=True)
        )
        + ".",
        "",
        "**Para un modelo de ubicación** (como el de geomodelo-retail), la población por hexágono "
        "tiene que salir del censo: con la mejor regla, la mitad de los hexágonos tiene un error de "
        f"población de más de {pct(mejor.error_mediano, 0)}. La tabla `outputs/hexagonos.csv` trae la "
        "población, los hogares, 11 indicadores y el nivel socioeconómico de cada hexágono, lista para cruzar "
        "con cualquier capa H3.",
    ]
    return "\n".join(lineas)


def bloque_ingles(res: Resultado) -> str:
    cob, mejor, centro = res.cobertura, res.mejor_regla(), res.error("centro")
    nombres_en = {
        "uniforme": "an equal share per inhabited hexagon",
        "centro": "a density that decays with distance to the centre",
        "manzanos": "the number of city blocks",
        "area_manzanos": "built-up block area",
        "area_centro": "block area times distance decay",
    }
    return (
        f"**Result** (real data, INE Bolivia 2024 census): {miles(cob.total_oficial).replace('.', ',')} people in "
        f"{len(res.totales.nombre)} municipalities, {miles(len(res.censo)).replace('.', ',')} resolution-"
        f"{config.RESOLUCION} hexagons; the table covers {pct(cob.suma_tabla / cob.total_oficial, 2).replace(',', '.')}"
        f" of the official total and reconciles with it. Without block-level census data, the best cheap rule "
        f"(allocating by {nombres_en[mejor.clave]}) puts {pct(mejor.mal_ubicada, 0)} of people in the wrong "
        f"hexagon and finds {mejor.acierto_top} of the {N_MAS_POBLADOS} most populated ones; the distance-decay "
        f"rule behind geomodelo-retail's simulated city misplaces {pct(centro.mal_ubicada, 0)} and finds "
        f"{centro.acierto_top}. A five-indicator socioeconomic index (Cronbach's alpha "
        f"{decimal(res.nse.alfa_cronbach, 2).replace(',', '.')}) is cut into population quintiles."
    )


def bloque_datos(res: Resultado) -> str:
    cob = res.cobertura
    filas = [
        "| Municipio | Personas (total oficial) | Manzanos | Hexágonos | De borde |",
        "|---|---:|---:|---:|---:|",
    ]
    for mun, v in res.por_municipio.items():
        filas.append(
            f"| {res.totales.nombre[mun]} | {miles(v['personas_oficial'])} | {miles(v['manzanos'])} | "
            f"{miles(v['hexagonos'])} | {miles(v['hexagonos_compartidos'])} |"
        )
    filas.append(
        f"| **Total** | **{miles(cob.total_oficial)}** | **{miles(cob.manzanos)}** | **{miles(len(res.censo))}** | |"
    )
    cobertura = [
        "",
        "| De dónde sale cada hexágono | Hexágonos | Personas |",
        "|---|---:|---:|",
        f"| Su propia ficha del INE | {miles(cob.hexagonos['hexagono'])} | {miles(cob.poblacion['hexagono'])} |",
        f"| Ficha de un grupo de hexágonos no publicados (estimado) | {miles(cob.hexagonos['grupo_r7'])} | "
        f"{miles(cob.poblacion['grupo_r7'])} |",
        f"| Sin dato (el INE no lo publica ni agrupado) | {miles(cob.hexagonos['sin_dato'])} | "
        f"{miles(cob.poblacion['sin_dato'])} |",
        f"| **Total** | **{miles(len(res.censo))}** | **{miles(cob.total_oficial)}** |",
        "",
        "«De borde»: hexágonos con manzanos de dos municipios; su ficha incluye a los dos y cuenta en ambas filas.",
    ]
    return "\n".join(filas + cobertura)


def bloque_validacion(res: Resultado) -> str:
    cob, coh = res.cobertura, res.coherencia
    dif = cob.total_oficial - cob.suma_tabla
    return "\n".join(
        [
            f"* **Conciliación.** La tabla suma {miles(cob.suma_tabla)} personas; el geoportal da "
            f"{miles(cob.total_oficial)} para todos los manzanos de los {len(res.totales.nombre)} municipios. "
            f"Faltan {miles(dif)} ({pct(dif / cob.total_oficial, 2)}): la gente de los hexágonos sin dato.",
            f"* **Personas.** En los {miles(coh.hexagonos)} hexágonos con ficha propia, las tablas de edad, a dónde "
            f"acude, lugar de nacimiento y residencia habitual cuentan a las mismas personas en "
            f"{miles(coh.personas_coinciden)} de {miles(coh.hexagonos)}.",
            f"* **Hogares.** Las ocho tablas de hogares (tenencia, electricidad, agua, desagüe, cocina, basura, TIC y "
            f"viviendas con personas presentes) coinciden en {miles(coh.hogares_coinciden)} de {miles(coh.hexagonos)}.",
            "* **Seguro de salud.** Su tabla no cuenta a quienes residen habitualmente en el exterior (nota 1 de la "
            f"ficha): {'nunca' if coh.seguro_nunca_mayor else 'no siempre'} supera al total de edad y en conjunto "
            f"tiene {pct(coh.seguro_faltante, 2)} menos personas. Por eso el indicador de seguro se calcula sobre "
            "su propio total.",
        ]
    )


def bloque_linea_base(res: Resultado) -> str:
    filas = [
        "| Regla | Población mal ubicada (res 8) | Acierto en los 20 más poblados | Correlación de rangos | "
        "Mal ubicada (res 7) | Mal ubicada (res 6) |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    mejor = res.mejor_regla().clave
    for r in REGLAS:
        e8, e7, e6 = (res.error(r.clave, k) for k in RESOLUCIONES_LINEA_BASE)
        nombre = f"**{r.nombre}**" if r.clave == mejor else r.nombre
        filas.append(
            f"| {nombre} | {pct(e8.mal_ubicada, 0)} | {e8.acierto_top} de {N_MAS_POBLADOS} | "
            f"{decimal(e8.spearman, 2)} | {pct(e7.mal_ubicada, 0)} | {pct(e6.mal_ubicada, 0)} |"
        )
    n = {k: res.error(REGLAS[0].clave, k).hexagonos for k in RESOLUCIONES_LINEA_BASE}
    filas += [
        "",
        f"Comparación en los {miles(n[8])} hexágonos con ficha propia ({miles(n[7])} a resolución 7, "
        f"{miles(n[6])} a resolución 6). Cada regla reparte el mismo total que el censo entre esos hexágonos.",
    ]
    return "\n".join(filas)


def bloque_nse(res: Resultado) -> str:
    nse = res.nse
    c = res.censo
    lineas = [
        f"Componentes: {', '.join(NOMBRE_COMPONENTE[k] for k in COMPONENTES_NSE)}. Alfa de Cronbach "
        f"{decimal(nse.alfa_cronbach, 2)}; la menor correlación entre dos componentes es "
        f"{decimal(nse.correlacion_min, 2)}. Sacando cualquiera de los cinco, el orden de los hexágonos casi "
        f"no cambia (correlación de rangos con el índice completo de {decimal(min(nse.estabilidad.values()), 2)}"
        " o más).",
        "",
        "| NSE | Personas | Educación superior | Caja o seguro privado | Internet | Gas por cañería | "
        "Alcantarillado | Se automedica o va a la farmacia sin receta |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    pob = c.poblacion
    for q in range(1, 6):
        m = nse.quintil == q
        w = pob[m]

        def prom(k: str, m: np.ndarray = m, w: np.ndarray = w) -> str:
            nums, den, _ = INDICADORES[k]
            num = np.nansum([c.var(n)[m] for n in nums])
            return pct(float(num / np.nansum(c.var(den)[m])), 0)

        lineas.append(
            f"| {q} | {miles(float(w.sum()))} | {prom('superior')} | {prom('seguro')} | {prom('internet')} | "
            f"{prom('gas_red')} | {prom('alcantarillado')} | {prom('automedica')} |"
        )
    lineas += ["", "Cada celda es el cociente de las sumas del quintil (no el promedio de los hexágonos)."]
    return "\n".join(lineas)


def bloques(res: Resultado) -> dict[str, str]:
    return {
        "": bloque_principal(res),
        "ingles": bloque_ingles(res),
        "datos": bloque_datos(res),
        "validacion": bloque_validacion(res),
        "linea-base": bloque_linea_base(res),
        "nse": bloque_nse(res),
    }


def actualizar_readme(ruta: Path, res: Resultado) -> bool:
    if not ruta.exists():
        return False
    texto = ruta.read_text(encoding="utf-8")
    nuevo, encontrado = texto, False
    for nombre, contenido in bloques(res).items():
        ini, fin = marcas(nombre)
        a, b = nuevo.find(ini), nuevo.find(fin)
        if a < 0 or b < a:
            continue
        encontrado = encontrado or nombre == ""
        nuevo = nuevo[: a + len(ini)] + "\n" + contenido + "\n" + nuevo[b:]
    if nuevo != texto:
        ruta.write_text(nuevo, encoding="utf-8")
    return encontrado


def escribir_reporte(res: Resultado, destino: Path = config.SALIDAS) -> Path:
    b = bloques(res)
    texto = "\n\n".join(
        [
            "# Censo 2024 por hexágono: reporte",
            "## Respuesta",
            b[""],
            "## Datos",
            b["datos"],
            "## Validación",
            b["validacion"],
            "## Línea base",
            b["linea-base"],
            "## Nivel socioeconómico",
            b["nse"],
        ]
    )
    destino.mkdir(parents=True, exist_ok=True)
    ruta = destino / "reporte.md"
    ruta.write_text(texto + "\n", encoding="utf-8")
    return ruta
