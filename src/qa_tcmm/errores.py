"""Excepciones propias de QA-TCMM.

Cada tipo de fallo tiene su propia excepción para que la interfaz (consola o
web) pueda mostrar un mensaje claro en lugar de bloquearse.
"""


class QATCMMError(Exception):
    """Clase base de todos los errores controlados del sistema."""


class ValidacionError(QATCMMError, ValueError):
    """Un dato de entrada es inválido (vacío, con formato incorrecto, etc.)."""


class TransicionInvalidaError(ValidacionError):
    """Se intentó un cambio de estado que el flujo no permite."""


class PermisoDenegadoError(QATCMMError):
    """El rol de la sesión actual no puede realizar la acción."""


class NoEncontradoError(QATCMMError):
    """No existe el proyecto, caso, defecto o usuario solicitado."""


class AutenticacionError(QATCMMError):
    """Correo o clave incorrectos, o no hay sesión iniciada."""
