# Usa el entorno de la carpeta si existe (python -m venv .venv); si no, el python activo (CI).
PY := $(shell test -x .venv/bin/python && echo .venv/bin/python || echo python)

.PHONY: help instalar check lint formato-check tipos pruebas formatear reproducir extraer consolidar build report export-web limpiar

help:
	@echo "make instalar    entorno de desarrollo (pip install -e '.[dev]')"
	@echo "make check       ruff check, ruff format --check, mypy estricto y pytest"
	@echo "make reproducir  build + report + export-web: las cifras y figuras del README (sin red)"
	@echo "make extraer     baja del geoportal del INE lo que falte y rehace data/ (con red; leer antes las condiciones del INE en el README)"
	@echo "make formatear   aplica ruff format y las correcciones automáticas de ruff"

instalar:
	$(PY) -m pip install -e ".[dev]"

check: lint formato-check tipos pruebas

lint:
	$(PY) -m ruff check src tests

formato-check:
	$(PY) -m ruff format --check src tests

tipos:
	$(PY) -m mypy

pruebas:
	$(PY) -m pytest

formatear:
	$(PY) -m ruff format src tests
	$(PY) -m ruff check --fix src tests

reproducir: build report export-web

extraer:
	$(PY) -m censo extraer

consolidar:
	$(PY) -m censo consolidar

build:
	$(PY) -m censo build

report:
	$(PY) -m censo report

export-web:
	$(PY) -m censo export-web

limpiar:
	rm -rf .pytest_cache .mypy_cache .ruff_cache
	find . -name __pycache__ -type d -prune -not -path "./.venv/*" -exec rm -rf {} +
