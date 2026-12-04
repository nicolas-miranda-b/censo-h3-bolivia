"""Del geoportal a dos tablas versionadas: manzanos (con su hexágono) y censo por hexágono H3.

1. Baja los polígonos de los manzanos de cada municipio y les calcula centroide, área y hexágono.
2. Pide una ficha resumen **por hexágono**, con todos los manzanos cuyo centroide cae adentro
   (aunque sean de municipios distintos).
3. Si el INE no publica un hexágono solo (tiene muy poca gente), lo junta con los demás hexágonos
   no publicados del mismo padre H3 de resolución 7 y pide la ficha del grupo. El grupo se reparte
   entre sus hexágonos según el área de sus manzanos y queda marcado como estimado. Nunca se restan
   fichas entre sí: un hexágono no publicado no se puede reconstruir a partir de lo publicado.
4. Pide el total de cada municipio, para conciliar.

Todo lo que devuelve el geoportal queda en `data/crudo/` (no se versiona), con el nombre del
hexágono y una huella del conjunto exacto de manzanos pedido: si la descarga se corta, `extraer`
sigue donde quedó, y si un hexágono gana manzanos (otro municipio), se vuelve a pedir.
"""

from __future__ import annotations

import csv
import hashlib
import json
import time
from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

import h3

from censo import ficha
from censo.config import (
    CENSO_CSV,
    CRUDO,
    MANZANOS_CSV,
    MUNICIPIOS,
    RESOLUCION,
    RESOLUCION_GRUPO,
    TOTALES_JSON,
)
from censo.geometria import centroide_y_area
from censo.ine import ClienteINE, Suprimido


@dataclass(frozen=True)
class Manzano:
    codigo: str
    nombre: str
    municipio: str
    lon: float
    lat: float
    area_m2: float
    h3: str


def _log(msg: str) -> None:
    print(time.strftime("%H:%M:%S"), msg, flush=True)


def huella(codigos: Iterable[str]) -> str:
    """Identificador corto y estable de un conjunto de códigos de manzano."""
    return hashlib.sha1("\n".join(sorted(codigos)).encode()).hexdigest()[:10]


def leer_manzanos(crudo: list[dict[str, object]], municipio: str, resolucion: int = RESOLUCION) -> list[Manzano]:
    out: dict[str, Manzano] = {}
    for it in crudo:
        codigo = str(it.get("Cod. Amanzanado") or it.get("codigo") or "").strip()
        geom = it.get("geojson")
        if not codigo or not isinstance(geom, dict | str):
            continue
        lon, lat, area = centroide_y_area(geom)
        nombre = str(it.get("nombre") or "").strip()
        out[codigo] = Manzano(
            codigo,
            nombre,
            municipio,
            round(lon, 6),
            round(lat, 6),
            round(area, 1),
            h3.latlng_to_cell(lat, lon, resolucion),
        )
    return sorted(out.values(), key=lambda m: m.codigo)


def _ruta_poligonos(crudo: Path, municipio: str) -> Path:
    return crudo / f"manzanos_{municipio}.json"


def todos_los_manzanos(crudo: Path = CRUDO, municipios: Iterable[str] | None = None) -> list[Manzano]:
    vistos: dict[str, Manzano] = {}
    for mun in MUNICIPIOS if municipios is None else municipios:
        for m in leer_manzanos(json.loads(_ruta_poligonos(crudo, mun).read_text(encoding="utf-8")), mun):
            vistos.setdefault(m.codigo, m)  # un código no se repite entre municipios; por las dudas
    return sorted(vistos.values(), key=lambda m: m.codigo)


def escribir_manzanos(manzanos: list[Manzano], ruta: Path | None = None) -> None:
    ruta = MANZANOS_CSV if ruta is None else ruta
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with ruta.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["codigo", "nombre", "municipio", "lon", "lat", "area_m2", f"h3_r{RESOLUCION}"])
        for m in manzanos:
            w.writerow([m.codigo, m.nombre, m.municipio, f"{m.lon:.6f}", f"{m.lat:.6f}", f"{m.area_m2:.1f}", m.h3])


def _base(directorio: Path, clave: str, codigos: Iterable[str]) -> Path:
    return directorio / f"{clave}-{huella(codigos)}"


def _pedir(cliente: ClienteINE, codigos: list[str], base: Path) -> bool:
    """Ficha del conjunto, con caché: `base.xlsx` si se publica, `base.suprimido` si no."""
    xlsx, sup = base.with_suffix(".xlsx"), base.with_suffix(".suprimido")
    if xlsx.exists():
        return True
    if sup.exists():
        return False
    base.parent.mkdir(parents=True, exist_ok=True)
    try:
        contenido = cliente.ficha(codigos)
    except Suprimido:
        sup.touch()
        return False
    ficha.leer(contenido)  # falla aquí, y no en la consolidación, si el formato cambió
    tmp = base.with_suffix(".tmp")
    tmp.write_bytes(contenido)
    tmp.replace(xlsx)
    return True


def _por_hexagono(manzanos: list[Manzano]) -> dict[str, list[Manzano]]:
    por_hex: dict[str, list[Manzano]] = defaultdict(list)
    for m in manzanos:
        por_hex[m.h3].append(m)
    return dict(sorted(por_hex.items()))


def _grupos(suprimidos: Iterable[str]) -> dict[str, list[str]]:
    grupos: dict[str, list[str]] = defaultdict(list)
    for hx in suprimidos:
        grupos[h3.cell_to_parent(hx, RESOLUCION_GRUPO)].append(hx)
    return {p: sorted(h) for p, h in sorted(grupos.items())}


def descargar(cliente: ClienteINE | None = None, crudo: Path = CRUDO) -> None:
    cliente = cliente or ClienteINE()
    for mun, nombre in MUNICIPIOS.items():
        ruta = _ruta_poligonos(crudo, mun)
        if not ruta.exists():
            _log(f"Bajando los polígonos de los manzanos de {nombre}…")
            ruta.parent.mkdir(parents=True, exist_ok=True)
            ruta.write_text(json.dumps(cliente.manzanos(mun), ensure_ascii=False), encoding="utf-8", newline="\n")
    manzanos = todos_los_manzanos(crudo)
    escribir_manzanos(manzanos)

    por_hex = _por_hexagono(manzanos)
    _log(f"{len(manzanos)} manzanos en {len(por_hex)} hexágonos de resolución {RESOLUCION}.")
    dir_hex = crudo / "fichas" / f"r{RESOLUCION}"
    suprimidos: list[str] = []
    for i, (hx, ms) in enumerate(por_hex.items(), 1):
        codigos = [m.codigo for m in ms]
        if not _pedir(cliente, codigos, _base(dir_hex, hx, codigos)):
            suprimidos.append(hx)
        if i % 50 == 0 or i == len(por_hex):
            _log(f"hexágonos {i}/{len(por_hex)} · no publicados: {len(suprimidos)}")

    dir_grp = crudo / "fichas" / f"grupos_r{RESOLUCION_GRUPO}"
    sin_dato = 0
    grupos = _grupos(suprimidos)
    for padre, hijos in grupos.items():
        if len(hijos) < 2:
            sin_dato += 1  # un hexágono solo ya se pidió y no se publica
            continue
        codigos = [m.codigo for hx in hijos for m in por_hex[hx]]
        if not _pedir(cliente, codigos, _base(dir_grp, padre, codigos)):
            sin_dato += len(hijos)
    _log(f"Grupos: {len(grupos)}; hexágonos sin dato después de agrupar: {sin_dato}.")

    totales = json.loads(TOTALES_JSON.read_text(encoding="utf-8")) if TOTALES_JSON.exists() else {}
    for mun, nombre in MUNICIPIOS.items():
        codigos = [m.codigo for m in manzanos if m.municipio == mun]
        if mun in totales and totales[mun].get("manzanos") == len(codigos):
            continue
        _log(f"Total de {nombre} para conciliar…")
        v = cliente.validar(codigos)
        totales[mun] = {
            "nombre": nombre,
            "personas": v.get("cantidad_personas"),
            "viviendas": v.get("cantidad_viviendas"),
            "manzanos": len(codigos),
        }
        TOTALES_JSON.write_text(
            json.dumps(totales, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
        )


def consolidar(crudo: Path = CRUDO) -> None:
    """Fichas en caché → `censo_h3r8.csv` (una fila por hexágono con manzanos)."""
    manzanos = todos_los_manzanos(crudo)
    por_hex = _por_hexagono(manzanos)
    dir_hex = crudo / "fichas" / f"r{RESOLUCION}"
    dir_grp = crudo / "fichas" / f"grupos_r{RESOLUCION_GRUPO}"

    filas: dict[str, dict[str, object]] = {}
    variables: set[str] = set()
    suprimidos: list[str] = []
    for hx, ms in por_hex.items():
        base = {
            "h3": hx,
            "municipios": "+".join(sorted({m.municipio for m in ms})),
            "manzanos": len(ms),
            "area_manzanos_m2": round(sum(m.area_m2 for m in ms), 1),
        }
        xlsx = _base(dir_hex, hx, [m.codigo for m in ms]).with_suffix(".xlsx")
        if xlsx.exists():
            vals = ficha.leer(xlsx.read_bytes())
            variables |= vals.keys()
            filas[hx] = {**base, "fuente": "hexagono", **vals}
        else:
            filas[hx] = {**base, "fuente": "sin_dato"}
            suprimidos.append(hx)

    for padre, hijos in _grupos(suprimidos).items():
        codigos = [m.codigo for hx in hijos for m in por_hex[hx]]
        xlsx = _base(dir_grp, padre, codigos).with_suffix(".xlsx")
        if len(hijos) < 2 or not xlsx.exists():
            continue
        vals = ficha.leer(xlsx.read_bytes())
        variables |= vals.keys()
        areas = {hx: sum(m.area_m2 for m in por_hex[hx]) for hx in hijos}
        total_area = sum(areas.values())
        for hx in hijos:
            peso = areas[hx] / total_area if total_area > 0 else 1 / len(hijos)
            filas[hx].update({"fuente": f"grupo_r{RESOLUCION_GRUPO}", "grupo": padre, "peso_grupo": round(peso, 6)})
            filas[hx].update({k: round(v * peso, 3) for k, v in vals.items()})

    columnas = ["h3", "municipios", "fuente", "grupo", "peso_grupo", "manzanos", "area_manzanos_m2", *sorted(variables)]
    with CENSO_CSV.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=columnas, restval="", lineterminator="\n")
        w.writeheader()
        for hx in sorted(filas):
            w.writerow({k: (f"{v:g}" if isinstance(v, float) else v) for k, v in filas[hx].items()})
    _log(f"{CENSO_CSV.name}: {len(filas)} hexágonos, {len(variables)} variables.")


def main() -> None:
    descargar()
    consolidar()


if __name__ == "__main__":
    main()
