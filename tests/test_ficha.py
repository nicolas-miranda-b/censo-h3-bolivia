"""El lector de fichas, sobre una ficha armada en la prueba con la misma forma que la del geoportal."""

import io

import pytest
from openpyxl import Workbook

from censo import ficha


def _ficha(filas: dict[str, object], hoja: str = ficha.HOJA) -> bytes:
    wb = Workbook()
    ws = wb.active
    assert ws is not None
    ws.title = hoja
    for celda, valor in filas.items():
        ws[celda] = valor
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


BASE: dict[str, object] = {
    "B2": "Ficha resumen",
    "B4": "Departamento:",
    "C4": "SANTA CRUZ",
    "G4": "Comunidades/Manzanas seleccionadas:",
    "B9": "CARACTERÍSTICAS DE LA POBLACIÓN",
    "B11": "Grupo de edad",
    "C11": "Total",
    "D11": "Hombres",
    "E11": "Mujeres",
    "B12": "Total",
    "C12": 38,
    "D12": 22,
    "E12": 16,
    "B13": "De 0 a 19",
    "C13": 21,
    "D13": 13,
    "E13": 8,
    "G11": "Lugar de nacimiento",
    "H11": "Total",
    "I11": "Hombres",
    "J11": "Mujeres",
    "G12": "Total",
    "H12": 38,
    "I12": 22,
    "J12": 16,
    "G15": "En otro país",
    "H15": 0,
    "I15": 0,
    "J15": 0,
    "B57": "Tenencia de la vivienda",
    "E57": "Viviendas particulares ocupadas(2)",
    "B58": "Total",
    "E58": 11,
    "B60": "Alquilada",
    "E60": 3,
    "G77": "Tecnologías de Información y Comunicación (TIC)(4)",
    "J77": "Hogares (3)",
    "G82": "Internet fijo o móvil",
    "J82": 7,
    "B83": "Fuente: Instituto Nacional de Estadística, Censo de Población y Vivienda 2024.",
}


def test_lee_por_etiqueta() -> None:
    d = ficha.leer(_ficha(BASE))
    assert d["edad__total"] == 38
    assert d["edad__total__hombres"] == 22
    assert d["edad__total__mujeres"] == 16
    assert d["edad__de_0_a_19"] == 21
    assert d["nacimiento__en_otro_pais"] == 0
    assert d["tenencia__alquilada"] == 3
    assert d["tic__internet_fijo_o_movil"] == 7
    assert "nacimiento__total__hombres" not in d  # solo la tabla de edad guarda el sexo


def test_no_depende_de_la_fila() -> None:
    movida = {k.replace("60", "61") if k in ("B60", "E60") else k: v for k, v in BASE.items()}
    assert ficha.leer(_ficha(movida))["tenencia__alquilada"] == 3


def test_tabla_desconocida_falla() -> None:
    otra = {**BASE, "B70": "Material de las paredes", "E70": "Viviendas", "B71": "Ladrillo", "E71": 4}
    with pytest.raises(ValueError, match="Tabla desconocida"):
        ficha.leer(_ficha(otra))


def test_sin_poblacion_falla() -> None:
    sin = {k: v for k, v in BASE.items() if not k.startswith(("B1", "C1", "D1", "E1"))}
    with pytest.raises(ValueError, match="población total"):
        ficha.leer(_ficha(sin))


def test_hoja_equivocada_falla() -> None:
    with pytest.raises(ValueError, match="no trae la hoja"):
        ficha.leer(_ficha(BASE, hoja="Otra"))


@pytest.mark.parametrize(
    ("texto", "esperado"),
    [
        ("Tecnologías de Información y Comunicación (TIC)(4)", "tecnologias de informacion y comunicacion (tic)"),
        ("Acude a:", "acude a"),
        ("  Superior ", "superior"),
    ],
)
def test_normalizar(texto: str, esperado: str) -> None:
    assert ficha.normalizar(texto) == esperado
