"""Archivos de `outputs/`: tablas para usar en otro proyecto y el resumen con las cifras del README."""

from __future__ import annotations

import csv
import json
import math
from pathlib import Path
from typing import Any

import numpy as np

from censo import config, espacial, ruido
from censo.geo import zona
from censo.indicadores import COMPONENTES_NSE, INDICADORES, INDICADORES_QUINTIL, tabla_quintiles
from censo.linea_base import N_MAS_POBLADOS, REGLAS, lado
from censo.pipeline import PISO_RELATIVO, Resultado

COLUMNAS_BASICAS = (
    ("poblacion", "edad__total"),
    ("hombres", "edad__total__hombres"),
    ("mujeres", "edad__total__mujeres"),
    ("hogares", "vivienda__con_personas_presentes"),
    ("viviendas", "vivienda__total_viviendas"),
)


def _num(v: float, dec: int) -> str:
    return "" if not math.isfinite(v) else f"{round(v, dec):.{dec}f}"


def tabla_hexagonos(res: Resultado) -> list[dict[str, str]]:
    c = res.censo
    filas = []
    for i, celda in enumerate(c.celdas):
        fila = {
            "h3": celda,
            "municipios": c.municipios[i],
            "fuente": c.fuente[i],
            "zona": zona(float(c.lat[i]), float(c.lon[i]), config.CENTRO),
            "lat": f"{c.lat[i]:.6f}",
            "lon": f"{c.lon[i]:.6f}",
            "manzanos": str(int(c.manzanos[i])),
        }
        for nombre, var in COLUMNAS_BASICAS:
            fila[nombre] = _num(float(c.var(var)[i]), 1 if c.fuente[i] == "grupo_r7" else 0)
        fila["densidad_hab_km2"] = _num(float(res.densidad[i]), 0)
        for k in INDICADORES:
            fila[f"pct_{k}"] = _num(float(res.indicadores[k][i]) * 100, 1)
        fila["nse_indice"] = _num(float(res.nse.indice[i]), 3)
        fila["nse_quintil"] = _num(float(res.nse.quintil[i]), 0)
        filas.append(fila)
    return filas


def resumen_autocorrelacion(res: Resultado) -> dict[str, Any]:
    """I de Moran y LISA del error de la mejor regla, y el I de las demás como comparación."""
    c = res.censo
    mejor = res.mejor_regla().clave
    a = res.espacial[mejor]
    cl = np.array(a.local.cluster)
    real = c.poblacion[a.indices]
    est = real + a.error
    dist = c.dist_centro_km[a.indices]
    otros = np.array([config.MUNICIPIO_CENTRAL not in c.municipios[i] for i in a.indices])
    abs_total = float(np.abs(a.error).sum())

    def clusteres(k: str) -> dict[str, Any]:
        m = cl == k
        return {
            "hexagonos": int(m.sum()),
            "personas_censo": round(float(real[m].sum())),
            "personas_regla": round(float(est[m].sum())),
            "distancia_mediana_km": round(float(np.median(dist[m])), 1) if m.any() else None,
        }

    return {
        "regla": mejor,
        "error": "estimada − censo, en personas, en los hexágonos con ficha propia",
        "vecinos": "contigüidad H3 (grid_disk(h, 1)), pesos estandarizados por fila; sin islas",
        "permutaciones": espacial.PERMUTACIONES,
        "semilla": espacial.SEMILLA,
        "alfa": espacial.ALFA,
        "hexagonos": a.moran.n,
        "islas": a.islas,
        "moran_i": round(a.moran.i, 4),
        "esperado": round(a.moran.esperado, 5),
        "p": round(a.moran.p, 4),
        "z": round(a.moran.z, 1),
        "clusteres": {k: clusteres(k) for k in espacial.CUADRANTES},
        "no_significativos": int((cl == espacial.NO_SIGNIFICATIVO).sum()),
        "clusteres_azar": {k: round(v, 1) for k, v in res.clusteres_azar.items() if k != espacial.NO_SIGNIFICATIVO},
        "error_absoluto_en_aa_bb": round(float(np.abs(a.error[(cl == "AA") | (cl == "BB")]).sum()) / abs_total, 4),
        "bandas": [
            {"desde_km": b.desde_km, "hasta_km": b.hasta_km, "hexagonos": b.hexagonos, **b.clusteres}
            for b in espacial.por_banda(dist, a.local.cluster)
        ],
        "bb_lejos_otros_municipios": int(((cl == "BB") & (dist >= espacial.BANDAS_KM[-1]) & otros).sum()),
        "relativo": {
            "error": f"(estimada − censo) / max(censo, {PISO_RELATIVO:g})",
            "moran_i": round(res.espacial_relativo.moran.i, 4),
            "p": round(res.espacial_relativo.moran.p, 4),
            "aa": res.espacial_relativo.local.contar()["AA"],
            "bb": res.espacial_relativo.local.contar()["BB"],
        },
        "por_regla": [
            {
                "clave": r.clave,
                "moran_i": round(res.espacial[r.clave].moran.i, 4),
                "p": round(res.espacial[r.clave].moran.p, 4),
                "z": round(res.espacial[r.clave].moran.z, 1),
                "aa": res.espacial[r.clave].local.contar()["AA"],
                "bb": res.espacial[r.clave].local.contar()["BB"],
            }
            for r in REGLAS
        ],
    }


def resumen_ruido(res: Resultado) -> dict[str, Any]:
    """Cuántos hexágonos y cuánta gente tienen indicadores ruidosos, y si la tabla por quintil cambia sin ellos."""
    c, iv = res.censo, res.intervalos
    con = ~c.mascara("sin_dato")
    rui = iv.algun_ruidoso & con
    pob = c.poblacion
    completa = tabla_quintiles(c, res.nse.quintil)
    sin = tabla_quintiles(c, res.nse.quintil, excluir=rui)
    cambios = [
        (abs(b.fraccion(k) - a.fraccion(k)) * 100, k, a.quintil)
        for a, b in zip(completa, sin, strict=True)
        for k in INDICADORES_QUINTIL
    ]
    maximo = max(cambios)
    enteros = sum(
        round(a.fraccion(k) * 100) != round(b.fraccion(k) * 100)
        for a, b in zip(completa, sin, strict=True)
        for k in INDICADORES_QUINTIL
    )
    web = list(ruido.INDICADORES_WEB.values())
    saltos = [
        abs(completa[q + 1].fraccion(k) - completa[q].fraccion(k)) * 100 for k in web for q in range(len(completa) - 1)
    ]
    return {
        "metodo": "intervalo de Wilson al 95 % con el numerador y el denominador de la ficha",
        "umbral_pp": iv.umbral_pp,
        "indicadores": dict(ruido.INDICADORES_WEB),
        "hexagonos": int(con.sum()),
        "personas": round(float(np.nansum(pob[con]))),
        "hexagonos_ruidosos": int(rui.sum()),
        "personas_ruidosos": round(float(np.nansum(pob[rui]))),
        "grupo_r7_ruidosos": int((rui & c.mascara("grupo_r7")).sum()),
        "grupo_r7": int(c.mascara("grupo_r7").sum()),
        "salto_max_quintiles_pp": round(max(saltos), 1),
        "por_indicador": {
            k: {
                "ruidosos": int((iv.ruidoso(k) & con).sum()),
                "ancho_mediano_pp": round(float(np.nanmedian(iv.ancho_pp(k)[con])), 1),
                "ancho_p90_pp": round(float(np.nanpercentile(iv.ancho_pp(k)[con], 90)), 1),
            }
            for k in ruido.INDICADORES_WEB
        },
        "sensibilidad_quintiles": {
            "max_cambio_pp": round(maximo[0], 2),
            "indicador": maximo[1],
            "quintil": maximo[2],
            "celdas_que_cambian_al_entero": enteros,
            "celdas": len(cambios),
        },
    }


def resumen(res: Resultado) -> dict[str, Any]:
    cob, coh, nse = res.cobertura, res.coherencia, res.nse
    mejor = res.mejor_regla()
    return {
        "municipios": {k: res.totales.nombre[k] for k in res.totales.nombre},
        "resolucion": config.RESOLUCION,
        "manzanos": cob.manzanos,
        "hexagonos": cob.hexagonos,
        "poblacion": {k: round(v) for k, v in cob.poblacion.items()},
        "poblacion_oficial": cob.total_oficial,
        "poblacion_tabla": round(cob.suma_tabla),
        "cobertura_poblacion": round(cob.suma_tabla / cob.total_oficial, 4),
        "coherencia": {
            "hexagonos": coh.hexagonos,
            "personas_coinciden": coh.personas_coinciden,
            "hogares_coinciden": coh.hogares_coinciden,
            "max_dif_personas": round(coh.max_dif_personas, 4),
            "max_dif_hogares": round(coh.max_dif_hogares, 4),
            "seguro_nunca_mayor": coh.seguro_nunca_mayor,
            "seguro_faltante": round(coh.seguro_faltante, 4),
        },
        "nse": {
            "componentes": list(COMPONENTES_NSE),
            "alfa_cronbach": round(nse.alfa_cronbach, 3),
            "correlacion_min": round(nse.correlacion_min, 3),
            "estabilidad_min": round(min(nse.estabilidad.values()), 3),
        },
        "linea_base": {
            "n_mas_poblados": N_MAS_POBLADOS,
            "mejor_regla": mejor.clave,
            "reglas": [
                {
                    "clave": e.clave,
                    "resolucion": e.resolucion,
                    "hexagonos": e.hexagonos,
                    "mal_ubicada": round(e.mal_ubicada, 4),
                    "acierto_top": e.acierto_top,
                    "spearman": round(e.spearman, 3),
                    "error_mediano": round(e.error_mediano, 4),
                    "mal_ubicada_un_total": round(e.mal_ubicada_un_total, 4),
                }
                for e in res.errores
            ],
            "sesgo_por_banda": {
                "desde_km": list(espacial.BANDAS_KM),
                "reglas": [
                    {
                        "clave": r.clave,
                        "personas": [round(v) for v in res.sesgo[r.clave]],
                        "lado": lado(res.sesgo[r.clave]),
                    }
                    for r in REGLAS
                ],
            },
        },
        "autocorrelacion": resumen_autocorrelacion(res),
        "ruido": resumen_ruido(res),
    }


def _csv(ruta: Path, filas: list[dict[str, str]]) -> None:
    with ruta.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(filas[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(filas)


def escribir_salidas(res: Resultado, destino: Path = config.SALIDAS) -> list[Path]:
    destino.mkdir(parents=True, exist_ok=True)
    rutas = []
    hexs = destino / "hexagonos.csv"
    _csv(hexs, tabla_hexagonos(res))
    rutas.append(hexs)

    nombres = {r.clave: r.nombre for r in REGLAS}
    lb = destino / "linea_base.csv"
    _csv(
        lb,
        [
            {
                "regla": e.clave,
                "nombre": nombres[e.clave],
                "resolucion": str(e.resolucion),
                "hexagonos": str(e.hexagonos),
                "poblacion_mal_ubicada_pct": f"{e.mal_ubicada * 100:.1f}",
                f"acierto_top{N_MAS_POBLADOS}": str(e.acierto_top),
                "spearman": f"{e.spearman:.3f}",
                "error_mediano_pct": f"{e.error_mediano * 100:.1f}",
                "poblacion_mal_ubicada_un_total_pct": f"{e.mal_ubicada_un_total * 100:.1f}",
            }
            for e in res.errores
        ],
    )
    rutas.append(lb)

    mun = destino / "municipios.csv"
    _csv(
        mun,
        [
            {
                "municipio": k,
                "nombre": res.totales.nombre[k],
                "personas_oficial": f"{v['personas_oficial']:.0f}",
                "manzanos": f"{v['manzanos']:.0f}",
                "hexagonos": f"{v['hexagonos']:.0f}",
                "hexagonos_compartidos": f"{v['hexagonos_compartidos']:.0f}",
                "personas_hexagonos_propios": f"{v['personas_hexagonos_propios']:.0f}",
            }
            for k, v in res.por_municipio.items()
        ],
    )
    rutas.append(mun)

    rj = destino / "resumen.json"
    rj.write_text(json.dumps(resumen(res), ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    rutas.append(rj)
    return rutas
