"""Constantes con nombre: qué se baja, a qué resolución y con qué ritmo."""

from __future__ import annotations

from pathlib import Path

# Área metropolitana de Santa Cruz: código INE del geoportal → nombre.
MUNICIPIOS: dict[str, str] = {
    "070101": "Santa Cruz de la Sierra",
    "070102": "Cotoca",
    "070103": "Porongo",
    "070104": "La Guardia",
    "070105": "El Torno",
    "070201": "Warnes",
}
MUNICIPIO_CENTRAL = "070101"
CENTRO: tuple[float, float] = (-17.7833, -63.1821)  # plaza 24 de Septiembre (lat, lon)
# Los mapas muestran la mancha urbana: un cuadro de este semilado alrededor de la plaza. La tabla trae todo.
MAPA_SEMILADO_KM = 20.0

# Resolución H3 de la tabla final (res 8: hexágonos de ~0,74 km², unos 460 m de lado).
RESOLUCION = 8
# Resolución del grupo al que se suben los hexágonos que el INE no publica solos (res 7: ~5,2 km²).
RESOLUCION_GRUPO = 7

# Condiciones de uso del INE para todo `*.ine.gob.bo`: hay que leerlas antes de correr `extraer`.
AVISO_LEGAL_INE = "https://cpv2024.ine.gob.bo/index.php/aviso-legal-y-terminos-de-uso/"

# Ritmo con el geoportal: una consulta a la vez y una pausa entre consultas.
PAUSA_S = 1.0
TIMEOUT_S = 180
REINTENTOS = 4

RAIZ = next(p for p in Path(__file__).resolve().parents if (p / "pyproject.toml").is_file())
DATOS = RAIZ / "data"
CRUDO = DATOS / "crudo"  # respuestas del geoportal tal cual; no se versiona
SALIDAS = RAIZ / "outputs"
FIGURAS = RAIZ / "docs" / "img"
WEB = SALIDAS / "web"

MANZANOS_CSV = DATOS / "manzanos.csv"
CENSO_CSV = DATOS / f"censo_h3r{RESOLUCION}.csv"
TOTALES_JSON = DATOS / "totales_municipio.json"
