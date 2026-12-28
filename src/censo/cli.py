"""Línea de comandos: ``python -m censo {extraer,consolidar,build,report,export-web}``.

`extraer` es lo único que usa la red (el geoportal del INE). El resto corre sobre las tablas
versionadas en `data/` en unos segundos, sin azar: lo que se ve en el README sale de ahí.
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from censo import __version__, config

AVISO_EXTRAER = (
    "Aviso: las condiciones de uso del INE alcanzan a todo *.ine.gob.bo y prohíben el «scraping no autorizado». "
    f"Leerlas antes de descargar: {config.AVISO_LEGAL_INE}"
)


def _argumentos() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="python -m censo",
        description="Censo 2024 del INE por hexágono H3 en el área metropolitana de Santa Cruz.",
    )
    p.add_argument("--version", action="version", version=f"censo {__version__}")
    sub = p.add_subparsers(dest="comando", required=True)
    sub.add_parser("extraer", help="baja del geoportal lo que falte (data/crudo/) y rehace las tablas de data/")
    sub.add_parser("consolidar", help="rehace las tablas de data/ desde data/crudo/, sin red")
    b = sub.add_parser("build", help="calcula todo y escribe outputs/")
    b.add_argument("--salidas", type=Path, default=config.SALIDAS)
    r = sub.add_parser("report", help="figuras en docs/img/, outputs/reporte.md y los bloques de cifras del README")
    r.add_argument("--figuras", type=Path, default=config.FIGURAS)
    r.add_argument("--readme", type=Path, default=config.RAIZ / "README.md")
    w = sub.add_parser("export-web", help="outputs/web/censo.json para la página")
    w.add_argument("--destino", type=Path, default=config.WEB)
    return p


def main(argv: Sequence[str] | None = None) -> int:
    args = _argumentos().parse_args(argv)
    if args.comando == "extraer":
        from censo.extraer import consolidar, descargar

        print(AVISO_EXTRAER, file=sys.stderr)
        descargar()
        consolidar()
        return 0
    if args.comando == "consolidar":
        from censo.extraer import consolidar

        consolidar()
        return 0

    from censo.pipeline import ejecutar

    res = ejecutar()
    if args.comando == "build":
        from censo.salidas import escribir_salidas

        for ruta in escribir_salidas(res, args.salidas):
            print(ruta.relative_to(config.RAIZ) if ruta.is_relative_to(config.RAIZ) else ruta)
    elif args.comando == "report":
        from censo.figuras import escribir_figuras
        from censo.reporte import actualizar_readme, escribir_reporte

        for ruta in escribir_figuras(res, args.figuras):
            print(ruta.relative_to(config.RAIZ) if ruta.is_relative_to(config.RAIZ) else ruta)
        print(escribir_reporte(res).relative_to(config.RAIZ))
        if not actualizar_readme(args.readme, res):
            print(f"Aviso: {args.readme} no tiene el bloque <!-- cifras:inicio -->", file=sys.stderr)
    elif args.comando == "export-web":
        from censo.web import exportar

        print(exportar(res, args.destino))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
