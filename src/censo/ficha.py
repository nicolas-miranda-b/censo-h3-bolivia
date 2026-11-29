"""Lee la «ficha resumen» del geoportal y la vuelve un diccionario variable → valor.

La ficha es una hoja de Excel con dos columnas de tablas (izquierda: etiqueta en B y valores en C a
E; derecha: etiqueta en G y valores en H a J). No se leen celdas fijas: se recorre cada columna,
se reconoce el encabezado de cada tabla por su texto y cada fila por su etiqueta. Si el INE agrega
o mueve una fila, la variable sigue saliendo con su nombre; si aparece una tabla que no se conoce,
falla en vez de inventar un nombre.

Nombres: `<tabla>__<fila>`, por ejemplo `edad__de_0_a_19` o `tenencia__alquilada`. Las tablas por
sexo guardan además `__hombres` y `__mujeres` de la fila total.
"""

from __future__ import annotations

import io
import re
import unicodedata
import warnings
from typing import Any, TypeGuard

from openpyxl import load_workbook

HOJA = "Ficha_resumen"

# Encabezado normalizado de cada tabla → prefijo corto.
TABLAS = {
    "grupo de edad": "edad",
    "lugar de nacimiento": "nacimiento",
    "lugar de residencia habitual": "residencia",
    "nivel de instruccion alcanzado": "instruccion",
    "acude a": "acude",
    "sus o seguro de salud": "seguro",
    "categoria ocupacional": "ocupacion",
    "actividad economica": "actividad",
    "tipo de vivienda y condicion de ocupacion": "vivienda",
    "tenencia de la vivienda": "tenencia",
    "disponibilidad de la energia electrica": "electricidad",
    "procedencia del agua que utilizan en la vivienda": "agua",
    "desague del servicio sanitario": "desague",
    "combustible o energia mas utilizado para cocinar": "cocina",
    "forma de eliminacion de la basura": "basura",
    "tecnologias de informacion y comunicacion (tic)": "tic",
}
# Tablas cuya fila total también trae hombres y mujeres que vale la pena guardar.
POR_SEXO = {"edad"}

# Bloques de la hoja: (columna de la etiqueta, columnas de valores), 1 = A.
BLOQUES = ((2, (3, 4, 5)), (7, (8, 9, 10)))

_NOTA = re.compile(r"\(\d\)")


def normalizar(texto: str) -> str:
    """Minúsculas, sin tildes, sin notas al pie «(1)», sin «:» final y con espacios simples."""
    t = unicodedata.normalize("NFKD", texto)
    t = "".join(c for c in t if not unicodedata.combining(c)).lower()
    t = _NOTA.sub("", t)
    t = re.sub(r"\s+", " ", t).strip().rstrip(":").strip()
    return t


def slug(texto: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", normalizar(texto)).strip("_")


def _es_numero(v: Any) -> TypeGuard[int | float]:
    return isinstance(v, int | float) and not isinstance(v, bool)


def leer(xlsx: bytes) -> dict[str, float]:
    """Variables de una ficha resumen."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")  # «DrawingML support is incomplete»: la ficha trae un logo
        wb = load_workbook(io.BytesIO(xlsx), read_only=True, data_only=True)
    if HOJA not in wb.sheetnames:
        raise ValueError(f"La ficha no trae la hoja {HOJA!r}: {wb.sheetnames}")
    filas = list(wb[HOJA].iter_rows(values_only=True))
    wb.close()

    out: dict[str, float] = {}
    for col_etiqueta, cols_valor in BLOQUES:
        tabla: str | None = None
        for fila in filas:
            if len(fila) < col_etiqueta:
                continue
            etiqueta = fila[col_etiqueta - 1]
            if not isinstance(etiqueta, str) or not etiqueta.strip():
                continue
            valores = [fila[c - 1] if len(fila) >= c else None for c in cols_valor]
            numeros = [float(v) for v in valores if _es_numero(v)]
            if not numeros:
                # Encabezado: si es una tabla conocida, empieza; los títulos de sección no cuentan.
                clave = normalizar(etiqueta)
                if clave in TABLAS:
                    tabla = TABLAS[clave]
                elif tabla is not None and any(isinstance(v, str) and v.strip() for v in valores):
                    # Tiene «Total / Hombres / Mujeres» o «Viviendas» al lado: es un encabezado
                    # de tabla que no está en TABLAS. (Antes de la primera tabla está la
                    # cabecera de la ficha: departamento, provincia, municipio.)
                    raise ValueError(f"Tabla desconocida en la ficha: {etiqueta!r}")
                continue
            if tabla is None:
                raise ValueError(f"Fila con valores antes de cualquier tabla: {etiqueta!r}")
            nombre = f"{tabla}__{slug(etiqueta)}"
            if nombre in out:
                raise ValueError(f"Variable repetida en la ficha: {nombre}")
            out[nombre] = float(numeros[0])
            if tabla in POR_SEXO and slug(etiqueta) == "total" and len(numeros) == 3:
                out[f"{nombre}__hombres"] = float(numeros[1])
                out[f"{nombre}__mujeres"] = float(numeros[2])
    if "edad__total" not in out:
        raise ValueError("La ficha no trae la población total (tabla «Grupo de edad»).")
    return out
