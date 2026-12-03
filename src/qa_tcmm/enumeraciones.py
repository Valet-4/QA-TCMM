"""Enumeraciones con los valores permitidos para estados, roles y prioridades."""

from enum import Enum

from .errores import ValidacionError


class Rol(Enum):
    """Rol de un usuario dentro de la plataforma."""

    ANALISTA_QA = "Analista QA"
    DESARROLLADOR = "Desarrollador"


class Prioridad(Enum):
    """Prioridad de un caso de prueba."""

    ALTA = "Alta"
    MEDIA = "Media"
    BAJA = "Baja"


class EstadoCaso(Enum):
    """Estado actual de un caso de prueba."""

    DISENADO = "Diseñado"
    APROBADO = "Aprobado"
    FALLIDO = "Fallido"


class ResultadoEjecucion(Enum):
    """Resultado final de una ejecución."""

    APROBADA = "APROBADA"
    FALLIDA = "FALLIDA"


class Severidad(Enum):
    """Severidad de un defecto."""

    CRITICA = "Crítica"
    ALTA = "Alta"
    MEDIA = "Media"
    BAJA = "Baja"


class EstadoDefecto(Enum):
    """Estado de un defecto a lo largo de su ciclo de vida."""

    ASIGNADO = "Asignado"
    EN_CORRECCION = "En corrección"
    RESUELTO = "Resuelto"
    CERRADO = "Cerrado"


def convertir_enum(tipo_enum: type, valor: "str | Enum", nombre_campo: str) -> Enum:
    """Convierte un texto (o un miembro) al miembro de ``tipo_enum`` que le corresponde.

    Acepta el valor visible ("Alta") o el nombre interno ("ALTA"), sin importar
    mayúsculas.

    Args:
        tipo_enum: Enumeración destino.
        valor: Texto o miembro a convertir.
        nombre_campo: Nombre del campo, usado en el mensaje de error.

    Raises:
        ValidacionError: si el valor no pertenece a la enumeración.
    """
    if isinstance(valor, tipo_enum):
        return valor
    texto = str(valor).strip().lower()
    for miembro in tipo_enum:
        if texto in (miembro.value.lower(), miembro.name.lower()):
            return miembro
    permitidos = ", ".join(m.value for m in tipo_enum)
    raise ValidacionError(f"{nombre_campo}: '{valor}' no es válido. Valores permitidos: {permitidos}.")
