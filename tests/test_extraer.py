"""El extractor con un geoportal falso: caché, agrupación de lo no publicado y que nunca resta."""

from __future__ import annotations

import io
import json
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import h3
import pytest
from openpyxl import Workbook

from censo import extraer
from censo.config import CENTRO
from censo.ine import Suprimido

MINIMO = 30  # personas: por debajo, el geoportal falso no publica


def _xlsx(personas: int) -> bytes:
    wb = Workbook()
    ws = wb.active
    assert ws is not None
    ws.title = "Ficha_resumen"
    ws["B11"], ws["C11"] = "Grupo de edad", "Total"
    ws["B12"], ws["C12"] = "Total", personas
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


class GeoportalFalso:
    def __init__(self, manzanos: list[dict[str, Any]], personas: dict[str, int]) -> None:
        self._manzanos = manzanos
        self.personas = personas
        self.pedidos: list[list[str]] = []

    def manzanos(self, id_municipio: str) -> list[dict[str, Any]]:
        return self._manzanos if id_municipio == "070101" else []

    def ficha(self, codigos: Sequence[str]) -> bytes:
        self.pedidos.append(sorted(codigos))
        total = sum(self.personas[c] for c in codigos)
        if total < MINIMO:
            raise Suprimido()
        return _xlsx(total)

    def validar(self, codigos: Sequence[str]) -> dict[str, Any]:
        return {"validado": True, "cantidad_personas": sum(self.personas[c] for c in codigos), "cantidad_viviendas": 1}


def _manzano(codigo: str, lat: float, lon: float) -> dict[str, Any]:
    d = 0.0002
    anillo = [[lon, lat], [lon + d, lat], [lon + d, lat + d], [lon, lat + d], [lon, lat]]
    return {"codigo": codigo, "nombre": codigo, "geojson": {"type": "Polygon", "coordinates": [anillo]}}


@pytest.fixture
def entorno(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[Path, GeoportalFalso]:
    centro = h3.latlng_to_cell(CENTRO[0], CENTRO[1], 8)
    vecinos = sorted(h3.grid_ring(centro, 1))[:3]
    hexs = [centro, *vecinos]
    manzanos, personas = [], {}
    for i, hx in enumerate(hexs):
        lat, lon = h3.cell_to_latlng(hx)
        for j in range(2):
            cod = f"M{i}{j}"
            manzanos.append(_manzano(cod, lat + j * 0.0004, lon))
            # el hexágono 0 tiene mucha gente; 1 y 2, poca (juntos sí pasan); el 3, poca y solo en su padre
            personas[cod] = 100 if i == 0 else 9
    falso = GeoportalFalso(manzanos, personas)
    monkeypatch.setattr(extraer, "MUNICIPIOS", {"070101": "SCZ"})
    monkeypatch.setattr(extraer, "MANZANOS_CSV", tmp_path / "manzanos.csv")
    monkeypatch.setattr(extraer, "CENSO_CSV", tmp_path / "censo.csv")
    monkeypatch.setattr(extraer, "TOTALES_JSON", tmp_path / "totales.json")
    return tmp_path, falso


def test_descarga_agrupa_y_no_resta(entorno: tuple[Path, GeoportalFalso]) -> None:
    tmp, falso = entorno
    crudo = tmp / "crudo"
    extraer.descargar(falso, crudo)  # type: ignore[arg-type]
    extraer.consolidar(crudo)
    filas = (tmp / "censo.csv").read_text(encoding="utf-8").splitlines()
    assert len(filas) == 1 + 4
    publicados = [p for p in falso.pedidos if len(p) == 2]
    assert len(publicados) == 4  # una ficha por hexágono
    grupos = [p for p in falso.pedidos if len(p) > 2]
    for g in grupos:
        # un grupo junta solo hexágonos no publicados: nunca un publicado (no hay resta posible)
        assert not any(c.startswith("M0") for c in g)
    totales = json.loads((tmp / "totales.json").read_text(encoding="utf-8"))
    assert totales["070101"]["personas"] == 2 * 100 + 6 * 9


def test_la_cache_no_repite_pedidos(entorno: tuple[Path, GeoportalFalso]) -> None:
    tmp, falso = entorno
    crudo = tmp / "crudo"
    extraer.descargar(falso, crudo)  # type: ignore[arg-type]
    antes = len(falso.pedidos)
    extraer.descargar(falso, crudo)  # type: ignore[arg-type]
    assert len(falso.pedidos) == antes


def test_huella_estable() -> None:
    assert extraer.huella(["b", "a"]) == extraer.huella(["a", "b"])
    assert extraer.huella(["a"]) != extraer.huella(["a", "b"])
