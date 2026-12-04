"""Intervalo de Wilson y la marca de indicador ruidoso, sin desagregar los grupos."""

from __future__ import annotations

import dataclasses

import numpy as np
import pytest

from censo.datos import Censo
from censo.ruido import UMBRAL_PP, calcular, num_den, wilson


def test_wilson_valores_conocidos() -> None:
    bajo, alto = wilson(np.array([0.0, 5.0, 10.0]), np.array([10.0, 10.0, 10.0]))
    # Wilson al 95 % (z = 1,96): 0/10 → [0; 0,2775], 5/10 → [0,2366; 0,7634], 10/10 → [0,7225; 1]
    assert bajo.tolist() == pytest.approx([0.0, 0.2366, 0.7225], abs=1e-4)
    assert alto.tolist() == pytest.approx([0.2775, 0.7634, 1.0], abs=1e-4)


def test_wilson_sin_denominador_es_nan() -> None:
    bajo, alto = wilson(np.array([0.0, np.nan]), np.array([0.0, np.nan]))
    assert np.all(np.isnan(bajo))
    assert np.all(np.isnan(alto))


def test_el_intervalo_se_angosta_con_mas_gente() -> None:
    n = np.array([20.0, 200.0, 2000.0])
    bajo, alto = wilson(n * 0.3, n)
    ancho = alto - bajo
    assert np.all(np.diff(ancho) < 0)
    assert np.all((bajo < 0.3) & (alto > 0.3))


def _con_grupo(c: Censo) -> tuple[Censo, np.ndarray, dict[str, float]]:
    """Las celdas 1 a 3 pasan a ser un grupo: cada una guarda la ficha del grupo × su peso, como `consolidar`."""
    miembros = np.array([1, 2, 3])
    pesos = np.array([0.5, 0.3, 0.2])
    ficha = {"instruccion__superior": 7.0, "instruccion__total": 40.0}
    variables = {k: v.copy() for k, v in c.variables.items()}
    for k, total in ficha.items():
        variables[k][miembros] = np.round(total * pesos, 3)
    fuente = list(c.fuente)
    grupo = list(c.grupo)
    for i in miembros:
        fuente[i] = "grupo_r7"
        grupo[i] = "878b2219fffffff"
    return dataclasses.replace(c, fuente=tuple(fuente), grupo=tuple(grupo), variables=variables), miembros, ficha


def test_en_un_grupo_el_intervalo_es_el_del_grupo(censo: Censo) -> None:
    c, miembros, ficha = _con_grupo(censo)
    num, den = num_den(c, "superior")
    assert num[miembros].tolist() == [ficha["instruccion__superior"]] * 3
    assert den[miembros].tolist() == [ficha["instruccion__total"]] * 3
    # fuera del grupo, lo del propio hexágono
    otros = [i for i in range(len(c)) if i not in miembros and c.fuente[i] == "hexagono"]
    assert num[otros].tolist() == c.var("instruccion__superior")[otros].tolist()
    iv = calcular(c)
    assert len({float(iv.bajo["sup"][i]) for i in miembros}) == 1


def test_ruidoso_segun_el_umbral(censo: Censo) -> None:
    iv = calcular(censo)
    for k in iv.num:
        ancho = iv.ancho_pp(k)
        assert np.array_equal(iv.ruidoso(k), np.nan_to_num(np.round(ancho, 2), nan=0.0) > UMBRAL_PP)
    assert not iv.algun_ruidoso[0]  # sin dato: no se marca
    estricto = calcular(censo, umbral_pp=0.0)
    assert estricto.algun_ruidoso[1:].all()
