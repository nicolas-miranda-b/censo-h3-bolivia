"""JSON para la página: un hexágono por fila con lo que muestra el mapa, y las cifras del resumen.

Es un contrato con el sitio: las claves de la primera versión no cambian de valor ni de tipo; lo
nuevo se agrega (`quintiles`, `clusteres`, `resumen.autocorrelacion`, `resumen.ruido` y, por
hexágono, `ic`, `r` y `cl`). El README documenta cada clave.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

from censo import config
from censo.espacial import NO_SIGNIFICATIVO
from censo.indicadores import DENOMINADORES, INDICADORES, INDICADORES_QUINTIL, tabla_quintiles
from censo.linea_base import REGLAS, regla, repartir
from censo.pipeline import Resultado
from censo.ruido import INDICADORES_WEB
from censo.salidas import resumen

FUENTE_CORTA = {"hexagono": "h", "grupo_r7": "g", "sin_dato": "s"}
AVISO = (
    "Fuente: INE, Censo de Población y Vivienda 2024, fichas resumen del geoportal "
    "(geoportal.ine.gob.bo), agregadas por hexágono H3. Elaboración propia, no oficial."
)
NOTA_QUINTILES = (
    "Cada porcentaje es el cociente de las sumas del quintil (Σ numerador / Σ denominador), no el promedio "
    "de los hexágonos. Es la misma tabla que publica el README."
)
CLUSTERES = {
    "AA": "alto-alto: la regla pone gente de más en el hexágono y en sus vecinos",
    "BB": "bajo-bajo: la regla pone gente de menos en el hexágono y en sus vecinos",
    "AB": "alto rodeado de bajo",
    "BA": "bajo rodeado de alto",
    NO_SIGNIFICATIVO: "no significativo al 5 %",
}


def _r(v: float, dec: int = 1) -> float | None:
    return round(v, dec) if math.isfinite(v) else None


def _entero(v: float) -> int | None:
    return round(v) if math.isfinite(v) else None


def quintiles(res: Resultado) -> dict[str, Any]:
    """La tabla por quintil de NSE del README, con numerador y denominador agregados."""
    filas = tabla_quintiles(res.censo, res.nse.quintil)
    return {
        "nota": NOTA_QUINTILES,
        "indicadores": [
            {
                "clave": k,
                "nombre": nombre,
                "descripcion": INDICADORES[k][2],
                "numerador": list(INDICADORES[k][0]),
                "denominador": INDICADORES[k][1],
                "definicion_denominador": DENOMINADORES[INDICADORES[k][1]],
            }
            for k, nombre in INDICADORES_QUINTIL.items()
        ],
        "filas": [
            {
                "nse": f.quintil,
                "hexagonos": f.hexagonos,
                "personas": round(f.personas),
                "valores": {
                    k: {"pct": round(f.fraccion(k) * 100, 1), "num": round(f.num[k], 1), "den": round(f.den[k], 1)}
                    for k in INDICADORES_QUINTIL
                },
            }
            for f in filas
        ],
    }


def datos(res: Resultado) -> dict[str, Any]:
    c = res.censo
    propia = c.mascara("hexagono")
    mejor = regla(res.mejor_regla().clave)
    estimada = [math.nan] * len(c)
    est = repartir(float(c.poblacion[propia].sum()), mejor.peso(c)[propia])
    for i, v in zip([int(i) for i in propia.nonzero()[0]], est, strict=True):
        estimada[i] = float(v)

    analisis = res.espacial[mejor.clave]
    cluster: list[str | None] = [None] * len(c)
    for i, k in zip(analisis.indices.tolist(), analisis.local.cluster, strict=True):
        cluster[i] = k
    iv = res.intervalos
    con = ~c.mascara("sin_dato")
    ruidoso = iv.algun_ruidoso

    hexagonos: list[dict[str, Any]] = []
    for i, celda in enumerate(c.celdas):
        fila: dict[str, Any] = {
            "h3": celda,
            "f": FUENTE_CORTA[c.fuente[i]],
            "pob": _r(float(c.poblacion[i]), 0),
            "dens": _r(float(res.densidad[i]), 0),
            "nse": _r(float(res.nse.quintil[i]), 0),
            "sup": _r(float(res.indicadores["superior"][i]) * 100),
            "seg": _r(float(res.indicadores["seguro"][i]) * 100),
            "int": _r(float(res.indicadores["internet"][i]) * 100),
            "auto": _r(float(res.indicadores["automedica"][i]) * 100),
            "est": _r(estimada[i], 0),
        }
        # Aditivo: intervalo de Wilson de sup, seg, int y auto ([bajo, alto] × 4, en % entero, para no
        # inflar el archivo), si alguno de los cuatro es ruidoso (decidido sin redondear) y el clúster LISA
        # del error de la regla del mapa (null fuera del análisis).
        fila["ic"] = (
            [_entero(float(x[k][i]) * 100) for k in INDICADORES_WEB for x in (iv.bajo, iv.alto)] if con[i] else None
        )
        fila["r"] = int(ruidoso[i]) if con[i] else None
        fila["cl"] = cluster[i]
        hexagonos.append(fila)
    return {
        "version": 1,
        "aviso": AVISO,
        "centro": list(config.CENTRO),
        "resolucion": config.RESOLUCION,
        "resumen": resumen(res),
        "reglas": [{"clave": r.clave, "nombre": r.nombre, "descripcion": r.descripcion} for r in REGLAS],
        "regla_mapa": mejor.clave,
        "hexagonos": hexagonos,
        "quintiles": quintiles(res),
        "clusteres": CLUSTERES,
    }


def exportar(res: Resultado, destino: Path = config.WEB) -> Path:
    destino.mkdir(parents=True, exist_ok=True)
    ruta = destino / "censo.json"
    texto = json.dumps(datos(res), ensure_ascii=False, separators=(",", ":"))
    ruta.write_text(texto + "\n", encoding="utf-8", newline="\n")
    return ruta
