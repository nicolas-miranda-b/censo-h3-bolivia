"""Línea base: repartir la población sin el censo por manzano, y cuánto se equivoca cada regla.

Sin las fichas por hexágono, lo habitual es tomar el total de cada municipio (que el INE publica) y
repartirlo entre sus hexágonos con una regla. Cada regla de este módulo usa solo datos que se tienen
sin el censo por manzano: la grilla, los polígonos de los manzanos (públicos en el mismo geoportal) y
la distancia al centro.

El total de cada municipio se escala por un mismo factor (gente en los hexágonos que se comparan /
total oficial de los municipios, 0,9985), así que todas las reglas reparten **el mismo total** que el
censo y el error es solo de ubicación. Un hexágono de borde recibe de cada uno de sus municipios la
parte que le toca por sus manzanos. Como referencia se calcula también el reparto de **un solo total**
para todos los municipios juntos, que es más flojo: no usa lo que el INE publica de cada uno.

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
from itertools import pairwise

import h3
import numpy as np
from numpy.typing import NDArray

from censo.datos import Censo, Totales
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
    peso: Callable[[Censo], NDArray[np.float64]]  # hexágono × municipio (`Censo.codigos_municipio`)


def _parte(c: Censo) -> NDArray[np.float64]:
    """Qué parte de los manzanos del hexágono es de cada municipio (1 si no es de borde)."""
    return np.asarray(c.manzanos_municipio / c.manzanos[:, None], dtype=np.float64)


def _caida(c: Censo) -> NDArray[np.float64]:
    return np.asarray(np.exp(-c.dist_centro_km / ESCALA_CENTRO_KM)[:, None], dtype=np.float64)


REGLAS: tuple[Regla, ...] = (
    Regla(
        "uniforme",
        "Igual en cada hexágono habitado",
        "el total del municipio en partes iguales entre sus hexágonos con al menos un manzano",
        _parte,
    ),
    Regla(
        "centro",
        "Densidad que cae con la distancia al centro",
        f"peso exp(−distancia / {ESCALA_CENTRO_KM:g} km), la regla de la ciudad simulada del geomodelo-retail",
        lambda c: _parte(c) * _caida(c),
    ),
    Regla(
        "manzanos",
        "Por cantidad de manzanos",
        "peso = número de manzanos del municipio en el hexágono",
        lambda c: c.manzanos_municipio.astype(np.float64),
    ),
    Regla(
        "area_manzanos",
        "Por área de los manzanos",
        "peso = m² de manzanos del municipio en el hexágono (área amanzanada)",
        lambda c: c.area_municipio_km2,
    ),
    Regla(
        "area_centro",
        "Área de los manzanos × distancia al centro",
        f"peso = m² de manzanos × exp(−distancia / {ESCALA_CENTRO_KM:g} km)",
        lambda c: c.area_municipio_km2 * _caida(c),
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
    mal_ubicada_un_total: float  # la misma medida repartiendo un solo total para todos los municipios


def repartir(total: float, peso: NDArray[np.float64]) -> NDArray[np.float64]:
    if peso.sum() <= 0:
        raise ValueError("los pesos de la regla suman cero")
    return np.asarray(total * peso / peso.sum(), dtype=np.float64)


def estimar(
    c: Censo, t: Totales, r: Regla, mascara: NDArray[np.bool_], por_municipio: bool = True
) -> NDArray[np.float64]:
    """Personas que la regla pone en cada hexágono de `mascara`; suman lo mismo que el censo ahí.

    Con `por_municipio`, cada municipio reparte su total oficial entre sus hexágonos. Sin él, se reparte
    un solo total entre todos (la referencia más floja).
    """
    total = float(c.poblacion[mascara].sum())
    peso = r.peso(c)[mascara]
    if not por_municipio:
        return repartir(total, peso.sum(axis=1))
    oficial = np.array([t.personas[m] for m in c.codigos_municipio], dtype=np.float64)
    de_cada_uno = total * oficial / oficial.sum()
    return np.asarray(sum(repartir(p, peso[:, j]) for j, p in enumerate(de_cada_uno)), dtype=np.float64)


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


def sesgo_por_banda(
    est: NDArray[np.float64], real: NDArray[np.float64], dist_km: NDArray[np.float64], bandas: tuple[float, ...]
) -> tuple[float, ...]:
    """Personas de más (+) o de menos (−) que pone la regla en cada banda de distancia al centro."""
    banda = np.digitize(dist_km, bandas) - 1
    return tuple(float((est - real)[banda == j].sum()) for j in range(len(bandas)))


def lado(sesgo: tuple[float, ...]) -> str:
    """De qué lado se equivoca una regla según la distancia: lo decide el signo de cada banda.

    «falta cerca»: de menos cerca del centro y de más lejos, con un solo cambio de signo; «sobra cerca»:
    al revés; «mixto»: cualquier otro caso.
    """
    signos = [s > 0 for s in sesgo]
    cambios = sum(a != b for a, b in pairwise(signos))
    if cambios != 1:
        return "mixto"
    return "sobra cerca" if signos[0] else "falta cerca"


def evaluar(c: Censo, t: Totales, mascara: NDArray[np.bool_], resolucion: int) -> list[Error]:
    """Errores de cada regla en los hexágonos de `mascara`, agregados a `resolucion` (≤ la de la tabla)."""
    celdas = tuple(np.array(c.celdas)[mascara].tolist())
    real8 = c.poblacion[mascara]
    real = agregar(celdas, real8, resolucion)
    out = []
    for r in REGLAS:
        est = agregar(celdas, estimar(c, t, r, mascara), resolucion)
        un_total = agregar(celdas, estimar(c, t, r, mascara, por_municipio=False), resolucion)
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
                mal_ubicada_un_total=mal_ubicada(un_total, real),
            )
        )
    return out


def regla(clave: str) -> Regla:
    for r in REGLAS:
        if r.clave == clave:
            return r
    raise KeyError(clave)
