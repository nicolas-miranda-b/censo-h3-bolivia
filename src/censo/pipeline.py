"""El cálculo completo, de las tablas versionadas a las cifras del README. Sin red y sin azar."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
from numpy.typing import NDArray

from censo import config
from censo.datos import Censo, Totales, cargar_censo, cargar_totales
from censo.indicadores import NSE, calcular_nse, todos
from censo.linea_base import Error, evaluar
from censo.validacion import Cobertura, Coherencia, cobertura, cobertura_por_municipio, coherencia

RESOLUCIONES_LINEA_BASE = (8, 7, 6)


@dataclass(frozen=True)
class Resultado:
    censo: Censo
    totales: Totales
    cobertura: Cobertura
    por_municipio: dict[str, dict[str, float]]
    coherencia: Coherencia
    indicadores: dict[str, NDArray[np.float64]]
    nse: NSE
    errores: list[Error]  # todas las reglas × resoluciones, en los hexágonos con ficha propia

    @property
    def densidad(self) -> NDArray[np.float64]:
        return np.asarray(self.censo.poblacion / self.censo.area_celda_km2, dtype=np.float64)

    def error(self, clave: str, resolucion: int = config.RESOLUCION) -> Error:
        for e in self.errores:
            if e.clave == clave and e.resolucion == resolucion:
                return e
        raise KeyError((clave, resolucion))

    def mejor_regla(self, resolucion: int = config.RESOLUCION) -> Error:
        return min((e for e in self.errores if e.resolucion == resolucion), key=lambda e: e.mal_ubicada)


def ejecutar(censo_csv: Path = config.CENSO_CSV, totales_json: Path = config.TOTALES_JSON) -> Resultado:
    c = cargar_censo(censo_csv)
    t = cargar_totales(totales_json)
    propia = c.mascara("hexagono")
    errores = [e for r in RESOLUCIONES_LINEA_BASE for e in evaluar(c, propia, r)]
    return Resultado(
        censo=c,
        totales=t,
        cobertura=cobertura(c, t),
        por_municipio=cobertura_por_municipio(c, t),
        coherencia=coherencia(c),
        indicadores=todos(c),
        nse=calcular_nse(c),
        errores=errores,
    )
