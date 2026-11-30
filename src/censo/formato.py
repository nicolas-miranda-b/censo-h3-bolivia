"""Cifras en español: punto de miles y coma decimal (mismo formato que el geomodelo-retail)."""

from __future__ import annotations


def miles(valor: float) -> str:
    """1234567.8 -> "1.234.568"."""
    return f"{round(valor):,}".replace(",", ".")


def bs(valor: float) -> str:
    """1234567.8 -> "Bs 1.234.568"."""
    signo = "−" if round(valor) < 0 else ""
    return f"{signo}Bs {miles(abs(valor))}"


def millones(valor: float, decimales: int = 1) -> str:
    """49750753 -> "Bs 49,8 millones"."""
    return f"Bs {valor / 1e6:.{decimales}f} millones".replace(".", ",")


def decimal(valor: float, decimales: int = 1) -> str:
    """2.345 -> "2,3"."""
    return f"{valor:.{decimales}f}".replace(".", ",")


def pct(fraccion: float, decimales: int = 1, signo: bool = False) -> str:
    """0.0751 -> "7,5 %"; con ``signo``, "+7,5 %" o "−7,5 %"."""
    texto = f"{abs(fraccion) * 100:.{decimales}f}".replace(".", ",")
    if signo:
        prefijo = "+" if fraccion >= 0 else "−"
        return f"{prefijo}{texto} %"
    return f"{'−' if fraccion < 0 else ''}{texto} %"
