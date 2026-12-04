"""Indicadores ruidosos: intervalo de Wilson al 95 % de cada porcentaje por hexágono.

El censo cuenta a todos, así que no hay error de muestreo. Pero un porcentaje calculado sobre 40
personas se mueve mucho con pocos casos: si se lo usa como la propensión del barrio (para ordenar
zonas, para un modelo), su incertidumbre es la de una proporción binomial con ese denominador.
El intervalo de Wilson la mide sin salirse de [0, 1] y sin colapsar en 0 % o 100 %.

Hay dos supuestos que lo hacen optimista: las personas de un mismo hogar se parecen entre sí (el
denominador efectivo es menor), y no hay otra fuente de variación que el conteo.

Secreto estadístico: se usan solo el numerador y el denominador de la ficha que el INE publica.
En un hexágono `grupo_r7` (estimado a partir de la ficha de un grupo) el intervalo es **el del
grupo**: se suman los valores repartidos de los hexágonos del grupo, que devuelven exactamente la
ficha publicada del grupo. No se desagrega nada hacia abajo.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from censo.datos import Censo
from censo.indicadores import INDICADORES

Z95 = 1.959963984540054
# Ancho del intervalo (en puntos porcentuales) por encima del cual un indicador es «ruidoso». 20
# puntos es más que el salto entre dos quintiles de NSE vecinos en todos los indicadores de la web:
# con un intervalo así, el hexágono no se puede ubicar ni en su quintil.
UMBRAL_PP = 20.0
# Los cuatro porcentajes que exporta la web, con su campo corto en `censo.json`.
INDICADORES_WEB: dict[str, str] = {"sup": "superior", "seg": "seguro", "int": "internet", "auto": "automedica"}


@dataclass(frozen=True)
class Intervalos:
    """Por indicador: numerador y denominador usados (del hexágono o de su grupo) y el intervalo, en [0, 1]."""

    num: dict[str, NDArray[np.float64]]
    den: dict[str, NDArray[np.float64]]
    bajo: dict[str, NDArray[np.float64]]
    alto: dict[str, NDArray[np.float64]]
    umbral_pp: float

    def ancho_pp(self, clave: str) -> NDArray[np.float64]:
        return np.asarray((self.alto[clave] - self.bajo[clave]) * 100, dtype=np.float64)

    def ruidoso(self, clave: str) -> NDArray[np.bool_]:
        """Ancho > umbral, comparado en centésimas de punto para que un último bit no cambie el resultado."""
        ancho = np.round(self.ancho_pp(clave), 2)
        return np.asarray(np.nan_to_num(ancho, nan=0.0) > self.umbral_pp, dtype=np.bool_)

    @property
    def algun_ruidoso(self) -> NDArray[np.bool_]:
        """El hexágono tiene al menos uno de los cuatro indicadores de la web ruidoso."""
        return np.asarray(np.any([self.ruidoso(k) for k in self.num], axis=0), dtype=np.bool_)


def wilson(x: NDArray[np.float64], n: NDArray[np.float64], z: float = Z95) -> tuple[NDArray[np.float64], ...]:
    """Extremos del intervalo de Wilson de x éxitos en n; NaN donde n ≤ 0 o no hay dato."""
    x = np.asarray(x, dtype=np.float64)
    n = np.asarray(n, dtype=np.float64)
    ok = np.isfinite(x) & np.isfinite(n) & (n > 0)
    bajo = np.full(x.shape, np.nan)
    alto = np.full(x.shape, np.nan)
    p = np.clip(x[ok] / n[ok], 0.0, 1.0)
    nn = n[ok]
    centro = (p + z**2 / (2 * nn)) / (1 + z**2 / nn)
    medio = z / (1 + z**2 / nn) * np.sqrt(p * (1 - p) / nn + z**2 / (4 * nn**2))
    bajo[ok] = np.clip(centro - medio, 0.0, 1.0)
    alto[ok] = np.clip(centro + medio, 0.0, 1.0)
    return bajo, alto


def num_den(c: Censo, nombre: str) -> tuple[NDArray[np.float64], NDArray[np.float64]]:
    """Numerador y denominador publicados: los del hexágono, o los del grupo para `grupo_r7`."""
    nums, den_var, _ = INDICADORES[nombre]
    num = np.sum([c.var(n) for n in nums], axis=0)
    den = c.var(den_var).copy()
    grupos = np.array(c.grupo)
    en_grupo = c.mascara("grupo_r7")
    for g in sorted(set(grupos[en_grupo].tolist())):
        m = en_grupo & (grupos == g)
        # Cada hexágono guarda round(valor del grupo × peso, 3) y los pesos suman 1: redondear la suma
        # devuelve el conteo entero de la ficha del grupo.
        num[m] = round(float(num[m].sum()))
        den[m] = round(float(den[m].sum()))
    return num, den


def calcular(c: Censo, umbral_pp: float = UMBRAL_PP) -> Intervalos:
    num: dict[str, NDArray[np.float64]] = {}
    den: dict[str, NDArray[np.float64]] = {}
    bajo: dict[str, NDArray[np.float64]] = {}
    alto: dict[str, NDArray[np.float64]] = {}
    for corto, nombre in INDICADORES_WEB.items():
        num[corto], den[corto] = num_den(c, nombre)
        bajo[corto], alto[corto] = wilson(num[corto], den[corto])
    return Intervalos(num=num, den=den, bajo=bajo, alto=alto, umbral_pp=umbral_pp)
