"""Distancias y zonas, sin dependencias geoespaciales."""

from __future__ import annotations

import numpy as np
from numpy.typing import ArrayLike, NDArray

RADIO_TIERRA_KM = 6371.0088
RUMBOS = ("Norte", "Noreste", "Este", "Sureste", "Sur", "Suroeste", "Oeste", "Noroeste")


def distancia_km(lat1: ArrayLike, lon1: ArrayLike, lat2: ArrayLike, lon2: ArrayLike) -> NDArray[np.float64]:
    """Distancia en línea recta (haversine), en km."""
    p1, p2 = np.radians(lat1), np.radians(lat2)
    dlat = p2 - p1
    dlon = np.radians(np.asarray(lon2) - np.asarray(lon1))
    a = np.sin(dlat / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(dlon / 2) ** 2
    return np.asarray(2 * RADIO_TIERRA_KM * np.arcsin(np.sqrt(a)), dtype=np.float64)


def zona(lat: float, lon: float, centro: tuple[float, float]) -> str:
    """«Norte, a 6,4 km del centro»: rumbo (8 sectores) y distancia a la plaza."""
    d = float(distancia_km(centro[0], centro[1], lat, lon))
    if d < 1.0:
        return "Centro"
    dy = lat - centro[0]
    dx = (lon - centro[1]) * np.cos(np.radians(centro[0]))
    rumbo = (np.degrees(np.arctan2(dx, dy)) + 360) % 360
    sector = RUMBOS[int(((rumbo + 22.5) % 360) // 45)]
    return f"{sector}, a {d:.1f} km del centro".replace(".", ",")
