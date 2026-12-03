"""Puertos del dominio: contratos que la infraestructura implementa """
from __future__ import annotations

from abc import ABC, abstractmethod


class Exportador(ABC):
    """Contrato para exportar un reporte a un archivo."""

    @abstractmethod
    def exportar(self, titulo: str, datos: list[dict] | dict, ruta: str) -> str:
        """Escribe el archivo y devuelve la ruta final."""


_actual: Exportador | None = None


def configurar_exportador(exportador: Exportador) -> None:
    global _actual
    _actual = exportador


def exportar(titulo: str, datos: list[dict] | dict, ruta: str) -> str:
    """Exporta con el exportador configurado."""
    if _actual is None:
        raise RuntimeError("No hay un exportador configurado (ver main.py).")
    return _actual.exportar(titulo, datos, ruta)
