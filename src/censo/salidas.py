"""Archivos de `outputs/`: tablas para usar en otro proyecto y el resumen con las cifras del README."""

from __future__ import annotations

import csv
import json
import math
from pathlib import Path
from typing import Any

from censo import config
from censo.geo import zona
from censo.indicadores import COMPONENTES_NSE, INDICADORES
from censo.linea_base import N_MAS_POBLADOS, REGLAS
from censo.pipeline import Resultado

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
                }
                for e in res.errores
            ],
        },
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
    rj.write_text(json.dumps(resumen(res), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    rutas.append(rj)
    return rutas
