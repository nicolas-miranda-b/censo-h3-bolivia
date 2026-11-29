"""JSON para la página: un hexágono por fila con lo que muestra el mapa, y las cifras del resumen."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

from censo import config
from censo.linea_base import REGLAS, regla, repartir
from censo.pipeline import Resultado
from censo.salidas import resumen

FUENTE_CORTA = {"hexagono": "h", "grupo_r7": "g", "sin_dato": "s"}
AVISO = (
    "Fuente: INE, Censo de Población y Vivienda 2024, fichas resumen del geoportal "
    "(geoportal.ine.gob.bo), agregadas por hexágono H3. Elaboración propia, no oficial."
)


def _r(v: float, dec: int = 1) -> float | None:
    return round(v, dec) if math.isfinite(v) else None


def exportar(res: Resultado, destino: Path = config.WEB) -> Path:
    c = res.censo
    propia = c.mascara("hexagono")
    mejor = regla(res.mejor_regla().clave)
    estimada = [math.nan] * len(c)
    est = repartir(float(c.poblacion[propia].sum()), mejor.peso(c)[propia])
    for i, v in zip([int(i) for i in propia.nonzero()[0]], est, strict=True):
        estimada[i] = float(v)

    hexagonos: list[dict[str, Any]] = []
    for i, celda in enumerate(c.celdas):
        hexagonos.append(
            {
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
        )
    datos = {
        "version": 1,
        "aviso": AVISO,
        "centro": list(config.CENTRO),
        "resolucion": config.RESOLUCION,
        "resumen": resumen(res),
        "reglas": [{"clave": r.clave, "nombre": r.nombre, "descripcion": r.descripcion} for r in REGLAS],
        "regla_mapa": mejor.clave,
        "hexagonos": hexagonos,
    }
    destino.mkdir(parents=True, exist_ok=True)
    ruta = destino / "censo.json"
    ruta.write_text(json.dumps(datos, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    return ruta
