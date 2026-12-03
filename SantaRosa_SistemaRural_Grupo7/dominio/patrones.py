"""Patrones de diseño — Singleton y Factory Method (Tema 3 de clase)."""
from __future__ import annotations

from abc import ABC, abstractmethod

from dominio.modelo import AtencionMedica, CitaMedica, Medicamento, Paciente
from dominio.funcional import FuncionalReportes
from dominio import puertos


class SingletonMeta(type):
    """Metaclase Singleton."""

    _instancias: dict[type, object] = {}

    def __call__(cls, *args, **kwargs):
        if cls not in cls._instancias:
            cls._instancias[cls] = super().__call__(*args, **kwargs)
        return cls._instancias[cls]

    def reiniciar(cls) -> None:
        """Permite a las pruebas automatizadas limpiar la instancia única entre casos."""
        cls._instancias.pop(cls, None)

#  Factory Method: una interfaz común 
class Reporte(ABC):
    """Interfaz común para todos los reportes del sistema."""

    @abstractmethod
    def generar(self) -> list[dict] | dict:
        raise NotImplementedError

    @abstractmethod
    def titulo(self) -> str:
        raise NotImplementedError

    @classmethod
    def desde_datos(cls, datos: dict) -> "Reporte":
        """Cada reporte sabe construirse a partir de las colecciones del sistema."""
        raise NotImplementedError

    def exportar(self, ruta: str) -> str:
        """Exporta este reporte a un archivo PDF."""
        return puertos.exportar(self.titulo(), self.generar(), ruta)


class ReportePacientes(Reporte):
    def __init__(self, pacientes: list[Paciente]):
        self._pacientes = pacientes

    @classmethod
    def desde_datos(cls, datos: dict) -> "ReportePacientes":
        return cls(datos["pacientes"])

    def titulo(self) -> str:
        return "Listado protegido de pacientes"

    def generar(self) -> list[dict]:
        return FuncionalReportes.mapear_resumen(self._pacientes)


class ReporteCitas(Reporte):
    def __init__(self, citas: list[CitaMedica]):
        self._citas = citas

    @classmethod
    def desde_datos(cls, datos: dict) -> "ReporteCitas":
        return cls(datos["citas"])

    def titulo(self) -> str:
        return "Citas pendientes (estado PENDIENTE)"

    def generar(self) -> list[dict]:
        pendientes = FuncionalReportes.filtrar_pendientes(self._citas)
        return [{"ID": c.id_cita, "Paciente": c.paciente.nombre, "Fecha": c.fecha_hora} for c in pendientes]


class ReporteInventario(Reporte):
    def __init__(self, medicamentos: list[Medicamento]):
        self._medicamentos = medicamentos

    @classmethod
    def desde_datos(cls, datos: dict) -> "ReporteInventario":
        return cls(datos["medicamentos"])

    def titulo(self) -> str:
        return "Medicamentos con stock crítico"

    def generar(self) -> dict:
        return {
            "stock_bajo": FuncionalReportes.codigos_stock_critico(self._medicamentos),
            "valor_total_inventario": round(FuncionalReportes.valor_total_inventario(self._medicamentos), 2),
        }


class ReporteAtenciones(Reporte):
    def __init__(self, atenciones: list[AtencionMedica]):
        self._atenciones = atenciones

    @classmethod
    def desde_datos(cls, datos: dict) -> "ReporteAtenciones":
        return cls(datos["atenciones"])

    def titulo(self) -> str:
        return "Atenciones registradas por médico"

    def generar(self) -> dict:
        return FuncionalReportes.contar_atenciones_por_medico(self._atenciones)


class ReporteFactory:
    """Fábrica (Factory Method) abierta a extensión y cerrada a modificación (OCP)."""

    _registro: dict[str, type[Reporte]] = {}

    @classmethod
    def registrar(cls, tipo: str, clase: type[Reporte]) -> None:
        cls._registro[tipo] = clase

    @classmethod
    def olvidar(cls, tipo: str) -> None:
        cls._registro.pop(tipo, None)

    @classmethod
    def tipos_validos(cls) -> tuple[str, ...]:
        return tuple(cls._registro)

    @classmethod
    def crear_reporte(cls, tipo: str, **datos) -> Reporte:
        if tipo not in cls._registro:
            raise ValueError(f"Tipo de reporte no soportado: {tipo}. Use uno de {cls.tipos_validos()}")
        return cls._registro[tipo].desde_datos(datos)


for _tipo, _clase in (("pacientes", ReportePacientes), ("citas", ReporteCitas),
                      ("inventario", ReporteInventario), ("atenciones", ReporteAtenciones)):
    ReporteFactory.registrar(_tipo, _clase)
