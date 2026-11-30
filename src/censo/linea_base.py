"""Línea base: repartir la población sin el censo por manzano, y cuánto se equivoca cada regla.

Sin las fichas por hexágono, lo habitual es tomar el total del municipio (que el INE publica) y
repartirlo con una regla. Cada regla de este módulo usa solo datos que se tienen sin el censo
por manzano: la grilla, los polígonos de los manzanos (públicos en el mismo geoportal) y la
distancia al centro. Todas reparten **el mismo total** que el censo en los mismos hexágonos, así
que el error es solo de ubicación.

Medidas:

* **población mal ubicada**: ½ Σ |estimada − censo| / Σ censo. Es la fracción de la gente que
  habría que mover de hexágono para que el mapa estimado coincida con el censo (índice de
  disimilitud). 0 % es perfecto.
* **acierto en los más poblados**: de los N hexágonos con más gente según el censo, cuántos
  están entre los N primeros de la regla.
* **correlación de rangos** (Spearman) de la población por hexágono.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

import h3
import numpy as np
from numpy.typing import NDArray

from censo.datos import Censo
from censo.indicadores import spearman

# Escala de la densidad que cae con la distancia al centro: la de la ciudad simulada del
# geomodelo-retail (densidad = 9.500 hab/km² × exp(−d / 6 km), sin el término vial ni el ruido).
ESCALA_CENTRO_KM = 6.0
N_MAS_POBLADOS = 20


@dataclass(frozen=True)
class Regla:
    clave: str
    nombre: str
    descripcion: str
    peso: Callable[[Censo], NDArray[np.float64]]


REGLAS: tuple[Regla, ...] = (
    Regla(
        "uniforme",
        "Igual en cada hexágono habitado",
        "el total repartido en partes iguales entre los hexágonos que tienen al menos un manzano",
        lambda c: np.ones(len(c)),
    ),
    Regla(
        "centro",
        "Densidad que cae con la distancia al centro",
        f"peso exp(−distancia / {ESCALA_CENTRO_KM:g} km), la regla de la ciudad simulada del geomodelo-retail",
        lambda c: np.exp(-c.dist_centro_km / ESCALA_CENTRO_KM),
    ),
    Regla(
        "manzanos",
        "Por cantidad de manzanos",
        "peso = número de manzanos del hexágono",
        lambda c: c.manzanos.astype(np.float64),
    ),
    Regla(
        "area_manzanos",
        "Por área de los manzanos",
        "peso = m² de manzanos del hexágono (área amanzanada)",
        lambda c: c.area_manzanos_km2,
    ),
    Regla(
        "area_centro",
        "Área de los manzanos × distancia al centro",
        f"peso = m² de manzanos × exp(−distancia / {ESCALA_CENTRO_KM:g} km)",
        lambda c: c.area_manzanos_km2 * np.exp(-c.dist_centro_km / ESCALA_CENTRO_KM),
    ),
)


@dataclass(frozen=True)
class Error:
    clave: str
    resolucion: int
    hexagonos: int
    mal_ubicada: float  # fracción de la población
    acierto_top: int  # de N_MAS_POBLADOS
    spearman: float
    error_mediano: float  # mediana de |estimada − censo| / censo por hexágono


def repartir(total: float, peso: NDArray[np.float64]) -> NDArray[np.float64]:
    if peso.sum() <= 0:
        raise ValueError("los pesos de la regla suman cero")
    return np.asarray(total * peso / peso.sum(), dtype=np.float64)


def mal_ubicada(est: NDArray[np.float64], real: NDArray[np.float64]) -> float:
    return float(0.5 * np.abs(est - real).sum() / real.sum())


def acierto_top(est: NDArray[np.float64], real: NDArray[np.float64], n: int = N_MAS_POBLADOS) -> int:
    top_real = set(np.argsort(-real, kind="stable")[:n].tolist())
    top_est = set(np.argsort(-est, kind="stable")[:n].tolist())
    return len(top_real & top_est)


def agregar(celdas: tuple[str, ...], valores: NDArray[np.float64], resolucion: int) -> NDArray[np.float64]:
    """Suma por padre H3 de `resolucion`, en orden de identificador del padre."""
    padres = np.array([h3.cell_to_parent(c, resolucion) for c in celdas])
    unicos, inv = np.unique(padres, return_inverse=True)
    out = np.zeros(len(unicos))
    np.add.at(out, inv, valores)
    return out


def evaluar(c: Censo, mascara: NDArray[np.bool_], resolucion: int) -> list[Error]:
    """Errores de cada regla en los hexágonos de `mascara`, agregados a `resolucion` (≤ la de la tabla)."""
    celdas = tuple(np.array(c.celdas)[mascara].tolist())
    real8 = c.poblacion[mascara]
    real = agregar(celdas, real8, resolucion)
    out = []
    for r in REGLAS:
        est8 = repartir(real8.sum(), r.peso(c)[mascara])
        est = agregar(celdas, est8, resolucion)
        pos = real > 0
        out.append(
            Error(
                clave=r.clave,
                resolucion=resolucion,
                hexagonos=len(real),
                mal_ubicada=mal_ubicada(est, real),
                acierto_top=acierto_top(est, real),
                spearman=spearman(est, real),
                error_mediano=float(np.median(np.abs(est[pos] - real[pos]) / real[pos])),
            )
        )
    return out


def regla(clave: str) -> Regla:
    for r in REGLAS:
        if r.clave == clave:
            return r
    raise KeyError(clave)
