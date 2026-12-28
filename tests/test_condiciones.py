"""Las condiciones de uso del INE están a la vista: en el README, en el método y antes de descargar."""

from __future__ import annotations

import pytest

from censo import cli, config, extraer


@pytest.mark.parametrize("ruta", ["README.md", "docs/metodo.md"])
def test_los_documentos_citan_las_condiciones_del_ine(ruta: str) -> None:
    texto = " ".join((config.RAIZ / ruta).read_text(encoding="utf-8").split())
    assert config.AVISO_LEGAL_INE in texto
    for condicion in ("scraping no autorizado", "autorización previa", "carácter referencial"):
        assert condicion in texto


def test_extraer_avisa_antes_de_usar_la_red(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    avisos: list[str] = []
    monkeypatch.setattr(extraer, "descargar", lambda: avisos.append(capsys.readouterr().err))
    monkeypatch.setattr(extraer, "consolidar", lambda: None)
    assert cli.main(["extraer"]) == 0
    assert config.AVISO_LEGAL_INE in avisos[0]
