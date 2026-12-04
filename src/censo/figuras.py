"""Figuras de `docs/img/`, con la misma paleta y tipografía que el geomodelo-retail."""

from __future__ import annotations

import math
from pathlib import Path

import h3
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import patheffects
from matplotlib.axes import Axes
from matplotlib.collections import PolyCollection
from matplotlib.colors import BoundaryNorm, ListedColormap, LogNorm
from matplotlib.figure import Figure
from matplotlib.patches import Patch
from matplotlib.ticker import FuncFormatter
from numpy.typing import NDArray

from censo import config
from censo.espacial import NO_SIGNIFICATIVO
from censo.formato import decimal, miles, pct
from censo.linea_base import REGLAS, regla, repartir
from censo.pipeline import RESOLUCIONES_LINEA_BASE, Resultado

RAMPA = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]
ORDINAL = ["#84b9f3", "#519ced", "#2370cd", "#1757ac", "#0e3d7e"]  # NSE 1 a 5 (ordinal: desde el paso 250)
# Divergente azul ↔ rojo con gris neutro al medio: azul = la regla pone menos gente que el censo.
DIVERGENTE = ["#1757ac", "#519ced", "#b6d5f8", "#efefef", "#f8c4c4", "#ee7f80", "#c42f30"]
TINTA, TINTA_2, GRILLA, EJE, SUPERFICIE = "#191919", "#666666", "#e7e7e7", "#c2c2c2", "#ffffff"
SIN_DATO = "#e7e7e7"
SERIE_1 = "#257de0"
AVISO = (
    "Fuente: INE, Censo de Población y Vivienda 2024 (fichas resumen del geoportal), agregadas por hexágono H3 "
    "de resolución 8. Elaboración propia, no oficial."
)
FIGURAS = ("poblacion.png", "nse.png", "linea_base.png", "error_regla.png", "lisa.png")
# Clústeres LISA: los dos polos del divergente (rojo = la regla pone gente de más, azul = de menos),
# los atípicos con el paso más claro de cada polo y lo no significativo en gris neutro.
COLOR_CLUSTER = {"AA": "#c42f30", "AB": "#ee7f80", "BB": "#1757ac", "BA": "#84b9f3", "ns": "#d4d4d4"}
FUERA = "#f3f3f3"
# El mapa LISA necesita más cuadro que los otros: los clústeres de la periferia llegan lejos.
LISA_SEMILADO_KM = 30.0

plt.rcParams.update(
    {
        "font.family": "sans-serif",
        "font.size": 9,
        "axes.edgecolor": EJE,
        "axes.labelcolor": TINTA_2,
        "axes.titlecolor": TINTA,
        "xtick.color": TINTA_2,
        "ytick.color": TINTA_2,
        "figure.facecolor": SUPERFICIE,
        "axes.facecolor": SUPERFICIE,
        "savefig.facecolor": SUPERFICIE,
    }
)


def _contorno(celda: str) -> list[tuple[float, float]]:
    return [(lon, lat) for lat, lon in h3.cell_to_boundary(celda)]


def _mapa(titulo: str, subtitulo: str) -> tuple[Figure, Axes]:
    figura = plt.figure(figsize=(7.2, 8.0), dpi=150)
    eje = figura.add_axes((0.02, 0.13, 0.96, 0.73))
    eje.set_axis_off()
    eje.set_aspect(1 / math.cos(math.radians(config.CENTRO[0])))
    figura.text(0.03, 0.962, titulo, fontsize=13, color=TINTA, weight="bold")
    figura.text(0.03, 0.950, subtitulo, fontsize=9, color=TINTA_2, va="top", linespacing=1.35)
    figura.text(0.03, 0.03, AVISO, fontsize=7, color=TINTA_2, wrap=True)
    return figura, eje


def _hexagonos(eje: Axes, celdas: list[str], colores: list[str] | NDArray[np.float64], **kw: object) -> None:
    eje.add_collection(
        PolyCollection([_contorno(c) for c in celdas], facecolors=colores, edgecolors=SUPERFICIE, linewidths=0.3, **kw)  # type: ignore[arg-type]
    )


def _encuadre(
    eje: Axes,
    res: Resultado,
    semilado_km: float = config.MAPA_SEMILADO_KM,
    km: float = 5.0,
    escala_derecha: bool = False,
) -> None:
    lat0, lon0 = config.CENTRO
    dlat = semilado_km / 110.574
    dlon = semilado_km / (111.320 * math.cos(math.radians(lat0)))
    x0, x1, y0, y1 = lon0 - dlon, lon0 + dlon, lat0 - dlat, lat0 + dlat
    eje.set_xlim(x0, x1)
    eje.set_ylim(y0, y1)
    grados = km / (111.32 * math.cos(math.radians(config.CENTRO[0])))
    x = x1 - 0.03 * (x1 - x0) - grados if escala_derecha else x0 + 0.03 * (x1 - x0)
    y = y0 + 0.03 * (y1 - y0)
    eje.plot([x, x + grados], [y, y], color=TINTA, linewidth=2, solid_capstyle="butt", zorder=5)
    eje.text(x + grados / 2, y + 0.012 * (y1 - y0), f"{decimal(km, 0)} km", ha="center", fontsize=8, color=TINTA)
    eje.plot(config.CENTRO[1], config.CENTRO[0], marker="o", markersize=4, color=TINTA, zorder=6)
    eje.annotate(
        "Plaza 24 de Septiembre",
        (config.CENTRO[1], config.CENTRO[0]),
        xytext=(6, -3),
        textcoords="offset points",
        fontsize=7.5,
        color=TINTA,
        zorder=6,
        path_effects=[patheffects.withStroke(linewidth=2.5, foreground=SUPERFICIE)],
    )


def _leyenda(figura: Figure, entradas: list[Patch]) -> None:
    figura.legend(
        handles=entradas,
        loc="upper left",
        bbox_to_anchor=(0.025, 0.903),
        ncol=len(entradas),
        frameon=False,
        fontsize=8,
        labelcolor=TINTA,
        handletextpad=0.4,
        columnspacing=1.4,
    )


def _barra(
    figura: Figure,
    mapeable: plt.cm.ScalarMappable,
    etiqueta: str,
    formato: FuncFormatter,
    ticks: list[float] | None = None,
) -> None:
    eje = figura.add_axes((0.56, 0.095, 0.4, 0.014))
    barra = figura.colorbar(mapeable, cax=eje, orientation="horizontal")
    barra.outline.set_visible(False)
    barra.ax.tick_params(length=0, labelsize=7.5, colors=TINTA_2)
    if ticks is not None:
        barra.set_ticks(ticks)
    barra.ax.xaxis.set_major_formatter(formato)
    barra.ax.xaxis.set_label_position("top")
    barra.set_label(etiqueta, fontsize=8, color=TINTA_2, labelpad=4)


def figura_poblacion(res: Resultado, ruta: Path) -> None:
    c = res.censo
    figura, eje = _mapa(
        "Dónde vive la gente: área metropolitana de Santa Cruz",
        f"Habitantes por km² en los {miles(len(c))} hexágonos con manzanos.\n"
        f"{miles(res.cobertura.total_oficial)} personas en {len(res.totales.nombre)} municipios; "
        f"el mapa muestra {miles(2 * config.MAPA_SEMILADO_KM)} × {miles(2 * config.MAPA_SEMILADO_KM)} km.",
    )
    con = ~c.mascara("sin_dato")
    dens = res.densidad
    positivos = dens[con & (dens > 0)]
    norma = LogNorm(vmin=max(50.0, float(np.percentile(positivos, 2))), vmax=float(np.percentile(positivos, 99.5)))
    mapa_color = ListedColormap(RAMPA)
    celdas = list(c.celdas)
    _hexagonos(eje, [celdas[i] for i in np.nonzero(~con)[0]], [SIN_DATO] * int((~con).sum()))
    idx = np.nonzero(con)[0]
    colores = mapa_color(norma(np.clip(dens[idx], norma.vmin, norma.vmax)))
    _hexagonos(eje, [celdas[i] for i in idx], colores)
    grupo = np.nonzero(c.mascara("grupo_r7"))[0]
    eje.add_collection(
        PolyCollection(
            [_contorno(celdas[i]) for i in grupo],
            facecolors="none",
            edgecolors=TINTA_2,
            linewidths=0.0,
            hatch="//////",
            alpha=0.35,
        )
    )
    _encuadre(eje, res)
    _leyenda(
        figura,
        [
            Patch(facecolor=SIN_DATO, edgecolor=SIN_DATO, label="Sin dato: el INE no la publica"),
            Patch(facecolor=RAMPA[2], edgecolor=TINTA_2, hatch="//////", label="Estimado a partir de un grupo"),
        ],
    )
    _barra(
        figura,
        plt.cm.ScalarMappable(norm=norma, cmap=mapa_color),
        "Habitantes por km² (escala logarítmica)",
        FuncFormatter(lambda v, _: miles(v)),
    )
    figura.savefig(ruta)
    plt.close(figura)


def figura_nse(res: Resultado, ruta: Path) -> None:
    c = res.censo
    figura, eje = _mapa(
        "Nivel socioeconómico por hexágono",
        "Quintiles de población de un índice de 5 indicadores del censo (educación superior, caja o seguro"
        " privado,\ninternet, gas por cañería y alcantarillado). NSE 1 = el 20 % de la gente en los hexágonos"
        " de índice más bajo.",
    )
    q = res.nse.quintil
    ok = np.isfinite(q)
    celdas = list(c.celdas)
    _hexagonos(eje, [celdas[i] for i in np.nonzero(~ok)[0]], [SIN_DATO] * int((~ok).sum()))
    idx = np.nonzero(ok)[0]
    _hexagonos(eje, [celdas[i] for i in idx], [ORDINAL[int(q[i]) - 1] for i in idx])
    _encuadre(eje, res)
    _leyenda(figura, [Patch(facecolor=SIN_DATO, edgecolor=SIN_DATO, label="Sin dato")])
    norma = BoundaryNorm(np.arange(0.5, 6.5, 1.0), 5)
    _barra(
        figura,
        plt.cm.ScalarMappable(norm=norma, cmap=ListedColormap(ORDINAL)),
        "NSE (quintil de población)",
        FuncFormatter(lambda v, _: f"{v:.0f}"),
        ticks=[1, 2, 3, 4, 5],
    )
    figura.savefig(ruta)
    plt.close(figura)


def figura_linea_base(res: Resultado, ruta: Path) -> None:
    nombres = [r.nombre for r in REGLAS]
    figura, ejes = plt.subplots(1, len(RESOLUCIONES_LINEA_BASE), figsize=(10.5, 3.9), dpi=150, sharey=True)
    figura.subplots_adjust(left=0.27, right=0.98, top=0.70, bottom=0.10, wspace=0.12)
    figura.text(
        0.01,
        0.95,
        "Cuánta gente queda en el hexágono equivocado sin el censo por manzano",
        fontsize=12,
        color=TINTA,
        weight="bold",
    )
    figura.text(
        0.01,
        0.885,
        "Población mal ubicada (índice de disimilitud) de cada regla contra el censo, en los "
        "hexágonos con ficha propia. Cuanto más grande el hexágono, menos error.",
        fontsize=8.5,
        color=TINTA_2,
    )
    tope = max(e.mal_ubicada for e in res.errores) * 1.22
    lado = {8: "~0,7 km²", 7: "~5 km²", 6: "~36 km²"}
    for eje, resol in zip(ejes, RESOLUCIONES_LINEA_BASE, strict=True):
        valores = [res.error(r.clave, resol).mal_ubicada for r in REGLAS]
        y = np.arange(len(REGLAS))[::-1]
        eje.barh(y, valores, height=0.56, color=SERIE_1, edgecolor=SUPERFICIE, linewidth=2)
        for yi, v in zip(y, valores, strict=True):
            eje.text(v + tope * 0.015, yi, pct(v, 0), va="center", fontsize=8, color=TINTA)
        eje.set_xlim(0, tope)
        eje.set_yticks(y, nombres)
        eje.tick_params(axis="y", labelleft=resol == RESOLUCIONES_LINEA_BASE[0])
        eje.tick_params(axis="y", length=0, labelsize=8.5, labelcolor=TINTA)
        eje.tick_params(axis="x", length=0, labelsize=7.5)
        eje.xaxis.set_major_formatter(FuncFormatter(lambda v, _: pct(v, 0)))
        eje.grid(axis="x", color=GRILLA, linewidth=0.6)
        eje.set_axisbelow(True)
        for lado_eje in ("top", "right", "left"):
            eje.spines[lado_eje].set_visible(False)
        n = res.error(REGLAS[0].clave, resol).hexagonos
        titulo = f"Resolución {resol}\n{lado[resol]} · {miles(n)} hexágonos"
        eje.set_title(titulo, fontsize=9, color=TINTA, loc="left")
    figura.savefig(ruta)
    plt.close(figura)


def figura_error(res: Resultado, ruta: Path) -> None:
    c = res.censo
    mejor = regla(res.mejor_regla().clave)
    propia = c.mascara("hexagono")
    real = c.poblacion[propia]
    est = repartir(float(real.sum()), mejor.peso(c)[propia])
    dif = est - real
    figura, eje = _mapa(
        f"Dónde se equivoca la mejor regla: «{mejor.nombre.lower()}»",
        "Personas que la regla pone de más (rojo) o de menos (azul) en cada hexágono.\n"
        f"En total deja al {pct(res.mejor_regla().mal_ubicada, 0)} de la gente en el hexágono equivocado.",
    )
    celdas = list(c.celdas)
    otros = np.nonzero(~propia)[0]
    _hexagonos(eje, [celdas[i] for i in otros], [SIN_DATO] * len(otros))
    tope = float(np.percentile(np.abs(dif), 97))
    bordes = np.array([-1, -0.6, -0.25, -0.08, 0.08, 0.25, 0.6, 1]) * tope
    norma = BoundaryNorm(bordes, len(DIVERGENTE), clip=True)
    mapa_color = ListedColormap(DIVERGENTE)
    _hexagonos(eje, [celdas[i] for i in np.nonzero(propia)[0]], mapa_color(norma(dif)))
    _encuadre(eje, res)
    _leyenda(
        figura, [Patch(facecolor=SIN_DATO, edgecolor=SIN_DATO, label="Sin ficha propia (no entra en la comparación)")]
    )
    _barra(
        figura,
        plt.cm.ScalarMappable(norm=norma, cmap=mapa_color),
        "Personas: regla − censo",
        FuncFormatter(lambda v, _: ("+" if v > 0 else "") + miles(v)),
        ticks=[float(b) for b in bordes[1:-1]],
    )
    figura.savefig(ruta)
    plt.close(figura)


def figura_lisa(res: Resultado, ruta: Path) -> None:
    c = res.censo
    mejor = regla(res.mejor_regla().clave)
    a = res.espacial[mejor.clave]
    cl = np.array(a.local.cluster)
    dist = c.dist_centro_km[a.indices]
    n_aa, n_bb = int((cl == "AA").sum()), int((cl == "BB").sum())
    d_aa, d_bb = float(np.median(dist[cl == "AA"])), float(np.median(dist[cl == "BB"]))
    if not a.moran.significativo:
        titulo = "El error de la regla no se agrupa:\nno hay zonas donde falle más que al azar"
    elif d_bb < d_aa:
        titulo = "La regla falla en manchas: le falta gente\ncerca del centro y le sobra en la periferia"
    else:
        titulo = "La regla falla en manchas: le sobra gente\ncerca del centro y le falta en la periferia"
    lat0, lon0 = config.CENTRO
    dy = (c.lat[a.indices] - lat0) * 110.574
    dx = (c.lon[a.indices] - lon0) * 111.320 * math.cos(math.radians(lat0))
    fuera_cuadro = int(((np.maximum(np.abs(dx), np.abs(dy)) > LISA_SEMILADO_KM) & (cl != NO_SIGNIFICATIVO)).sum())
    subtitulo = (
        f"Error de la regla «{mejor.nombre.lower()}» por hexágono. I de Moran = {decimal(a.moran.i, 2)} "
        f"(sin patrón ≈ 0; p = {decimal(a.moran.p, 3)}).\n"
        f"Le falta gente en {n_bb} hexágonos rodeados de lo mismo, a {decimal(d_bb, 1)} km de la plaza (mediana);\n"
        f"le sobra en {n_aa}, a {decimal(d_aa, 1)} km. LISA con {miles(a.local.permutaciones)} permutaciones, al 5 %."
        + (f" {fuera_cuadro} significativos quedan fuera del cuadro." if fuera_cuadro else "")
    )
    figura = plt.figure(figsize=(7.2, 8.6), dpi=150)
    eje = figura.add_axes((0.02, 0.07, 0.96, 0.69))
    eje.set_axis_off()
    eje.set_aspect(1 / math.cos(math.radians(config.CENTRO[0])))
    figura.text(0.03, 0.975, titulo, fontsize=13, color=TINTA, weight="bold", va="top", linespacing=1.25)
    figura.text(0.03, 0.905, subtitulo, fontsize=8.5, color=TINTA_2, va="top", linespacing=1.4)
    figura.text(0.03, 0.025, AVISO, fontsize=7, color=TINTA_2, wrap=True)
    celdas = list(c.celdas)
    dentro = np.zeros(len(c), dtype=bool)
    dentro[a.indices] = True
    otros = np.nonzero(~dentro)[0]
    _hexagonos(eje, [celdas[i] for i in otros], [FUERA] * len(otros))
    orden = ["ns", "BA", "AB", "BB", "AA"]  # lo significativo encima
    for k in orden:
        idx = a.indices[cl == k]
        _hexagonos(eje, [celdas[i] for i in idx], [COLOR_CLUSTER[k]] * len(idx))
    _encuadre(eje, res, LISA_SEMILADO_KM, km=10.0, escala_derecha=True)
    cuenta = a.local.contar()
    figura.legend(
        handles=[
            Patch(facecolor=COLOR_CLUSTER["AA"], label=f"Sobra gente, en vecinos también ({cuenta['AA']})"),
            Patch(facecolor=COLOR_CLUSTER["BB"], label=f"Falta gente, en vecinos también ({cuenta['BB']})"),
            Patch(facecolor=COLOR_CLUSTER["AB"], label=f"Sobra, entre vecinos donde falta ({cuenta['AB']})"),
            Patch(facecolor=COLOR_CLUSTER["BA"], label=f"Falta, entre vecinos donde sobra ({cuenta['BA']})"),
            Patch(facecolor=COLOR_CLUSTER["ns"], label=f"No significativo ({cuenta['ns']})"),
            Patch(facecolor=FUERA, edgecolor=EJE, label="Fuera del análisis (sin ficha propia o sin vecinos)"),
        ],
        loc="upper left",
        bbox_to_anchor=(0.025, 0.835),
        ncol=2,
        frameon=False,
        fontsize=8,
        labelcolor=TINTA,
        handletextpad=0.4,
        columnspacing=1.4,
    )
    figura.savefig(ruta)
    plt.close(figura)


def escribir_figuras(res: Resultado, destino: Path = config.FIGURAS) -> list[Path]:
    destino.mkdir(parents=True, exist_ok=True)
    rutas = [destino / n for n in FIGURAS]
    figura_poblacion(res, rutas[0])
    figura_nse(res, rutas[1])
    figura_linea_base(res, rutas[2])
    figura_error(res, rutas[3])
    figura_lisa(res, rutas[4])
    return rutas
