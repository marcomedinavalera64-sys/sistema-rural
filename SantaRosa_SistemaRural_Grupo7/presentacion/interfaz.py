"""Interfaz gráfica (Tkinter) — Paradigma Orientado a Eventos."""
import tkinter as tk
from datetime import date
from tkinter import filedialog, messagebox, ttk

from dominio.modelo import RolUsuario, ValidacionError

FONDO = "#F3F6FA"
TINTA = "#173247"
SUAVE = "#647789"
AZUL = "#102E43"
VERDE = "#087E86"
BORDE = "#DDE5EB"
ALERTA = "#A35D10"


class Aplicacion:
    def __init__(self, raiz, sistema):
        self.raiz, self.sistema = raiz, sistema
        self.raiz.title("Santa Rosa · SistemaRural-PE | Grupo 7")
        self.raiz.geometry("1220x800")
        self.raiz.minsize(1080, 740)
        self.raiz.configure(bg=FONDO)
        self.estilos()
        self.raiz.protocol("WM_DELETE_WINDOW", self.salir)
        self.mostrar_login()

    # LOGIN 
    def mostrar_login(self):
        self.login = tk.Frame(self.raiz, bg=FONDO)
        self.login.pack(fill="both", expand=True)
        presentacion = tk.Frame(self.login, bg=AZUL, width=425, padx=46)
        presentacion.pack(side="left", fill="y")
        presentacion.pack_propagate(False)
        self.etiqueta(presentacion, "+", 50, "#84DFCE", True).pack(anchor="w", pady=(90, 18))
        self.etiqueta(presentacion, "SANTA\nROSA", 37, "white", True, justify="left").pack(anchor="w")
        self.etiqueta(presentacion, "Centro de Salud Rural\nChugur · Cajamarca", 13, "#BBD1DD", justify="left").pack(anchor="w", pady=18)
        self.etiqueta(presentacion, "SistemaRural-PE\nGestión de pacientes, citas,\natenciones e inventario", 11,
                      "white", justify="left").pack(anchor="w", pady=14)
        self.etiqueta(presentacion, "LENGUAJE DE PROGRAMACIÓN\nGRUPO 7 · DEMOSTRACIÓN ACADÉMICA", 9,
                      "#BBD1DD", justify="left").pack(side="bottom", anchor="w", pady=30)
        lado = tk.Frame(self.login, bg=FONDO)
        lado.pack(side="left", fill="both", expand=True)
        tarjeta = tk.Frame(lado, bg="white", padx=36, pady=30,
                           highlightbackground=BORDE, highlightthickness=1)
        tarjeta.place(relx=.5, rely=.5, anchor="center", relwidth=.86)
        self.tarjeta_login = tarjeta
        if self.sistema.acceso_centro:  # ya inició sesión: solo falta elegir el rol
            self.mostrar_roles()
            return
        self.etiqueta(tarjeta, "Bienvenido", 27, TINTA, True).pack(anchor="w")
        self.etiqueta(tarjeta, "Inicia sesión con la cuenta del centro de salud.", 11, SUAVE).pack(anchor="w", pady=(8, 18))
        self.etiqueta(tarjeta, "Usuario", 9, SUAVE, True).pack(anchor="w", pady=(0, 6))
        self.usuario_login = tk.StringVar()
        ttk.Entry(tarjeta, textvariable=self.usuario_login).pack(fill="x", pady=(0, 12))
        self.etiqueta(tarjeta, "Contraseña", 9, SUAVE, True).pack(anchor="w", pady=(0, 6))
        self.clave = tk.StringVar()
        self.entrada_clave = ttk.Entry(tarjeta, textvariable=self.clave, show="•")
        self.entrada_clave.pack(fill="x")
        mostrar = tk.BooleanVar()
        tk.Checkbutton(tarjeta, text="Mostrar contraseña", variable=mostrar,
                       command=lambda: self.entrada_clave.configure(show="" if mostrar.get() else "•"),
                       bg="white", fg=SUAVE, activebackground="white", relief="flat").pack(anchor="w", pady=8)
        self.btn_ingresar = self.boton(tarjeta, "Ingresar al sistema", self.ingresar)
        self.btn_ingresar.pack(fill="x", pady=(6, 15))
        self.aviso_login = tk.StringVar(value="Tienes 3 intentos para ingresar.")
        tk.Label(tarjeta, textvariable=self.aviso_login, bg="white", fg=SUAVE,
                 font=("Segoe UI", 9), wraplength=380, justify="left").pack(anchor="w")

        # Un solo inicio de sesión; después se elige el rol.
        self.etiqueta(tarjeta, "Usuario: santarosa / Contraseña: Chugur2026", 10, VERDE, True).pack(anchor="w", pady=(16, 5))
        self.etiqueta(tarjeta, "Usa datos ficticios. Los registros duran esta sesión.", 9, SUAVE,
                      wraplength=380, justify="left").pack(anchor="w")
        self.entrada_clave.bind("<Return>", lambda evento: self.ingresar())
        self.usuario_login.set("")

    def mostrar_roles(self):
        """Segunda pantalla."""
        for hijo in self.tarjeta_login.winfo_children():
            hijo.destroy()
        self.etiqueta(self.tarjeta_login, "¿Ingresar como?", 27, TINTA, True).pack(anchor="w")
        self.etiqueta(self.tarjeta_login, "Elige cómo quieres usar el sistema.", 11,
                      SUAVE).pack(anchor="w", pady=(8, 18))
        for rol, texto in ((RolUsuario.RECEPCIONISTA, "Recepcionista"), (RolUsuario.MEDICO, "Médico(a)")):
            self.boton(self.tarjeta_login, texto, lambda r=rol: self.entrar_como(r)).pack(fill="x", pady=6, ipady=8)

    def entrar_como(self, rol):
        try:
            self.sistema.elegir_rol(rol)
        except ValidacionError as error:
            messagebox.showwarning("No se pudo ingresar", str(error), parent=self.raiz)
            return
        self.login.destroy()
        self.construir_marco()
        self.navegar("Resumen")

    def cambiar_rol(self):
        """Vuelve a la pregunta de rol sin pedir contraseña otra vez y sin borrar los datos."""
        self.sistema.cerrar_sesion()
        self.marco.destroy()
        self.mostrar_login()

    def ingresar(self):
        try:
            correcto = self.sistema.acceder_centro(self.usuario_login.get(), self.clave.get())
        except ValidacionError as error:
            self.aviso_login.set(str(error))
            return
        if correcto:
            self.mostrar_roles()
        else:
            restantes = 3 - self.sistema.intentos
            self.clave.set("")
            self.aviso_login.set(f"Contraseña incorrecta. Intentos restantes: {restantes}.")
            if restantes == 0:
                self.btn_ingresar.configure(state="disabled")
                self.entrada_clave.configure(state="disabled")
                messagebox.showerror("Acceso denegado", "Se agotaron los tres intentos. El sistema se cerrará.", parent=self.raiz)
                self.raiz.destroy()

    # MARCO PRINCIPAL 
    def construir_marco(self):
        self.marco = tk.Frame(self.raiz, bg=FONDO)  # contenedor único: se destruye al cambiar de rol
        self.marco.pack(fill="both", expand=True)
        lateral = tk.Frame(self.marco, bg=AZUL, width=210)
        lateral.pack(side="left", fill="y")
        lateral.pack_propagate(False)
        self.etiqueta(lateral, "+  SANTA ROSA", 17, "white", True).pack(anchor="w", padx=20, pady=(28, 6))
        self.etiqueta(lateral, "Chugur · Cajamarca", 10, "#BBD1DD").pack(anchor="w", padx=20)
        rol_actual = self.sistema.usuario_actual.rol()
        self.etiqueta(lateral, f"{rol_actual.value.upper()} · {self.sistema.usuario_actual.nombre}",
                      8, "#A4BECD", True, wraplength=170, justify="left").pack(anchor="w", padx=20, pady=(30, 12))
        # El rol (Recepcionista o Médico) decide las opciones del menú.
        opciones = ["Resumen", "Pacientes", "Citas", "Pendientes"]
        if rol_actual is RolUsuario.MEDICO:
            opciones.append("Atenciones")
        opciones += ["Inventario", "Reportes"]
        self.menu = {}
        for numero, nombre in enumerate(opciones, 1):
            boton = tk.Button(lateral, text=f"{numero:02}    {nombre}", anchor="w",
                              command=lambda n=nombre: self.navegar(n), bg=AZUL, fg="#CDDFE8",
                              activebackground="#245165", activeforeground="white", relief="flat", bd=0,
                              cursor="hand2", font=("Segoe UI", 11), padx=16, pady=13)
            boton.pack(fill="x", padx=10, pady=3)
            self.menu[nombre] = boton
        self.boton(lateral, "Salir del sistema", self.salir, True).pack(side="bottom", fill="x", padx=20, pady=(8, 25))
        self.boton(lateral, "Cambiar de rol", self.cambiar_rol).pack(side="bottom", fill="x", padx=20, pady=(15, 0))
        self.etiqueta(lateral, "Grupo 7\nDemostración académica\nDatos en memoria", 9, "#BBD1DD",
                      justify="left").pack(side="bottom", anchor="w", padx=20)
        derecha = tk.Frame(self.marco, bg=FONDO)
        derecha.pack(side="left", fill="both", expand=True)
        cabecera = tk.Frame(derecha, bg="white", padx=26, pady=14)
        cabecera.pack(fill="x")
        self.etiqueta(cabecera, self.sistema.usuario_actual.nombre, 10, SUAVE).pack(side="left")
        self.etiqueta(cabecera, "SESIÓN ACTIVA  /  " + date.today().strftime("%d.%m.%Y"), 9, VERDE, True).pack(side="right")
        self.estado = tk.StringVar(value="Acceso concedido.")
        tk.Label(derecha, textvariable=self.estado, bg="#E8F0F4", fg=TINTA, anchor="w",
                 font=("Segoe UI", 9), padx=24, pady=10).pack(side="bottom", fill="x")
        self.contenido = tk.Frame(derecha, bg=FONDO, padx=25, pady=20)
        self.contenido.pack(fill="both", expand=True)

    def navegar(self, nombre):
        if not self.sistema.autenticado:
            return
        for hijo in self.contenido.winfo_children():
            hijo.destroy()
        for clave, boton in self.menu.items():
            boton.configure(bg="#245165" if clave == nombre else AZUL)
        vistas = {"Resumen": self.resumen, "Pacientes": self.pacientes, "Citas": self.citas,
                  "Pendientes": self.pendientes, "Atenciones": self.atenciones,
                  "Inventario": self.inventario_vista, "Reportes": self.reportes}
        # Si una pantalla falla, las demás siguen funcionando.
        try:
            vistas[nombre]()
        except Exception as error:  # noqa: BLE001 - se informa, no se cierra la aplicación
            self.estado.set(f"La sección {nombre} tuvo un problema: {error}")
            messagebox.showerror("Sección con problema",
                                 f"No se pudo abrir «{nombre}».\nLas demás secciones siguen disponibles.\n\n{error}",
                                 parent=self.raiz)

    #  utilidades de layout 
    def titulo(self, titulo, subtitulo):
        self.etiqueta(self.contenido, titulo, 24, TINTA, True).pack(anchor="w")
        self.etiqueta(self.contenido, subtitulo, 10, SUAVE).pack(anchor="w", pady=(5, 16))

    def ejecutar(self, accion, mensaje):
        try:
            resultado = accion()
        except (ValidacionError, ValueError) as error:
            self.estado.set(str(error))
            messagebox.showwarning("Revisa los datos", str(error), parent=self.raiz)
            return False
        except Exception as error:  # noqa: BLE001 - error inesperado: se aísla en esta acción
            self.estado.set(f"Error inesperado en esta acción: {error}")
            messagebox.showerror("Error inesperado",
                                 f"La acción falló, pero el resto del sistema sigue funcionando.\n\n{error}",
                                 parent=self.raiz)
            return False
        self.estado.set(mensaje(resultado) if callable(mensaje) else mensaje)
        return True

    def tarjetas(self, datos):
        fila = tk.Frame(self.contenido, bg=FONDO)
        fila.pack(fill="x", pady=(0, 16))
        for i, (titulo, valor) in enumerate(datos):
            fila.columnconfigure(i, weight=1)
            tarjeta = self.panel(fila)
            tarjeta.grid(row=0, column=i, sticky="ew", padx=(0, 10 if i < len(datos) - 1 else 0))
            self.etiqueta(tarjeta, titulo, 8, SUAVE, True).pack(anchor="w")
            self.etiqueta(tarjeta, str(valor), 26, VERDE, True).pack(anchor="w", pady=(8, 0))

    def tabla_citas(self, padre, datos):
        arbol = self.tabla(padre, [("id", "Cita", 60), ("pac", "Paciente", 170), ("med", "Médico", 150),
                                   ("motivo", "Motivo", 150), ("fecha", "Fecha y hora", 150),
                                   ("estado", "Estado", 110)], 6)
        self.llenar(arbol, [(c.id_cita, c.paciente.nombre, c.medico.nombre if c.medico else "Sin asignar",
                            c.motivo, c.fecha_hora, c.estado.value) for c in datos])
        return arbol

    #  VISTA: Resumen 
    def resumen(self):
        self.titulo("Gestión de pacientes y citas", "El módulo operativo de tu informe, con interfaz gráfica e inventario.")
        self.tarjetas((("PACIENTES", len(self.sistema.pacientes_db)), ("CITAS", len(self.sistema.citas_db)),
                      ("PROGRAMADAS", len(self.sistema.pendientes())), ("EDAD PROMEDIO", f"{self.sistema.promedio():.1f}")))
        bajos = self.sistema.medicamentos_stock_bajo()
        if bajos:
            alerta = self.panel()
            alerta.pack(fill="x", pady=(0, 15))
            self.etiqueta(alerta, f"⚠ Stock crítico: {', '.join(m.nombre for m in bajos)}", 10, ALERTA, True).pack(anchor="w")
        panel = self.panel()
        panel.pack(fill="both", expand=True)
        self.etiqueta(panel, "Últimas citas registradas", 14, TINTA, True).pack(anchor="w")
        self.tabla_citas(panel, self.sistema.citas_db[-10:])

    #  VISTA: Pacientes 
    def pacientes(self):
        self.titulo("Registro de pacientes", "Datos ficticios para la exposición · DNI de 8 dígitos · fecha de nacimiento AAAA-MM-DD.")
        panel = self.panel()
        panel.pack(fill="x")
        campos = tk.Frame(panel, bg="white")
        campos.pack(fill="x")
        self.p_dni, entrada_dni = self.campo(campos, "DNI ficticio", 0, ancho=12)
        entrada_dni.configure(show="•")
        self.p_nombres, _ = self.campo(campos, "Nombres", 1, ancho=16)
        self.p_apellidos, _ = self.campo(campos, "Apellidos", 2, ancho=16)
        self.p_nacimiento, _ = self.campo(campos, "Nacimiento AAAA-MM-DD", 3, ancho=14)
        campos2 = tk.Frame(panel, bg="white")
        campos2.pack(fill="x", pady=(10, 0))
        self.p_direccion, _ = self.campo(campos2, "Dirección", 0, ancho=28)
        self.p_telefono, _ = self.campo(campos2, "Teléfono", 1, ancho=14)
        barra = tk.Frame(panel, bg="white")
        barra.pack(fill="x", pady=(14, 0))
        listado = self.panel()
        listado.pack(fill="both", expand=True, pady=(16, 0))
        self.etiqueta(listado, "Pacientes registrados", 14, TINTA, True).pack(anchor="w")
        self.etiqueta(listado, "El listado muestra únicamente los últimos tres dígitos del DNI. "
                               "El DNI es también la contraseña inicial de acceso del paciente.", 9, SUAVE,
                      wraplength=640, justify="left").pack(anchor="w", pady=4)
        self.tabla_p = self.tabla(listado, [("id", "Código", 70), ("nombre", "Nombre", 260),
                                            ("dni", "DNI protegido", 130), ("edad", "Edad", 80)], 6)

        def actualizar():
            self.llenar(self.tabla_p, [(p["ID"], p["Nombre"], p["DNI_Protegido"], p["Edad"])
                                       for p in self.sistema.resumen_pacientes()])

        def limpiar():
            for var in (self.p_dni, self.p_nombres, self.p_apellidos,
                        self.p_nacimiento, self.p_direccion, self.p_telefono):
                var.set("")

        def registrar():
            if self.ejecutar(lambda: self.sistema.registrar_paciente(
                    self.p_dni.get(), self.p_nombres.get(), self.p_apellidos.get(),
                    self.p_nacimiento.get(), self.p_direccion.get(), self.p_telefono.get()),
                             lambda p: f"Paciente {p.id_usuario} registrado correctamente."):
                limpiar(); actualizar()

        self.boton(barra, "Registrar paciente", registrar).pack(side="left")
        self.boton(barra, "Limpiar", limpiar, True).pack(side="left", padx=10)
        actualizar()

    #  VISTA: Citas 
    def citas(self):
        self.titulo("Citas médicas", "Programa una cita, asígnale un médico y confírmala, cancélala o reprográmala.")
        panel = self.panel()
        panel.pack(fill="x")
        campos = tk.Frame(panel, bg="white")
        campos.pack(fill="x")
        opciones_pac = [f"{p.id_usuario} · {p.nombre}" for p in self.sistema.pacientes_db]
        self.c_paciente, _ = self.campo(campos, "Paciente registrado", 0, opciones=opciones_pac, ancho=22)
        # Médico por nombre o código; si no coincide, la cita queda "Sin asignar".
        self.c_medico, _ = self.campo(campos, "Médico asignado (nombre)", 1, ancho=22)
        self.c_motivo, _ = self.campo(campos, "Motivo", 2, ancho=18)
        self.c_fecha, _ = self.campo(campos, "Fecha AAAA-MM-DD", 3, date.today().isoformat(), ancho=13)
        self.c_hora, _ = self.campo(campos, "Hora HH:MM", 4, "09:00", ancho=7)
        lista = self.panel()
        lista.pack(fill="both", expand=True, pady=(16, 0))
        self.etiqueta(lista, "Citas registradas", 14, TINTA, True).pack(anchor="w")
        self.tabla_c = self.tabla_citas(lista, self.sistema.citas_db)

        def registrar():
            id_medico = self.c_medico.get().strip() or None
            fecha_hora = self.c_fecha.get().strip() + " " + self.c_hora.get().strip()
            if self.ejecutar(lambda: self.sistema.registrar_cita(
                    self.c_paciente.get().split(" · ")[0], fecha_hora, self.c_motivo.get(), id_medico),
                             lambda c: f"Cita {c.id_cita} registrada en estado PENDIENTE."):
                actualizar()

        self.boton(panel, "Registrar cita", registrar).pack(anchor="w", pady=(14, 0))
        barra = tk.Frame(lista, bg="white")
        barra.pack(side="bottom", fill="x", pady=(13, 0), before=self.tabla_c.master)
        self.etiqueta(barra, "Selecciona una cita y usa:", 9, SUAVE).pack(side="left", padx=(0, 10))

        def accion_sobre_seleccion(metodo, mensaje_exito, confirmar_antes=None):
            codigo = self.seleccionado(self.tabla_c)
            if not codigo:
                messagebox.showwarning("Selecciona una cita", "Elige una cita de la tabla.", parent=self.raiz)
                return
            if confirmar_antes and not messagebox.askyesno(confirmar_antes[0], confirmar_antes[1], parent=self.raiz):
                return
            if self.ejecutar(lambda: metodo(codigo), mensaje_exito):
                actualizar()

        self.boton(barra, "Confirmar",
                   lambda: accion_sobre_seleccion(self.sistema.confirmar_cita,
                                                   lambda c: f"Cita {c.id_cita} confirmada.")).pack(side="left")
        self.boton(barra, "Cancelar",
                   lambda: accion_sobre_seleccion(self.sistema.cancelar_cita,
                                                   lambda c: f"Cita {c.id_cita} cancelada.",
                                                   confirmar_antes=("Cancelar cita", "¿Confirmas cancelar esta cita?")),
                   True).pack(side="left", padx=8)
        self.boton(barra, "Reprogramar (con fecha/hora de arriba)",
                   lambda: accion_sobre_seleccion(
                       lambda codigo: self.sistema.reprogramar_cita(
                           codigo, self.c_fecha.get().strip() + " " + self.c_hora.get().strip()),
                       lambda c: f"Cita {c.id_cita} reprogramada a {c.fecha_hora}."),
                   True).pack(side="left", padx=8)

        def actualizar():
            self.llenar(self.tabla_c, [(c.id_cita, c.paciente.nombre, c.medico.nombre if c.medico else "Sin asignar",
                                        c.motivo, c.fecha_hora, c.estado.value) for c in self.sistema.citas_db])

    # VISTA: Pendientes 
    def pendientes(self):
        self.titulo("Citas pendientes", "Consulta las citas que conservan el estado PENDIENTE.")
        datos = self.sistema.pendientes()
        self.tarjetas((("CITAS PENDIENTES", len(datos)), ("TOTAL DE CITAS", len(self.sistema.citas_db))))
        panel = self.panel()
        panel.pack(fill="both", expand=True)
        self.etiqueta(panel, "Próximas atenciones registradas", 14, TINTA, True).pack(anchor="w")
        self.tabla_citas(panel, datos)

    # --- VISTA: Atenciones (solo Médico) ---
    def atenciones(self):
        self.titulo("Registrar atención médica", "Diagnóstico, tratamiento y receta — descuenta stock del inventario automáticamente.")
        pendientes = self.sistema.pendientes()
        panel = self.panel()
        panel.pack(fill="x")
        campos = tk.Frame(panel, bg="white")
        campos.pack(fill="x")
        opciones_citas = [f"{c.id_cita} · {c.paciente.nombre}" for c in pendientes]
        self.a_cita, _ = self.campo(campos, "Cita pendiente", 0, opciones=opciones_citas, ancho=22)
        self.a_diagnostico, _ = self.campo(campos, "Diagnóstico", 1, ancho=22)
        self.a_tratamiento, _ = self.campo(campos, "Tratamiento", 2, ancho=22)
        campos2 = tk.Frame(panel, bg="white")
        campos2.pack(fill="x", pady=(10, 0))
        self.a_indicaciones, _ = self.campo(campos2, "Indicaciones de la receta", 0, ancho=26)
        # El medicamento se busca por nombre o código para descontar el stock.
        self.a_medicamento, _ = self.campo(campos2, "Medicamento a recetar (nombre)", 1, ancho=22)
        self.a_cantidad, _ = self.campo(campos2, "Cantidad", 2, "1", ancho=8)
        self._ultima_atencion_id = None

        def registrar():
            id_c = self.a_cita.get().split(" · ")[0] if self.a_cita.get() else ""
            texto_medicamento = self.a_medicamento.get().strip()
            receta = [(texto_medicamento, int(self.a_cantidad.get() or 0))] if texto_medicamento else []

            def ejecutar_registro():
                atencion = self.sistema.registrar_atencion(
                    id_c, self.a_diagnostico.get(), self.a_tratamiento.get(), self.a_indicaciones.get(), receta)
                self._ultima_atencion_id = atencion.id_atencion
                return atencion

            if self.ejecutar(ejecutar_registro,
                             lambda a: f"Atención {a.id_atencion} registrada. Cita marcada como ATENDIDA."):
                self.navegar("Atenciones")

        self.boton(panel, "Registrar atención", registrar).pack(anchor="w", pady=(14, 0))
        historial = self.panel()
        historial.pack(fill="both", expand=True, pady=(16, 0))
        encabezado_hist = tk.Frame(historial, bg="white")
        encabezado_hist.pack(fill="x")
        self.etiqueta(encabezado_hist, "Atenciones registradas (resumen protegido)", 14, TINTA, True).pack(side="left")
        self.boton(encabezado_hist, "Exportar última receta a PDF", self.exportar_receta_pdf, True).pack(side="right")
        tabla_a = self.tabla(historial, [("id", "Atención", 90), ("resumen", "Resumen", 520)], 6)
        self.llenar(tabla_a, [(a.id_atencion, a.resumen_protegido()) for a in self.sistema.atenciones_db])

    def exportar_receta_pdf(self):
        if not getattr(self, "_ultima_atencion_id", None):
            messagebox.showwarning("Exportar receta", "Primero registra una atención con receta.", parent=self.raiz)
            return
        ruta = filedialog.asksaveasfilename(
            defaultextension=".pdf", filetypes=[("Archivo PDF", "*.pdf")],
            initialfile=f"receta_{self._ultima_atencion_id}.pdf",
        )
        if not ruta:
            return
        try:
            ruta_final = self.sistema.exportar_receta(self._ultima_atencion_id, ruta)
        except ValidacionError as error:
            messagebox.showerror("Exportar receta", str(error), parent=self.raiz)
            return
        messagebox.showinfo("Exportar receta", f"Receta exportada correctamente a:\n{ruta_final}", parent=self.raiz)

    # VISTA: Inventario 
    def inventario_vista(self):
        self.titulo("Inventario de medicamentos", "Agregación Inventario (movimiento)–Medicamento · alerta de stock crítico (< 10 unidades).")
        panel = self.panel()
        panel.pack(fill="x")
        self.etiqueta(panel, "1. Registrar un medicamento nuevo (stock inicial en 0)", 11, TINTA, True).pack(anchor="w")
        campos = tk.Frame(panel, bg="white")
        campos.pack(fill="x", pady=(8, 0))
        self.i_codigo, _ = self.campo(campos, "Código", 0, ancho=10)
        self.i_nombre, _ = self.campo(campos, "Nombre", 1, ancho=22)
        self.i_presentacion, _ = self.campo(campos, "Presentación", 2, ancho=14)
        self.i_precio, _ = self.campo(campos, "Precio unitario (S/)", 3, ancho=12)

        def limpiar_medicamento():
            self.i_codigo.set(""); self.i_nombre.set(""); self.i_presentacion.set(""); self.i_precio.set("")

        def registrar():
            if self.ejecutar(lambda: self.sistema.registrar_medicamento(
                    self.i_codigo.get(), self.i_nombre.get(), self.i_presentacion.get(), self.i_precio.get()),
                             lambda m: f"Medicamento {m.nombre} registrado (stock 0)."):
                limpiar_medicamento(); self.navegar("Inventario")

        self.boton(panel, "Agregar medicamento", registrar).pack(anchor="w", pady=(14, 0))

        panel_mov = self.panel()
        panel_mov.pack(fill="x", pady=(16, 0))
        self.etiqueta(panel_mov, "2. Registrar un movimiento de inventario (TipoMovimiento)", 11, TINTA, True).pack(anchor="w")
        campos_mov = tk.Frame(panel_mov, bg="white")
        campos_mov.pack(fill="x", pady=(8, 0))
        opciones_med = [f"{m.id_medicamento} · {m.nombre}" for m in self.sistema.medicamentos_db]
        self.m_medicamento, _ = self.campo(campos_mov, "Medicamento", 0, opciones=opciones_med, ancho=22)
        self.m_tipo, _ = self.campo(campos_mov, "Tipo", 1, "INGRESO", opciones=["INGRESO", "SALIDA"], ancho=12)
        self.m_cantidad, _ = self.campo(campos_mov, "Cantidad", 2, "10", ancho=10)

        def registrar_movimiento():
            codigo = self.m_medicamento.get().split(" · ")[0] if self.m_medicamento.get() else ""
            if self.ejecutar(lambda: self.sistema.registrar_movimiento(codigo, self.m_tipo.get(), self.m_cantidad.get()),
                             lambda mv: f"Movimiento {mv.id_movimiento} ({mv.tipo.value}) registrado. Stock actual: {mv.obtener_stock()}."):
                self.navegar("Inventario")

        self.boton(panel_mov, "Registrar movimiento", registrar_movimiento).pack(anchor="w", pady=(14, 0))

        listado = self.panel()
        listado.pack(fill="both", expand=True, pady=(16, 0))
        self.etiqueta(listado, "Medicamentos en inventario", 14, TINTA, True).pack(anchor="w")
        tabla_i = self.tabla(listado, [("cod", "Código", 70), ("nombre", "Nombre", 200), ("pres", "Presentación", 110),
                                       ("stock", "Stock", 80), ("precio", "Precio S/", 80), ("alerta", "Alerta", 120)], 6)
        self.llenar(tabla_i, [(m.id_medicamento, m.nombre, m.presentacion, m.stock, f"{m.precio_unitario:.2f}",
                              "STOCK BAJO" if m.stock_bajo() else "OK") for m in self.sistema.medicamentos_db])

    # VISTA: Reportes
    def reportes(self):
        self.titulo("Reportes del sistema", "Generados mediante el patrón Factory Method (ReporteFactory).")
        self.tarjetas((("PACIENTES REGISTRADOS", len(self.sistema.pacientes_db)),
                      ("EDAD PROMEDIO", f"{self.sistema.promedio():.1f} años")))
        barra = tk.Frame(self.contenido, bg=FONDO)
        barra.pack(fill="x", pady=(0, 14))
        self.r_salida = tk.StringVar(value="Elige un tipo de reporte.")
        self._ultimo_tipo_reporte = None
        for tipo, etiqueta in (("pacientes", "Pacientes"), ("citas", "Citas pendientes"),
                               ("inventario", "Inventario"), ("atenciones", "Atenciones")):
            self.boton(barra, etiqueta, lambda t=tipo: self.generar(t), True).pack(side="left", padx=(0, 8))
        self.boton(barra, "Exportar a PDF", self.exportar_pdf, False).pack(side="left", padx=(16, 0))
        panel = self.panel()
        panel.pack(fill="both", expand=True)
        self.etiqueta(panel, "map: listado protegido · filter: stock crítico · reduce: promedio/valor total", 9, SUAVE).pack(anchor="w")
        self.salida_reporte = tk.Label(panel, textvariable=self.r_salida, bg="white", fg=TINTA, justify="left",
                                       anchor="nw", wraplength=760, font=("Consolas", 10))
        self.salida_reporte.pack(fill="both", expand=True, pady=(10, 0))

    def generar(self, tipo):
        if self.ejecutar(lambda: self.sistema.generar_reporte(tipo), lambda r: f"Reporte '{r[0]}' generado."):
            titulo, datos = self.sistema.generar_reporte(tipo)
            self.r_salida.set(f"{titulo}\n\n{datos}")
            self._ultimo_tipo_reporte = tipo

    def exportar_pdf(self):
        if not self._ultimo_tipo_reporte:
            messagebox.showwarning("Exportar a PDF", "Primero genera un reporte para poder exportarlo.")
            return
        ruta = filedialog.asksaveasfilename(
            defaultextension=".pdf",
            filetypes=[("Archivo PDF", "*.pdf")],
            initialfile=f"reporte_{self._ultimo_tipo_reporte}.pdf",
        )
        if not ruta:
            return
        try:
            ruta_final = self.sistema.exportar_reporte(self._ultimo_tipo_reporte, ruta)
        except ValidacionError as error:
            messagebox.showerror("Exportar a PDF", str(error))
            return
        messagebox.showinfo("Exportar a PDF", f"Reporte exportado correctamente a:\n{ruta_final}")

    #salida 
    def salir(self):
        if not self.sistema.acceso_centro or messagebox.askyesno("Salir del sistema",
                "Los datos están en memoria y se perderán al cerrar. ¿Deseas salir?", parent=self.raiz):
            self.raiz.destroy()

    #  visuales 
    def estilos(self):
        estilo = ttk.Style()
        estilo.theme_use("clam")
        estilo.configure("TEntry", padding=8, fieldbackground="white", bordercolor=BORDE)
        estilo.configure("TCombobox", padding=7, fieldbackground="white", arrowsize=14)
        estilo.map("TCombobox", fieldbackground=[("readonly", "white")], foreground=[("readonly", TINTA)])
        estilo.configure("Treeview", font=("Segoe UI", 10), rowheight=32, background="white",
                         fieldbackground="white", foreground=TINTA, borderwidth=0)
        estilo.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"), background="#EAF0F5",
                         foreground=TINTA, padding=(8, 10), relief="flat")
        estilo.map("Treeview", background=[("selected", "#D3ECEE")], foreground=[("selected", TINTA)])
        estilo.configure("Vertical.TScrollbar", troughcolor=FONDO, background=BORDE)
        self.raiz.option_add("*Font", ("Segoe UI", 10))

    def etiqueta(self, padre, texto, tam=10, color=TINTA, negrita=False, **opciones):
        return tk.Label(padre, text=texto, font=("Segoe UI", tam, "bold" if negrita else "normal"),
                        fg=color, bg=padre.cget("bg"), **opciones)

    def boton(self, padre, texto, accion, secundario=False):
        return tk.Button(padre, text=texto, command=accion, cursor="hand2", font=("Segoe UI", 10, "bold"),
                         relief="flat", bd=0, bg="#EAF0F5" if secundario else VERDE,
                         fg=TINTA if secundario else "white", activebackground="#CDE7E9",
                         activeforeground=TINTA, padx=13, pady=10)

    def panel(self, padre=None):
        return tk.Frame(padre or self.contenido, bg="white", padx=16, pady=15,
                        highlightbackground=BORDE, highlightthickness=1)

    def campo(self, padre, titulo, columna, valor="", opciones=None, ancho=22):
        marco = tk.Frame(padre, bg=padre.cget("bg"))
        marco.grid(row=0, column=columna, sticky="ew", padx=(0, 12))
        padre.columnconfigure(columna, weight=1)
        self.etiqueta(marco, titulo, 9, SUAVE, True).pack(anchor="w", pady=(0, 6))
        variable = tk.StringVar(value=valor)
        if opciones is None:
            widget = ttk.Entry(marco, textvariable=variable, width=ancho)
        else:
            widget = ttk.Combobox(marco, textvariable=variable, values=opciones, state="readonly", width=ancho)
        widget.pack(fill="x")
        return variable, widget

    def tabla(self, padre, columnas, altura=8):
        marco = tk.Frame(padre, bg="white")
        marco.pack(fill="both", expand=True, pady=(10, 0))
        arbol = ttk.Treeview(marco, columns=[c[0] for c in columnas], show="headings", height=altura, selectmode="browse")
        for clave, titulo, ancho in columnas:
            arbol.heading(clave, text=titulo, anchor="w")
            arbol.column(clave, width=ancho, minwidth=55, anchor="w")
        vertical = ttk.Scrollbar(marco, orient="vertical", command=arbol.yview)
        horizontal = ttk.Scrollbar(marco, orient="horizontal", command=arbol.xview)
        arbol.configure(yscrollcommand=vertical.set, xscrollcommand=horizontal.set)
        arbol.grid(row=0, column=0, sticky="nsew")
        vertical.grid(row=0, column=1, sticky="ns")
        horizontal.grid(row=1, column=0, sticky="ew")
        marco.columnconfigure(0, weight=1)
        marco.rowconfigure(0, weight=1)
        arbol.tag_configure("par", background="#F5F8FB")
        return arbol

    def llenar(self, arbol, filas):
        seleccion = arbol.selection()
        arbol.delete(*arbol.get_children())
        for i, fila in enumerate(filas):
            arbol.insert("", "end", iid=str(fila[0]), values=fila, tags=("par",) if i % 2 else ())
        if seleccion and arbol.exists(seleccion[0]):
            arbol.selection_set(seleccion[0])

    def seleccionado(self, arbol):
        return arbol.selection()[0] if arbol.selection() else ""
