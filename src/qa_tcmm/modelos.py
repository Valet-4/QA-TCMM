"""Clases del dominio de QA-TCMM.

Implementan el Diagrama de Clases de la Actividad 2:

* ``Persona`` (abstracta) -> ``AnalistaQA`` y ``Desarrollador`` (herencia).
* ``Proyecto`` contiene ``CasoPrueba`` y este se compone de ``PasoPrueba``
  (composición).
* ``EjecucionPrueba`` evalúa un caso y puede generar ``Defecto``.
"""

from __future__ import annotations

import hashlib
import hmac
import os
import re
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from .enumeraciones import (
    EstadoCaso,
    EstadoDefecto,
    Prioridad,
    ResultadoEjecucion,
    Rol,
    Severidad,
    convertir_enum,
)
from .errores import TransicionInvalidaError, ValidacionError

PATRON_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PATRON_REQUISITO = re.compile(r"^[A-Z]{2,3}-\d{1,3}$")
LONGITUD_MINIMA_CLAVE = 6
FORMATO_FECHA = "%Y-%m-%d %H:%M"
ITERACIONES_HASH = 120_000

# Transiciones permitidas en el ciclo de vida de un defecto.
TRANSICIONES_DEFECTO: dict[EstadoDefecto, set[EstadoDefecto]] = {
    EstadoDefecto.ASIGNADO: {EstadoDefecto.EN_CORRECCION, EstadoDefecto.RESUELTO},
    EstadoDefecto.EN_CORRECCION: {EstadoDefecto.ASIGNADO, EstadoDefecto.RESUELTO},
    EstadoDefecto.RESUELTO: {EstadoDefecto.CERRADO, EstadoDefecto.ASIGNADO},
    EstadoDefecto.CERRADO: set(),
}


def texto_obligatorio(valor: Any, nombre_campo: str, maximo: int = 200) -> str:
    """Devuelve ``valor`` sin espacios sobrantes, o falla si está vacío o es muy largo.

    Raises:
        ValidacionError: si no es texto, queda vacío o supera ``maximo`` caracteres.
    """
    if not isinstance(valor, str) or not valor.strip():
        raise ValidacionError(f"{nombre_campo} es obligatorio.")
    limpio = valor.strip()
    if len(limpio) > maximo:
        raise ValidacionError(f"{nombre_campo} no puede superar {maximo} caracteres.")
    return limpio


def ahora() -> str:
    """Fecha y hora actual con el formato usado en todo el sistema."""
    return datetime.now().strftime(FORMATO_FECHA)


def calcular_hash_clave(clave: str, sal: bytes | None = None) -> str:
    """Genera ``sal$hash`` con PBKDF2; la clave nunca se guarda en texto plano."""
    sal = sal if sal is not None else os.urandom(16)
    derivada = hashlib.pbkdf2_hmac("sha256", clave.encode("utf-8"), sal, ITERACIONES_HASH)
    return f"{sal.hex()}${derivada.hex()}"


# ---------------------------------------------------------------- Personas
class Persona(ABC):
    """Usuario de la plataforma (clase abstracta)."""

    def __init__(self, id_persona: str, nombre: str, email: str, clave_hash: str) -> None:
        self.id_persona = texto_obligatorio(id_persona, "El código del usuario", 20)
        self.nombre = texto_obligatorio(nombre, "El nombre", 80)
        email = texto_obligatorio(email, "El correo", 120).lower()
        if not PATRON_EMAIL.match(email):
            raise ValidacionError(f"El correo '{email}' no tiene un formato válido.")
        self.email = email
        self._clave_hash = texto_obligatorio(clave_hash, "La clave", 400)

    @classmethod
    def crear(cls, id_persona: str, nombre: str, email: str, clave: str) -> "Persona":
        """Crea un usuario nuevo a partir de una clave en texto plano.

        Raises:
            ValidacionError: si la clave tiene menos de 6 caracteres.
        """
        if not isinstance(clave, str) or len(clave) < LONGITUD_MINIMA_CLAVE:
            raise ValidacionError(
                f"La clave debe tener al menos {LONGITUD_MINIMA_CLAVE} caracteres."
            )
        return cls(id_persona, nombre, email, calcular_hash_clave(clave))

    @property
    @abstractmethod
    def rol(self) -> Rol:
        """Rol que cumple el usuario."""

    def autenticar(self, email: str, clave: str) -> bool:
        """Indica si el correo y la clave corresponden a este usuario."""
        if not isinstance(email, str) or not isinstance(clave, str):
            return False
        if email.strip().lower() != self.email:
            return False
        sal_hex, hash_hex = self._clave_hash.split("$")
        derivada = hashlib.pbkdf2_hmac(
            "sha256", clave.encode("utf-8"), bytes.fromhex(sal_hex), ITERACIONES_HASH
        )
        return hmac.compare_digest(derivada.hex(), hash_hex)

    def get_nombre(self) -> str:
        """Nombre visible del usuario."""
        return self.nombre

    def a_dict(self) -> dict[str, Any]:
        """Representación serializable (sin la clave en texto plano)."""
        return {
            "tipo": self.rol.name,
            "id": self.id_persona,
            "nombre": self.nombre,
            "email": self.email,
            "clave_hash": self._clave_hash,
        }

    @staticmethod
    def desde_dict(datos: dict[str, Any]) -> "Persona":
        """Reconstruye un objeto ``Persona`` a partir de ``a_dict``."""
        """Reconstruye el usuario del tipo correcto a partir de ``a_dict``."""
        rol = convertir_enum(Rol, datos.get("tipo", ""), "El rol")
        clase = AnalistaQA if rol is Rol.ANALISTA_QA else Desarrollador
        return clase(datos["id"], datos["nombre"], datos["email"], datos["clave_hash"])


class AnalistaQA(Persona):
    """Usuario que diseña casos, ejecuta pruebas y cierra defectos."""

    @property
    def rol(self) -> Rol:
        """Siempre ``Rol.ANALISTA_QA``."""
        return Rol.ANALISTA_QA


class Desarrollador(Persona):
    """Usuario que recibe defectos y los corrige."""

    @property
    def rol(self) -> Rol:
        """Siempre ``Rol.DESARROLLADOR``."""
        return Rol.DESARROLLADOR


# ------------------------------------------------------------------- Casos
class PasoPrueba:
    """Un paso de un caso: acción a realizar y resultado esperado."""

    def __init__(self, numero: int, accion: str, resultado_esperado: str) -> None:
        if not isinstance(numero, int) or numero < 1:
            raise ValidacionError("El número de paso debe ser un entero mayor o igual a 1.")
        self.numero = numero
        self.accion = texto_obligatorio(accion, f"La acción del paso {numero}", 300)
        self.resultado_esperado = texto_obligatorio(
            resultado_esperado, f"El resultado esperado del paso {numero}", 300
        )

    def validar_resultado(self, resultado_obtenido: str) -> bool:
        """Compara el resultado obtenido con el esperado (sin mayúsculas ni espacios extra)."""
        normalizar = lambda t: " ".join(str(t).lower().split())  # noqa: E731
        return normalizar(resultado_obtenido) == normalizar(self.resultado_esperado)

    def a_dict(self) -> dict[str, Any]:
        """Representación serializable a JSON."""
        return {"accion": self.accion, "resultado_esperado": self.resultado_esperado}


class CasoPrueba:
    """Caso de prueba con pasos, requisito asociado e historial de versiones."""

    def __init__(
        self,
        id_caso: str,
        titulo: str,
        requisito: str,
        precondiciones: str,
        prioridad: Prioridad | str,
        pasos: list[tuple[str, str]],
        estado: EstadoCaso | str = EstadoCaso.DISENADO,
        version: int = 1,
        historial: list[dict[str, Any]] | None = None,
    ) -> None:
        self.id_caso = texto_obligatorio(id_caso, "El código del caso", 20)
        self.estado = convertir_enum(EstadoCaso, estado, "El estado")
        self.version = version
        self._asignar_datos(titulo, requisito, precondiciones, prioridad, pasos)
        self.historial: list[dict[str, Any]] = historial or [
            {"version": 1, "fecha": ahora(), "nota": "Creación del caso"}
        ]

    def _asignar_datos(
        self,
        titulo: str,
        requisito: str,
        precondiciones: str,
        prioridad: Prioridad | str,
        pasos: list[tuple[str, str]],
    ) -> None:
        """Valida y asigna los datos editables; no modifica nada si algo falla."""
        titulo = texto_obligatorio(titulo, "El título", 150)
        requisito = texto_obligatorio(requisito, "El requisito asociado", 20).upper()
        if not PATRON_REQUISITO.match(requisito):
            raise ValidacionError(
                f"El requisito '{requisito}' no es válido. Use el formato RF-01."
            )
        precondiciones = texto_obligatorio(precondiciones, "Las precondiciones", 300)
        prioridad = convertir_enum(Prioridad, prioridad, "La prioridad")
        if not pasos:
            raise ValidacionError("El caso debe tener al menos un paso.")
        lista_pasos = [PasoPrueba(i, a, r) for i, (a, r) in enumerate(pasos, start=1)]
        self.titulo, self.requisito = titulo, requisito
        self.precondiciones, self.prioridad = precondiciones, prioridad
        self.pasos = lista_pasos

    def editar(
        self,
        titulo: str,
        requisito: str,
        precondiciones: str,
        prioridad: Prioridad | str,
        pasos: list[tuple[str, str]],
    ) -> None:
        """Modifica el caso, sube la versión y lo devuelve al estado Diseñado."""
        self._asignar_datos(titulo, requisito, precondiciones, prioridad, pasos)
        self.version += 1
        self.estado = EstadoCaso.DISENADO
        self.historial.append(
            {"version": self.version, "fecha": ahora(), "nota": "Modificación del caso"}
        )

    def duplicar(self, nuevo_id: str) -> "CasoPrueba":
        """Crea una copia independiente en versión 1 y estado Diseñado."""
        copia = CasoPrueba(
            nuevo_id,
            f"{self.titulo} (copia)",
            self.requisito,
            self.precondiciones,
            self.prioridad,
            [(p.accion, p.resultado_esperado) for p in self.pasos],
        )
        copia.historial[0]["nota"] = f"Duplicado de {self.id_caso}"
        return copia

    def a_dict(self) -> dict[str, Any]:
        """Representación serializable a JSON."""
        return {
            "id": self.id_caso,
            "titulo": self.titulo,
            "requisito": self.requisito,
            "precondiciones": self.precondiciones,
            "prioridad": self.prioridad.value,
            "pasos": [p.a_dict() for p in self.pasos],
            "estado": self.estado.value,
            "version": self.version,
            "historial": self.historial,
        }

    @staticmethod
    def desde_dict(datos: dict[str, Any]) -> "CasoPrueba":
        """Reconstruye un objeto ``CasoPrueba`` a partir de ``a_dict``."""
        return CasoPrueba(
            datos["id"],
            datos["titulo"],
            datos["requisito"],
            datos["precondiciones"],
            datos["prioridad"],
            [(p["accion"], p["resultado_esperado"]) for p in datos["pasos"]],
            datos["estado"],
            datos["version"],
            datos["historial"],
        )


class Proyecto:
    """Espacio de trabajo que agrupa casos de prueba."""

    def __init__(self, id_proyecto: str, nombre: str, descripcion: str = "") -> None:
        self.id_proyecto = texto_obligatorio(id_proyecto, "El código del proyecto", 20)
        self.nombre = texto_obligatorio(nombre, "El nombre del proyecto", 100)
        self.descripcion = str(descripcion).strip()[:300]
        self.casos: dict[str, CasoPrueba] = {}

    @property
    def total_casos(self) -> int:
        """Cantidad de casos del proyecto (atributo derivado /totalCasosPrueba)."""
        return len(self.casos)

    def agregar_caso(self, caso: CasoPrueba) -> None:
        """Agrega un caso; falla si el código ya existe."""
        if caso.id_caso in self.casos:
            raise ValidacionError(f"Ya existe el caso {caso.id_caso} en el proyecto.")
        self.casos[caso.id_caso] = caso

    def calcular_cobertura(self) -> float:
        """Porcentaje (0 a 100) de casos aprobados; 0 si el proyecto no tiene casos."""
        if not self.casos:
            return 0.0
        aprobados = sum(1 for c in self.casos.values() if c.estado is EstadoCaso.APROBADO)
        return round(aprobados * 100 / len(self.casos), 1)

    def a_dict(self) -> dict[str, Any]:
        """Representación serializable a JSON."""
        return {
            "id": self.id_proyecto,
            "nombre": self.nombre,
            "descripcion": self.descripcion,
            "casos": [c.a_dict() for c in self.casos.values()],
        }

    @staticmethod
    def desde_dict(datos: dict[str, Any]) -> "Proyecto":
        """Reconstruye un objeto ``Proyecto`` a partir de ``a_dict``."""
        proyecto = Proyecto(datos["id"], datos["nombre"], datos.get("descripcion", ""))
        for caso in datos.get("casos", []):
            proyecto.agregar_caso(CasoPrueba.desde_dict(caso))
        return proyecto


# ------------------------------------------------------------- Ejecuciones
@dataclass(frozen=True)
class ResultadoPaso:
    """Resultado de ejecutar un paso: si cumplió y qué se obtuvo."""

    cumple: bool
    obtenido: str = ""


class EjecucionPrueba:
    """Registro de una ejecución de un caso, con el resultado de cada paso."""

    def __init__(
        self,
        id_ejecucion: str,
        id_caso: str,
        version_caso: int,
        id_ejecutor: str,
        resultados: list[ResultadoPaso],
        observaciones: str = "",
        evidencia: str = "",
        fecha: str | None = None,
    ) -> None:
        if not resultados:
            raise ValidacionError("Una ejecución necesita el resultado de al menos un paso.")
        self.id_ejecucion = texto_obligatorio(id_ejecucion, "El código de la ejecución", 20)
        self.id_caso = id_caso
        self.version_caso = version_caso
        self.id_ejecutor = id_ejecutor
        self.resultados = list(resultados)
        self.observaciones = str(observaciones).strip()[:500]
        self.evidencia = str(evidencia).strip()[:200]
        self.fecha = fecha or ahora()
        if self.resultado is ResultadoEjecucion.FALLIDA and not self.observaciones:
            raise ValidacionError("Describe el fallo en las observaciones antes de finalizar.")

    @property
    def resultado(self) -> ResultadoEjecucion:
        """FALLIDA si algún paso no cumple; APROBADA si todos cumplen."""
        if all(r.cumple for r in self.resultados):
            return ResultadoEjecucion.APROBADA
        return ResultadoEjecucion.FALLIDA

    @property
    def primer_paso_fallido(self) -> int | None:
        """Número (desde 1) del primer paso que no cumplió, o ``None``."""
        for numero, r in enumerate(self.resultados, start=1):
            if not r.cumple:
                return numero
        return None

    def a_dict(self) -> dict[str, Any]:
        """Representación serializable a JSON."""
        return {
            "id": self.id_ejecucion,
            "caso": self.id_caso,
            "version_caso": self.version_caso,
            "ejecutor": self.id_ejecutor,
            "resultados": [{"cumple": r.cumple, "obtenido": r.obtenido} for r in self.resultados],
            "observaciones": self.observaciones,
            "evidencia": self.evidencia,
            "fecha": self.fecha,
        }

    @staticmethod
    def desde_dict(datos: dict[str, Any]) -> "EjecucionPrueba":
        """Reconstruye un objeto ``EjecucionPrueba`` a partir de ``a_dict``."""
        return EjecucionPrueba(
            datos["id"],
            datos["caso"],
            datos["version_caso"],
            datos["ejecutor"],
            [ResultadoPaso(r["cumple"], r.get("obtenido", "")) for r in datos["resultados"]],
            datos.get("observaciones", ""),
            datos.get("evidencia", ""),
            datos["fecha"],
        )


class Defecto:
    """Defecto detectado en una ejecución fallida."""

    def __init__(
        self,
        id_defecto: str,
        id_ejecucion: str,
        id_caso: str,
        resumen: str,
        severidad: Severidad | str,
        id_desarrollador: str | None,
        estado: EstadoDefecto | str = EstadoDefecto.ASIGNADO,
        reincidente: bool = False,
    ) -> None:
        self.id_defecto = texto_obligatorio(id_defecto, "El código del defecto", 20)
        self.id_ejecucion = id_ejecucion
        self.id_caso = id_caso
        self.resumen = texto_obligatorio(resumen, "El resumen del defecto", 300)
        self.severidad = convertir_enum(Severidad, severidad, "La severidad")
        self.id_desarrollador = id_desarrollador
        self.estado = convertir_enum(EstadoDefecto, estado, "El estado del defecto")
        self.reincidente = bool(reincidente)

    @property
    def esta_abierto(self) -> bool:
        """Verdadero mientras el defecto no esté cerrado."""
        return self.estado is not EstadoDefecto.CERRADO

    def cambiar_estado(self, nuevo_estado: EstadoDefecto | str) -> None:
        """Mueve el defecto a ``nuevo_estado`` si el flujo lo permite.

        Raises:
            TransicionInvalidaError: si la transición no está permitida.
        """
        nuevo = convertir_enum(EstadoDefecto, nuevo_estado, "El estado del defecto")
        if nuevo not in TRANSICIONES_DEFECTO[self.estado]:
            raise TransicionInvalidaError(
                f"No se puede pasar de '{self.estado.value}' a '{nuevo.value}'."
            )
        self.estado = nuevo

    def asignar_a_desarrollador(self, desarrollador: Desarrollador) -> None:
        """Asigna el defecto a un desarrollador (debe ser del rol Desarrollador)."""
        if not isinstance(desarrollador, Desarrollador):
            raise ValidacionError("Solo se puede asignar un defecto a un Desarrollador.")
        self.id_desarrollador = desarrollador.id_persona

    def a_dict(self) -> dict[str, Any]:
        """Representación serializable a JSON."""
        return {
            "id": self.id_defecto,
            "ejecucion": self.id_ejecucion,
            "caso": self.id_caso,
            "resumen": self.resumen,
            "severidad": self.severidad.value,
            "desarrollador": self.id_desarrollador,
            "estado": self.estado.value,
            "reincidente": self.reincidente,
        }

    @staticmethod
    def desde_dict(datos: dict[str, Any]) -> "Defecto":
        """Reconstruye un objeto ``Defecto`` a partir de ``a_dict``."""
        return Defecto(
            datos["id"],
            datos["ejecucion"],
            datos["caso"],
            datos["resumen"],
            datos["severidad"],
            datos.get("desarrollador"),
            datos["estado"],
            datos.get("reincidente", False),
        )


@dataclass
class Notificacion:
    """Aviso dirigido a un usuario."""

    id_notificacion: int
    id_destinatario: str
    texto: str
    fecha: str = field(default_factory=ahora)
    leida: bool = False

    def a_dict(self) -> dict[str, Any]:
        """Representación serializable a JSON."""
        return {
            "id": self.id_notificacion,
            "para": self.id_destinatario,
            "texto": self.texto,
            "fecha": self.fecha,
            "leida": self.leida,
        }

    @staticmethod
    def desde_dict(datos: dict[str, Any]) -> "Notificacion":
        """Reconstruye un objeto ``Notificacion`` a partir de ``a_dict``."""
        return Notificacion(
            datos["id"], datos["para"], datos["texto"], datos["fecha"], datos["leida"]
        )
