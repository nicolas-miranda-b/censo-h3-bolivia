"""Los bloques de cifras del README y `outputs/reporte.md`, escritos desde el resultado.

Cada bloque va entre marcas ``<!-- cifras-<nombre>:inicio -->`` y ``<!-- cifras-<nombre>:fin -->``
(el principal, sin nombre). Ninguna cifra del README se escribe a mano.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np

from censo import config
from censo.espacial import BANDAS_KM
from censo.formato import decimal, miles, pct
from censo.geo import zona
from censo.indicadores import COMPONENTES_NSE, DENOMINADORES, INDICADORES, INDICADORES_QUINTIL, tabla_quintiles
from censo.linea_base import N_MAS_POBLADOS, REGLAS, lado, regla
from censo.pipeline import RESOLUCIONES_LINEA_BASE, Resultado
from censo.ruido import INDICADORES_WEB
from censo.salidas import resumen_autocorrelacion, resumen_ruido

BLOQUES = ("titular", "", "ingles", "datos", "validacion", "linea-base", "sesgo", "autocorrelacion", "nse", "ruido")
NOMBRE_WEB = {"sup": "Educación superior", "seg": "Caja o seguro privado", "int": "Internet", "auto": "Se automedica"}
NOMBRE_COMPONENTE = {
    "superior": "educación superior",
    "seguro": "caja de salud o seguro privado",
    "internet": "internet en el hogar",
    "gas_red": "gas por cañería",
    "alcantarillado": "alcantarillado",
}
LADO = {8: "~0,7 km²", 7: "~5 km²", 6: "~36 km²"}
# Por debajo de este cambio (en puntos) la tabla por quintil «no depende» de los hexágonos ruidosos:
# menos que el salto más chico entre quintiles que el README comenta.
UMBRAL_SENSIBILIDAD_PP = 2.0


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
    return idx, real, res.estimadas[clave]


def _signo(texto: str) -> str:
    return texto.replace("-", "−")


def _mal_ubicadas(res: Resultado, clave: str) -> float:
    """Personas que habría que mover de hexágono con la regla `clave` (a resolución 8)."""
    return res.error(clave).mal_ubicada * float(res.censo.poblacion[res.censo.mascara("hexagono")].sum())


def bloque_titular(res: Resultado) -> str:
    cob = res.cobertura
    mejor, peor = res.mejor_regla(), res.peor_regla()
    ac, ru = resumen_autocorrelacion(res), resumen_ruido(res)
    aa, bb = ac["clusteres"]["AA"], ac["clusteres"]["BB"]
    peor_i = next(r for r in ac["por_regla"] if r["clave"] == peor.clave)
    sens = ru["sensibilidad_quintiles"]
    filas = [
        "| Qué se midió | Resultado | Contra qué |",
        "|---|---|---|",
        f"| Personas y hexágonos | **{miles(cob.total_oficial)}** personas en **{miles(len(res.censo))}** hexágonos H3 "
        f"de resolución {config.RESOLUCION} ({len(res.totales.nombre)} municipios, {miles(cob.manzanos)} manzanos) "
        "| Total oficial del geoportal |",
        f"| Cobertura | **{pct(cob.suma_tabla / cob.total_oficial, 2)}** del total oficial; "
        f"{miles(cob.poblacion['sin_dato'])} personas en {miles(cob.hexagonos['sin_dato'])} hexágonos que el INE "
        "no publica | Sin reconstruir nada que el INE reserva |",
        f"| Gente en el hexágono equivocado, mejor regla («{regla(mejor.clave).nombre.lower()}») | "
        f"**{pct(mejor.mal_ubicada, 0)}** (unas {miles(round(_mal_ubicadas(res, mejor.clave), -3))} personas) | "
        f"Peor regla («{regla(peor.clave).nombre.lower()}»): {pct(peor.mal_ubicada, 0)} |",
        f"| I de Moran del error de la mejor regla | **{decimal(ac['moran_i'], 2)}** (p = {decimal(ac['p'], 3)}, "
        f"{miles(ac['permutaciones'])} permutaciones) | Sin patrón: {_signo(decimal(ac['esperado'], 4))}; "
        f"peor regla: {decimal(peor_i['moran_i'], 2)} |",
        f"| Dónde se concentra | Le **falta** gente en **{bb['hexagonos']}** hexágonos agrupados a "
        f"{decimal(bb['distancia_mediana_km'], 1)} km de la plaza (mediana): {miles(bb['personas_censo'])} personas, "
        f"la regla pone {miles(bb['personas_regla'])}. Le **sobra** en **{aa['hexagonos']}** a "
        f"{decimal(aa['distancia_mediana_km'], 1)} km | Con los mismos errores al azar: "
        f"{decimal(ac['clusteres_azar']['BB'], 0)} y {decimal(ac['clusteres_azar']['AA'], 0)} hexágonos |",
        f"| Gente en hexágonos con indicadores ruidosos | **{miles(ru['personas_ruidosos'])}** personas "
        f"({pct(ru['personas_ruidosos'] / ru['personas'], 1)}) en **{miles(ru['hexagonos_ruidosos'])}** de "
        f"{miles(ru['hexagonos'])} hexágonos con dato | Ruidoso = intervalo de Wilson al 95 % de más de "
        f"{decimal(ru['umbral_pp'], 0)} puntos; sin ellos la tabla por quintil se mueve "
        f"{decimal(sens['max_cambio_pp'], 1)} puntos como mucho |",
    ]
    return "\n".join(filas)


def bloque_autocorrelacion(res: Resultado) -> str:
    ac = resumen_autocorrelacion(res)
    mejor = ac["regla"]
    filas = [
        "| Regla | Mal ubicada (res 8) | I de Moran del error | z | Le sobra, agrupado (alto-alto) | "
        "Le falta, agrupado (bajo-bajo) |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for r in ac["por_regla"]:
        nombre = regla(r["clave"]).nombre
        nombre = f"**{nombre}**" if r["clave"] == mejor else nombre
        filas.append(
            f"| {nombre} | {pct(res.error(r['clave']).mal_ubicada, 0)} | {decimal(r['moran_i'], 2)} | "
            f"{decimal(r['z'], 1)} | {r['aa']} | {r['bb']} |"
        )
    azar = ac["clusteres_azar"]
    filas += [
        f"| Sin patrón (los errores de la mejor regla, barajados) | | {_signo(decimal(ac['esperado'], 4))} | 0 | "
        f"{decimal(azar['AA'], 0)} | {decimal(azar['BB'], 0)} |",
        "",
        f"En los {miles(ac['hexagonos'])} hexágonos con ficha propia que tienen al menos un vecino ({ac['islas']} "
        f"islas quedan fuera). Todas las reglas dan p = {decimal(max(r['p'] for r in ac['por_regla']), 3)}, el "
        f"mínimo posible con {miles(ac['permutaciones'])} permutaciones: ninguna permutación se acerca al I "
        "observado. La última fila es la línea base de los clústeres: con una prueba por hexágono al 5 %, el "
        "azar solo ya marca algunos (promedio de 20 barajadas).",
        "",
        "| Distancia a la plaza | Hexágonos | Le falta gente, agrupado | Le sobra, agrupado | Atípicos | "
        "No significativos |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for b in ac["bandas"]:
        tramo = _tramo(b["desde_km"], b["hasta_km"])
        filas.append(f"| {tramo} | {b['hexagonos']} | {b['BB']} | {b['AA']} | {b['AB'] + b['BA']} | {b['ns']} |")
    aa, bb = ac["clusteres"]["AA"], ac["clusteres"]["BB"]
    rel, bandas_lejos = ac["relativo"], ac["bandas"][-1]
    filas += [
        "",
        f"Los {bb['hexagonos'] + aa['hexagonos']} hexágonos de los dos clústeres juntan el "
        f"{pct(ac['error_absoluto_en_aa_bb'], 0)} del error absoluto de la regla. En el bajo-bajo viven "
        f"{miles(bb['personas_censo'])} personas y la regla pone {miles(bb['personas_regla'])}; en el alto-alto "
        f"viven {miles(aa['personas_censo'])} y pone {miles(aa['personas_regla'])}. "
        f"A {decimal(bandas_lejos['desde_km'], 0)} km o más hay {bandas_lejos['BB']} hexágonos con falta agrupada, "
        f"{ac['bb_lejos_otros_municipios']} de ellos en los otros municipios, que tienen su propio centro. "
        f"Con el error relativo ({rel['error']}) en vez del error en personas, el I es {decimal(rel['moran_i'], 2)} "
        f"(p = {decimal(rel['p'], 3)}): la conclusión no depende de la medida.",
    ]
    return "\n".join(filas)


def bloque_ruido(res: Resultado) -> str:
    ru = resumen_ruido(res)
    sens = ru["sensibilidad_quintiles"]
    filas = [
        "| Indicador | Denominador | Ancho mediano del intervalo | 1 de cada 10 hexágonos, más de | "
        f"Hexágonos con más de {decimal(ru['umbral_pp'], 0)} puntos |",
        "|---|---|---:|---:|---:|",
    ]
    for corto, nombre in INDICADORES_WEB.items():
        d = ru["por_indicador"][corto]
        filas.append(
            f"| {NOMBRE_WEB[corto]} | {DENOMINADORES[INDICADORES[nombre][1]].split(',')[0]} | "
            f"{decimal(d['ancho_mediano_pp'], 1)} puntos | {decimal(d['ancho_p90_pp'], 1)} puntos | "
            f"{miles(d['ruidosos'])} |"
        )
    filas += [
        "",
        f"**{miles(ru['hexagonos_ruidosos'])} de los {miles(ru['hexagonos'])} hexágonos con dato tienen al menos uno "
        f"de los cuatro porcentajes ruidosos, pero ahí vive poca gente: {miles(ru['personas_ruidosos'])} personas, "
        f"el {pct(ru['personas_ruidosos'] / ru['personas'], 1)}.** Incluye a los {ru['grupo_r7_ruidosos']} de "
        f"{ru['grupo_r7']} hexágonos estimados a partir de un grupo: su intervalo es el del grupo entero (la ficha "
        "que el INE publica), no el de cada hexágono.",
        "",
        f"**Umbral: {decimal(ru['umbral_pp'], 0)} puntos.** El salto más grande entre dos quintiles de NSE vecinos "
        f"en estos cuatro indicadores es de {decimal(ru['salto_max_quintiles_pp'], 1)} puntos: un intervalo más "
        "ancho que eso no deja saber ni en qué quintil está el hexágono.",
        "",
        f"**Sensibilidad.** Sacando los hexágonos ruidosos de las sumas (sin cambiar el quintil de nadie), la tabla "
        f"por quintil se mueve como mucho {decimal(sens['max_cambio_pp'], 2)} puntos "
        f"({INDICADORES_QUINTIL[sens['indicador']].lower()}, NSE {sens['quintil']}); "
        f"{sens['celdas_que_cambian_al_entero']} de sus {sens['celdas']} celdas cambian al redondear al entero. "
        + (
            "La tabla no depende de ellos: pesan poco en sumas de "
            f"{miles(round(min(f.personas for f in tabla_quintiles(res.censo, res.nse.quintil)), -4))} personas o más."
            if sens["max_cambio_pp"] < UMBRAL_SENSIBILIDAD_PP
            else "Los hexágonos ruidosos mueven la tabla: leerla con cuidado en ese quintil."
        ),
    ]
    return "\n".join(filas)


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
        f"hexágono equivocado.** Es «{regla(mejor.clave).nombre.lower()}»: el total oficial de cada municipio, "
        f"repartido entre sus hexágonos según sus manzanos. De los {N_MAS_POBLADOS} hexágonos más poblados acierta "
        f"{mejor.acierto_top}. Si en vez del total de cada municipio se reparte uno solo para los {n_mun}, el error "
        f"sube a {pct(mejor.mal_ubicada_un_total, 0)}. La regla de la ciudad simulada del "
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
    cob, mejor, centro, peor = res.cobertura, res.mejor_regla(), res.error("centro"), res.peor_regla()
    ac, ru = resumen_autocorrelacion(res), resumen_ruido(res)
    aa, bb = ac["clusteres"]["AA"], ac["clusteres"]["BB"]
    sens = ru["sensibilidad_quintiles"]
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
        f"(allocating each municipality's official total by {nombres_en[mejor.clave]}) "
        f"puts {pct(mejor.mal_ubicada, 0)} of people in the wrong hexagon and "
        f"finds {mejor.acierto_top} of the {N_MAS_POBLADOS} most populated ones; the distance-decay "
        f"rule behind geomodelo-retail's simulated city misplaces {pct(centro.mal_ubicada, 0)} and finds "
        f"{centro.acierto_top}; the worst rule ({nombres_en[peor.clave]}) misplaces {pct(peor.mal_ubicada, 0)}. "
        f"**The error is spatially clustered, not noise**: Moran's I of the best rule's error is "
        f"{ac['moran_i']:.2f} (p = {ac['p']:.3f}, {ac['permutaciones']} permutations; {ac['esperado']:.4f} expected "
        f"with no pattern). It misses people in {bb['hexagonos']} clustered hexagons around the centre (median "
        f"{bb['distancia_mediana_km']:.1f} km from the main square; {bb['personas_censo']:,} residents, the rule puts "
        f"{bb['personas_regla']:,}) and over-allocates in {aa['hexagonos']} on the fringe (median "
        f"{aa['distancia_mediana_km']:.1f} km); shuffling the same errors yields "
        f"{ac['clusteres_azar']['BB']:.0f} and {ac['clusteres_azar']['AA']:.0f}. "
        f"Small denominators make some percentages noisy: {ru['personas_ruidosos']:,} people "
        f"({ru['personas_ruidosos'] / ru['personas'] * 100:.1f} %) live in the {ru['hexagonos_ruidosos']:,} "
        f"hexagons where at least one 95 % Wilson interval is wider than {ru['umbral_pp']:.0f} points, and "
        f"dropping them moves the socioeconomic quintile table by at most {sens['max_cambio_pp']:.1f} points. "
        f"A five-indicator socioeconomic index (Cronbach's alpha "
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
        "Mal ubicada (res 7) | Mal ubicada (res 6) | Con un solo total (res 8) |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    mejor = res.mejor_regla().clave
    for r in REGLAS:
        e8, e7, e6 = (res.error(r.clave, k) for k in RESOLUCIONES_LINEA_BASE)
        nombre = f"**{r.nombre}**" if r.clave == mejor else r.nombre
        filas.append(
            f"| {nombre} | {pct(e8.mal_ubicada, 0)} | {e8.acierto_top} de {N_MAS_POBLADOS} | "
            f"{decimal(e8.spearman, 2)} | {pct(e7.mal_ubicada, 0)} | {pct(e6.mal_ubicada, 0)} | "
            f"{pct(e8.mal_ubicada_un_total, 0)} |"
        )
    n = {k: res.error(REGLAS[0].clave, k).hexagonos for k in RESOLUCIONES_LINEA_BASE}
    filas += [
        "",
        f"Comparación en los {miles(n[8])} hexágonos con ficha propia ({miles(n[7])} a resolución 7, "
        f"{miles(n[6])} a resolución 6). Cada municipio reparte su total oficial entre esos hexágonos (todos los "
        "totales por un mismo factor, para que sumen lo mismo que el censo ahí). La última columna es la referencia "
        f"más floja: un solo total para los {len(res.totales.nombre)} municipios juntos.",
    ]
    return "\n".join(filas)


def _tramo(desde: float, hasta: float | None) -> str:
    if hasta is None:
        return f"{decimal(desde, 0)} km o más"
    return f"{decimal(desde, 0)} a {decimal(hasta, 0)} km"


def _con_signo(v: float) -> str:
    return ("+" if round(v) > 0 else "") + _signo(miles(v))


def _corte(sesgo: tuple[float, ...]) -> float:
    """Distancia (borde de banda) donde el sesgo cambia de signo por primera vez."""
    return next(BANDAS_KM[j] for j in range(1, len(sesgo)) if (sesgo[j] > 0) != (sesgo[0] > 0))


FRASE_LADO = {
    "falta cerca": "de menos cerca del centro y de más lejos",
    "sobra cerca": "de más cerca del centro y de menos lejos",
    "mixto": "de más en unas distancias y de menos en otras, sin un solo cambio",
}


def frase_sesgo(sesgos: dict[str, tuple[float, ...]]) -> str:
    """De qué lado se equivoca cada regla, en palabras. Lo que dice sale del signo de cada banda."""
    grupos: dict[str, list[str]] = {}
    for clave, s in sesgos.items():
        grupos.setdefault(lado(s), []).append(clave)
    partes = []
    for tipo, claves in grupos.items():
        nombres = [f"«{regla(k).nombre}»" for k in claves]
        lista = nombres[0] if len(nombres) == 1 else ", ".join(nombres[:-1]) + " y " + nombres[-1]
        verbo = "pone gente" if len(claves) == 1 else "ponen gente"
        texto = f"{lista} {verbo} {FRASE_LADO[tipo]}"
        if tipo != "mixto":
            cortes = sorted({_corte(sesgos[k]) for k in claves})
            texto += f" (el signo cambia a {' o a '.join(decimal(x, 0) for x in cortes)} km de la plaza)"
        partes.append(texto + ".")
    if len(grupos) == 1 and "mixto" not in grupos:
        return "Las reglas se equivocan todas del mismo lado. " + partes[0]
    return "Las reglas no se equivocan todas del mismo lado. " + " ".join(partes)


def bloque_sesgo(res: Resultado) -> str:
    tramos = [_tramo(d, h) for d, h in zip(BANDAS_KM, (*BANDAS_KM[1:], None), strict=True)]
    mejor = res.mejor_regla().clave
    filas = [
        "| Personas de más (+) o de menos (−), por distancia a la plaza | " + " | ".join(tramos) + " |",
        "|---|" + "---:|" * len(tramos),
    ]
    for r in REGLAS:
        nombre = f"**{r.nombre}**" if r.clave == mejor else r.nombre
        filas.append(f"| {nombre} | " + " | ".join(_con_signo(v) for v in res.sesgo[r.clave]) + " |")
    return "\n".join([*filas, "", frase_sesgo(res.sesgo)])


def bloque_nse(res: Resultado) -> str:
    nse = res.nse
    lineas = [
        f"Componentes: {', '.join(NOMBRE_COMPONENTE[k] for k in COMPONENTES_NSE)}. Alfa de Cronbach "
        f"{decimal(nse.alfa_cronbach, 2)}; la menor correlación entre dos componentes es "
        f"{decimal(nse.correlacion_min, 2)}. Sacando cualquiera de los cinco, el orden de los hexágonos casi "
        f"no cambia (correlación de rangos con el índice completo de {decimal(min(nse.estabilidad.values()), 2)}"
        " o más).",
        "",
        "| NSE | Hexágonos | Personas | " + " | ".join(INDICADORES_QUINTIL.values()) + " |",
        "|---|---:|---:|" + "---:|" * len(INDICADORES_QUINTIL),
    ]
    for f in tabla_quintiles(res.censo, nse.quintil):
        celdas = " | ".join(pct(f.fraccion(k), 0) for k in INDICADORES_QUINTIL)
        lineas.append(f"| {f.quintil} | {miles(f.hexagonos)} | {miles(f.personas)} | {celdas} |")
    lineas += [
        "",
        "Cada celda es el cociente de las sumas del quintil (no el promedio de los hexágonos). La misma tabla, con "
        "numerador y denominador, está en `outputs/web/censo.json` (clave `quintiles`).",
    ]
    return "\n".join(lineas)


def bloques(res: Resultado) -> dict[str, str]:
    return {
        "titular": bloque_titular(res),
        "": bloque_principal(res),
        "ingles": bloque_ingles(res),
        "datos": bloque_datos(res),
        "validacion": bloque_validacion(res),
        "linea-base": bloque_linea_base(res),
        "sesgo": bloque_sesgo(res),
        "autocorrelacion": bloque_autocorrelacion(res),
        "nse": bloque_nse(res),
        "ruido": bloque_ruido(res),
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
        ruta.write_text(nuevo, encoding="utf-8", newline="\n")
    return encontrado


def escribir_reporte(res: Resultado, destino: Path = config.SALIDAS) -> Path:
    b = bloques(res)
    texto = "\n\n".join(
        [
            "# Censo 2024 por hexágono: reporte",
            "## En cifras",
            b["titular"],
            "## Respuesta",
            b[""],
            "## Datos",
            b["datos"],
            "## Validación",
            b["validacion"],
            "## Línea base",
            b["linea-base"],
            b["sesgo"],
            "## Dónde falla la regla: autocorrelación espacial del error",
            b["autocorrelacion"],
            "## Nivel socioeconómico",
            b["nse"],
            "## Indicadores ruidosos",
            b["ruido"],
        ]
    )
    destino.mkdir(parents=True, exist_ok=True)
    ruta = destino / "reporte.md"
    ruta.write_text(texto + "\n", encoding="utf-8", newline="\n")
    return ruta
