"""Reportes de un proyecto: exportación CSV y resumen imprimible."""

from __future__ import annotations

import csv
import io
from abc import ABC, abstractmethod
from pathlib import Path

from .gestor import GestorQA

ENCABEZADO_CSV = ["Ejecucion", "Caso", "Titulo", "Fecha", "Resultado", "Analista", "Defecto"]


class Reportable(ABC):
    """Interfaz «IReportable» del diagrama de clases."""

    @abstractmethod
    def exportar_csv(self) -> str:
        """Devuelve el reporte en formato CSV."""

    @abstractmethod
    def generar_resumen(self) -> str:
        """Devuelve el reporte como texto legible (para imprimir o guardar como PDF)."""


class ReporteProyecto(Reportable):
    """Reporte de ejecuciones, defectos y trazabilidad de un proyecto."""

    def __init__(self, gestor: GestorQA, id_proyecto: str) -> None:
        self._gestor = gestor
        self._proyecto = gestor.obtener_proyecto(id_proyecto)

    def _ejecuciones(self) -> list:
        ids_casos = set(self._proyecto.casos)
        return [e for e in self._gestor.ejecuciones.values() if e.id_caso in ids_casos]

    def _defecto_de(self, id_ejecucion: str) -> str:
        for defecto in self._gestor.defectos.values():
            if defecto.id_ejecucion == id_ejecucion:
                return defecto.id_defecto
        return ""

    def exportar_csv(self) -> str:
        """CSV con una fila por ejecución. Escapa comas y comillas de los títulos."""
        salida = io.StringIO()
        escritor = csv.writer(salida, lineterminator="\n")
        escritor.writerow(ENCABEZADO_CSV)
        for ej in self._ejecuciones():
            caso = self._proyecto.casos[ej.id_caso]
            analista = self._gestor.personas.get(ej.id_ejecutor)
            escritor.writerow(
                [
                    ej.id_ejecucion,
                    ej.id_caso,
                    caso.titulo,
                    ej.fecha,
                    ej.resultado.value,
                    analista.nombre if analista else "",
                    self._defecto_de(ej.id_ejecucion),
                ]
            )
        return salida.getvalue()

    def guardar_csv(self, ruta: str | Path) -> Path:
        """Guarda el CSV en ``ruta`` (UTF-8 con BOM, para que Excel lea las tildes)."""
        destino = Path(ruta)
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(self.exportar_csv(), encoding="utf-8-sig")
        return destino

    def generar_resumen(self) -> str:
        """Texto con indicadores y matriz de trazabilidad."""
        panel = self._gestor.panel(self._proyecto.id_proyecto)
        lineas = [
            f"REPORTE DE CALIDAD - {self._proyecto.nombre} ({self._proyecto.id_proyecto})",
            f"Casos: {panel['total_casos']} | Cobertura aprobada: {panel['cobertura']}% "
            f"| Defectos abiertos: {panel['defectos_abiertos']}",
            "Estado de los casos: "
            + ", ".join(f"{k} {v}" for k, v in panel["casos_por_estado"].items()),
            "",
            "Trazabilidad (requisito -> casos -> estado -> defectos abiertos):",
        ]
        for fila in self._gestor.matriz_trazabilidad(self._proyecto.id_proyecto):
            lineas.append(
                f"  {fila['requisito']}: {', '.join(fila['casos'])} -> {fila['estado']} "
                f"-> {fila['defectos_abiertos']}"
            )
        return "\n".join(lineas)
