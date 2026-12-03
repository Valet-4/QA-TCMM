"""Utilidades compartidas por las pruebas."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from qa_tcmm.datos_ejemplo import (  # noqa: E402
    CLAVE_DEV, CLAVE_QA, CORREO_DEV, CORREO_QA, crear_datos_ejemplo,
)
from qa_tcmm.modelos import ResultadoPaso  # noqa: E402


class PruebaConDatos(unittest.TestCase):
    """Crea un sistema con los datos de ejemplo antes de cada prueba."""

    def setUp(self) -> None:
        self.gestor = crear_datos_ejemplo()
        self.id_proyecto = "PRJ-2026"

    def como_qa(self) -> None:
        self.gestor.iniciar_sesion(CORREO_QA, CLAVE_QA)

    def como_dev(self) -> None:
        self.gestor.iniciar_sesion(CORREO_DEV, CLAVE_DEV)

    @staticmethod
    def resultados(*cumple: bool) -> list[ResultadoPaso]:
        return [ResultadoPaso(c, "obtenido") for c in cumple]
