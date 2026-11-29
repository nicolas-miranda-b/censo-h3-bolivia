import json
import math

import pytest

from censo.geometria import centroide_y_area

LAT0 = -17.78


def _cuadrado(lon0: float, lat0: float, lado_m: float) -> list[list[float]]:
    dlat = lado_m / 110_574.0
    dlon = lado_m / (111_320.0 * math.cos(math.radians(lat0)))
    return [[lon0, lat0], [lon0 + dlon, lat0], [lon0 + dlon, lat0 + dlat], [lon0, lat0 + dlat], [lon0, lat0]]


def test_area_y_centroide_de_un_cuadrado() -> None:
    anillo = _cuadrado(-63.18, LAT0, 100.0)
    lon, lat, area = centroide_y_area({"type": "Polygon", "coordinates": [anillo]})
    assert area == pytest.approx(10_000, rel=0.01)
    assert lon == pytest.approx((anillo[0][0] + anillo[1][0]) / 2, abs=1e-9)
    assert lat == pytest.approx((anillo[0][1] + anillo[2][1]) / 2, abs=1e-9)


def test_la_orientacion_no_importa() -> None:
    anillo = _cuadrado(-63.18, LAT0, 50.0)
    a = centroide_y_area({"type": "Polygon", "coordinates": [anillo]})
    b = centroide_y_area({"type": "Polygon", "coordinates": [anillo[::-1]]})
    assert a == pytest.approx(b)


def test_un_agujero_resta() -> None:
    exterior = _cuadrado(-63.18, LAT0, 100.0)
    agujero = _cuadrado(-63.1799, LAT0 + 0.0001, 20.0)
    _, _, area = centroide_y_area({"type": "Polygon", "coordinates": [exterior, agujero]})
    assert area == pytest.approx(10_000 - 400, rel=0.01)


def test_multipoligono_y_texto_json() -> None:
    a, b = _cuadrado(-63.18, LAT0, 100.0), _cuadrado(-63.17, LAT0, 100.0)
    lon, _, area = centroide_y_area(json.dumps({"type": "MultiPolygon", "coordinates": [[a], [b]]}))
    assert area == pytest.approx(20_000, rel=0.01)
    assert a[0][0] < lon < b[1][0]


def test_geometria_no_soportada() -> None:
    with pytest.raises(ValueError, match="no soportada"):
        centroide_y_area({"type": "Point", "coordinates": [0, 0]})
