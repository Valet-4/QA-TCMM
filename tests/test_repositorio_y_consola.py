"""Pruebas de persistencia, reportes y de la consola (incluidas entradas inesperadas)."""

import csv
import io
import tempfile
import unittest
from pathlib import Path

from base import PruebaConDatos
from qa_tcmm.consola import ConsolaQA
from qa_tcmm.errores import ValidacionError
from qa_tcmm.reportes import ReporteProyecto
from qa_tcmm.repositorio import RepositorioJSON


class PruebasRepositorio(PruebaConDatos):
    def setUp(self):
        super().setUp()
        self.carpeta = tempfile.TemporaryDirectory()
        self.addCleanup(self.carpeta.cleanup)
        self.ruta = Path(self.carpeta.name) / "datos" / "qatcmm.json"

    def test_guardar_y_cargar_conserva_todo(self):
        RepositorioJSON(self.ruta).guardar(self.gestor)
        cargado = RepositorioJSON(self.ruta).cargar()
        self.assertEqual(cargado.a_dict(), self.gestor.a_dict())
        cargado.iniciar_sesion("lizeth@qatcmm.co", "qa2026")  # la clave sigue funcionando

    def test_cargar_archivo_inexistente(self):
        with self.assertRaises(ValidacionError):
            RepositorioJSON(self.ruta).cargar()

    def test_cargar_archivo_con_json_danado(self):
        self.ruta.parent.mkdir(parents=True)
        self.ruta.write_text("{ esto no es json", encoding="utf-8")
        with self.assertRaises(ValidacionError):
            RepositorioJSON(self.ruta).cargar()

    def test_cargar_archivo_incompleto(self):
        self.ruta.parent.mkdir(parents=True)
        self.ruta.write_text('{"personas": []}', encoding="utf-8")
        with self.assertRaises(ValidacionError):
            RepositorioJSON(self.ruta).cargar()

    def test_cargar_json_que_no_es_un_objeto(self):
        self.ruta.parent.mkdir(parents=True)
        self.ruta.write_text("[1, 2, 3]", encoding="utf-8")
        with self.assertRaises(ValidacionError):
            RepositorioJSON(self.ruta).cargar()


class PruebasReportes(PruebaConDatos):
    def test_csv_tiene_encabezado_y_una_fila_por_ejecucion(self):
        self.como_qa()
        filas = list(csv.reader(io.StringIO(ReporteProyecto(self.gestor, self.id_proyecto).exportar_csv())))
        self.assertEqual(filas[0][0], "Ejecucion")
        self.assertEqual(len(filas), 3)
        self.assertEqual(filas[2][-1], "DEF-501")

    def test_csv_escapa_comas_y_comillas_del_titulo(self):
        self.como_qa()
        self.gestor.crear_caso(self.id_proyecto, 'Caso "raro", con coma', "RF-05", "P", "Baja", [("a", "b")])
        self.gestor.ejecutar_caso("TC-104", self.resultados(True))
        filas = list(csv.reader(io.StringIO(ReporteProyecto(self.gestor, self.id_proyecto).exportar_csv())))
        self.assertEqual(filas[-1][2], 'Caso "raro", con coma')

    def test_guardar_csv_crea_el_archivo(self):
        self.como_qa()
        with tempfile.TemporaryDirectory() as carpeta:
            destino = ReporteProyecto(self.gestor, self.id_proyecto).guardar_csv(Path(carpeta) / "sub" / "r.csv")
            self.assertTrue(destino.read_text(encoding="utf-8-sig").startswith("Ejecucion"))

    def test_resumen_incluye_trazabilidad(self):
        self.como_qa()
        texto = ReporteProyecto(self.gestor, self.id_proyecto).generar_resumen()
        self.assertIn("RF-04: TC-101 -> Fallido -> 1", texto)


class PruebasConsola(PruebaConDatos):
    def correr(self, *lineas: str) -> str:
        """Ejecuta la consola con las líneas dadas; termina sola al acabarse la entrada."""
        pendientes = iter(lineas)
        salida: list[str] = []

        def entrada(_pregunta: str) -> str:
            try:
                return next(pendientes)
            except StopIteration:
                raise EOFError from None

        ConsolaQA(self.gestor, None, entrada, salida.append).ejecutar()
        return "\n".join(salida)

    def test_login_incorrecto_muestra_error_y_permite_reintentar(self):
        texto = self.correr("lizeth@qatcmm.co", "mala", "lizeth@qatcmm.co", "qa2026", "0", "salir")
        self.assertIn("Correo o clave incorrectos", texto)
        self.assertIn("Bienvenida/o Lizeth Cuta", texto)

    def test_opcion_de_menu_invalida_no_rompe_el_programa(self):
        texto = self.correr("lizeth@qatcmm.co", "qa2026", "99", "abc", "", "0", "salir")
        self.assertEqual(texto.count("Opción no válida"), 3)

    def test_fin_de_entrada_inesperado_termina_con_gracia(self):
        self.assertIn("Hasta pronto", self.correr("lizeth@qatcmm.co"))

    def test_crear_caso_desde_la_consola(self):
        texto = self.correr(
            "lizeth@qatcmm.co", "qa2026", "3", "2", "Validar bloqueo", "RF-02", "Usuario registrado",
            "Alta", "Ingresar clave mala", "Se bloquea", "", "0", "0", "salir",
        )
        self.assertIn("Caso TC-104 creado", texto)

    def test_caso_con_datos_invalidos_muestra_el_error_y_sigue(self):
        texto = self.correr(
            "lizeth@qatcmm.co", "qa2026", "3", "2", "Sin pasos", "RF-02", "Pre", "Alta", "", "0", "salir",
        )
        self.assertIn("al menos un paso", texto)

    def test_el_desarrollador_recibe_un_mensaje_claro_al_intentar_crear(self):
        texto = self.correr(
            "juan@qatcmm.co", "dev2026", "3", "2", "T", "RF-01", "P", "Alta", "a", "b", "", "0", "salir",
        )
        self.assertIn("solo para el rol Analista QA", texto)

    def test_ejecutar_un_caso_con_fallo_desde_la_consola(self):
        texto = self.correr(
            "lizeth@qatcmm.co", "qa2026", "4", "TC-103", "quizas", "n", "no se descarga", "Alta",
            "No descarga el archivo", "", "0", "salir",
        )
        self.assertIn("Responde 's' o 'n'", texto)
        self.assertIn("FALLIDA", texto)
        self.assertIn("DEF-502", texto)

    def test_texto_en_lugar_de_numero_no_rompe_la_busqueda(self):
        texto = self.correr("lizeth@qatcmm.co", "qa2026", "3", "1", "zzz", "", "0", "0", "salir")
        self.assertIn("Ningún caso coincide", texto)


if __name__ == "__main__":
    unittest.main()
