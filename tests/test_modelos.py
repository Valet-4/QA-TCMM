"""Pruebas de las clases del dominio: casos válidos y casos de rechazo."""

import unittest

from base import PruebaConDatos  # noqa: F401  (configura la ruta de importación)
from qa_tcmm.enumeraciones import EstadoCaso, EstadoDefecto, Prioridad
from qa_tcmm.errores import TransicionInvalidaError, ValidacionError
from qa_tcmm.modelos import (
    AnalistaQA, CasoPrueba, Defecto, Desarrollador, EjecucionPrueba, PasoPrueba, Persona,
    Proyecto, ResultadoPaso,
)

PASOS = [("Abrir la página", "Se muestra el formulario")]


def caso_valido(**cambios) -> CasoPrueba:
    datos = dict(id_caso="TC-900", titulo="Caso de prueba", requisito="RF-01",
                 precondiciones="Usuario registrado", prioridad="Alta", pasos=PASOS)
    datos.update(cambios)
    return CasoPrueba(**datos)


class PruebasPersona(unittest.TestCase):
    def test_autentica_con_credenciales_correctas(self):
        persona = AnalistaQA.crear("USR-9", "Ana", "ana@mail.co", "secreta1")
        self.assertTrue(persona.autenticar("ANA@mail.co ", "secreta1"))

    def test_rechaza_clave_incorrecta(self):
        persona = Desarrollador.crear("USR-9", "Luis", "luis@mail.co", "secreta1")
        self.assertFalse(persona.autenticar("luis@mail.co", "otra-clave"))

    def test_la_clave_no_se_guarda_en_texto_plano(self):
        persona = AnalistaQA.crear("USR-9", "Ana", "ana@mail.co", "secreta1")
        self.assertNotIn("secreta1", str(persona.a_dict()))

    def test_rechaza_correo_invalido(self):
        with self.assertRaises(ValidacionError):
            AnalistaQA.crear("USR-9", "Ana", "sin-arroba", "secreta1")

    def test_rechaza_clave_corta(self):
        with self.assertRaises(ValidacionError):
            AnalistaQA.crear("USR-9", "Ana", "ana@mail.co", "123")

    def test_rechaza_nombre_vacio(self):
        with self.assertRaises(ValueError):
            AnalistaQA.crear("USR-9", "   ", "ana@mail.co", "secreta1")

    def test_persona_es_abstracta(self):
        with self.assertRaises(TypeError):
            Persona("USR-1", "X", "x@mail.co", "a$b")  # type: ignore[abstract]

    def test_ida_y_vuelta_conserva_el_tipo(self):
        original = Desarrollador.crear("USR-9", "Luis", "luis@mail.co", "secreta1")
        copia = Persona.desde_dict(original.a_dict())
        self.assertIsInstance(copia, Desarrollador)
        self.assertTrue(copia.autenticar("luis@mail.co", "secreta1"))


class PruebasPasoYCaso(unittest.TestCase):
    def test_paso_valida_resultado_ignorando_mayusculas(self):
        paso = PasoPrueba(1, "Pulsar", "Se muestra el MENSAJE")
        self.assertTrue(paso.validar_resultado("  se muestra el mensaje "))
        self.assertFalse(paso.validar_resultado("otra cosa"))

    def test_paso_rechaza_numero_cero_y_textos_vacios(self):
        with self.assertRaises(ValidacionError):
            PasoPrueba(0, "a", "b")
        with self.assertRaises(ValidacionError):
            PasoPrueba(1, "", "b")
        with self.assertRaises(ValidacionError):
            PasoPrueba(1, "a", "")

    def test_caso_nuevo_empieza_en_version_1_y_disenado(self):
        caso = caso_valido()
        self.assertEqual((caso.version, caso.estado), (1, EstadoCaso.DISENADO))

    def test_requisito_se_normaliza_a_mayusculas(self):
        self.assertEqual(caso_valido(requisito="rf-07").requisito, "RF-07")

    def test_rechaza_requisito_con_formato_incorrecto(self):
        with self.assertRaises(ValidacionError):
            caso_valido(requisito="requisito uno")

    def test_rechaza_caso_sin_pasos(self):
        with self.assertRaises(ValidacionError):
            caso_valido(pasos=[])

    def test_rechaza_prioridad_desconocida(self):
        with self.assertRaises(ValidacionError):
            caso_valido(prioridad="Urgentísima")

    def test_rechaza_titulo_demasiado_largo(self):
        with self.assertRaises(ValidacionError):
            caso_valido(titulo="x" * 151)

    def test_editar_sube_version_y_registra_historial(self):
        caso = caso_valido(estado="Aprobado")
        caso.editar("Nuevo título", "RF-02", "Otra", "Baja", PASOS)
        self.assertEqual((caso.version, caso.estado), (2, EstadoCaso.DISENADO))
        self.assertEqual(len(caso.historial), 2)
        self.assertEqual(caso.prioridad, Prioridad.BAJA)

    def test_editar_con_datos_invalidos_no_modifica_el_caso(self):
        caso = caso_valido()
        with self.assertRaises(ValidacionError):
            caso.editar("Título nuevo", "RF-02", "Pre", "Alta", [])
        self.assertEqual((caso.titulo, caso.version), ("Caso de prueba", 1))

    def test_duplicar_crea_copia_independiente(self):
        original = caso_valido()
        copia = original.duplicar("TC-901")
        copia.pasos[0].accion = "Cambiada"
        self.assertEqual(copia.titulo, "Caso de prueba (copia)")
        self.assertEqual(original.pasos[0].accion, "Abrir la página")
        self.assertEqual(copia.version, 1)


class PruebasProyecto(unittest.TestCase):
    def test_cobertura_sin_casos_es_cero(self):
        self.assertEqual(Proyecto("PRJ-1", "Demo").calcular_cobertura(), 0.0)

    def test_cobertura_cuenta_solo_aprobados(self):
        proyecto = Proyecto("PRJ-1", "Demo")
        proyecto.agregar_caso(caso_valido(id_caso="TC-1", estado="Aprobado"))
        proyecto.agregar_caso(caso_valido(id_caso="TC-2"))
        self.assertEqual(proyecto.calcular_cobertura(), 50.0)
        self.assertEqual(proyecto.total_casos, 2)

    def test_rechaza_codigo_de_caso_repetido(self):
        proyecto = Proyecto("PRJ-1", "Demo")
        proyecto.agregar_caso(caso_valido(id_caso="TC-1"))
        with self.assertRaises(ValidacionError):
            proyecto.agregar_caso(caso_valido(id_caso="TC-1"))


class PruebasEjecucionYDefecto(unittest.TestCase):
    def test_todos_los_pasos_cumplen_es_aprobada(self):
        ej = EjecucionPrueba("EJ-1", "TC-1", 1, "USR-1", [ResultadoPaso(True), ResultadoPaso(True)])
        self.assertEqual(ej.resultado.value, "APROBADA")
        self.assertIsNone(ej.primer_paso_fallido)

    def test_un_paso_fallido_es_fallida_e_indica_cual(self):
        ej = EjecucionPrueba("EJ-1", "TC-1", 1, "USR-1",
                             [ResultadoPaso(True), ResultadoPaso(False)], "No responde")
        self.assertEqual(ej.resultado.value, "FALLIDA")
        self.assertEqual(ej.primer_paso_fallido, 2)

    def test_fallo_sin_observaciones_se_rechaza(self):
        with self.assertRaises(ValidacionError):
            EjecucionPrueba("EJ-1", "TC-1", 1, "USR-1", [ResultadoPaso(False)])

    def test_ejecucion_sin_resultados_se_rechaza(self):
        with self.assertRaises(ValidacionError):
            EjecucionPrueba("EJ-1", "TC-1", 1, "USR-1", [])

    def _defecto(self) -> Defecto:
        return Defecto("DEF-1", "EJ-1", "TC-1", "Falla", "Alta", "USR-2")

    def test_defecto_sigue_el_flujo_hasta_cerrarse(self):
        d = self._defecto()
        for estado in ("En corrección", "Resuelto", "Cerrado"):
            d.cambiar_estado(estado)
        self.assertEqual(d.estado, EstadoDefecto.CERRADO)
        self.assertFalse(d.esta_abierto)

    def test_defecto_no_puede_saltar_de_asignado_a_cerrado(self):
        with self.assertRaises(TransicionInvalidaError):
            self._defecto().cambiar_estado("Cerrado")

    def test_defecto_cerrado_no_se_puede_mover(self):
        d = self._defecto()
        d.cambiar_estado("Resuelto")
        d.cambiar_estado("Cerrado")
        with self.assertRaises(TransicionInvalidaError):
            d.cambiar_estado("Asignado")

    def test_defecto_rechaza_estado_inexistente(self):
        with self.assertRaises(ValidacionError):
            self._defecto().cambiar_estado("Dormido")

    def test_asignar_solo_a_desarrolladores(self):
        d = self._defecto()
        with self.assertRaises(ValidacionError):
            d.asignar_a_desarrollador(AnalistaQA.crear("USR-5", "Ana", "ana@mail.co", "secreta1"))  # type: ignore[arg-type]


if __name__ == "__main__":
    unittest.main()
