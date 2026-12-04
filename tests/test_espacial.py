"""I de Moran global y local: contra un caso calculado a mano, contra datos al azar y con un patrón claro."""

from __future__ import annotations

import h3
import numpy as np
import pytest

from censo.config import CENTRO
from censo.espacial import (
    NO_SIGNIFICATIVO,
    Vecinos,
    analizar,
    moran_global,
    moran_local,
    por_banda,
    rezago,
    sin_islas,
    vecinos_h3,
)


def _linea(n: int) -> Vecinos:
    """Celdas 0-1-2-...-(n−1) en fila: cada una toca a la anterior y a la siguiente."""
    indices = np.full((n, 2), -1, dtype=np.int64)
    for i in range(n):
        vs = [j for j in (i - 1, i + 1) if 0 <= j < n]
        indices[i, : len(vs)] = vs
    return Vecinos(indices=indices, cantidad=np.array([1 if i in (0, n - 1) else 2 for i in range(n)]))


def _disco(anillos: int) -> tuple[str, ...]:
    return tuple(sorted(h3.grid_disk(h3.latlng_to_cell(CENTRO[0], CENTRO[1], 8), anillos)))


def test_moran_a_mano() -> None:
    # x = 1, 2, 3, 4 en fila → z = −1,5, −0,5, 0,5, 1,5; Σz² = 5.
    # Wz (estandarizada por fila) = −0,5, −0,5, 0,5, 0,5 → Σ z·Wz = 0,75 + 0,25 + 0,25 + 0,75 = 2.
    # I = 2 / 5 = 0,4. Local: m₂ = 5 / 4 → Iᵢ = zᵢ·(Wz)ᵢ / m₂ = 0,6, 0,2, 0,2, 0,6.
    v = _linea(4)
    x = np.array([1.0, 2.0, 3.0, 4.0])
    assert rezago(x - x.mean(), v).tolist() == [-0.5, -0.5, 0.5, 0.5]
    g = moran_global(x, v, permutaciones=99)
    assert g.i == pytest.approx(0.4)
    assert g.esperado == pytest.approx(-1 / 3)
    loc = moran_local(x, v, permutaciones=99)
    assert loc.i.tolist() == pytest.approx([0.6, 0.2, 0.2, 0.6])


def test_vecinos_h3_y_las_islas() -> None:
    disco = _disco(1)  # el centro y sus 6 vecinos
    lejos = h3.latlng_to_cell(CENTRO[0] + 0.5, CENTRO[1], 8)
    celdas = (*disco, lejos)
    v = vecinos_h3(celdas)
    centro = disco.index(h3.latlng_to_cell(CENTRO[0], CENTRO[1], 8))
    assert v.cantidad[centro] == 6
    assert sorted(v.cantidad.tolist()) == [0, 3, 3, 3, 3, 3, 3, 6]  # el anillo toca al centro y a 2 del anillo
    sin, quedan = sin_islas(v)
    assert len(sin) == 7
    assert lejos not in [celdas[i] for i in quedan]
    # la contigüidad es simétrica
    for i in range(len(sin)):
        for j in sin.indices[i, : sin.cantidad[i]]:
            assert i in sin.indices[j, : sin.cantidad[j]]


def test_sin_patron_el_i_promedio_es_el_esperado() -> None:
    celdas = _disco(10)
    v = vecinos_h3(celdas)
    rng = np.random.default_rng(0)
    resultados = [moran_global(rng.normal(size=len(celdas)), v, permutaciones=99, semilla=k) for k in range(60)]
    esperado = -1 / (len(celdas) - 1)
    assert np.mean([g.i for g in resultados]) == pytest.approx(esperado, abs=0.01)
    # al 5 %, el azar solo rechaza pocas veces
    assert np.mean([g.significativo for g in resultados]) < 0.15


def test_con_patron_es_significativo_y_ubica_los_clusteres() -> None:
    celdas = _disco(8)
    lat = np.array([h3.cell_to_latlng(c)[0] for c in celdas])
    a = analizar(celdas, lat, permutaciones=199)
    assert a.moran.i > 0.8
    assert a.moran.p == pytest.approx(1 / 200)  # ninguna permutación llega
    cl = np.array(a.local.cluster)
    assert np.all(lat[a.indices][cl == "AA"] > CENTRO[0])  # el norte es «alto» y está rodeado de alto
    assert np.all(lat[a.indices][cl == "BB"] < CENTRO[0])
    assert (cl == "AA").sum() > 20
    assert (cl == "BB").sum() > 20


def test_la_semilla_no_cambia_la_conclusion() -> None:
    celdas = _disco(8)
    lat = np.array([h3.cell_to_latlng(c)[0] for c in celdas])
    a, b = analizar(celdas, lat, semilla=1), analizar(celdas, lat, semilla=2)
    assert a.moran.i == b.moran.i
    assert a.moran.significativo
    assert b.moran.significativo
    distintos = sum(x != y for x, y in zip(a.local.cluster, b.local.cluster, strict=True))
    assert distintos <= 0.05 * len(celdas)


def test_misma_semilla_mismo_resultado() -> None:
    celdas = _disco(6)
    x = np.random.default_rng(3).normal(size=len(celdas))
    a, b = analizar(celdas, x), analizar(celdas, x)
    assert a.local.cluster == b.local.cluster
    assert a.local.extremas.tolist() == b.local.extremas.tolist()


def test_un_valor_constante_no_marca_clusteres() -> None:
    v = _linea(6)
    x = np.array([5.0, 5.0, 5.0, 5.0, 5.0, 5.000001])
    loc = moran_local(x, v, permutaciones=99)
    assert loc.cluster.count(NO_SIGNIFICATIVO) >= 5


def test_moran_pide_sacar_las_islas() -> None:
    v = vecinos_h3((*_disco(1), h3.latlng_to_cell(CENTRO[0] + 0.5, CENTRO[1], 8)))
    with pytest.raises(ValueError, match="sin vecinos"):
        moran_global(np.arange(8.0), v)


def test_por_banda_cuenta_todo() -> None:
    dist = np.array([1.0, 4.0, 7.0, 12.0, 20.0, 30.0])
    cluster = ("BB", "BB", NO_SIGNIFICATIVO, "AA", "AA", "AB")
    bandas = por_banda(dist, cluster)
    assert sum(b.hexagonos for b in bandas) == len(dist)
    assert bandas[-1].hasta_km is None
    assert bandas[-1].clusteres["AA"] == 1
    assert bandas[0].clusteres["BB"] == 1
