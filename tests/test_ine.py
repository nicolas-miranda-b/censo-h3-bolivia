"""El cliente del geoportal sin red: un error nunca queda guardado como «no publicado»."""

from __future__ import annotations

import io
import json
from pathlib import Path
from typing import Any

import pytest
import requests
from openpyxl import Workbook

from censo import ine
from censo.extraer import _pedir


def _respuesta(codigo: int, cuerpo: Any, cabeceras: dict[str, str] | None = None) -> requests.Response:
    r = requests.Response()
    r.status_code = codigo
    r._content = cuerpo if isinstance(cuerpo, bytes) else json.dumps(cuerpo).encode()
    r.headers.update({"content-type": "application/json", **(cabeceras or {})})
    return r


def _xlsx() -> bytes:
    wb = Workbook()
    ws = wb.active
    assert ws is not None
    ws.title = "Ficha_resumen"
    ws["B11"], ws["C11"] = "Grupo de edad", "Total"
    ws["B12"], ws["C12"] = "Total", 100
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


class SesionFalsa:
    """Contesta por ruta, en orden; la última respuesta de cada ruta se repite."""

    def __init__(self, fichas: list[requests.Response], validacion: requests.Response) -> None:
        self.fichas = fichas
        self.validacion = validacion
        self.rutas: list[str] = []

    def post(self, url: str, json: Any, timeout: float) -> requests.Response:
        ruta = url.removeprefix(ine.BASE)
        self.rutas.append(ruta)
        if ruta == ine.RUTA_VALIDAR:
            return self.validacion
        assert ruta == ine.RUTA_FICHA
        return self.fichas.pop(0) if len(self.fichas) > 1 else self.fichas[0]


@pytest.fixture
def esperas(monkeypatch: pytest.MonkeyPatch) -> list[float]:
    out: list[float] = []
    monkeypatch.setattr("censo.ine.time.sleep", out.append)
    monkeypatch.setattr(ine.ClienteINE, "_abrir_sesion", lambda self: None)
    return out


def _cliente(sesion: SesionFalsa) -> ine.ClienteINE:
    c = ine.ClienteINE(pausa_s=0)
    c._s = sesion  # type: ignore[assignment]
    return c


NO_PUBLICA = _respuesta(200, {"validado": False})
SI_PUBLICA = _respuesta(200, {"validado": True, "cantidad_personas": 100, "cantidad_viviendas": 30})


def test_no_publicado_confirmado_queda_guardado(tmp_path: Path, esperas: list[float]) -> None:
    c = _cliente(SesionFalsa([_respuesta(200, {"message": "no llega al mínimo"})], NO_PUBLICA))
    base = tmp_path / "hex"
    assert _pedir(c, ["a"], base) is False
    assert [p.name for p in tmp_path.iterdir()] == ["hex.suprimido"]


@pytest.mark.parametrize(
    ("codigo", "mensaje"),
    [
        (429, "Too Many Requests"),
        (400, "código inválido"),
        (404, "Not Found"),
        (200, "mantenimiento"),
        (503, "sin servicio"),
    ],
)
@pytest.mark.parametrize("validacion", [SI_PUBLICA, _respuesta(200, {"message": "mantenimiento"})])
def test_un_error_no_se_guarda_como_no_publicado(
    codigo: int, mensaje: str, validacion: requests.Response, tmp_path: Path, esperas: list[float]
) -> None:
    c = _cliente(SesionFalsa([_respuesta(codigo, {"message": mensaje})], validacion))
    with pytest.raises(RuntimeError):
        _pedir(c, ["a"], tmp_path / "hex")
    assert list(tmp_path.iterdir()) == []


def test_limite_de_ritmo_espera_lo_que_pide_y_reintenta(tmp_path: Path, esperas: list[float]) -> None:
    sesion = SesionFalsa([_respuesta(429, {}, {"Retry-After": "42"}), _respuesta(200, _xlsx())], SI_PUBLICA)
    assert _pedir(_cliente(sesion), ["a"], tmp_path / "hex") is True
    assert 42.0 in esperas
    assert ine.RUTA_VALIDAR not in sesion.rutas
    assert [p.name for p in tmp_path.iterdir()] == ["hex.xlsx"]


def test_un_error_al_validar_tampoco_se_guarda(tmp_path: Path, esperas: list[float]) -> None:
    c = _cliente(SesionFalsa([_respuesta(200, {"message": "?"})], _respuesta(400, {"message": "?"})))
    with pytest.raises(requests.HTTPError):
        _pedir(c, ["a"], tmp_path / "hex")
    assert list(tmp_path.iterdir()) == []
