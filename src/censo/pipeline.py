"""El cálculo completo, de las tablas versionadas a las cifras del README.

Sin red. El único azar son las permutaciones del I de Moran, con semilla fija (`espacial.SEMILLA`).
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
from numpy.typing import NDArray

from censo import config
from censo.datos import Censo, Totales, cargar_censo, cargar_totales
from censo.espacial import BANDAS_KM, Analisis, analizar, clusteres_al_azar
from censo.indicadores import NSE, calcular_nse, todos
from censo.linea_base import REGLAS, Error, estimar, evaluar, sesgo_por_banda
from censo.ruido import Intervalos
from censo.ruido import calcular as calcular_intervalos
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
    estimadas: dict[str, NDArray[np.float64]]  # regla → personas que pone en cada hexágono con ficha propia
    sesgo: dict[str, tuple[float, ...]]  # regla → personas de más o de menos en cada banda de `BANDAS_KM`
    errores: list[Error]  # todas las reglas × resoluciones, en los hexágonos con ficha propia
    espacial: dict[str, Analisis]  # regla → I de Moran y LISA de su error a resolución 8
    espacial_relativo: Analisis  # la mejor regla con el error relativo (sensibilidad a la medida)
    clusteres_azar: dict[str, float]  # la mejor regla con sus errores barajados: clústeres del azar solo
    intervalos: Intervalos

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

    def peor_regla(self, resolucion: int = config.RESOLUCION) -> Error:
        return max((e for e in self.errores if e.resolucion == resolucion), key=lambda e: e.mal_ubicada)


# Piso del denominador del error relativo: sin él, un hexágono de 20 personas con 200 estimadas
# (error de 900 %) pesaría más que un barrio denso con miles de personas de menos. 500 personas está
# cerca de la mediana de los hexágonos con ficha propia (430).
PISO_RELATIVO = 500.0


def ejecutar(censo_csv: Path = config.CENSO_CSV, totales_json: Path = config.TOTALES_JSON) -> Resultado:
    c = cargar_censo(censo_csv)
    t = cargar_totales(totales_json)
    propia = c.mascara("hexagono")
    errores = [e for r in RESOLUCIONES_LINEA_BASE for e in evaluar(c, t, propia, r)]
    celdas = tuple(np.array(c.celdas)[propia].tolist())
    pos = np.nonzero(propia)[0]
    real = c.poblacion[propia]
    estimadas = {r.clave: estimar(c, t, r, propia) for r in REGLAS}
    espacial = {k: analizar(celdas, est - real, pos) for k, est in estimadas.items()}
    mejor = min((e for e in errores if e.resolucion == config.RESOLUCION), key=lambda e: e.mal_ubicada).clave
    err = estimadas[mejor] - real
    return Resultado(
        censo=c,
        totales=t,
        cobertura=cobertura(c, t),
        por_municipio=cobertura_por_municipio(c, t),
        coherencia=coherencia(c),
        indicadores=todos(c),
        nse=calcular_nse(c),
        estimadas=estimadas,
        sesgo={k: sesgo_por_banda(est, real, c.dist_centro_km[propia], BANDAS_KM) for k, est in estimadas.items()},
        errores=errores,
        espacial=espacial,
        espacial_relativo=analizar(celdas, err / np.maximum(real, PISO_RELATIVO), pos),
        clusteres_azar=clusteres_al_azar(celdas, err),
        intervalos=calcular_intervalos(c),
    )
