"""Las tablas versionadas de `data/` cumplen lo que dice el README."""

from __future__ import annotations

import numpy as np
import pytest

from censo import config
from censo.datos import cargar_censo, cargar_manzanos, cargar_totales
from censo.linea_base import lado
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


def test_manzanos_por_municipio_suman_los_del_hexagono(res: Resultado) -> None:
    c, t = res.censo, res.totales
    assert c.manzanos_municipio.sum(axis=1).tolist() == c.manzanos.tolist()
    assert np.allclose(c.area_municipio_km2.sum(axis=1), c.area_manzanos_km2, atol=1e-4)
    assert c.manzanos_municipio.sum(axis=0).tolist() == [t.manzanos[m] for m in c.codigos_municipio]


def test_repartir_por_municipio_baja_el_error_de_todas_las_reglas(res: Resultado) -> None:
    """La línea base usa el total de cada municipio, como dice el README. Cifras rehechas aparte: 21,3 % y 26,8 %."""
    e = res.error("manzanos")
    assert e.mal_ubicada == pytest.approx(0.2131, abs=5e-4)
    assert e.mal_ubicada_un_total == pytest.approx(0.2683, abs=5e-4)
    for x in res.errores:
        assert x.mal_ubicada <= x.mal_ubicada_un_total


def test_las_reglas_no_se_equivocan_todas_del_mismo_lado(res: Resultado) -> None:
    """Las que no usan la distancia quedan cortas cerca del centro; las que la usan, al revés."""
    assert {k: lado(s) for k, s in res.sesgo.items()} == {
        "uniforme": "falta cerca",
        "centro": "sobra cerca",
        "manzanos": "falta cerca",
        "area_manzanos": "falta cerca",
        "area_centro": "sobra cerca",
    }
    for s in res.sesgo.values():
        assert sum(s) == pytest.approx(0, abs=1e-3)


def test_sin_dato_no_tiene_valores(res: Resultado) -> None:
    c = res.censo
    sin = c.mascara("sin_dato")
    assert np.all(np.isnan(c.poblacion[sin]))
    assert np.all(np.isfinite(c.poblacion[~sin]))
