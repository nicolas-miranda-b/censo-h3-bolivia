from dataclasses import replace

import numpy as np
import pytest

from censo.datos import Censo, Totales
from censo.indicadores import calcular_nse, cuantiles_ponderados, indicador, spearman
from censo.linea_base import (
    REGLAS,
    acierto_top,
    agregar,
    estimar,
    evaluar,
    lado,
    mal_ubicada,
    repartir,
    sesgo_por_banda,
)
from censo.reporte import frase_sesgo
from censo.validacion import cobertura, coherencia


def test_mal_ubicada() -> None:
    real = np.array([10.0, 0.0, 30.0])
    assert mal_ubicada(real, real) == 0
    # mover 10 personas de la celda 0 a la 1: 10 de 40 mal ubicadas
    assert mal_ubicada(np.array([0.0, 10.0, 30.0]), real) == pytest.approx(0.25)


def test_repartir_conserva_el_total() -> None:
    est = repartir(100.0, np.array([1.0, 3.0]))
    assert est.tolist() == [25.0, 75.0]
    with pytest.raises(ValueError, match="suman cero"):
        repartir(100.0, np.zeros(2))


def test_acierto_top() -> None:
    real = np.arange(10, dtype=float)
    assert acierto_top(real, real, 3) == 3
    assert acierto_top(-real, real, 3) == 0


def test_agregar_suma_por_padre(censo: Censo) -> None:
    v = np.ones(len(censo))
    assert agregar(censo.celdas, v, 7).sum() == len(censo)


def test_reglas_reparten_el_mismo_total(censo: Censo, totales: Totales) -> None:
    m = censo.mascara("hexagono")
    errores = evaluar(censo, totales, m, 8)
    real = censo.poblacion[m].sum()
    for r in REGLAS:
        assert estimar(censo, totales, r, m).sum() == pytest.approx(real)
    assert [e.clave for e in errores] == [r.clave for r in REGLAS]
    for e in errores:
        assert 0 <= e.mal_ubicada <= 1
        assert e.hexagonos == int(m.sum())


def test_agregar_baja_el_error(censo: Censo, totales: Totales) -> None:
    m = censo.mascara("hexagono")
    e8 = {e.clave: e.mal_ubicada for e in evaluar(censo, totales, m, 8)}
    e6 = {e.clave: e.mal_ubicada for e in evaluar(censo, totales, m, 6)}
    assert all(e6[k] <= e8[k] + 1e-12 for k in e8)


def test_cada_municipio_reparte_su_propio_total(censo: Censo) -> None:
    """Dos municipios con la misma cantidad de manzanos y distinta gente: el reparto no los mezcla."""
    n = len(censo)
    norte = censo.lat >= np.median(censo.lat)
    dos = replace(
        censo,
        codigos_municipio=("a", "b"),
        manzanos=np.full(n, 2, dtype=np.int64),
        manzanos_municipio=np.where(norte[:, None], [[2, 0]], [[0, 2]]).astype(np.int64),
        area_municipio_km2=np.where(norte[:, None], [[0.1, 0.0]], [[0.0, 0.1]]),
    )
    t = Totales(nombre={"a": "A", "b": "B"}, personas={"a": 900, "b": 100}, viviendas={}, manzanos={})
    m = censo.mascara("hexagono")
    total = dos.poblacion[m].sum()
    for r in REGLAS:
        est = estimar(dos, t, r, m)
        assert est[norte[m]].sum() == pytest.approx(0.9 * total)
        assert est.sum() == pytest.approx(total)
    # con un solo total, manda la cantidad de hexágonos y no la gente de cada municipio
    uno = estimar(dos, t, REGLAS[0], m, por_municipio=False)
    assert uno[norte[m]].sum() == pytest.approx(total * norte[m].sum() / m.sum())


def test_hexagono_de_borde_recibe_de_sus_dos_municipios(censo: Censo) -> None:
    n = len(censo)
    manzanos = np.tile([[3, 0]], (n, 1))
    manzanos[1] = [1, 2]  # el único con manzanos de los dos municipios
    dos = replace(
        censo, codigos_municipio=("a", "b"), manzanos=np.full(n, 3), manzanos_municipio=manzanos.astype(np.int64)
    )
    t = Totales(nombre={}, personas={"a": 700, "b": 300}, viviendas={}, manzanos={})
    m = censo.mascara("hexagono")
    est = estimar(dos, t, REGLAS[2], m)
    total = dos.poblacion[m].sum()
    con_a = 3 * (int(m.sum()) - 1) + 1
    assert est[0] == pytest.approx(total * (0.3 + 0.7 / con_a))  # la fila 0 no tiene dato: la 1 es la primera


def test_sesgo_por_banda_suma_cero_y_respeta_los_bordes() -> None:
    est, real = np.array([5.0, 10.0, 25.0]), np.array([10.0, 10.0, 20.0])
    assert sesgo_por_banda(est, real, np.array([0.0, 3.0, 20.0]), (0.0, 3.0, 15.0)) == (-5.0, 0.0, 5.0)


def test_lado_sale_de_los_signos() -> None:
    assert lado((-5.0, -1.0, 6.0)) == "falta cerca"
    assert lado((5.0, 1.0, -6.0)) == "sobra cerca"
    assert lado((5.0, -6.0, 1.0)) == "mixto"


def test_la_frase_del_sesgo_cambia_con_las_cuentas() -> None:
    falta, sobra = (-3.0, -2.0, -1.0, 2.0, 4.0), (3.0, 2.0, -1.0, -2.0, -2.0)
    todas = frase_sesgo({"manzanos": falta, "area_manzanos": falta})
    assert "todas del mismo lado" in todas
    assert "no se equivocan" not in todas
    mezcla = frase_sesgo({"manzanos": falta, "centro": sobra})
    assert mezcla.startswith("Las reglas no se equivocan todas del mismo lado.")
    assert "10 km" in mezcla
    assert "6 km" in mezcla


def test_indicador_sin_denominador_es_nan(censo: Censo) -> None:
    x = indicador(censo, "superior")
    assert np.isnan(x[0])
    assert np.all((x[1:] >= 0) & (x[1:] <= 1))


def test_nse_quintiles_de_poblacion(censo: Censo) -> None:
    nse = calcular_nse(censo)
    ok = np.isfinite(nse.quintil)
    assert set(np.unique(nse.quintil[ok])) <= {1.0, 2.0, 3.0, 4.0, 5.0}
    pob = censo.poblacion[ok]
    # cada quintil junta alrededor del 20 % de la gente (hexágonos enteros: no exacto)
    for q in range(1, 6):
        assert pob[nse.quintil[ok] == q].sum() / pob.sum() == pytest.approx(0.2, abs=0.12)
    assert -1 <= nse.correlacion_min <= 1
    assert all(-1 <= v <= 1 for v in nse.estabilidad.values())


def test_cuantiles_ponderados() -> None:
    x = np.array([1.0, 2.0, 3.0, 4.0])
    w = np.array([1.0, 1.0, 1.0, 97.0])
    assert cuantiles_ponderados(x, w, np.array([0.5]))[0] == 4.0


def test_spearman() -> None:
    a = np.array([1.0, 2.0, 3.0])
    assert spearman(a, a**3) == pytest.approx(1.0)
    assert spearman(a, -a) == pytest.approx(-1.0)


def test_cobertura_y_coherencia(censo: Censo) -> None:
    total = int(np.nansum(censo.poblacion)) + 500
    t = Totales(
        nombre={"070101": "SCZ"},
        personas={"070101": total},
        viviendas={"070101": 1},
        manzanos={"070101": int(censo.manzanos.sum())},
    )
    cob = cobertura(censo, t)
    assert cob.poblacion["sin_dato"] == pytest.approx(500)
    assert cob.hexagonos["sin_dato"] == 1
    coh = coherencia(censo)
    assert coh.personas_coinciden == coh.hexagonos
    assert coh.hogares_coinciden == coh.hexagonos
