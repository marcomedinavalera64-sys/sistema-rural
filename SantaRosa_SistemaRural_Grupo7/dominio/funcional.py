"""Paradigma Funcional — procesamiento de colecciones del sistema."""
from __future__ import annotations

from functools import reduce

from dominio.modelo import AtencionMedica, CitaMedica, EstadoCita, Medicamento, Paciente


class FuncionalReportes:
    """Operaciones puras sobre colecciones del dominio."""

    # ---- Citas -------------------------------------------------------------------
    @staticmethod
    def filtrar_pendientes(citas: list[CitaMedica]) -> list[CitaMedica]:
        """filter(): citas que siguen en estado PENDIENTE."""
        return list(filter(lambda c: c.estado is EstadoCita.PENDIENTE, citas))

    # ---- Pacientes -----------------------------------------------------------------
    @staticmethod
    def mapear_resumen(pacientes: list[Paciente]) -> list[dict]:
        """map: resumen seguro de pacientes (DNI protegido) sin alterar los originales."""
        return list(map(lambda p: {
            "ID": p.id_usuario,
            "Nombre": p.nombre,
            "DNI_Protegido": p.dni_protegido,
            "Edad": p.obtener_edad(),
        }, pacientes))

    @staticmethod
    def promedio_edad(pacientes: list[Paciente]) -> float:
        """reduce: suma las edades para calcular el promedio."""
        if not pacientes:
            return 0.0
        return reduce(lambda acumulado, p: acumulado + p.obtener_edad(), pacientes, 0) / len(pacientes)

    # Medicamentos /Inventario 
    @staticmethod
    def medicamentos_stock_bajo(medicamentos: list[Medicamento]) -> list[Medicamento]:
        return list(filter(lambda m: m.stock_bajo(), medicamentos))

    @staticmethod
    def actualizar_stock(medicamentos: list[Medicamento], codigo: str, nuevo_stock: int) -> list[Medicamento]:
        def _actualizar(m: Medicamento) -> Medicamento:
            if m.id_medicamento == codigo:
                m.stock = nuevo_stock
            return m
        return list(map(_actualizar, medicamentos))

    @staticmethod
    def valor_total_inventario(medicamentos: list[Medicamento]) -> float:
        return reduce(lambda acumulado, m: acumulado + (m.stock * m.precio_unitario), medicamentos, 0.0)

    @staticmethod
    def codigos_stock_critico(medicamentos: list[Medicamento]) -> list[str]:
        return [m.id_medicamento for m in medicamentos if m.stock_bajo()]

    # Atenciones clínicas 
    @staticmethod
    def contar_atenciones_por_medico(atenciones: list[AtencionMedica]) -> dict:
    
        def _acumular(contador: dict, atencion: AtencionMedica) -> dict:
            clave = atencion.medico.nombre
            contador[clave] = contador.get(clave, 0) + 1
            return contador
        return reduce(_acumular, atenciones, {})
