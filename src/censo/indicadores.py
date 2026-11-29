"""Indicadores por hexágono y un índice de nivel socioeconómico (NSE) con nombre y fórmula.

Cada indicador es un cociente de dos variables de la misma ficha (numerador / denominador), así
que no depende del tamaño del hexágono. El NSE es el promedio de cinco indicadores
estandarizados (con medias y desvíos ponderados por población) y se corta en quintiles de
población: NSE 1 es el 20 % de la gente que vive en los hexágonos de índice más bajo.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from censo.datos import Censo

# nombre → (numerador, denominador, descripción)
INDICADORES: dict[str, tuple[tuple[str, ...], str, str]] = {
    "menores_20": (("edad__de_0_a_19",), "edad__total", "personas de 0 a 19 años"),
    "mayores_60": (("edad__de_60_o_mas",), "edad__total", "personas de 60 años o más"),
    "superior": (("instruccion__superior",), "instruccion__total", "personas de 19 años o más con educación superior"),
    "seguro": (
        ("seguro__caja_de_salud", "seguro__seguro_privado_de_salud"),
        "seguro__total",
        "personas con caja de salud o seguro privado",
    ),
    "internet": (("tic__internet_fijo_o_movil",), "tic__total", "hogares con internet fijo o móvil"),
    "gas_red": (("cocina__gas_por_caneria_a_domicilio",), "cocina__total", "hogares que cocinan con gas por cañería"),
    "alcantarillado": (
        ("desague__a_la_red_de_alcantarillado",),
        "desague__total",
        "hogares con desagüe a la red de alcantarillado",
    ),
    "alquiler": (("tenencia__alquilada",), "tenencia__total", "hogares en vivienda alquilada"),
    "desocupadas": (
        ("vivienda__viviendas_particulares_desocupadas",),
        "vivienda__viviendas_particulares",
        "viviendas particulares desocupadas",
    ),
    "automedica": (
        ("acude__farmacia_sin_receta_medica_o_se_automedica",),
        "acude__total",
        "personas que ante un problema de salud van a la farmacia sin receta o se automedican",
    ),
    "salud_privada": (
        ("acude__consultorio_clinica_hospital_de_salud_privado",),
        "acude__total",
        "personas que ante un problema de salud van a un consultorio, clínica u hospital privado",
    ),
}
COMPONENTES_NSE = ("superior", "seguro", "internet", "gas_red", "alcantarillado")
QUINTILES = 5


@dataclass(frozen=True)
class NSE:
    indice: NDArray[np.float64]  # promedio de z; NaN sin dato
    quintil: NDArray[np.float64]  # 1 a 5; NaN sin dato
    cortes: NDArray[np.float64]  # 4 cortes del índice entre quintiles
    alfa_cronbach: float
    correlacion_min: float  # la menor correlación entre dos componentes
    estabilidad: dict[str, float]  # componente → correlación de rangos del índice sin él contra el completo


def indicador(c: Censo, nombre: str) -> NDArray[np.float64]:
    nums, den, _ = INDICADORES[nombre]
    numerador = np.sum([c.var(n) for n in nums], axis=0)
    denominador = c.var(den)
    out = np.full(len(c), np.nan)
    ok = denominador > 0
    out[ok] = numerador[ok] / denominador[ok]
    return out


def todos(c: Censo) -> dict[str, NDArray[np.float64]]:
    return {n: indicador(c, n) for n in INDICADORES}


def _ponderados(x: NDArray[np.float64], w: NDArray[np.float64]) -> tuple[float, float]:
    m = float(np.average(x, weights=w))
    return m, float(np.sqrt(np.average((x - m) ** 2, weights=w)))


def _rangos(x: NDArray[np.float64]) -> NDArray[np.float64]:
    orden = np.argsort(x, kind="stable")
    r = np.empty(len(x))
    r[orden] = np.arange(len(x), dtype=np.float64)
    return r


def spearman(a: NDArray[np.float64], b: NDArray[np.float64]) -> float:
    return float(np.corrcoef(_rangos(a), _rangos(b))[0, 1])


def cuantiles_ponderados(
    x: NDArray[np.float64], w: NDArray[np.float64], qs: NDArray[np.float64]
) -> NDArray[np.float64]:
    orden = np.argsort(x, kind="stable")
    acum = np.cumsum(w[orden]) / w.sum()
    return np.asarray(x[orden][np.searchsorted(acum, qs)], dtype=np.float64)


def _indice(z: dict[str, NDArray[np.float64]], componentes: tuple[str, ...]) -> NDArray[np.float64]:
    return np.asarray(np.mean([z[k] for k in componentes], axis=0), dtype=np.float64)


def calcular_nse(c: Censo, componentes: tuple[str, ...] = COMPONENTES_NSE) -> NSE:
    ind = {k: indicador(c, k) for k in componentes}
    pob = c.poblacion
    ok = np.isfinite(pob) & (pob > 0)
    for k in componentes:
        ok &= np.isfinite(ind[k])
    w = pob[ok]
    z: dict[str, NDArray[np.float64]] = {}
    for k in componentes:
        m, s = _ponderados(ind[k][ok], w)
        z[k] = (ind[k][ok] - m) / s
    idx = _indice(z, componentes)

    cortes = cuantiles_ponderados(idx, w, np.arange(1, QUINTILES) / QUINTILES)
    quintil = np.searchsorted(cortes, idx, side="right") + 1

    n_comp = len(componentes)
    var_items = sum(float(np.var(z[c_])) for c_ in componentes)
    var_total = float(np.var(np.sum([z[c_] for c_ in componentes], axis=0)))
    alfa = n_comp / (n_comp - 1) * (1 - var_items / var_total)
    corr = np.corrcoef(np.array([z[c_] for c_ in componentes]))
    corr_min = float(corr[np.triu_indices(n_comp, 1)].min())
    estabilidad = {
        sacado: spearman(idx, _indice(z, tuple(c_ for c_ in componentes if c_ != sacado))) for sacado in componentes
    }

    indice = np.full(len(c), np.nan)
    indice[ok] = idx
    q = np.full(len(c), np.nan)
    q[ok] = quintil
    return NSE(
        indice=indice, quintil=q, cortes=cortes, alfa_cronbach=alfa, correlacion_min=corr_min, estabilidad=estabilidad
    )
