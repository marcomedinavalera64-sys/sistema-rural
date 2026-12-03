"""Servicios — responsabilidad única por área (SOLID: S) y fallas aisladas."""
from __future__ import annotations

import hashlib
from datetime import date, datetime

from dominio.modelo import (
    AtencionMedica, CitaMedica, Inventario, Medicamento,
    Medico, Paciente, Recepcionista, RolUsuario, TipoMovimiento, Usuario, ValidacionError,
)
from dominio.funcional import FuncionalReportes
from dominio.patrones import ReporteFactory


class Contexto:

    def __init__(self):
        self.pacientes_db: list[Paciente] = []
        self.citas_db: list[CitaMedica] = []
        self.atenciones_db: list[AtencionMedica] = []
        self.medicamentos_db: list[Medicamento] = []
        self.movimientos_db: list[Inventario] = []
        self.usuarios: list[Usuario] = []
        self.usuario_actual: Usuario | None = None
        self.intentos = 0
        self.autenticado = False
        self.acceso_centro = False  # ya pasó el inicio de sesión único; falta elegir el rol


class ServicioBase:
    """Comportamiento común."""

    def __init__(self, contexto: Contexto):
        self.ctx = contexto

    def verificar_sesion(self) -> None:
        if not self.ctx.autenticado:
            raise ValidacionError("Primero debes iniciar sesión.")

    def verificar_permiso(self, permiso: str) -> None:
        self.verificar_sesion()
        if permiso not in self.ctx.usuario_actual.permisos():
            raise ValidacionError(
                f"El rol '{self.ctx.usuario_actual.rol().value}' no tiene permiso para '{permiso}'."
            )


class ServicioSesion(ServicioBase):
    # Cuenta única del centro; la contraseña se guarda como hash SHA-256.
    USUARIO_CENTRO = "santarosa"
    HASH_CENTRO = hashlib.sha256("Chugur2026".encode()).hexdigest()

    def acceder_centro(self, usuario_texto: str, clave: str) -> bool:
        """Inicio de sesión único."""
        ctx = self.ctx
        if ctx.intentos >= 3:
            raise ValidacionError("Se agotaron los tres intentos. Reinicia el programa.")
        correcto = (usuario_texto.strip() == self.USUARIO_CENTRO
                    and hashlib.sha256(clave.encode()).hexdigest() == self.HASH_CENTRO)
        if correcto:
            ctx.acceso_centro = True
            ctx.intentos = 0
            return True
        ctx.intentos += 1
        return False

    def elegir_rol(self, rol: RolUsuario) -> Usuario:
        """Tras el acceso único, el usuario elige Recepcionista o Médico."""
        if not self.ctx.acceso_centro:
            raise ValidacionError("Primero debes iniciar sesión.")
        if rol not in (RolUsuario.RECEPCIONISTA, RolUsuario.MEDICO):
            raise ValidacionError("Solo la recepcionista o el médico pueden usar el sistema.")
        usuario = next((u for u in self.ctx.usuarios if u.rol() is rol), None)
        if usuario is None:
            raise ValidacionError("No hay un usuario registrado para ese rol.")
        self.ctx.usuario_actual = usuario
        self.ctx.autenticado = True
        return usuario

    def iniciar_sesion(self, usuario_texto: str, clave: str) -> bool:
        ctx = self.ctx
        if ctx.intentos >= 3:
            raise ValidacionError("Se agotaron los tres intentos. Reinicia el programa.")
        usuario_texto = usuario_texto.strip()
        # El paciente no usa el sistema: no puede iniciar sesión.
        candidato = next((u for u in ctx.usuarios if u.username == usuario_texto), None)
        if isinstance(candidato, Paciente):
            raise ValidacionError(
                "Los pacientes no inician sesión en este sistema. "
                "Deben ser atendidos por la recepcionista o el médico."
            )
        usuario = candidato if candidato is not None and candidato.iniciar_sesion(clave) else None
        if usuario is not None:
            ctx.usuario_actual = usuario
            ctx.autenticado = True
            ctx.intentos = 0
            return True
        ctx.intentos += 1
        return False

    def cerrar_sesion(self) -> None:
        if self.ctx.usuario_actual is not None:
            self.ctx.usuario_actual.cerrar_sesion()
        self.ctx.usuario_actual = None
        self.ctx.autenticado = False


class ServicioPacientes(ServicioBase):
    def registrar_paciente(self, dni: str, nombres: str, apellidos: str,
                           fecha_nacimiento_texto: str, direccion: str, telefono: str) -> Paciente:
        self.verificar_permiso("registrar_paciente")
        nombres, apellidos, dni = nombres.strip(), apellidos.strip(), dni.strip()
        if not nombres or not apellidos:
            raise ValidacionError("Escribe los nombres y apellidos del paciente.")
        try:
            fecha_nacimiento = datetime.strptime(fecha_nacimiento_texto.strip(), "%Y-%m-%d").date()
        except ValueError:
            raise ValidacionError("Usa el formato AAAA-MM-DD para la fecha de nacimiento.") from None
        if fecha_nacimiento >= date.today():
            raise ValidacionError("La fecha de nacimiento debe ser anterior a hoy.")
        if any(p.dni == dni for p in self.ctx.pacientes_db):
            raise ValidacionError(f"Ya existe un paciente con DNI {dni}.")
        # Contraseña inicial = DNI (limitación documentada en el informe).
        paciente = Paciente(f"P{len(self.ctx.pacientes_db) + 1:02d}", dni, nombres, apellidos,
                            fecha_nacimiento, direccion.strip(), telefono.strip(), clave=dni)
        self.ctx.pacientes_db.append(paciente)
        self.ctx.usuarios.append(paciente)
        return paciente

    def resumen_pacientes(self) -> list[dict]:
        self.verificar_sesion()
        return FuncionalReportes.mapear_resumen(self.ctx.pacientes_db)

    def promedio(self) -> float:
        self.verificar_sesion()
        return FuncionalReportes.promedio_edad(self.ctx.pacientes_db)


class ServicioCitas(ServicioBase):
    def registrar_cita(self, id_p: str, fecha_hora_texto: str, motivo: str,
                       id_medico: str | None = None) -> CitaMedica:
        self.verificar_permiso("registrar_cita")
        paciente = next((p for p in self.ctx.pacientes_db if p.id_usuario == id_p), None)
        if paciente is None:
            raise ValidacionError("Registra y selecciona un paciente antes de programar la cita.")
        fecha_hora_texto = fecha_hora_texto.strip()
        try:
            momento = datetime.strptime(fecha_hora_texto, "%Y-%m-%d %H:%M")
        except ValueError:
            raise ValidacionError("Usa una fecha real con el formato AAAA-MM-DD HH:MM.") from None
        if momento.strftime("%Y-%m-%d %H:%M") != fecha_hora_texto:
            raise ValidacionError("Usa el formato AAAA-MM-DD HH:MM, por ejemplo 2026-11-18 09:00.")
        texto_medico = (id_medico or "").strip()
        medico = next(
            (u for u in self.ctx.usuarios
             if isinstance(u, Medico)
             and texto_medico.lower() in (u.id_usuario.lower(), u.username.lower(), u.nombre.strip().lower())),
            None,
        ) if texto_medico else None
        cita = CitaMedica(f"C{len(self.ctx.citas_db) + 1:02d}", paciente, fecha_hora_texto, motivo.strip(), medico)
        self.ctx.citas_db.append(cita)
        return cita

    def buscar_cita(self, id_c: str) -> CitaMedica:
        cita = next((c for c in self.ctx.citas_db if c.id_cita == id_c), None)
        if cita is None:
            raise ValidacionError("Selecciona una cita en la tabla.")
        return cita

    def confirmar_cita(self, id_c: str) -> CitaMedica:
        self.verificar_sesion()
        cita = self.buscar_cita(id_c)
        cita.confirmar()
        return cita

    def cancelar_cita(self, id_c: str) -> CitaMedica:
        self.verificar_sesion()
        cita = self.buscar_cita(id_c)
        cita.cancelar()
        return cita

    def reprogramar_cita(self, id_c: str, nueva_fecha_hora: str) -> CitaMedica:
        self.verificar_sesion()
        cita = self.buscar_cita(id_c)
        cita.reprogramar(nueva_fecha_hora.strip())
        return cita

    def pendientes(self) -> list[CitaMedica]:
        self.verificar_sesion()
        return FuncionalReportes.filtrar_pendientes(self.ctx.citas_db)


class ServicioAtenciones(ServicioBase):
    def __init__(self, contexto: Contexto, citas: ServicioCitas):
        super().__init__(contexto)
        self._citas = citas  # solo para buscar la cita; no comparte estado interno

    def registrar_atencion(self, id_c: str, diagnostico: str, tratamiento: str,
                           indicaciones: str, receta_items: list[tuple[str, int]]) -> AtencionMedica:
        self.verificar_permiso("registrar_atencion")
        cita = self._citas.buscar_cita(id_c)
        pedidos = self._resolver_receta(receta_items)
        self._validar_stock_total(pedidos)
        atencion = self.ctx.usuario_actual.registrar_atencion(cita, diagnostico, tratamiento)
        self.ctx.atenciones_db.append(atencion)
        if pedidos:
            receta = atencion.generar_receta(indicaciones)
            for medicamento, cantidad in pedidos:
                movimiento = Inventario.registrar_salida(medicamento, cantidad)  # afecta el stock
                self.ctx.movimientos_db.append(movimiento)
                receta.agregar_medicamento(medicamento, cantidad)
        return atencion

    def _resolver_receta(self, receta_items: list[tuple[str, int]]) -> list[tuple[Medicamento, int]]:
        pedidos = []
        for texto, cantidad in receta_items:
            texto = texto.strip()
            medicamento = next(
                (m for m in self.ctx.medicamentos_db
                 if m.id_medicamento == texto or m.nombre.strip().lower() == texto.lower()),
                None,
            )
            if medicamento is None:
                raise ValidacionError(
                    f"No existe en el inventario un medicamento llamado \"{texto}\". "
                    "Verifica el nombre o regístralo primero en Inventario."
                )
            if cantidad <= 0:
                raise ValidacionError("La cantidad recetada debe ser mayor a cero.")
            pedidos.append((medicamento, cantidad))
        return pedidos

    @staticmethod
    def _validar_stock_total(pedidos: list[tuple[Medicamento, int]]) -> None:
        totales: dict[str, int] = {}
        for medicamento, cantidad in pedidos:
            totales[medicamento.id_medicamento] = totales.get(medicamento.id_medicamento, 0) + cantidad
        for medicamento, _ in pedidos:
            if totales[medicamento.id_medicamento] > medicamento.stock:
                raise ValidacionError(
                    f"Stock insuficiente de {medicamento.nombre} (disponible: {medicamento.stock}).")

    def exportar_receta(self, id_atencion: str, ruta: str) -> str:
        self.verificar_sesion()
        atencion = next((a for a in self.ctx.atenciones_db if a.id_atencion == id_atencion), None)
        if atencion is None or atencion.receta is None:
            raise ValidacionError("Esta atención no tiene una receta generada para exportar.")
        return atencion.receta.generar_pdf(ruta)

class ServicioInventario(ServicioBase):
    SEMILLAS = (
        ("M01", "Paracetamol 500mg", 120, "Tableta", 0.30),
        ("M02", "Amoxicilina 500mg", 8, "Cápsula", 0.80),
        ("M03", "Suero oral", 5, "Sobre", 1.20),
        ("M04", "Ibuprofeno 400mg", 60, "Tableta", 0.40),
        ("M05", "Omeprazol 20mg", 45, "Cápsula", 0.60),
        ("M06", "Loratadina 10mg", 30, "Tableta", 0.50),
        ("M07", "Metronidazol 500mg", 6, "Tableta", 0.70),
        ("M08", "Dexametasona crema", 15, "Tubo", 3.50),
        ("M09", "Vacuna antitetánica", 4, "Ampolla", 12.00),
        ("M10", "Alcohol 70%", 25, "Frasco", 4.50),
        ("M11", "Gasas estériles", 80, "Paquete", 1.00),
        ("M12", "Ácido fólico 1mg", 50, "Tableta", 0.20),
    )

    def sembrar_inicial(self) -> None:
        for codigo, nombre, stock_inicial, presentacion, precio in self.SEMILLAS:
            medicamento = Medicamento(codigo, nombre, stock=0, presentacion=presentacion, precio_unitario=precio)
            self.ctx.medicamentos_db.append(medicamento)
            if stock_inicial:
                self.ctx.movimientos_db.append(Inventario.registrar_ingreso(medicamento, stock_inicial))

    def registrar_medicamento(self, codigo: str, nombre: str, presentacion: str, precio_texto: str) -> Medicamento:
        self.verificar_permiso("registrar_cita")  # cualquier rol administrativo puede abastecer
        codigo, nombre, presentacion = codigo.strip(), nombre.strip(), presentacion.strip()
        if any(m.id_medicamento == codigo for m in self.ctx.medicamentos_db):
            raise ValidacionError(f"Ya existe un medicamento con código {codigo}.")
        try:
            precio = float(precio_texto)
        except ValueError:
            raise ValidacionError("El precio debe ser un número.") from None
        medicamento = Medicamento(codigo, nombre, stock=0, presentacion=presentacion, precio_unitario=precio)
        self.ctx.medicamentos_db.append(medicamento)
        return medicamento

    def registrar_movimiento(self, codigo: str, tipo_texto: str, cantidad_texto: str) -> Inventario:
        self.verificar_permiso("registrar_cita")
        medicamento = next((m for m in self.ctx.medicamentos_db if m.id_medicamento == codigo.strip()), None)
        if medicamento is None:
            raise ValidacionError(f"No existe el medicamento con código {codigo}.")
        try:
            cantidad = int(cantidad_texto)
        except ValueError:
            raise ValidacionError("La cantidad debe ser un número entero.") from None
        tipo = TipoMovimiento.INGRESO if tipo_texto.strip().upper() == "INGRESO" else TipoMovimiento.SALIDA
        movimiento = (Inventario.registrar_ingreso if tipo is TipoMovimiento.INGRESO
                      else Inventario.registrar_salida)(medicamento, cantidad)
        self.ctx.movimientos_db.append(movimiento)
        return movimiento

    def medicamentos_stock_bajo(self) -> list[Medicamento]:
        self.verificar_sesion()
        return FuncionalReportes.medicamentos_stock_bajo(self.ctx.medicamentos_db)


class ServicioReportes(ServicioBase):
    def _crear_reporte(self, tipo: str):
        ctx = self.ctx
        try:
            return ReporteFactory.crear_reporte(
                tipo, pacientes=ctx.pacientes_db, citas=ctx.citas_db,
                medicamentos=ctx.medicamentos_db, atenciones=ctx.atenciones_db)
        except ValueError as error:
            raise ValidacionError(f"Tipo de reporte desconocido: {tipo}") from error

    def generar_reporte(self, tipo: str):
        self.verificar_permiso("generar_reporte")
        reporte = self._crear_reporte(tipo)
        return reporte.titulo(), reporte.generar()

    def exportar_reporte(self, tipo: str, ruta: str) -> str:
        """Genera el reporte pedido y lo escribe en disco como PDF ."""
        self.verificar_permiso("generar_reporte")
        return self._crear_reporte(tipo).exportar(ruta)
