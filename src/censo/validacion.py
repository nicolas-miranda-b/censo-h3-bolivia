"""Validación de la tabla: cuánto cubre, si concilia con el total oficial y si es coherente.

* **Cobertura**: cuántos hexágonos y cuánta población vienen de su propia ficha, de un grupo o
  quedan sin dato. La población sin dato se mide contra el total del municipio, no se estima.
* **Conciliación**: Σ población de los hexágonos (propios + grupos) contra el total que el
  geoportal da para todos los manzanos del municipio. La diferencia es la gente de los
  hexágonos sin dato (más, si los hay, redondeos del INE).
* **Coherencia interna**: cada ficha cuenta a las mismas personas en varias tablas (edad, a dónde
  acude, lugar de nacimiento, residencia habitual) y a los mismos hogares en otras (tenencia, agua,
  TIC...). En cada hexágono con ficha propia esos totales tienen que coincidir. La tabla de seguro
  de salud, por su nota (1), no cuenta a quienes residen habitualmente en el exterior: su total
  puede ser menor, nunca mayor.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from censo.datos import Censo, Totales

TOTALES_PERSONAS = ("edad__total", "acude__total", "nacimiento__total", "residencia__total")
TOTAL_SEGURO = "seguro__total"  # sin quienes residen en el exterior (nota 1 de la ficha)
TOTALES_HOGARES = (
    "vivienda__con_personas_presentes",
    "tenencia__total",
    "electricidad__total",
    "agua__total",
    "desague__total",
    "cocina__total",
    "basura__total",
    "tic__total",
)


@dataclass(frozen=True)
class Cobertura:
    hexagonos: dict[str, int]  # fuente → hexágonos
    poblacion: dict[str, float]  # fuente → personas (sin_dato: lo que falta para el total)
    total_oficial: int
    suma_tabla: float  # hexágonos propios + grupos
    manzanos: int


@dataclass(frozen=True)
class Coherencia:
    hexagonos: int
    personas_coinciden: int  # hexágonos donde todos los totales de personas son iguales
    hogares_coinciden: int
    max_dif_personas: float  # mayor diferencia relativa entre totales de personas
    max_dif_hogares: float
    seguro_nunca_mayor: bool  # el total de la tabla de seguro no supera nunca al de edad
    seguro_faltante: float  # 1 − Σ seguro / Σ edad: residentes en el exterior, según la nota (1)


def cobertura(c: Censo, t: Totales) -> Cobertura:
    hexs = {f: int(c.mascara(f).sum()) for f in ("hexagono", "grupo_r7", "sin_dato")}
    pob = {f: float(np.nansum(c.poblacion[c.mascara(f)])) for f in ("hexagono", "grupo_r7")}
    total = sum(t.personas.values())
    suma = pob["hexagono"] + pob["grupo_r7"]
    pob["sin_dato"] = max(0.0, total - suma)
    return Cobertura(
        hexagonos=hexs, poblacion=pob, total_oficial=total, suma_tabla=suma, manzanos=int(c.manzanos.sum())
    )


def _coinciden(c: Censo, nombres: tuple[str, ...], mascara: np.ndarray) -> tuple[int, float]:
    m = np.array([c.var(n)[mascara] for n in nombres])
    ref = m[0]
    dif = np.abs(m - ref).max(axis=0) / np.maximum(ref, 1)
    return int((dif == 0).sum()), float(dif.max())


def coherencia(c: Censo) -> Coherencia:
    propia = c.mascara("hexagono")
    p_ok, p_max = _coinciden(c, TOTALES_PERSONAS, propia)
    h_ok, h_max = _coinciden(c, TOTALES_HOGARES, propia)
    edad, seguro = c.var("edad__total")[propia], c.var(TOTAL_SEGURO)[propia]
    return Coherencia(
        hexagonos=int(propia.sum()),
        personas_coinciden=p_ok,
        hogares_coinciden=h_ok,
        max_dif_personas=p_max,
        max_dif_hogares=h_max,
        seguro_nunca_mayor=bool(np.all(seguro <= edad)),
        seguro_faltante=float(1 - seguro.sum() / edad.sum()),
    )


def cobertura_por_municipio(c: Censo, t: Totales) -> dict[str, dict[str, float]]:
    """Por municipio: total oficial, hexágonos que toca y población de los hexágonos que son solo suyos.

    Un hexágono de borde tiene manzanos de dos municipios y una sola ficha: no se parte.
    """
    out: dict[str, dict[str, float]] = {}
    for mun in t.nombre:
        toca = np.array([mun in m.split("+") for m in c.municipios])
        solo = np.array([m == mun for m in c.municipios])
        con_dato = solo & ~c.mascara("sin_dato")
        out[mun] = {
            "personas_oficial": float(t.personas[mun]),
            "manzanos": float(t.manzanos[mun]),
            "hexagonos": float(toca.sum()),
            "hexagonos_compartidos": float((toca & ~solo).sum()),
            "personas_hexagonos_propios": float(np.nansum(c.poblacion[con_dato])),
        }
    return out
