"""Un censo chico armado en la prueba: hexágonos reales de Santa Cruz con valores inventados."""

from __future__ import annotations

import h3
import numpy as np
import pytest

from censo.config import CENTRO
from censo.datos import Censo, Totales
from censo.geo import distancia_km


def armar_censo(n_anillos: int = 3, semilla: int = 7) -> Censo:
    rng = np.random.default_rng(semilla)
    origen = h3.latlng_to_cell(CENTRO[0], CENTRO[1], 8)
    celdas = tuple(sorted(h3.grid_disk(origen, n_anillos)))
    n = len(celdas)
    centros = np.array([h3.cell_to_latlng(c) for c in celdas])
    lat, lon = centros[:, 0], centros[:, 1]
    d = distancia_km(CENTRO[0], CENTRO[1], lat, lon)
    pob = np.round(4000 * np.exp(-d / 2) * rng.lognormal(0, 0.3, n))
    hogares = np.round(pob / 3.4)
    sup = np.round(pob * 0.6 * rng.uniform(0.1, 0.5, n))
    v: dict[str, np.ndarray] = {
        "edad__total": pob,
        "edad__total__hombres": np.round(pob * 0.49),
        "edad__total__mujeres": pob - np.round(pob * 0.49),
        "edad__de_0_a_19": np.round(pob * 0.35),
        "edad__de_60_o_mas": np.round(pob * 0.1),
        "instruccion__total": np.round(pob * 0.6),
        "instruccion__superior": sup,
        "seguro__total": pob,
        "seguro__caja_de_salud": np.round(sup * 0.8),
        "seguro__seguro_privado_de_salud": np.round(sup * 0.1),
        "acude__total": pob,
        "acude__farmacia_sin_receta_medica_o_se_automedica": np.round(pob * 0.4),
        "acude__consultorio_clinica_hospital_de_salud_privado": np.round(sup * 0.5),
        "nacimiento__total": pob,
        "residencia__total": pob,
        "vivienda__total_viviendas": np.round(hogares * 1.1),
        "vivienda__viviendas_particulares": np.round(hogares * 1.1),
        "vivienda__con_personas_presentes": hogares,
        "vivienda__viviendas_particulares_desocupadas": np.round(hogares * 0.1),
    }
    for t in ("tenencia", "electricidad", "agua", "desague", "cocina", "basura", "tic"):
        v[f"{t}__total"] = hogares
    v["tenencia__alquilada"] = np.round(hogares * 0.3)
    v["tic__internet_fijo_o_movil"] = np.round(hogares * (0.4 + 0.5 * sup / np.maximum(pob, 1)))
    v["cocina__gas_por_caneria_a_domicilio"] = np.round(hogares * np.clip(1 - d / 4, 0, 1))
    v["desague__a_la_red_de_alcantarillado"] = np.round(hogares * np.clip(1.1 - d / 4, 0, 1))
    fuente = ["hexagono"] * n
    fuente[0] = "sin_dato"
    for k in v:
        v[k] = v[k].astype(np.float64)
        v[k][0] = np.nan
    manzanos = np.maximum(1, np.round(pob / 150)).astype(np.int64)
    area = np.maximum(0.01, pob / 20000) * rng.uniform(0.7, 1.3, n)
    return Censo(
        celdas=celdas,
        municipios=("070101",) * n,
        fuente=tuple(fuente),
        grupo=("",) * n,
        manzanos=manzanos,
        area_manzanos_km2=area,
        lat=lat,
        lon=lon,
        dist_centro_km=d,
        area_celda_km2=np.array([h3.cell_area(c, unit="km^2") for c in celdas]),
        codigos_municipio=("070101",),
        manzanos_municipio=manzanos[:, None],
        area_municipio_km2=area[:, None],
        variables=v,
    )


def armar_totales(c: Censo) -> Totales:
    """El total oficial de un censo armado: la gente de la tabla más 500 personas sin dato."""
    return Totales(
        nombre={"070101": "SCZ"},
        personas={"070101": int(np.nansum(c.poblacion)) + 500},
        viviendas={"070101": 1},
        manzanos={"070101": int(c.manzanos.sum())},
    )


@pytest.fixture
def censo() -> Censo:
    return armar_censo()


@pytest.fixture
def totales(censo: Censo) -> Totales:
    return armar_totales(censo)
