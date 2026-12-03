"""Pruebas automatizadas — SistemaRural-PE (Centro de Salud Rural "Santa Rosa")."""
import os
import tempfile
import unittest
from datetime import date

from dominio.modelo import (
    AtencionMedica, EstadoCita, Medicamento, Medico, Paciente,
    Recepcionista, RolUsuario, Usuario, ValidacionError,
)
from dominio.funcional import FuncionalReportes
from dominio.patrones import Reporte, ReporteFactory, ReportePacientes, SingletonMeta
from aplicacion.sistema import Sistema


class PruebasBase(unittest.TestCase):
    """Reinicia el Singleton antes de cada prueba para que los casos no compartan estado."""

    FECHA_PACIENTE = date(2000, 6, 15)

    def setUp(self):
        SingletonMeta.reiniciar(Sistema)
        self.s = Sistema()
        self.assertTrue(self.s.iniciar_sesion("recepcion1", "Chugur2026"))  # Recepcionista

    def paciente(self, dni="00000123", nombres="Paciente", apellidos="Ficticio Alfa", nacimiento=None):
        nacimiento = nacimiento or self.FECHA_PACIENTE
        return self.s.registrar_paciente(dni, nombres, apellidos, nacimiento.isoformat(), "Chugur", "900000000")

    @staticmethod
    def edad_esperada(nacimiento: date) -> int:
        hoy = date.today()
        cumplio = (hoy.month, hoy.day) >= (nacimiento.month, nacimiento.day)
        return hoy.year - nacimiento.year - (0 if cumplio else 1)


#  1. Herencia y polimorfismo 
class PruebasHerenciaYPolimorfismo(PruebasBase):
    def test_singleton_una_sola_instancia(self):
        """El patrón Singleton garantiza que Sistema() siempre devuelva el mismo objeto."""
        otro = Sistema()
        self.assertIs(self.s, otro)

    def test_tres_subclases_heredan_de_usuario(self):
        """Paciente, Medico y Recepcionista son subclases de Usuario."""
        medico = Medico("U50", "demo.medico", "clave123", "Carlos", "Ramos", "Pediatría", "CMP12345", "999000000")
        recepcion = Recepcionista("U51", "demo.recep", "clave123", "Recep. Demo")
        paciente = Paciente("U52", "00000999", "Ana", "Demo", date(1990, 1, 1), "Chugur", "900000001", "clave123")
        for usuario in (medico, recepcion, paciente):
            self.assertIsInstance(usuario, Usuario)
        self.assertTrue(medico.iniciar_sesion("clave123"))
        self.assertFalse(medico.iniciar_sesion("otra"))
        self.assertNotIn("clave123", vars(medico).values())  # el hash no expone la clave real

    def test_polimorfismo_rol_y_permisos(self):
        """Mismo método invocado sobre instancias distintas de Usuario produce."""
        medico = Medico("U53", "demo.medico2", "clave", "Marisol", "Quispe", "Medicina General", "CMP00002", "900000002")
        recepcion = Recepcionista("U54", "demo.recep2", "clave", "Recep. Demo 2")
        paciente = Paciente("U55", "00000888", "Luis", "Demo", date(1985, 5, 5), "Chugur", "900000003", "clave")
        usuarios: list[Usuario] = [medico, recepcion, paciente]
        roles = [u.rol() for u in usuarios]
        self.assertEqual(roles, [RolUsuario.MEDICO, RolUsuario.RECEPCIONISTA, RolUsuario.PACIENTE])
        self.assertIn("registrar_atencion", medico.permisos())
        self.assertNotIn("registrar_atencion", recepcion.permisos())
        self.assertNotIn("registrar_atencion", paciente.permisos())

    def test_recepcionista_no_puede_registrar_atencion(self):
        p = self.paciente()
        cita = self.s.registrar_cita(p.id_usuario, "2026-11-18 09:00", "Control", id_medico="U02")
        with self.assertRaises(ValidacionError):
            self.s.registrar_atencion(cita.id_cita, "Diagnóstico ficticio", "Reposo", "", [])

    def test_medico_puede_registrar_atencion(self):
        p = self.paciente()
        cita = self.s.registrar_cita(p.id_usuario, "2026-11-18 09:00", "Control", id_medico="U02")
        self.assertTrue(self.s.iniciar_sesion("medico1", "Medico2026"))  # cambia la sesión activa
        atencion = self.s.registrar_atencion(cita.id_cita, "Resfrío común", "Hidratación",
                                              "Cada 8 horas", [("M01", 2)])
        self.assertEqual(atencion.diagnostico, "Resfrío común")
        self.assertIs(cita.estado, EstadoCita.ATENDIDA)
        self.assertEqual(len(self.s.atenciones_db), 1)


#  2. Agregación / Composición 
class PruebasRelaciones(PruebasBase):
    def test_cita_es_agregacion_con_paciente(self):
        """Si la cita se elimina de la lista, el paciente sigue existiendo (vida independiente)."""
        p = self.paciente()
        cita = self.s.registrar_cita(p.id_usuario, "2026-11-18 09:00", "Control")
        self.s.citas_db.remove(cita)
        self.assertIn(p, self.s.pacientes_db)  # el paciente no desapareció

    def test_agenda_del_medico_referencia_sus_citas(self):
        """La agenda del Médico agrega  las citas que se le asignan."""
        p = self.paciente()
        cita = self.s.registrar_cita(p.id_usuario, "2026-11-18 09:00", "Control", id_medico="U02")
        self.assertIn(cita, cita.medico.obtener_agenda())
        cita.medico.obtener_agenda().clear()  # es una copia defensiva: no altera la agenda real
        self.assertIn(cita, cita.medico.obtener_agenda())

    def test_cita_compone_atencion(self):
        """La AtencionMedica nace de la CitaMedica."""
        p = self.paciente()
        cita = self.s.registrar_cita(p.id_usuario, "2026-11-18 09:00", "Control", id_medico="U02")
        self.assertIsNone(cita.atencion)
        self.s.iniciar_sesion("medico1", "Medico2026")
        atencion = self.s.registrar_atencion(cita.id_cita, "Diagnóstico", "Tratamiento", "", [])
        self.assertIs(cita.atencion, atencion)

    def test_atencion_compone_receta_con_medicamentos_agregados(self):
        """AtencionMedica.generarrecet crea una Receta propia (composición); los Medicamento que."""
        medico = Medico("U60", "demo.medico3", "clave", "Dra.", "Demo", "General", "CMP00001", "900000004")
        medicamento = Medicamento("MX1", "Ibuprofeno", 50, "Tableta", 0.5)
        atencion = AtencionMedica(medico)
        atencion.registrar_diagnostico("Dolor de cabeza")
        receta = atencion.generar_receta("Cada 12 horas")
        receta.agregar_medicamento(medicamento, 2)
        self.assertIs(atencion.receta, receta)
        self.assertEqual(len(receta.items), 1)
        self.assertEqual(receta.items[0][1], 2)
        self.assertIn(medicamento, self.s.medicamentos_db + [medicamento])  # el medicamento sigue existiendo

    def test_inventario_es_agregacion_de_medicamento(self):
        """Inventario (cada instancia = un movimiento) referencia a Medicamento pero no lo posee."""
        medicamento = Medicamento("MX2", "Amoxicilina", 10, "Cápsula", 0.8)
        from dominio.modelo import Inventario
        movimiento = Inventario.registrar_ingreso(medicamento, 5)
        self.assertIs(movimiento.medicamento, medicamento)
        self.assertEqual(medicamento.stock, 15)
        del movimiento  # el movimiento puede descartarse; el medicamento sigue intacto
        self.assertEqual(medicamento.stock, 15)


#  3. Encapsulamiento, validaciones y manejo de errores 
class PruebasEncapsulamientoYErrores(PruebasBase):
    def test_dni_invalido(self):
        for dni in ("abc", "123", "123456789", "1234 678"):
            with self.subTest(dni=dni), self.assertRaises(ValidacionError):
                self.paciente(dni=dni)

    def test_fecha_nacimiento_invalida(self):
        casos = ("no-es-fecha", "2026-13-01", date.today().isoformat())
        for fecha_texto in casos:
            with self.subTest(fecha=fecha_texto), self.assertRaises(ValidacionError):
                self.s.registrar_paciente("00000321", "Demo", "Demo", fecha_texto, "Chugur", "900000000")

    def test_dni_protegido_oculta_informacion(self):
        p = self.paciente(dni="00000123")
        self.assertEqual(p.dni_protegido, "*****123")
        self.assertEqual(p.dni, "00000123")

    def test_cita_no_permite_confirmar_una_cita_cancelada(self):
        p = self.paciente()
        cita = self.s.registrar_cita(p.id_usuario, "2026-11-18 09:00", "Control")
        self.s.cancelar_cita(cita.id_cita)
        with self.assertRaises(ValidacionError):
            cita.confirmar()

    def test_tres_intentos_de_acceso(self):
        SingletonMeta.reiniciar(Sistema)
        s = Sistema()
        for _ in range(3):
            self.assertFalse(s.iniciar_sesion("recepcion1", "incorrecta"))
        with self.assertRaises(ValidacionError):
            s.iniciar_sesion("recepcion1", "Chugur2026")

    def test_operaciones_sin_sesion_lanzan_error(self):
        SingletonMeta.reiniciar(Sistema)
        s = Sistema()
        with self.assertRaises(ValidacionError):
            s.registrar_paciente("00000123", "Demo", "Demo", "2000-01-01", "Chugur", "900000000")

    def test_medicamento_stock_no_negativo(self):
        with self.assertRaises(ValidacionError):
            Medicamento("MX3", "Demo", -5, "Tableta")

    def test_descontar_stock_insuficiente(self):
        m = Medicamento("MX4", "Demo", 2, "Tableta")
        with self.assertRaises(ValidacionError):
            m.descontar(5)


#  4. Programación funcional 
class PruebasFuncional(PruebasBase):
    def test_filter_citas_pendientes(self):
        p = self.paciente()
        c1 = self.s.registrar_cita(p.id_usuario, "2026-11-18 09:00", "Control")
        c2 = self.s.registrar_cita(p.id_usuario, "2026-11-18 10:00", "Control")
        c3 = self.s.registrar_cita(p.id_usuario, "2026-11-18 11:00", "Control")
        self.s.confirmar_cita(c2.id_cita)
        self.s.cancelar_cita(c3.id_cita)
        self.assertEqual([c.id_cita for c in self.s.pendientes()], [c1.id_cita])

    def test_map_resumen_no_muta_lista_original(self):
        """Propiedad de inmutabilidad."""
        self.paciente()
        resumen = self.s.resumen_pacientes()
        resumen[-1]["Nombre"] = "Cambio externo"
        self.assertEqual(self.s.pacientes_db[-1].nombre, "Paciente Ficticio Alfa")

    def test_reduce_promedio_edad(self):
        """Sistema ya nace con un paciente de demostración sembrado (Flor Mendoza, 1995-03-12); el."""
        nacimiento_beta = date(1995, 3, 10)
        nacimiento_demo = date(1995, 3, 12)
        self.paciente(nacimiento=self.FECHA_PACIENTE)
        self.paciente(dni="00000456", nombres="Paciente", apellidos="Ficticio Beta", nacimiento=nacimiento_beta)
        edades = [self.edad_esperada(nacimiento_demo), self.edad_esperada(self.FECHA_PACIENTE),
                  self.edad_esperada(nacimiento_beta)]
        esperado = sum(edades) / len(edades)
        self.assertAlmostEqual(self.s.promedio(), esperado, places=2)

    def test_filter_medicamentos_stock_bajo(self):
        bajos = self.s.medicamentos_stock_bajo()
        codigos = [m.id_medicamento for m in bajos]
        self.assertIn("M02", codigos)  # sembrado con stock 8 (< 10)
        self.assertIn("M03", codigos)  # sembrado con stock 5 (< 10)
        self.assertIn("M07", codigos)  # sembrado con stock 6 (< 10)
        self.assertIn("M09", codigos)  # sembrado con stock 4 (< 10)
        self.assertNotIn("M01", codigos)  # sembrado con stock 120

    def test_reduce_valor_total_inventario(self):
        valor = FuncionalReportes.valor_total_inventario(self.s.medicamentos_db)
        esperado = (
            120 * 0.30 + 8 * 0.80 + 5 * 1.20 + 60 * 0.40 + 45 * 0.60 + 30 * 0.50
            + 6 * 0.70 + 15 * 3.50 + 4 * 12.00 + 25 * 4.50 + 80 * 1.00 + 50 * 0.20
        )
        self.assertAlmostEqual(valor, esperado, places=2)

    def test_list_comprehension_codigos_criticos(self):
        criticos = FuncionalReportes.codigos_stock_critico(self.s.medicamentos_db)
        self.assertEqual(set(criticos), {"M02", "M03", "M07", "M09"})


# 5. Patrón Factory Method 
class PruebasFactory(PruebasBase):
    def test_factory_crea_subclase_correcta(self):
        reporte = ReporteFactory.crear_reporte("pacientes", pacientes=[])
        self.assertIsInstance(reporte, ReportePacientes)

    def test_factory_tipo_no_soportado(self):
        with self.assertRaises(ValueError):
            ReporteFactory.crear_reporte("facturas", facturas=[])

    def test_factory_abierta_a_extension_sin_modificarla(self):
        """OCP."""
        class ReporteDemo(Reporte):
            def titulo(self):
                return "Demo"

            def generar(self):
                return {"ok": True}

            @classmethod
            def desde_datos(cls, datos):
                return cls()

        ReporteFactory.registrar("demo", ReporteDemo)
        try:
            self.assertIsInstance(ReporteFactory.crear_reporte("demo"), ReporteDemo)
        finally:
            ReporteFactory.olvidar("demo")  # no contamina las demás pruebas

    def test_sistema_genera_reporte_pacientes(self):
        self.paciente()
        titulo, datos = self.s.generar_reporte("pacientes")
        self.assertEqual(titulo, "Listado protegido de pacientes")
        self.assertEqual(datos[-1]["DNI_Protegido"], "*****123")

    def test_sistema_genera_reporte_inventario(self):
        titulo, datos = self.s.generar_reporte("inventario")
        self.assertIn("M02", datos["stock_bajo"])
        self.assertGreater(datos["valor_total_inventario"], 0)


#  6. Exportación a PDF 
class PruebasExportacionPDF(PruebasBase):
    def test_exportar_reporte_genera_pdf_valido(self):
        self.paciente()
        ruta = os.path.join(tempfile.gettempdir(), "reporte_pacientes_test.pdf")
        ruta_final = self.s.exportar_reporte("pacientes", ruta)
        self.assertTrue(os.path.exists(ruta_final))
        with open(ruta_final, "rb") as archivo:
            self.assertTrue(archivo.read(5).startswith(b"%PDF-"))
        os.remove(ruta_final)

    def test_receta_generar_pdf_valido(self):
        medico = Medico("U70", "demo.medico4", "clave", "Dra.", "Demo", "General", "CMP00003", "900000005")
        medicamento = Medicamento("MX5", "Paracetamol", 20, "Tableta", 0.3)
        atencion = AtencionMedica(medico)
        atencion.registrar_diagnostico("Gripe")
        receta = atencion.generar_receta("Cada 8 horas")
        receta.agregar_medicamento(medicamento, 6)
        ruta = os.path.join(tempfile.gettempdir(), "receta_test.pdf")
        ruta_final = receta.generar_pdf(ruta)
        self.assertTrue(os.path.exists(ruta_final))
        with open(ruta_final, "rb") as archivo:
            self.assertTrue(archivo.read(5).startswith(b"%PDF-"))
        os.remove(ruta_final)


# 7. Aislamiento de fallas: servicios independientes 
class PruebasAislamientoServicios(PruebasBase):
    def test_servicios_son_objetos_distintos_con_datos_compartidos(self):
        servicios = {id(x) for x in (self.s.sesion, self.s.pacientes, self.s.citas,
                                     self.s.atenciones, self.s.inventario, self.s.reportes)}
        self.assertEqual(len(servicios), 6)
        paciente = self.paciente()
        self.assertIn(paciente, self.s.pacientes_db)  # el Contexto compartido lo ve cualquier servicio

    def test_falla_en_inventario_no_afecta_citas_ni_pacientes(self):
        paciente = self.paciente()
        with self.assertRaises(ValidacionError):
            self.s.registrar_movimiento("NO-EXISTE", "INGRESO", "5")  # falla el servicio de inventario
        cita = self.s.registrar_cita(paciente.id_usuario, "2030-01-10 09:00", "Control")  # citas sigue OK
        self.assertEqual(cita.estado, EstadoCita.PENDIENTE)
        self.assertEqual(len(self.s.generar_reporte("pacientes")[1]), len(self.s.pacientes_db))

    def test_falla_en_reportes_no_afecta_inventario(self):
        with self.assertRaises(ValidacionError):
            self.s.generar_reporte("tipo-inexistente")
        movimiento = self.s.registrar_movimiento("M01", "INGRESO", "5")
        self.assertEqual(movimiento.cantidad, 5)

    def test_atencion_con_medicamento_inexistente_no_deja_cita_a_medias(self):
        paciente = self.paciente()
        cita = self.s.registrar_cita(paciente.id_usuario, "2030-01-10 09:00", "Control", "medico1")
        self.s.cerrar_sesion()
        self.assertTrue(self.s.iniciar_sesion("medico1", "Medico2026"))
        with self.assertRaisesRegex(ValidacionError, "No existe en el inventario"):
            self.s.registrar_atencion(cita.id_cita, "Gripe", "Reposo", "", [("Inventado 999", 1)])
        self.assertEqual(cita.estado, EstadoCita.PENDIENTE)  # no quedó ATENDIDA a medias
        self.assertEqual(len(self.s.atenciones_db), 0)


#  8. Inicio de sesión único y elección de rol 
class PruebasLoginUnicoYRol(unittest.TestCase):
    def setUp(self):
        SingletonMeta.reiniciar(Sistema)
        self.s = Sistema()

    def test_sin_login_no_se_puede_elegir_rol(self):
        with self.assertRaises(ValidacionError):
            self.s.elegir_rol(RolUsuario.MEDICO)
        self.assertFalse(self.s.autenticado)

    def test_login_correcto_habilita_elegir_rol(self):
        self.assertTrue(self.s.acceder_centro("santarosa", "Chugur2026"))
        self.assertTrue(self.s.acceso_centro)
        self.assertFalse(self.s.autenticado)  # todavía falta elegir el rol

    def test_elegir_medico_y_recepcionista_dan_permisos_distintos(self):
        self.s.acceder_centro("santarosa", "Chugur2026")
        self.s.elegir_rol(RolUsuario.MEDICO)
        self.assertIn("registrar_atencion", self.s.usuario_actual.permisos())
        self.s.cerrar_sesion()
        self.assertTrue(self.s.acceso_centro)  # cambiar de rol no pide contraseña otra vez
        self.s.elegir_rol(RolUsuario.RECEPCIONISTA)
        self.assertNotIn("registrar_atencion", self.s.usuario_actual.permisos())

    def test_paciente_no_puede_ser_elegido(self):
        self.s.acceder_centro("santarosa", "Chugur2026")
        with self.assertRaises(ValidacionError):
            self.s.elegir_rol(RolUsuario.PACIENTE)

    def test_clave_incorrecta_y_bloqueo_a_los_tres_intentos(self):
        for _ in range(3):
            self.assertFalse(self.s.acceder_centro("santarosa", "mala"))
        with self.assertRaises(ValidacionError):
            self.s.acceder_centro("santarosa", "Chugur2026")
        self.assertFalse(self.s.acceso_centro)


#  9. Atomicidad: una atención se registra completa o no se registra 
class PruebasAtomicidadAtencion(PruebasBase):
    def preparar_cita_con_medico(self):
        paciente = self.paciente()
        cita = self.s.registrar_cita(paciente.id_usuario, "2030-01-10 09:00", "Control", "medico1")
        self.s.cerrar_sesion()
        self.assertTrue(self.s.iniciar_sesion("medico1", "Medico2026"))
        return cita

    def stock(self, codigo):
        return next(m for m in self.s.medicamentos_db if m.id_medicamento == codigo).stock

    def test_receta_con_segundo_medicamento_sin_stock_no_descuenta_el_primero(self):
        cita = self.preparar_cita_con_medico()
        antes = self.stock("M01")
        with self.assertRaisesRegex(ValidacionError, "Stock insuficiente"):
            self.s.registrar_atencion(cita.id_cita, "Gripe", "Reposo", "", [("M01", 2), ("M03", 999)])
        self.assertEqual(self.stock("M01"), antes)          # no se descontó a medias
        self.assertEqual(cita.estado, EstadoCita.PENDIENTE)  # la cita sigue pendiente
        self.assertEqual(len(self.s.atenciones_db), 0)
        self.assertEqual(len(self.s.movimientos_db), len(self.s.medicamentos_db))  # solo ingresos iniciales

    def test_cantidad_cero_no_deja_atencion_a_medias(self):
        cita = self.preparar_cita_con_medico()
        with self.assertRaisesRegex(ValidacionError, "mayor a cero"):
            self.s.registrar_atencion(cita.id_cita, "Gripe", "Reposo", "", [("M01", 0)])
        self.assertEqual(cita.estado, EstadoCita.PENDIENTE)
        self.assertEqual(len(self.s.atenciones_db), 0)

    def test_mismo_medicamento_repetido_se_valida_por_el_total(self):
        cita = self.preparar_cita_con_medico()
        antes = self.stock("M03")  # 5 unidades
        with self.assertRaisesRegex(ValidacionError, "Stock insuficiente"):
            self.s.registrar_atencion(cita.id_cita, "Diarrea", "Hidratación", "", [("M03", 3), ("M03", 3)])
        self.assertEqual(self.stock("M03"), antes)


#  10. Prueba de ACEPTACIÓN
class PruebasAceptacionFlujoCompleto(unittest.TestCase):
    def test_login_unico_rol_paciente_cita_atencion_receta_y_stock(self):
        SingletonMeta.reiniciar(Sistema)
        s = Sistema()
        # 1. Un solo inicio de sesión y luego se elige el rol
        self.assertTrue(s.acceder_centro("santarosa", "Chugur2026"))
        s.elegir_rol(RolUsuario.RECEPCIONISTA)
        # 2. La recepcionista registra al paciente y programa la cita con el médico
        paciente = s.registrar_paciente("45678912", "Rosa", "Quispe", "1988-05-20", "Chugur", "999111222")
        cita = s.registrar_cita(paciente.id_usuario, "2030-02-01 10:00", "Fiebre", "medico1")
        self.assertEqual(cita.estado, EstadoCita.PENDIENTE)
        # 3. Cambia de rol (sin contraseña otra vez) y el médico atiende y receta
        s.cerrar_sesion()
        s.elegir_rol(RolUsuario.MEDICO)
        stock_antes = next(m for m in s.medicamentos_db if m.id_medicamento == "M01").stock
        atencion = s.registrar_atencion(cita.id_cita, "Faringitis", "Reposo", "Cada 8 horas", [("Paracetamol 500mg", 3)])
        # 4. Resultado: cita atendida, stock descontado y receta exportable a PDF
        self.assertEqual(cita.estado, EstadoCita.ATENDIDA)
        self.assertEqual(next(m for m in s.medicamentos_db if m.id_medicamento == "M01").stock, stock_antes - 3)
        self.assertIsNotNone(atencion.receta)
        with tempfile.TemporaryDirectory() as carpeta:
            ruta = s.exportar_receta(atencion.id_atencion, os.path.join(carpeta, "receta.pdf"))
            with open(ruta, "rb") as archivo:
                self.assertTrue(archivo.read().startswith(b"%PDF"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
