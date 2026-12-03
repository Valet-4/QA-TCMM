"""Persistencia del sistema en un archivo JSON."""

from __future__ import annotations

import json
import os
from pathlib import Path

from .errores import ValidacionError
from .gestor import GestorQA


class RepositorioJSON:
    """Guarda y carga el estado completo de ``GestorQA`` en un archivo JSON."""

    def __init__(self, ruta: str | Path) -> None:
        self.ruta = Path(ruta)

    def existe(self) -> bool:
        """Indica si ya hay un archivo de datos."""
        return self.ruta.is_file()

    def guardar(self, gestor: GestorQA) -> None:
        """Guarda el estado. Escribe en un archivo temporal y lo reemplaza, para no
        dejar el archivo a medias si el programa se interrumpe."""
        self.ruta.parent.mkdir(parents=True, exist_ok=True)
        temporal = self.ruta.with_suffix(self.ruta.suffix + ".tmp")
        temporal.write_text(
            json.dumps(gestor.a_dict(), ensure_ascii=False, indent=2), encoding="utf-8"
        )
        os.replace(temporal, self.ruta)

    def cargar(self) -> GestorQA:
        """Carga el estado guardado.

        Raises:
            ValidacionError: si el archivo no existe, no es JSON válido o está incompleto.
        """
        if not self.existe():
            raise ValidacionError(f"No existe el archivo de datos {self.ruta}.")
        try:
            datos = json.loads(self.ruta.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError) as error:
            raise ValidacionError(f"El archivo de datos no es JSON válido: {error}") from error
        if not isinstance(datos, dict):
            raise ValidacionError("El archivo de datos tiene un formato inesperado.")
        return GestorQA.desde_dict(datos)
