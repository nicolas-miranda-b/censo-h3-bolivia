"""El JSON de la página y el README dicen lo mismo, y las claves nuevas tienen la forma documentada."""

from __future__ import annotations

import json
import re
from typing import Any

import pytest

from censo import config
from censo.formato import miles, pct
from censo.indicadores import INDICADORES_QUINTIL
from censo.pipeline import Resultado, ejecutar
from censo.reporte import bloque_nse, marcas
from censo.web import datos

CLAVES_V1 = ("h3", "f", "pob", "dens", "nse", "sup", "seg", "int", "auto", "est")


@pytest.fixture(scope="module")
def res() -> Resultado:
    return ejecutar()


@pytest.fixture(scope="module")
def web(res: Resultado) -> dict[str, Any]:
    return datos(res)


def _filas_nse(texto: str) -> list[list[str]]:
    """Las filas de datos de la tabla por quintil de un bloque `cifras-nse`."""
    return [
        [c.strip() for c in linea.strip("|").split("|")]
        for linea in texto.splitlines()
        if re.match(r"\| [1-5] \|", linea)
    ]


def _como_readme(fila: dict[str, Any]) -> list[str]:
    """Una fila de `quintiles.filas` escrita como en el README, desde el numerador y el denominador del JSON."""
    valores = [pct(v["num"] / v["den"], 0) for v in (fila["valores"][k] for k in INDICADORES_QUINTIL)]
    return [str(fila["nse"]), miles(fila["hexagonos"]), miles(fila["personas"]), *valores]


def test_readme_y_json_salen_de_la_misma_tabla(res: Resultado, web: dict[str, Any]) -> None:
    filas = _filas_nse(bloque_nse(res))
    assert len(filas) == 5
    assert filas == [_como_readme(f) for f in web["quintiles"]["filas"]]


def test_readme_y_json_versionados_dicen_lo_mismo() -> None:
    readme = (config.RAIZ / "README.md").read_text(encoding="utf-8")
    ini, fin = marcas("nse")
    bloque = readme[readme.index(ini) : readme.index(fin)]
    publicado = json.loads((config.WEB / "censo.json").read_text(encoding="utf-8"))
    assert _filas_nse(bloque) == [_como_readme(f) for f in publicado["quintiles"]["filas"]]
    for f in publicado["quintiles"]["filas"]:
        for v in f["valores"].values():
            assert v["pct"] == pytest.approx(100 * v["num"] / v["den"], abs=0.051)


def test_quintiles_documenta_cada_indicador(web: dict[str, Any]) -> None:
    ind = web["quintiles"]["indicadores"]
    assert [i["clave"] for i in ind] == list(INDICADORES_QUINTIL)
    for i in ind:
        assert i["denominador"]
        assert i["definicion_denominador"]
        assert i["numerador"]


def test_hexagonos_claves_viejas_primero_y_nuevas_con_su_forma(web: dict[str, Any]) -> None:
    codigos = set(web["clusteres"])
    for h in web["hexagonos"]:
        assert tuple(h)[: len(CLAVES_V1)] == CLAVES_V1
        if h["f"] == "s":
            assert h["ic"] is None
            assert h["r"] is None
            assert h["cl"] is None
            continue
        assert len(h["ic"]) == 8
        assert h["r"] in (0, 1)
        for bajo, alto in zip(h["ic"][::2], h["ic"][1::2], strict=True):
            assert bajo is None or 0 <= bajo <= alto <= 100
        assert h["cl"] is None or h["cl"] in codigos
        if h["f"] == "g":
            assert h["cl"] is None  # el análisis espacial usa solo hexágonos con ficha propia


def test_el_mapa_lisa_cubre_los_hexagonos_con_ficha_propia(web: dict[str, Any]) -> None:
    ac = web["resumen"]["autocorrelacion"]
    con_cluster = [h for h in web["hexagonos"] if h["cl"] is not None]
    assert len(con_cluster) == ac["hexagonos"]
    propios = sum(h["f"] == "h" for h in web["hexagonos"])
    assert ac["hexagonos"] + ac["islas"] == propios
    for k in ("AA", "BB", "AB", "BA"):
        assert sum(h["cl"] == k for h in con_cluster) == ac["clusteres"][k]["hexagonos"]


def test_ruidosos_del_json_y_del_resumen_coinciden(web: dict[str, Any]) -> None:
    ru = web["resumen"]["ruido"]
    assert sum(h["r"] == 1 for h in web["hexagonos"]) == ru["hexagonos_ruidosos"]
    personas = sum(h["pob"] for h in web["hexagonos"] if h["r"] == 1)
    assert personas == pytest.approx(ru["personas_ruidosos"], abs=0.5 * ru["hexagonos_ruidosos"] + 1)
