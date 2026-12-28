"""Cliente del geoportal del Censo 2024 (INE Bolivia).

Antes de usarlo hay que leer las condiciones del INE (`config.AVISO_LEGAL_INE`): alcanzan a todo
`*.ine.gob.bo` y prohíben el «scraping no autorizado». El README resume lo que dicen.

El geoportal (https://geoportal.ine.gob.bo) no pide registro: abre una sesión anónima, devuelve los
polígonos de los manzanos de un municipio y arma una «ficha resumen» en Excel para cualquier
conjunto de manzanos. Si el conjunto tiene menos gente de la mínima que fija el INE, no hay ficha:
el secreto estadístico se respeta y el cliente lo informa con `Suprimido`.

Una respuesta sin ficha solo cuenta como «no publicada» si el geoportal lo confirma en su consulta de
validación. Cualquier otra respuesta es un error: la descarga se corta y no queda nada guardado de ese
conjunto, así que la próxima corrida lo vuelve a pedir.

El cliente va de a una consulta por vez, con una pausa entre consultas, y reintenta con espera
creciente si el servidor falla.
"""

from __future__ import annotations

import time
from collections.abc import Sequence
from typing import Any

import requests

from censo.config import PAUSA_S, REINTENTOS, TIMEOUT_S

BASE = "https://wgeoportal.ine.gob.bo/api/v1"
RUTA_SESION = "/geoportal/registroSesion"
RUTA_BUSCAR = "/mapa/buscarDepMun"
RUTA_POLIGONOS = "/selecccion/depMunSeleccionadoPoligono"  # sic: así está en el geoportal
RUTA_VALIDAR = "/ficha-tecnica/verificar-validar"
RUTA_FICHA = "/generar-excel"

CABECERAS = {
    "Accept": "application/json, text/plain, */*",
    "Content-Type": "application/json;charset=UTF-8",
    "Origin": "https://geoportal.ine.gob.bo",
    "Referer": "https://geoportal.ine.gob.bo/",
    "User-Agent": "censo-h3/1.0 (proyecto de datos abiertos)",
}


# Rechazos que se pasan solos (tiempo agotado, límite de ritmo): se reintentan igual que un error 5xx.
PASAJEROS = (408, 429)
ESPERA_MAXIMA_S = 300.0


def _retry_after(r: requests.Response) -> float:
    """Segundos que pide esperar el servidor (cabecera Retry-After); 0 si no lo dice en segundos."""
    texto = r.headers.get("Retry-After", "")
    return min(float(texto), ESPERA_MAXIMA_S) if texto.isdigit() else 0.0


class Suprimido(Exception):
    """El INE no publica ese conjunto de manzanos: no llega a la cantidad mínima de personas."""


class ClienteINE:
    def __init__(self, pausa_s: float = PAUSA_S, timeout_s: float = TIMEOUT_S, reintentos: int = REINTENTOS) -> None:
        self.pausa_s = pausa_s
        self.timeout_s = timeout_s
        self.reintentos = reintentos
        self._s = requests.Session()
        self._s.headers.update(CABECERAS)
        self._ultima = 0.0
        self._abrir_sesion()

    def _esperar_turno(self) -> None:
        falta = self.pausa_s - (time.monotonic() - self._ultima)
        if falta > 0:
            time.sleep(falta)
        self._ultima = time.monotonic()

    def _abrir_sesion(self) -> None:
        self._esperar_turno()
        r = self._s.post(BASE + RUTA_SESION, json={}, timeout=self.timeout_s)
        r.raise_for_status()
        token = r.headers.get("x-session-token")
        if not token:
            raise RuntimeError("El geoportal no devolvió el token de sesión (cabecera x-session-token).")
        self._s.headers.update({"Authorization": f"Bearer {token}", "X-Session-Token": token})

    def _post(self, ruta: str, cuerpo: dict[str, Any]) -> requests.Response:
        ultimo_error: Exception | None = None
        for intento in range(self.reintentos):
            espera = min(60.0, 5.0 * 2**intento)
            self._esperar_turno()
            try:
                r = self._s.post(BASE + ruta, json=cuerpo, timeout=self.timeout_s)
            except requests.RequestException as e:
                ultimo_error = e
            else:
                if r.status_code in (401, 403):
                    self._abrir_sesion()  # la sesión vence: se abre otra y se repite
                    ultimo_error = RuntimeError(f"HTTP {r.status_code}")
                elif r.status_code in PASAJEROS or r.status_code >= 500:
                    ultimo_error = RuntimeError(f"HTTP {r.status_code}")
                    espera = max(espera, _retry_after(r))
                else:
                    return r
            time.sleep(espera)
        raise RuntimeError(f"{ruta}: falló {self.reintentos} veces") from ultimo_error

    def buscar(self, nombre: str) -> list[dict[str, Any]]:
        """Departamentos y municipios cuyo nombre se parece a `nombre`."""
        r = self._post(RUTA_BUSCAR, {"nombre": nombre})
        r.raise_for_status()
        return list(r.json())

    def manzanos(self, id_municipio: str) -> list[dict[str, Any]]:
        """Manzanos y comunidades del municipio: código, nombre y polígono GeoJSON."""
        r = self._post(RUTA_POLIGONOS, {"id": id_municipio, "tipo": "municipio"})
        r.raise_for_status()
        return list(r.json())

    def validar(self, codigos: Sequence[str]) -> dict[str, Any]:
        """Si el INE publica ese conjunto, con cuántas personas y viviendas."""
        r = self._post(RUTA_VALIDAR, {"codigos": list(codigos)})
        r.raise_for_status()
        return dict(r.json())

    def ficha(self, codigos: Sequence[str]) -> bytes:
        """Ficha resumen (xlsx) del conjunto de manzanos; `Suprimido` si el INE no la publica."""
        r = self._post(RUTA_FICHA, {"codigos": list(codigos)})
        es_xlsx = r.content[:2] == b"PK"
        if r.ok and es_xlsx:
            return r.content
        if not es_xlsx and self._no_publica(codigos):
            raise Suprimido()
        raise RuntimeError(f"Ficha: respuesta inesperada (HTTP {r.status_code}, {r.headers.get('content-type')})")

    def _no_publica(self, codigos: Sequence[str]) -> bool:
        """Si el propio geoportal confirma que no publica el conjunto (`validado` es falso).

        Sin ficha no alcanza para decir «no publicado»: un límite de ritmo, un código inválido o un aviso de
        mantenimiento también contestan en JSON. De la respuesta se mira solo `validado`: no se guarda nada
        de lo que diga del conjunto.
        """
        return self.validar(codigos).get("validado") is False
