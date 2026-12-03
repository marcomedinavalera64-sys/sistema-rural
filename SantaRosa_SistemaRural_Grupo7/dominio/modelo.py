"""Modelo de dominio — SistemaRural-PE (Centro de Salud Rural "Santa Rosa", Chugur, Cajamarca)."""
from __future__ import annotations

import hashlib
from abc import ABC, abstractmethod
from datetime import date, datetime
from enum import Enum

from dominio import puertos


class ValidacionError(Exception):
    """Excepción propia del dominio."""
    pass


# --- ENUMERACIONES ---
class RolUsuario(Enum):
    PACIENTE = "Paciente"
    MEDICO = "Médico"
    RECEPCIONISTA = "Recepcionista"


class EstadoCita(Enum):
    PENDIENTE = "PENDIENTE"
    CONFIRMADA = "CONFIRMADA"
    ATENDIDA = "ATENDIDA"
    CANCELADA = "CANCELADA"


class TipoMovimiento(Enum):
    INGRESO = "INGRESO"
    SALIDA = "SALIDA"


def exigir_texto(valor: str, mensaje: str) -> None:
    """Validación común de texto obligatorio (evita repetir el mismo if en cada clase)."""
    if not valor.strip():
        raise ValidacionError(mensaje)


# --- HERENCIA Y POLIMORFISMO ---
class Usuario(ABC):
    """Clase base abstracta."""

    def __init__(self, id_usuario: str, username: str, clave: str):
        exigir_texto(username, "El nombre de usuario no puede estar vacío.")
        self.id_usuario = id_usuario
        self.username = username
        self.__password_hash = hashlib.sha256(clave.encode()).hexdigest()
        self.activo = True

    def iniciar_sesion(self, clave_ingresada: str) -> bool:
        if not self.activo:
            return False
        return self.__password_hash == hashlib.sha256(clave_ingresada.encode()).hexdigest()

    def cerrar_sesion(self) -> None:
        """Punto de extensión para registrar el cierre de sesión (auditoría)."""
        return None

    @abstractmethod
    def rol(self) -> RolUsuario:
        """Cada subclase define su propio rol (polimorfismo)."""
        raise NotImplementedError

    @abstractmethod
    def permisos(self) -> list[str]:
        """Devuelve los permisos del rol."""
        raise NotImplementedError

    def __str__(self) -> str:
        return f"{self.rol().value}: {self.username} ({self.id_usuario})"


class Paciente(Usuario):
    """Paciente del establecimiento."""

    def __init__(self, id_usuario: str, dni: str, nombres: str, apellidos: str,
                 fecha_nacimiento: date, direccion: str, telefono: str, clave: str):
        self.dni = dni  # valida antes de usarlo como username
        super().__init__(id_usuario, username=self.__dni, clave=clave)
        self.nombres = nombres
        self.apellidos = apellidos
        self.fecha_nacimiento = fecha_nacimiento
        self.direccion = direccion
        self.telefono = telefono

    def rol(self) -> RolUsuario:
        return RolUsuario.PACIENTE

    def permisos(self) -> list[str]:
        return ["ver_mis_citas", "ver_mi_historial"]

    def obtener_edad(self) -> int:
        hoy = date.today()
        cumplio = (hoy.month, hoy.day) >= (self.fecha_nacimiento.month, self.fecha_nacimiento.day)
        return hoy.year - self.fecha_nacimiento.year - (0 if cumplio else 1)

    @property
    def nombre_completo(self) -> str:
        return f"{self.nombres} {self.apellidos}"

    # Alias de conveniencia usado por los reportes y la interfaz
    nombre = nombre_completo

    @property
    def dni(self) -> str:
        return self.__dni

    @dni.setter
    def dni(self, valor: str):
        if not valor.isdigit() or len(valor) != 8:
            raise ValidacionError("El DNI debe tener exactamente 8 dígitos numéricos.")
        self.__dni = valor

    @property
    def dni_protegido(self) -> str:
        return f"*****{self.__dni[-3:]}"


class Medico(Usuario):
    """Subclase de Usuario propia del personal clínico."""

    def __init__(self, id_usuario: str, username: str, clave: str,
                 nombres: str, apellidos: str, especialidad: str, cmp: str, telefono: str):
        super().__init__(id_usuario, username, clave)
        self.nombres = nombres
        self.apellidos = apellidos
        self.especialidad = especialidad
        self.cmp = cmp
        self.telefono = telefono
        self.__agenda: list[CitaMedica] = []

    def rol(self) -> RolUsuario:
        return RolUsuario.MEDICO

    def permisos(self) -> list[str]:
        return ["registrar_atencion", "ver_historial_clinico", "generar_reporte"]

    @property
    def nombre_completo(self) -> str:
        return f"{self.nombres} {self.apellidos}"

    nombre = nombre_completo

    def _agregar_a_agenda(self, cita: CitaMedica) -> None:
        """Mantiene la agenda del médico sincronizada."""
        self.__agenda.append(cita)

    def obtener_agenda(self) -> list[CitaMedica]:
        return list(self.__agenda)  # copia defensiva

    def registrar_atencion(self, cita: CitaMedica, diagnostico: str, tratamiento: str) -> AtencionMedica:
        """Registra la atención clínica de una cita propia."""
        if cita.medico is not self:
            raise ValidacionError("Solo el médico asignado a la cita puede registrar la atención.")
        return cita.generar_atencion(diagnostico, tratamiento)


class Recepcionista(Usuario):
    """Subclase de Usuario."""

    def __init__(self, id_usuario: str, username: str, clave: str, nombre: str, turno: str = "mañana"):
        super().__init__(id_usuario, username, clave)
        self.nombre = nombre
        self.turno = turno

    def rol(self) -> RolUsuario:
        return RolUsuario.RECEPCIONISTA

    def permisos(self) -> list[str]:
        return ["registrar_paciente", "registrar_cita", "generar_reporte"]


# COMPOSICIÓN 
class Receta:
    """Receta médica emitida al cerrar una atención."""

    _contador = 0

    def __init__(self, indicaciones: str = ""):
        Receta._contador += 1
        self.id_receta = f"R{Receta._contador:04d}"
        self.fecha = datetime.now().strftime("%Y-%m-%d")
        self.indicaciones = indicaciones
        self.__items: list[tuple[Medicamento, int]] = []

    def agregar_medicamento(self, medicamento: Medicamento, cantidad: int) -> None:
        if cantidad <= 0:
            raise ValidacionError("La cantidad recetada debe ser mayor a cero.")
        self.__items.append((medicamento, cantidad))

    @property
    def items(self) -> list[tuple[Medicamento, int]]:
        return list(self.__items)

    def generar_pdf(self, ruta: str) -> str:
        """Exporta la receta a un archivo PDF real (ver exportador.py)."""
        filas: list[dict] = [{"Indicaciones": self.indicaciones or "(sin indicaciones adicionales)"}]
        for medicamento, cantidad in self.__items:
            filas.append({
                "Medicamento": medicamento.nombre,
                "Presentación": medicamento.presentacion,
                "Cantidad": cantidad,
            })
        return puertos.exportar(f"Receta médica N.° {self.id_receta}", filas, ruta)

    def __str__(self) -> str:
        return f"Receta {self.id_receta} ({len(self.__items)} medicamento(s))"


class AtencionMedica:
    """Atención clínica registrada por un Médico sobre una CitaMedica."""

    _contador = 0

    def __init__(self, medico: Medico):
        AtencionMedica._contador += 1
        self.id_atencion = f"A{AtencionMedica._contador:04d}"
        self.fecha = datetime.now().strftime("%Y-%m-%d")
        self.medico = medico  # Agregación: el médico existe independientemente de la atención
        self.diagnostico = ""
        self.tratamiento = ""
        self.__receta: Receta | None = None

    def registrar_diagnostico(self, texto: str) -> None:
        exigir_texto(texto, "El diagnóstico no puede estar vacío.")
        self.diagnostico = texto

    def registrar_tratamiento(self, texto: str) -> None:
        self.tratamiento = texto

    def generar_receta(self, indicaciones: str = "") -> Receta:
        self.__receta = Receta(indicaciones)
        return self.__receta

    @property
    def receta(self) -> Receta | None:
        return self.__receta

    def resumen_protegido(self) -> str:
        """Resumen que NO expone el diagnóstico completo en listados."""
        return f"Atención {self.id_atencion} — {self.fecha} — Dr(a). {self.medico.nombre}"


class CitaMedica:
    """Cita médica."""

    def __init__(self, id_cita: str, paciente: Paciente, fecha_hora: str,
                 motivo: str, medico: Medico | None = None):
        exigir_texto(motivo, "El motivo de la cita no puede estar vacío.")
        self.id_cita = id_cita
        self.paciente = paciente       # Agregación (1 del lado del paciente)
        self.medico = medico           # Agregación (0..1 del lado del médico)
        self.fecha_hora = fecha_hora
        self.motivo = motivo
        self.__estado = EstadoCita.PENDIENTE
        self.__atencion: AtencionMedica | None = None
        if medico is not None:
            medico._agregar_a_agenda(self)

    @property
    def estado(self) -> EstadoCita:
        return self.__estado

    @property
    def atencion(self) -> AtencionMedica | None:
        return self.__atencion

    def confirmar(self) -> None:
        if self.__estado is not EstadoCita.PENDIENTE:
            raise ValidacionError("Solo una cita PENDIENTE puede confirmarse.")
        self.__estado = EstadoCita.CONFIRMADA

    def cancelar(self) -> None:
        if self.__estado is EstadoCita.ATENDIDA:
            raise ValidacionError("Una cita ya ATENDIDA no puede cancelarse.")
        self.__estado = EstadoCita.CANCELADA

    def reprogramar(self, nueva_fecha_hora: str) -> None:
        if self.__estado is EstadoCita.ATENDIDA:
            raise ValidacionError("Una cita ya ATENDIDA no puede reprogramarse.")
        self.fecha_hora = nueva_fecha_hora
        self.__estado = EstadoCita.PENDIENTE

    def generar_atencion(self, diagnostico: str, tratamiento: str) -> AtencionMedica:
        """Crea la AtencionMedica propiedad de esta cita (composición) y marca la cita como ATENDIDA."""
        if self.__atencion is not None:
            raise ValidacionError("Esta cita ya tiene una atención registrada.")
        atencion = AtencionMedica(self.medico)
        atencion.registrar_diagnostico(diagnostico)
        atencion.registrar_tratamiento(tratamiento)
        self.__atencion = atencion
        self.__estado = EstadoCita.ATENDIDA
        return atencion


#  AGREGACIÓN 
class Medicamento:
    """Medicamento disponible en el botiquín rural."""

    UMBRAL_STOCK_BAJO = 10

    def __init__(self, id_medicamento: str, nombre: str, stock: int, presentacion: str,
                 precio_unitario: float = 0.0):
        self.id_medicamento = id_medicamento
        self.nombre = nombre
        self.stock = stock
        self.presentacion = presentacion
        self.precio_unitario = precio_unitario

    @property
    def stock(self) -> int:
        return self.__stock

    @stock.setter
    def stock(self, valor: int):
        if not isinstance(valor, int) or valor < 0:
            raise ValidacionError("El stock de un medicamento no puede ser negativo.")
        self.__stock = valor

    def actualizar_stock(self, delta: int) -> None:
        """Aplica un movimiento (positivo = ingreso, negativo = salida) validando que el stock nunca sea negativo."""
        nuevo_valor = self.__stock + delta
        if nuevo_valor < 0:
            raise ValidacionError(f"Stock insuficiente de {self.nombre} (disponible: {self.__stock}).")
        self.__stock = nuevo_valor

    def descontar(self, cantidad: int) -> None:
        if cantidad <= 0:
            raise ValidacionError("La cantidad a descontar debe ser mayor a cero.")
        self.actualizar_stock(-cantidad)

    def registrar_movimiento(self, tipo: TipoMovimiento, cantidad: int) -> Inventario:
        """Punto de entrada simétrico al de Inventario."""
        if tipo is TipoMovimiento.INGRESO:
            return Inventario.registrar_ingreso(self, cantidad)
        return Inventario.registrar_salida(self, cantidad)

    def stock_bajo(self) -> bool:
        return self.__stock < self.UMBRAL_STOCK_BAJO


class Inventario:
    """Cada instancia representa UN movimiento de stock, tal como en el diagrama."""

    _contador = 0

    def __init__(self, medicamento: Medicamento, tipo: TipoMovimiento, cantidad: int):
        if cantidad <= 0:
            raise ValidacionError("La cantidad de un movimiento debe ser mayor a cero.")
        Inventario._contador += 1
        self.id_movimiento = f"M{Inventario._contador:04d}"
        self.fecha = datetime.now().strftime("%Y-%m-%d %H:%M")
        self.medicamento = medicamento
        self.tipo = tipo
        self.cantidad = cantidad

    @classmethod
    def registrar_ingreso(cls, medicamento: Medicamento, cantidad: int) -> Inventario:
        medicamento.actualizar_stock(cantidad)
        return cls(medicamento, TipoMovimiento.INGRESO, cantidad)

    @classmethod
    def registrar_salida(cls, medicamento: Medicamento, cantidad: int) -> Inventario:
        medicamento.actualizar_stock(-cantidad)
        return cls(medicamento, TipoMovimiento.SALIDA, cantidad)

    def obtener_stock(self) -> int:
        """Stock vigente del medicamento afectado por este movimiento."""
        return self.medicamento.stock
