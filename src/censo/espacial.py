"""Dónde falla una regla de reparto: autocorrelación espacial de su error (I de Moran y LISA).

Si el error de una regla fuera ruido, un hexágono sobreestimado tendría vecinos sobreestimados o
subestimados por igual. Si la regla falla en zonas enteras (la periferia de loteos, el anillo
consolidado), los errores del mismo signo se juntan. Se mide con:

* **I de Moran global**: I = Σᵢ zᵢ · (Wz)ᵢ / Σᵢ zᵢ², con z el error centrado y W la matriz de
  vecinos estandarizada por fila (cada vecino pesa 1/k). Bajo aleatoriedad, E[I] = −1/(n − 1).
* **I de Moran local (LISA)**: Iᵢ = zᵢ · (Wz)ᵢ / m₂, con m₂ = Σ z² / n. Un hexágono es
  «alto-alto» si la regla pone gente de más en él y en sus vecinos (zᵢ > 0, (Wz)ᵢ > 0) y el Iᵢ es
  significativo; «bajo-bajo» si pone de menos en los dos.

Vecinos: contigüidad H3 (los hasta 6 hexágonos de `grid_disk(h, 1)` que están en el análisis). Un
hexágono sin vecinos en el análisis (isla) queda fuera.

Inferencia por permutación con semilla fija: para el global se permutan los errores entre los
hexágonos; para el local, con zᵢ fijo se sortean sus k vecinos entre los otros n − 1 (permutación
condicional). El p es el pseudo p de una cola en la dirección de lo observado,
(#{simulaciones al menos tan extremas} + 1) / (permutaciones + 1). La significancia se decide
contando simulaciones (enteros), con una tolerancia en la comparación de flotantes, para que un
último bit distinto entre Windows y Linux no cambie un hexágono de clúster.
"""

from __future__ import annotations

from dataclasses import dataclass

import h3
import numpy as np
from numpy.typing import NDArray

PERMUTACIONES = 999
SEMILLA = 2024
ALFA = 0.05
TOLERANCIA = 1e-9  # en unidades de z (desvíos): muy por debajo de cualquier diferencia real
# Bandas de distancia a la plaza para decir dónde quedan los clústeres (no son los anillos viales).
BANDAS_KM = (0.0, 3.0, 6.0, 10.0, 15.0)
CUADRANTES = ("AA", "BB", "AB", "BA")  # alto-alto, bajo-bajo, alto rodeado de bajo, bajo rodeado de alto
NO_SIGNIFICATIVO = "ns"


@dataclass(frozen=True)
class Vecinos:
    """Vecinos de contigüidad H3 como matriz de índices rellenada con −1 (una fila por celda)."""

    indices: NDArray[np.int64]  # (n, kmax), −1 donde no hay vecino
    cantidad: NDArray[np.int64]  # (n,)

    def __len__(self) -> int:
        return len(self.cantidad)


@dataclass(frozen=True)
class MoranGlobal:
    n: int
    i: float
    esperado: float  # −1/(n − 1)
    media_sim: float
    desvio_sim: float
    p: float  # pseudo p de una cola en la dirección de lo observado
    permutaciones: int

    @property
    def z(self) -> float:
        return (self.i - self.media_sim) / self.desvio_sim

    @property
    def significativo(self) -> bool:
        return self.p <= ALFA + 1e-12


@dataclass(frozen=True)
class MoranLocal:
    """Iᵢ, su p y su clúster, en el orden de las celdas analizadas (las islas no están)."""

    i: NDArray[np.float64]
    rezago: NDArray[np.float64]  # (Wz)ᵢ
    z: NDArray[np.float64]
    extremas: NDArray[np.int64]  # simulaciones al menos tan extremas como lo observado
    permutaciones: int
    cluster: tuple[str, ...]  # "AA", "BB", "AB", "BA" o "ns"

    @property
    def p(self) -> NDArray[np.float64]:
        return np.asarray((self.extremas + 1) / (self.permutaciones + 1), dtype=np.float64)

    def contar(self) -> dict[str, int]:
        return {k: self.cluster.count(k) for k in (*CUADRANTES, NO_SIGNIFICATIVO)}


def vecinos_h3(celdas: tuple[str, ...] | list[str]) -> Vecinos:
    pos = {c: i for i, c in enumerate(celdas)}
    listas = [sorted(pos[v] for v in h3.grid_disk(c, 1) if v != c and v in pos) for c in celdas]
    kmax = max((len(v) for v in listas), default=0)
    indices = np.full((len(celdas), max(kmax, 1)), -1, dtype=np.int64)
    for i, v in enumerate(listas):
        indices[i, : len(v)] = v
    return Vecinos(indices=indices, cantidad=np.array([len(v) for v in listas], dtype=np.int64))


def sin_islas(v: Vecinos) -> tuple[Vecinos, NDArray[np.int64]]:
    """Saca las celdas sin vecinos y renumera. Devuelve los vecinos nuevos y las posiciones que quedan.

    La contigüidad es simétrica: el vecino de una celda con vecinos también tiene vecinos, así que
    sacar las islas no deja a nadie sin vecinos.
    """
    quedan = np.nonzero(v.cantidad > 0)[0]
    nuevo = np.full(len(v), -1, dtype=np.int64)
    nuevo[quedan] = np.arange(len(quedan))
    viejos = v.indices[quedan]
    indices = np.where(viejos >= 0, nuevo[np.maximum(viejos, 0)], -1)
    return Vecinos(indices=indices, cantidad=v.cantidad[quedan]), quedan


def rezago(z: NDArray[np.float64], v: Vecinos) -> NDArray[np.float64]:
    """(Wz)ᵢ con W estandarizada por fila: el promedio de z en los vecinos de i. Acepta z de (n,) o (m, n)."""
    relleno = np.concatenate([z, np.zeros((*z.shape[:-1], 1))], axis=-1)
    idx = np.where(v.indices >= 0, v.indices, z.shape[-1])
    return np.asarray(relleno[..., idx].sum(axis=-1) / v.cantidad, dtype=np.float64)


def _centrar(x: NDArray[np.float64]) -> NDArray[np.float64]:
    return np.asarray(x - x.mean(), dtype=np.float64)


def _extremas(sim: NDArray[np.float64], obs: NDArray[np.float64], permutaciones: int) -> NDArray[np.int64]:
    """Cuántas simulaciones son al menos tan extremas como lo observado, en su misma dirección (por columna)."""
    mayores = np.sum(sim >= obs - TOLERANCIA, axis=0)
    menores = np.sum(sim <= obs + TOLERANCIA, axis=0)
    return np.asarray(np.where(mayores <= permutaciones - mayores, mayores, menores), dtype=np.int64)


def moran_global(
    x: NDArray[np.float64], v: Vecinos, permutaciones: int = PERMUTACIONES, semilla: int = SEMILLA
) -> MoranGlobal:
    if np.any(v.cantidad == 0):
        raise ValueError("hay celdas sin vecinos: sacarlas antes con sin_islas()")
    z = _centrar(x)
    n = len(z)
    i_obs = float(z @ rezago(z, v) / (z @ z))
    rng = np.random.default_rng(semilla)
    perm = np.array([rng.permutation(n) for _ in range(permutaciones)])
    zp = z[perm]
    sims = np.sum(zp * rezago(zp, v), axis=1) / (z @ z)
    extremas = int(_extremas(sims[:, None], np.array([i_obs]), permutaciones)[0])
    return MoranGlobal(
        n=n,
        i=i_obs,
        esperado=-1 / (n - 1),
        media_sim=float(sims.mean()),
        desvio_sim=float(sims.std(ddof=1)),
        p=(extremas + 1) / (permutaciones + 1),
        permutaciones=permutaciones,
    )


def moran_local(
    x: NDArray[np.float64], v: Vecinos, permutaciones: int = PERMUTACIONES, semilla: int = SEMILLA
) -> MoranLocal:
    if np.any(v.cantidad == 0):
        raise ValueError("hay celdas sin vecinos: sacarlas antes con sin_islas()")
    z = _centrar(x)
    z = z / np.sqrt(np.mean(z**2))  # en desvíos: m₂ = 1 y la tolerancia queda en una escala conocida
    n = len(z)
    lag = rezago(z, v)
    i_loc = z * lag
    kmax = int(v.cantidad.max())
    rng = np.random.default_rng(semilla)
    # Las mismas posiciones sorteadas para todas las celdas (como esda): una fila por permutación.
    sorteo = np.array([rng.permutation(n - 1)[:kmax] for _ in range(permutaciones)], dtype=np.int64)
    extremas = np.empty(n, dtype=np.int64)
    for i in range(n):
        k = int(v.cantidad[i])
        otros = sorteo[:, :k]
        otros = otros + (otros >= i)  # saltea a la celda i
        sim = z[i] * z[otros].mean(axis=1)
        extremas[i] = _extremas(sim[:, None], np.array([i_loc[i]]), permutaciones)[0]
    limite = round(ALFA * (permutaciones + 1))  # p ≤ α  ⇔  extremas + 1 ≤ α (P + 1)
    cluster = []
    for i in range(n):
        if extremas[i] + 1 > limite or z[i] == 0 or lag[i] == 0:
            cluster.append(NO_SIGNIFICATIVO)
        elif z[i] > 0:
            cluster.append("AA" if lag[i] > 0 else "AB")
        else:
            cluster.append("BB" if lag[i] < 0 else "BA")
    return MoranLocal(i=i_loc, rezago=lag, z=z, extremas=extremas, permutaciones=permutaciones, cluster=tuple(cluster))


@dataclass(frozen=True)
class Analisis:
    """El error de una regla en las celdas analizadas, con su I global y su LISA."""

    indices: NDArray[np.int64]  # posiciones de las celdas analizadas en la tabla de origen
    islas: int
    error: NDArray[np.float64]
    moran: MoranGlobal
    local: MoranLocal


def analizar(
    celdas: tuple[str, ...],
    x: NDArray[np.float64],
    posiciones: NDArray[np.int64] | None = None,
    permutaciones: int = PERMUTACIONES,
    semilla: int = SEMILLA,
) -> Analisis:
    """I global y LISA de `x` (un valor por celda) con vecinos H3, sin las islas.

    `posiciones` dice dónde está cada celda en la tabla de origen (por defecto, 0..n−1): `indices`
    del resultado son posiciones en esa tabla.
    """
    v, quedan = sin_islas(vecinos_h3(celdas))
    xx = np.asarray(x, dtype=np.float64)[quedan]
    pos = np.arange(len(celdas), dtype=np.int64) if posiciones is None else np.asarray(posiciones, dtype=np.int64)
    return Analisis(
        indices=pos[quedan],
        islas=len(celdas) - len(quedan),
        error=xx,
        moran=moran_global(xx, v, permutaciones, semilla),
        local=moran_local(xx, v, permutaciones, semilla),
    )


def clusteres_al_azar(
    celdas: tuple[str, ...], x: NDArray[np.float64], veces: int = 20, semilla: int = SEMILLA
) -> dict[str, float]:
    """Línea base: cuántos hexágonos salen en cada clúster si los mismos errores se barajan entre las celdas.

    Con α = 5 % y una prueba por hexágono, el azar solo ya marca algunos: esto dice cuántos.
    """
    v, quedan = sin_islas(vecinos_h3(celdas))
    xx = np.asarray(x, dtype=np.float64)[quedan]
    rng = np.random.default_rng(semilla + 1)
    cuentas = dict.fromkeys((*CUADRANTES, NO_SIGNIFICATIVO), 0)
    for _ in range(veces):
        loc = moran_local(rng.permutation(xx), v, permutaciones=PERMUTACIONES, semilla=semilla)
        for k, n in loc.contar().items():
            cuentas[k] += n
    return {k: n / veces for k, n in cuentas.items()}


@dataclass(frozen=True)
class Banda:
    desde_km: float
    hasta_km: float | None  # None: sin tope
    hexagonos: int
    clusteres: dict[str, int]


def por_banda(
    dist_km: NDArray[np.float64], cluster: tuple[str, ...], bandas: tuple[float, ...] = BANDAS_KM
) -> list[Banda]:
    cl = np.array(cluster)
    out = []
    for j, desde in enumerate(bandas):
        hasta = bandas[j + 1] if j + 1 < len(bandas) else None
        m = (dist_km >= desde) & (dist_km < (hasta if hasta is not None else np.inf))
        out.append(
            Banda(
                desde_km=desde,
                hasta_km=hasta,
                hexagonos=int(m.sum()),
                clusteres={k: int(((cl == k) & m).sum()) for k in (*CUADRANTES, NO_SIGNIFICATIVO)},
            )
        )
    return out
