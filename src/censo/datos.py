"""Carga las tablas versionadas (`data/`) en arreglos de numpy. No usa la red."""

from __future__ import annotations

import csv
import json
from dataclasses import dataclass
from pathlib import Path

import h3
import numpy as np
from numpy.typing import NDArray

from censo.config import CENSO_CSV, CENTRO, MANZANOS_CSV, RESOLUCION, TOTALES_JSON
from censo.geo import distancia_km

FUENTES = ("hexagono", "grupo_r7", "sin_dato")


@dataclass(frozen=True)
class Censo:
    """Una fila por hexágono con manzanos, en orden de identificador H3."""

    celdas: tuple[str, ...]
    municipios: tuple[str, ...]
    fuente: tuple[str, ...]
    grupo: tuple[str, ...]  # padre H3 del grupo para `grupo_r7`; "" en el resto
    manzanos: NDArray[np.int64]
    area_manzanos_km2: NDArray[np.float64]
    lat: NDArray[np.float64]
    lon: NDArray[np.float64]
    dist_centro_km: NDArray[np.float64]
    area_celda_km2: NDArray[np.float64]
    # Lo mismo que `manzanos` y `area_manzanos_km2`, abierto por municipio: una fila por hexágono y una
    # columna por municipio, en el orden de `codigos_municipio`. Un hexágono de borde tiene dos columnas.
    codigos_municipio: tuple[str, ...]
    manzanos_municipio: NDArray[np.int64]
    area_municipio_km2: NDArray[np.float64]
    variables: dict[str, NDArray[np.float64]]  # NaN donde no hay dato

    def __len__(self) -> int:
        return len(self.celdas)

    def var(self, nombre: str) -> NDArray[np.float64]:
        if nombre not in self.variables:
            raise KeyError(f"La tabla no trae la variable {nombre!r}")
        return self.variables[nombre]

    def mascara(self, *fuentes: str) -> NDArray[np.bool_]:
        return np.isin(np.array(self.fuente), fuentes)

    @property
    def poblacion(self) -> NDArray[np.float64]:
        return self.var("edad__total")


@dataclass(frozen=True)
class Totales:
    """Total de personas y viviendas de cada municipio según el geoportal."""

    nombre: dict[str, str]
    personas: dict[str, int]
    viviendas: dict[str, int]
    manzanos: dict[str, int]


def _float(texto: str) -> float:
    return float(texto) if texto != "" else float("nan")


def por_municipio(
    filas: list[dict[str, str]], celdas: tuple[str, ...]
) -> tuple[tuple[str, ...], NDArray[np.int64], NDArray[np.float64]]:
    """Cuántos manzanos y cuántos km² de manzanos pone cada municipio en cada hexágono."""
    codigos = tuple(sorted({m["municipio"] for m in filas}))
    fila = {c: i for i, c in enumerate(celdas)}
    columna = {c: j for j, c in enumerate(codigos)}
    cuenta = np.zeros((len(celdas), len(codigos)), dtype=np.int64)
    area = np.zeros((len(celdas), len(codigos)), dtype=np.float64)
    for m in filas:
        i, j = fila[m[f"h3_r{RESOLUCION}"]], columna[m["municipio"]]
        cuenta[i, j] += 1
        area[i, j] += float(m["area_m2"]) / 1e6
    return codigos, cuenta, area


def cargar_censo(
    ruta: Path = CENSO_CSV, centro: tuple[float, float] = CENTRO, manzanos_csv: Path = MANZANOS_CSV
) -> Censo:
    with ruta.open(encoding="utf-8", newline="") as f:
        filas = list(csv.DictReader(f))
    if not filas:
        raise ValueError(f"{ruta} está vacío")
    fijas = {"h3", "municipios", "fuente", "grupo", "peso_grupo", "manzanos", "area_manzanos_m2"}
    nombres = [c for c in filas[0] if c not in fijas]
    celdas = tuple(r["h3"] for r in filas)
    fuentes = tuple(r["fuente"] for r in filas)
    desconocidas = set(fuentes) - set(FUENTES)
    if desconocidas:
        raise ValueError(f"Fuentes desconocidas en {ruta}: {desconocidas}")
    if any(h3.get_resolution(c) != RESOLUCION for c in celdas):
        raise ValueError(f"Hay celdas que no son de resolución {RESOLUCION}")
    centros = np.array([h3.cell_to_latlng(c) for c in celdas], dtype=np.float64)
    lat, lon = centros[:, 0], centros[:, 1]
    codigos, cuenta, area = por_municipio(cargar_manzanos(manzanos_csv), celdas)
    return Censo(
        celdas=celdas,
        municipios=tuple(r["municipios"] for r in filas),
        fuente=fuentes,
        grupo=tuple(r["grupo"] for r in filas),
        manzanos=np.array([int(r["manzanos"]) for r in filas], dtype=np.int64),
        area_manzanos_km2=np.array([float(r["area_manzanos_m2"]) / 1e6 for r in filas]),
        lat=lat,
        lon=lon,
        dist_centro_km=distancia_km(centro[0], centro[1], lat, lon),
        area_celda_km2=np.array([h3.cell_area(c, unit="km^2") for c in celdas]),
        codigos_municipio=codigos,
        manzanos_municipio=cuenta,
        area_municipio_km2=area,
        variables={n: np.array([_float(r[n]) for r in filas]) for n in nombres},
    )


def cargar_totales(ruta: Path = TOTALES_JSON) -> Totales:
    d = json.loads(ruta.read_text(encoding="utf-8"))
    return Totales(
        nombre={k: v["nombre"] for k, v in d.items()},
        personas={k: int(v["personas"]) for k, v in d.items()},
        viviendas={k: int(v["viviendas"]) for k, v in d.items()},
        manzanos={k: int(v["manzanos"]) for k, v in d.items()},
    )


def cargar_manzanos(ruta: Path = MANZANOS_CSV) -> list[dict[str, str]]:
    with ruta.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))
