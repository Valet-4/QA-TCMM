"""Punto de entrada: ``python -m qa_tcmm`` (con ``PYTHONPATH=src``)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .consola import ConsolaQA
from .datos_ejemplo import crear_datos_ejemplo
from .errores import QATCMMError
from .repositorio import RepositorioJSON

RUTA_DATOS_PREDETERMINADA = Path("datos") / "qatcmm.json"


def main() -> None:
    """Carga (o crea) los datos y abre la consola."""
    # Evita errores de codificación con los símbolos ✓ y ✗ en consolas de Windows.
    for flujo in (sys.stdout, sys.stderr):
        if hasattr(flujo, "reconfigure"):
            flujo.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(prog="qa_tcmm", description="QA-TCMM: gestión de casos de prueba")
    parser.add_argument("--datos", default=str(RUTA_DATOS_PREDETERMINADA), help="archivo JSON de datos")
    parser.add_argument("--restablecer", action="store_true", help="vuelve a los datos de ejemplo")
    argumentos = parser.parse_args()

    repositorio = RepositorioJSON(argumentos.datos)
    try:
        if argumentos.restablecer or not repositorio.existe():
            gestor = crear_datos_ejemplo()
            repositorio.guardar(gestor)
            print("Se cargaron los datos de ejemplo.")
        else:
            gestor = repositorio.cargar()
    except QATCMMError as error:
        print(f"✗ {error}\nUsa --restablecer para volver a los datos de ejemplo.")
        raise SystemExit(1) from error
    print("Cuentas de ejemplo: lizeth@qatcmm.co / qa2026 (Analista QA) · juan@qatcmm.co / dev2026 (Desarrollador)")
    ConsolaQA(gestor, repositorio).ejecutar()


if __name__ == "__main__":
    main()
