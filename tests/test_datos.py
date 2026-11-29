"""Las tablas versionadas de `data/` cumplen lo que dice el README."""

from __future__ import annotations

import numpy as np
import pytest

from censo import config
from censo.datos import cargar_censo, cargar_manzanos, cargar_totales
from censo.pipeline import Resultado, ejecutar


@pytest.fixture(scope="module")
def res() -> Resultado:
    return ejecutar()


def test_todos_los_municipios(res: Resultado) -> None:
    assert set(res.totales.nombre) == set(config.MUNICIPIOS)


def test_concilia_con_el_total_oficial(res: Resultado) -> None:
    cob = res.cobertura
    assert cob.suma_tabla <= cob.total_oficial  # lo publicado no puede sumar más que el total
    assert cob.suma_tabla / cob.total_oficial > 0.99


def test_coherencia_interna(res: Resultado) -> None:
    coh = res.coherencia
    assert coh.personas_coinciden == coh.hexagonos
    assert coh.hogares_coinciden == coh.hexagonos
    assert coh.seguro_nunca_mayor


def test_manzanos_y_hexagonos_coinciden() -> None:
    manzanos = cargar_manzanos()
    censo = cargar_censo()
    totales = cargar_totales()
    assert len(manzanos) == sum(totales.manzanos.values())
    assert len({m[f"h3_r{config.RESOLUCION}"] for m in manzanos}) == len(censo)
    assert int(censo.manzanos.sum()) == len(manzanos)


def test_sin_dato_no_tiene_valores(res: Resultado) -> None:
    c = res.censo
    sin = c.mascara("sin_dato")
    assert np.all(np.isnan(c.poblacion[sin]))
    assert np.all(np.isfinite(c.poblacion[~sin]))
