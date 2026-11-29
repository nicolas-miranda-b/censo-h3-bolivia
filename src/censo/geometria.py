"""Centroide y área de un polígono GeoJSON en grados, sin dependencias geoespaciales.

A la escala de un manzano (decenas a cientos de metros) una proyección equirectangular local
alcanza: el error de área es de orden 1e-4 en Santa Cruz.
"""

from __future__ import annotations

import json
import math
from typing import Any

RADIO_TIERRA_M = 6_371_008.8


def _anillo(puntos: list[list[float]], lon0: float, lat0: float, k: float) -> tuple[float, float, float]:
    """Área con signo (m²) y momentos (m³) de un anillo, en metros respecto de (lon0, lat0)."""
    a = cx = cy = 0.0
    xs = [(p[0] - lon0) * k for p in puntos]
    ys = [(p[1] - lat0) * (math.pi / 180) * RADIO_TIERRA_M for p in puntos]
    n = len(puntos)
    for i in range(n):
        j = (i + 1) % n
        cruz = xs[i] * ys[j] - xs[j] * ys[i]
        a += cruz
        cx += (xs[i] + xs[j]) * cruz
        cy += (ys[i] + ys[j]) * cruz
    return a / 2, cx / 6, cy / 6


def poligonos(geom: dict[str, Any] | str) -> list[list[list[list[float]]]]:
    """Lista de polígonos (cada uno: anillo exterior y agujeros) de un Polygon o MultiPolygon."""
    g = json.loads(geom) if isinstance(geom, str) else geom
    if g["type"] == "Polygon":
        return [g["coordinates"]]
    if g["type"] == "MultiPolygon":
        return list(g["coordinates"])
    raise ValueError(f"Geometría no soportada: {g['type']}")


def centroide_y_area(geom: dict[str, Any] | str) -> tuple[float, float, float]:
    """(lon, lat, área en m²) de un Polygon o MultiPolygon GeoJSON en WGS84."""
    polys = poligonos(geom)
    pts = [p for poly in polys for p in poly[0]]
    lon0 = sum(p[0] for p in pts) / len(pts)
    lat0 = sum(p[1] for p in pts) / len(pts)
    k = math.cos(math.radians(lat0)) * (math.pi / 180) * RADIO_TIERRA_M
    area = mx = my = 0.0
    for poly in polys:
        for i, anillo in enumerate(poly):
            a, cx, cy = _anillo(anillo, lon0, lat0, k)
            signo = 1.0 if i == 0 else -1.0  # el exterior suma, los agujeros restan
            if a < 0:  # la orientación del anillo no importa
                a, cx, cy = -a, -cx, -cy
            area += signo * a
            mx += signo * cx
            my += signo * cy
    if area <= 0:
        return lon0, lat0, 0.0
    lon = lon0 + (mx / area) / k
    lat = lat0 + (my / area) / ((math.pi / 180) * RADIO_TIERRA_M)
    return lon, lat, area
