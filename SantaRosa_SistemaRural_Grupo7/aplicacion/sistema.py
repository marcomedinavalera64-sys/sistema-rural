"""Sistema — fachada de la aplicación (Singleton)."""
from __future__ import annotations

from datetime import date

from dominio.modelo import Medico, Paciente, Recepcionista, Usuario
from dominio.patrones import SingletonMeta
from aplicacion.servicios import (
    Contexto, ServicioAtenciones, ServicioCitas, ServicioInventario,
    ServicioPacientes, ServicioReportes, ServicioSesion,
)


class Sistema(metaclass=SingletonMeta):
    """Fachada única del sistema ."""

    def __init__(self):
        self._ctx = Contexto()
        # Servicios independientes: comparten datos, no se conocen entre sí 
        self.sesion = ServicioSesion(self._ctx)
        self.pacientes = ServicioPacientes(self._ctx)
        self.citas = ServicioCitas(self._ctx)
        self.atenciones = ServicioAtenciones(self._ctx, self.citas)
        self.inventario = ServicioInventario(self._ctx)
        self.reportes = ServicioReportes(self._ctx)

        # Usuarios de demostración: Recepcionista, Médico y Paciente
        medico_demo = Medico("U02", "medico1", "Medico2026", "Marisol", "Quispe",
                             especialidad="Medicina General", cmp="CMP00000", telefono="976000000")
        paciente_demo = Paciente("P01", "71234567", "Flor", "Mendoza",
                                 date(1995, 3, 12), "Chugur, Cajamarca", "912345678", "Paciente2026")
        self._ctx.usuarios.extend([
            Recepcionista("U01", "recepcion1", "Chugur2026", nombre="Recepcionista Santa Rosa", turno="mañana"),
            medico_demo,
            paciente_demo,
        ])
        self._ctx.pacientes_db.append(paciente_demo)
        self.inventario.sembrar_inicial()

    # estado
    @property
    def pacientes_db(self): return self._ctx.pacientes_db
    @property
    def citas_db(self): return self._ctx.citas_db
    @property
    def atenciones_db(self): return self._ctx.atenciones_db
    @property
    def medicamentos_db(self): return self._ctx.medicamentos_db
    @property
    def movimientos_db(self): return self._ctx.movimientos_db
    @property
    def usuarios(self) -> list[Usuario]: return self._ctx.usuarios
    @property
    def usuario_actual(self): return self._ctx.usuario_actual
    @property
    def intentos(self): return self._ctx.intentos
    @property
    def autenticado(self): return self._ctx.autenticado
    @property
    def acceso_centro(self): return self._ctx.acceso_centro

    #  sesión 
    def iniciar_sesion(self, usuario_texto, clave): return self.sesion.iniciar_sesion(usuario_texto, clave)
    def acceder_centro(self, usuario_texto, clave): return self.sesion.acceder_centro(usuario_texto, clave)
    def elegir_rol(self, rol): return self.sesion.elegir_rol(rol)
    def cerrar_sesion(self): return self.sesion.cerrar_sesion()
    def verificar_sesion(self): return self.sesion.verificar_sesion()
    def verificar_permiso(self, permiso): return self.sesion.verificar_permiso(permiso)

    #  pacientes 
    def registrar_paciente(self, *args, **kwargs): return self.pacientes.registrar_paciente(*args, **kwargs)
    def resumen_pacientes(self): return self.pacientes.resumen_pacientes()
    def promedio(self): return self.pacientes.promedio()

    # citas
    def registrar_cita(self, *args, **kwargs): return self.citas.registrar_cita(*args, **kwargs)
    def confirmar_cita(self, id_c): return self.citas.confirmar_cita(id_c)
    def cancelar_cita(self, id_c): return self.citas.cancelar_cita(id_c)
    def reprogramar_cita(self, id_c, nueva): return self.citas.reprogramar_cita(id_c, nueva)
    def pendientes(self): return self.citas.pendientes()

    # atenciones
    def registrar_atencion(self, *args, **kwargs): return self.atenciones.registrar_atencion(*args, **kwargs)
    def exportar_receta(self, id_atencion, ruta): return self.atenciones.exportar_receta(id_atencion, ruta)

    # inventario 
    def registrar_medicamento(self, *args, **kwargs): return self.inventario.registrar_medicamento(*args, **kwargs)
    def registrar_movimiento(self, *args, **kwargs): return self.inventario.registrar_movimiento(*args, **kwargs)
    def medicamentos_stock_bajo(self): return self.inventario.medicamentos_stock_bajo()

    #  reportes 
    def generar_reporte(self, tipo): return self.reportes.generar_reporte(tipo)
    def exportar_reporte(self, tipo, ruta): return self.reportes.exportar_reporte(tipo, ruta)
