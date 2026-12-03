"""Datos de ejemplo: el mismo escenario del Diagrama de Objetos (Actividad 2)."""

from __future__ import annotations

from .enumeraciones import Severidad
from .gestor import GestorQA
from .modelos import AnalistaQA, Desarrollador, ResultadoPaso

CORREO_QA = "lizeth@qatcmm.co"
CLAVE_QA = "qa2026"
CORREO_DEV = "juan@qatcmm.co"
CLAVE_DEV = "dev2026"


def crear_datos_ejemplo() -> GestorQA:
    """Crea un sistema con dos usuarios, un proyecto, tres casos y una falla registrada."""
    gestor = GestorQA()
    qa = AnalistaQA.crear("USR-001", "Lizeth Cuta", CORREO_QA, CLAVE_QA)
    dev = Desarrollador.crear("USR-002", "Juan Gil", CORREO_DEV, CLAVE_DEV)
    gestor.personas.update({qa.id_persona: qa, dev.id_persona: dev})
    gestor.contadores["USR"] = 2

    gestor.iniciar_sesion(CORREO_QA, CLAVE_QA)
    proyecto = gestor.crear_proyecto("Módulo Mantenimiento Salud", "Sistema de auditoría de facturación")
    id_proyecto = proyecto.id_proyecto
    gestor.crear_caso(
        id_proyecto, "Verificar cálculo de copago de usuario", "RF-04",
        "Usuario activo en base de datos", "Alta",
        [("Enviar trama XML con servicio liquidado", "Respuesta HTTP 200 con valor calculado"),
         ("Consultar el copago en pantalla", "El valor coincide con la tarifa vigente")],
    )
    gestor.crear_caso(
        id_proyecto, "Rechazar inicio de sesión con clave inválida", "RF-01",
        "Usuario registrado", "Media",
        [("Ingresar correo válido y clave incorrecta", "El sistema muestra el mensaje de error")],
    )
    gestor.crear_caso(
        id_proyecto, "Exportar reporte de auditoría a CSV", "RF-09",
        "Existen ejecuciones registradas", "Baja",
        [("Abrir Reportes y descargar el CSV", "El archivo contiene una fila por ejecución")],
    )
    gestor.ejecutar_caso("TC-102", [ResultadoPaso(True, "Mensaje de error mostrado")])
    gestor.ejecutar_caso(
        "TC-101",
        [ResultadoPaso(True, "HTTP 200 recibido"), ResultadoPaso(False, "Time-out en el servicio web")],
        Severidad.CRITICA,
        "Time-out en el servicio web de liquidación",
        "log_timeout.txt",
    )
    gestor.cerrar_sesion()
    return gestor
