"""Pruebas del flujo completo: permisos por rol, ejecución, defectos y reportes."""

import unittest

from base import PruebaConDatos
from qa_tcmm.enumeraciones import EstadoCaso
from qa_tcmm.errores import (
    AutenticacionError, NoEncontradoError, PermisoDenegadoError, TransicionInvalidaError,
    ValidacionError,
)

PASOS_NUEVO = [("Ingresar clave incorrecta 3 veces", "La cuenta queda bloqueada"),
               ("Intentar un cuarto ingreso", "El sistema informa el bloqueo")]


class PruebasSesion(PruebaConDatos):
    def test_sin_sesion_no_se_puede_operar(self):
        with self.assertRaises(AutenticacionError):
            self.gestor.panel(self.id_proyecto)

    def test_credenciales_invalidas_dan_el_mismo_mensaje(self):
        with self.assertRaises(AutenticacionError) as c1:
            self.gestor.iniciar_sesion("nadie@mail.co", "qa2026")
        with self.assertRaises(AutenticacionError) as c2:
            self.gestor.iniciar_sesion("lizeth@qatcmm.co", "mala")
        self.assertEqual(str(c1.exception), str(c2.exception))

    def test_cerrar_sesion_bloquea_de_nuevo(self):
        self.como_qa()
        self.gestor.cerrar_sesion()
        with self.assertRaises(AutenticacionError):
            self.gestor.crear_proyecto("Otro")


class PruebasPermisos(PruebaConDatos):
    def test_el_desarrollador_no_puede_crear_casos(self):
        self.como_dev()
        with self.assertRaises(PermisoDenegadoError):
            self.gestor.crear_caso(self.id_proyecto, "T", "RF-01", "P", "Alta", PASOS_NUEVO)

    def test_el_desarrollador_no_puede_ejecutar_ni_crear_proyectos(self):
        self.como_dev()
        with self.assertRaises(PermisoDenegadoError):
            self.gestor.ejecutar_caso("TC-103", self.resultados(True))
        with self.assertRaises(PermisoDenegadoError):
            self.gestor.crear_proyecto("X")

    def test_el_desarrollador_si_puede_consultar_casos_y_panel(self):
        self.como_dev()
        self.assertEqual(len(self.gestor.buscar_casos(self.id_proyecto)), 3)
        self.assertEqual(self.gestor.panel(self.id_proyecto)["total_casos"], 3)

    def test_el_desarrollador_no_puede_cerrar_defectos(self):
        self.como_dev()
        self.gestor.cambiar_estado_defecto("DEF-501", "Resuelto")
        with self.assertRaises(PermisoDenegadoError):
            self.gestor.cambiar_estado_defecto("DEF-501", "Cerrado")

    def test_el_qa_no_puede_cerrar_un_defecto_sin_resolver(self):
        self.como_qa()
        with self.assertRaises(TransicionInvalidaError):
            self.gestor.cambiar_estado_defecto("DEF-501", "Cerrado")


class PruebasCasos(PruebaConDatos):
    def test_crear_caso_valido_consume_el_siguiente_codigo(self):
        self.como_qa()
        caso = self.gestor.crear_caso(self.id_proyecto, "Bloqueo de cuenta", "RF-02", "Usuario registrado", "Alta", PASOS_NUEVO)
        self.assertEqual(caso.id_caso, "TC-104")
        self.assertEqual(caso.estado, EstadoCaso.DISENADO)

    def test_un_intento_invalido_no_deja_huecos_en_la_numeracion(self):
        self.como_qa()
        with self.assertRaises(ValidacionError):
            self.gestor.crear_caso(self.id_proyecto, "", "RF-02", "P", "Alta", PASOS_NUEVO)
        caso = self.gestor.crear_caso(self.id_proyecto, "Válido", "RF-02", "P", "Alta", PASOS_NUEVO)
        self.assertEqual(caso.id_caso, "TC-104")

    def test_proyecto_inexistente(self):
        self.como_qa()
        with self.assertRaises(NoEncontradoError):
            self.gestor.crear_caso("PRJ-0000", "T", "RF-01", "P", "Alta", PASOS_NUEVO)

    def test_editar_y_duplicar(self):
        self.como_qa()
        editado = self.gestor.editar_caso("TC-103", "Exportar CSV v2", "RF-09", "Hay datos", "Media", PASOS_NUEVO)
        copia = self.gestor.duplicar_caso("TC-103")
        self.assertEqual(editado.version, 2)
        self.assertEqual(copia.id_caso, "TC-104")

    def test_busqueda_por_texto_y_por_estado(self):
        self.como_qa()
        self.assertEqual([c.id_caso for c in self.gestor.buscar_casos(self.id_proyecto, "copago")], ["TC-101"])
        self.assertEqual([c.id_caso for c in self.gestor.buscar_casos(self.id_proyecto, estado="Aprobado")], ["TC-102"])
        self.assertEqual(self.gestor.buscar_casos(self.id_proyecto, "no existe"), [])

    def test_busqueda_con_estado_invalido_se_rechaza(self):
        self.como_qa()
        with self.assertRaises(ValidacionError):
            self.gestor.buscar_casos(self.id_proyecto, estado="Raro")


class PruebasEjecucionYDefectos(PruebaConDatos):
    def test_ejecucion_aprobada_actualiza_el_caso_y_no_crea_defecto(self):
        self.como_qa()
        ejecucion, defecto = self.gestor.ejecutar_caso("TC-103", self.resultados(True))
        self.assertIsNone(defecto)
        self.assertEqual(ejecucion.resultado.value, "APROBADA")
        self.assertEqual(self.gestor.obtener_caso("TC-103")[1].estado, EstadoCaso.APROBADO)

    def test_ejecucion_fallida_crea_defecto_y_notifica_al_desarrollador(self):
        self.como_qa()
        _, defecto = self.gestor.ejecutar_caso("TC-103", self.resultados(False), "Alta", "No genera el archivo")
        self.assertEqual(defecto.id_defecto, "DEF-502")
        self.assertEqual(defecto.id_desarrollador, "USR-002")
        self.assertIn("DEF-502", self.gestor.notificaciones_de("USR-002")[0].texto)
        self.assertEqual(self.gestor.obtener_caso("TC-103")[1].estado, EstadoCaso.FALLIDO)

    def test_fallo_sin_observaciones_no_registra_nada(self):
        self.como_qa()
        total_antes = len(self.gestor.ejecuciones)
        with self.assertRaises(ValidacionError):
            self.gestor.ejecutar_caso("TC-103", self.resultados(False))
        self.assertEqual(len(self.gestor.ejecuciones), total_antes)
        self.assertEqual(self.gestor.obtener_caso("TC-103")[1].estado, EstadoCaso.DISENADO)

    def test_cantidad_de_resultados_distinta_a_los_pasos_se_rechaza(self):
        self.como_qa()
        with self.assertRaises(ValidacionError):
            self.gestor.ejecutar_caso("TC-101", self.resultados(True))

    def test_caso_inexistente(self):
        self.como_qa()
        with self.assertRaises(NoEncontradoError):
            self.gestor.ejecutar_caso("TC-999", self.resultados(True))

    def test_severidad_invalida_se_rechaza(self):
        self.como_qa()
        with self.assertRaises(ValidacionError):
            self.gestor.ejecutar_caso("TC-103", self.resultados(True), "Mortal")

    def test_ciclo_completo_hasta_la_reincidencia(self):
        self.como_dev()
        self.gestor.cambiar_estado_defecto("DEF-501", "En corrección")
        self.gestor.cambiar_estado_defecto("DEF-501", "Resuelto")
        self.assertIn("DEF-501 fue resuelto", self.gestor.notificaciones_de("USR-001")[0].texto)
        self.gestor.cerrar_sesion()
        self.como_qa()
        self.gestor.cambiar_estado_defecto("DEF-501", "Cerrado")
        self.assertEqual(self.gestor.obtener_caso("TC-101")[1].estado, EstadoCaso.DISENADO)
        _, nuevo = self.gestor.ejecutar_caso("TC-101", self.resultados(True, False), "Media", "Vuelve a fallar")
        self.assertTrue(nuevo.reincidente)

    def test_otro_desarrollador_no_puede_tocar_un_defecto_ajeno(self):
        self.como_qa()
        self.gestor.agregar_usuario("Pedro Ruiz", "pedro@qatcmm.co", "clave123", "Desarrollador")
        self.gestor.cerrar_sesion()
        self.gestor.iniciar_sesion("pedro@qatcmm.co", "clave123")
        with self.assertRaises(PermisoDenegadoError):
            self.gestor.cambiar_estado_defecto("DEF-501", "En corrección")

    def test_defecto_inexistente(self):
        self.como_dev()
        with self.assertRaises(NoEncontradoError):
            self.gestor.cambiar_estado_defecto("DEF-999", "Resuelto")


class PruebasUsuariosYReportes(PruebaConDatos):
    def test_no_permite_correos_repetidos(self):
        self.como_qa()
        with self.assertRaises(ValidacionError):
            self.gestor.agregar_usuario("Otra Lizeth", "LIZETH@qatcmm.co", "clave123", "Analista QA")

    def test_rol_invalido_se_rechaza(self):
        self.como_qa()
        with self.assertRaises(ValidacionError):
            self.gestor.agregar_usuario("Ana", "ana@mail.co", "clave123", "Jefe")

    def test_panel_y_matriz_de_trazabilidad(self):
        self.como_qa()
        panel = self.gestor.panel(self.id_proyecto)
        self.assertEqual(panel["defectos_abiertos"], 1)
        self.assertEqual(panel["abiertos_por_severidad"]["Crítica"], 1)
        matriz = {f["requisito"]: f for f in self.gestor.matriz_trazabilidad(self.id_proyecto)}
        self.assertEqual(matriz["RF-04"]["estado"], "Fallido")
        self.assertEqual(matriz["RF-04"]["defectos_abiertos"], 1)
        self.assertEqual(matriz["RF-01"]["estado"], "Aprobado")

    def test_marcar_notificaciones_leidas(self):
        self.como_dev()
        self.assertEqual(self.gestor.marcar_notificaciones_leidas(), 1)
        self.assertEqual(self.gestor.marcar_notificaciones_leidas(), 0)


if __name__ == "__main__":
    unittest.main()
