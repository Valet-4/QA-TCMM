"""Servicio principal: coordina usuarios, proyectos, ejecuciones y defectos.

``GestorQA`` concentra las reglas de negocio y los permisos por rol, de modo
que la interfaz (consola o web) solo llama a sus métodos.
"""

from __future__ import annotations

from typing import Any

from .enumeraciones import EstadoCaso, EstadoDefecto, ResultadoEjecucion, Rol, Severidad, convertir_enum
from .errores import (
    AutenticacionError,
    NoEncontradoError,
    PermisoDenegadoError,
    ValidacionError,
)
from .modelos import (
    AnalistaQA,
    CasoPrueba,
    Defecto,
    Desarrollador,
    EjecucionPrueba,
    Notificacion,
    Persona,
    Proyecto,
    ResultadoPaso,
)


class GestorQA:
    """Punto de entrada de la lógica de negocio de QA-TCMM."""

    def __init__(self) -> None:
        self.personas: dict[str, Persona] = {}
        self.proyectos: dict[str, Proyecto] = {}
        self.ejecuciones: dict[str, EjecucionPrueba] = {}
        self.defectos: dict[str, Defecto] = {}
        self.notificaciones: list[Notificacion] = []
        self.contadores: dict[str, int] = {"USR": 0, "PRJ": 2025, "TC": 100, "EJ": 887, "DEF": 500, "NT": 0}
        self._id_sesion: str | None = None

    # ------------------------------------------------------------ utilidades
    def _nuevo_codigo(self, prefijo: str) -> str:
        """Genera el siguiente código consecutivo (por ejemplo ``TC-106``)."""
        self.contadores[prefijo] += 1
        ancho = 3 if prefijo != "PRJ" else 4
        return f"{prefijo}-{self.contadores[prefijo]:0{ancho}d}"

    def _notificar(self, id_destinatario: str | None, texto: str) -> None:
        if id_destinatario is None:
            return
        self.contadores["NT"] += 1
        self.notificaciones.append(Notificacion(self.contadores["NT"], id_destinatario, texto))

    def _requerir_rol(self, rol: Rol) -> Persona:
        """Devuelve el usuario de la sesión si tiene ``rol``; si no, falla."""
        usuario = self.usuario_actual
        if usuario.rol is not rol:
            raise PermisoDenegadoError(
                f"Esta acción es solo para el rol {rol.value}. "
                f"Tu sesión es de {usuario.rol.value}."
            )
        return usuario

    def obtener_proyecto(self, id_proyecto: str) -> Proyecto:
        """Busca un proyecto por código.

        Raises:
            NoEncontradoError: si no existe.
        """
        try:
            return self.proyectos[id_proyecto]
        except KeyError:
            raise NoEncontradoError(f"No existe el proyecto '{id_proyecto}'.") from None

    def obtener_caso(self, id_caso: str) -> tuple[Proyecto, CasoPrueba]:
        """Busca un caso en todos los proyectos y devuelve (proyecto, caso).

        Raises:
            NoEncontradoError: si no existe.
        """
        for proyecto in self.proyectos.values():
            if id_caso in proyecto.casos:
                return proyecto, proyecto.casos[id_caso]
        raise NoEncontradoError(f"No existe el caso '{id_caso}'.")

    def obtener_defecto(self, id_defecto: str) -> Defecto:
        """Busca un defecto por código.

        Raises:
            NoEncontradoError: si no existe.
        """
        try:
            return self.defectos[id_defecto]
        except KeyError:
            raise NoEncontradoError(f"No existe el defecto '{id_defecto}'.") from None

    # ---------------------------------------------------------------- sesión
    @property
    def usuario_actual(self) -> Persona:
        """Usuario con sesión iniciada.

        Raises:
            AutenticacionError: si nadie inició sesión.
        """
        if self._id_sesion is None or self._id_sesion not in self.personas:
            raise AutenticacionError("Debes iniciar sesión primero.")
        return self.personas[self._id_sesion]

    @property
    def hay_sesion(self) -> bool:
        """Indica si hay un usuario con sesión iniciada."""
        return self._id_sesion is not None and self._id_sesion in self.personas

    def iniciar_sesion(self, email: str, clave: str) -> Persona:
        """Inicia sesión con correo y clave.

        Raises:
            AutenticacionError: si las credenciales no coinciden. El mensaje es
                el mismo para correo inexistente y clave errónea.
        """
        for persona in self.personas.values():
            if persona.autenticar(email, clave):
                self._id_sesion = persona.id_persona
                return persona
        raise AutenticacionError("Correo o clave incorrectos.")

    def cerrar_sesion(self) -> None:
        """Cierra la sesión actual (no falla si no había una)."""
        self._id_sesion = None

    # ------------------------------------------------- proyectos y usuarios
    def agregar_usuario(self, nombre: str, email: str, clave: str, rol: Rol | str) -> Persona:
        """Crea un usuario nuevo. Solo el Analista QA puede hacerlo.

        Raises:
            PermisoDenegadoError: si la sesión no es de Analista QA.
            ValidacionError: si los datos son inválidos o el correo ya existe.
        """
        self._requerir_rol(Rol.ANALISTA_QA)
        rol = convertir_enum(Rol, rol, "El rol")
        correo = str(email).strip().lower()
        if any(p.email == correo for p in self.personas.values()):
            raise ValidacionError(f"Ya existe un usuario con el correo {correo}.")
        clase = AnalistaQA if rol is Rol.ANALISTA_QA else Desarrollador
        persona = clase.crear(self._nuevo_codigo("USR"), nombre, email, clave)
        self.personas[persona.id_persona] = persona
        return persona

    def crear_proyecto(self, nombre: str, descripcion: str = "") -> Proyecto:
        """Crea un proyecto nuevo. Solo el Analista QA puede hacerlo."""
        self._requerir_rol(Rol.ANALISTA_QA)
        proyecto = Proyecto(self._nuevo_codigo("PRJ"), nombre, descripcion)
        self.proyectos[proyecto.id_proyecto] = proyecto
        return proyecto

    # ------------------------------------------------------------------ casos
    def crear_caso(
        self,
        id_proyecto: str,
        titulo: str,
        requisito: str,
        precondiciones: str,
        prioridad: str,
        pasos: list[tuple[str, str]],
    ) -> CasoPrueba:
        """Crea un caso de prueba en un proyecto. Solo el Analista QA puede hacerlo.

        Los datos se validan antes de consumir un código, así un intento
        inválido no deja huecos en la numeración.
        """
        self._requerir_rol(Rol.ANALISTA_QA)
        proyecto = self.obtener_proyecto(id_proyecto)
        caso = CasoPrueba("TC-000", titulo, requisito, precondiciones, prioridad, pasos)
        caso.id_caso = self._nuevo_codigo("TC")
        caso.historial[0]["nota"] = "Creación del caso"
        proyecto.agregar_caso(caso)
        return caso

    def editar_caso(
        self,
        id_caso: str,
        titulo: str,
        requisito: str,
        precondiciones: str,
        prioridad: str,
        pasos: list[tuple[str, str]],
    ) -> CasoPrueba:
        """Edita un caso y genera una nueva versión. Solo el Analista QA."""
        self._requerir_rol(Rol.ANALISTA_QA)
        _, caso = self.obtener_caso(id_caso)
        caso.editar(titulo, requisito, precondiciones, prioridad, pasos)
        return caso

    def duplicar_caso(self, id_caso: str) -> CasoPrueba:
        """Duplica un caso dentro de su proyecto. Solo el Analista QA."""
        self._requerir_rol(Rol.ANALISTA_QA)
        proyecto, original = self.obtener_caso(id_caso)
        copia = original.duplicar(self._nuevo_codigo("TC"))
        proyecto.agregar_caso(copia)
        return copia

    def buscar_casos(
        self, id_proyecto: str, texto: str = "", estado: EstadoCaso | str | None = None
    ) -> list[CasoPrueba]:
        """Busca casos por código, título o requisito y, opcionalmente, por estado.

        Cualquier rol puede consultar. Una búsqueda sin resultados devuelve una
        lista vacía.
        """
        self.usuario_actual  # exige sesión
        proyecto = self.obtener_proyecto(id_proyecto)
        filtro_estado = convertir_enum(EstadoCaso, estado, "El estado") if estado else None
        buscado = str(texto).strip().lower()
        return [
            c
            for c in proyecto.casos.values()
            if (filtro_estado is None or c.estado is filtro_estado)
            and buscado in f"{c.id_caso} {c.titulo} {c.requisito}".lower()
        ]

    # -------------------------------------------------------------- ejecución
    def ejecutar_caso(
        self,
        id_caso: str,
        resultados: list[ResultadoPaso],
        severidad: Severidad | str = Severidad.MEDIA,
        observaciones: str = "",
        evidencia: str = "",
    ) -> tuple[EjecucionPrueba, Defecto | None]:
        """Registra la ejecución de un caso. Solo el Analista QA.

        Si algún paso falla, el caso queda ``Fallido``, se crea un defecto
        asignado al primer desarrollador y se le notifica. Si el caso ya tuvo un
        defecto cerrado, el nuevo se marca como reincidente.

        Returns:
            La ejecución y el defecto creado (``None`` si todo cumplió).

        Raises:
            ValidacionError: si la cantidad de resultados no coincide con los
                pasos, o si hay fallo sin observaciones.
        """
        analista = self._requerir_rol(Rol.ANALISTA_QA)
        _, caso = self.obtener_caso(id_caso)
        if len(resultados) != len(caso.pasos):
            raise ValidacionError(
                f"El caso {id_caso} tiene {len(caso.pasos)} paso(s) y se recibieron "
                f"{len(resultados)} resultado(s)."
            )
        severidad = convertir_enum(Severidad, severidad, "La severidad")
        ejecucion = EjecucionPrueba(
            "EJ-000", id_caso, caso.version, analista.id_persona, resultados, observaciones, evidencia
        )
        ejecucion.id_ejecucion = self._nuevo_codigo("EJ")
        self.ejecuciones[ejecucion.id_ejecucion] = ejecucion

        if ejecucion.resultado is ResultadoEjecucion.APROBADA:
            caso.estado = EstadoCaso.APROBADO
            return ejecucion, None

        caso.estado = EstadoCaso.FALLIDO
        paso = ejecucion.primer_paso_fallido or 1
        reincidente = any(
            d.id_caso == id_caso and not d.esta_abierto for d in self.defectos.values()
        )
        id_dev = next(
            (p.id_persona for p in self.personas.values() if p.rol is Rol.DESARROLLADOR), None
        )
        defecto = Defecto(
            "DEF-000",
            ejecucion.id_ejecucion,
            id_caso,
            f"Falla en el paso {paso}: {caso.pasos[paso - 1].accion}",
            severidad,
            id_dev,
            reincidente=reincidente,
        )
        defecto.id_defecto = self._nuevo_codigo("DEF")
        self.defectos[defecto.id_defecto] = defecto
        etiqueta = " (reincidente)" if reincidente else ""
        self._notificar(id_dev, f"Se te asignó {defecto.id_defecto}{etiqueta}: {defecto.resumen}")
        return ejecucion, defecto

    # --------------------------------------------------------------- defectos
    def cambiar_estado_defecto(self, id_defecto: str, nuevo_estado: EstadoDefecto | str) -> Defecto:
        """Cambia el estado de un defecto respetando el rol.

        * El Desarrollador asignado puede pasarlo a Asignado, En corrección o Resuelto.
        * El Analista QA puede cerrarlo o reabrirlo (Asignado).

        Al cerrarlo, el caso vuelve a ``Diseñado`` para poder reprobarse.

        Raises:
            PermisoDenegadoError: si el rol o el usuario no corresponde.
            TransicionInvalidaError: si el flujo no permite el cambio.
        """
        usuario = self.usuario_actual
        defecto = self.obtener_defecto(id_defecto)
        nuevo = convertir_enum(EstadoDefecto, nuevo_estado, "El estado del defecto")
        if usuario.rol is Rol.DESARROLLADOR:
            if defecto.id_desarrollador != usuario.id_persona:
                raise PermisoDenegadoError("Solo el desarrollador asignado puede cambiar este defecto.")
            if nuevo is EstadoDefecto.CERRADO:
                raise PermisoDenegadoError("Solo el Analista QA puede cerrar un defecto.")
        defecto.cambiar_estado(nuevo)
        ejecucion = self.ejecuciones[defecto.id_ejecucion]
        if nuevo is EstadoDefecto.RESUELTO:
            self._notificar(
                ejecucion.id_ejecutor,
                f"{defecto.id_defecto} fue resuelto por {usuario.nombre}. "
                f"Ya puedes volver a probar {defecto.id_caso}.",
            )
        if nuevo is EstadoDefecto.CERRADO:
            _, caso = self.obtener_caso(defecto.id_caso)
            caso.estado = EstadoCaso.DISENADO
            self._notificar(defecto.id_desarrollador, f"{defecto.id_defecto} fue cerrado por QA.")
        return defecto

    # ---------------------------------------------------------- notificaciones
    def notificaciones_de(self, id_persona: str | None = None) -> list[Notificacion]:
        """Notificaciones del usuario indicado (o de la sesión), más recientes primero."""
        destino = id_persona or self.usuario_actual.id_persona
        return [n for n in reversed(self.notificaciones) if n.id_destinatario == destino]

    def marcar_notificaciones_leidas(self) -> int:
        """Marca como leídas las de la sesión actual y devuelve cuántas cambió."""
        propias = [n for n in self.notificaciones_de() if not n.leida]
        for notificacion in propias:
            notificacion.leida = True
        return len(propias)

    # --------------------------------------------------------- panel y reportes
    def panel(self, id_proyecto: str) -> dict[str, Any]:
        """Resumen del proyecto: casos por estado, cobertura y defectos abiertos."""
        self.usuario_actual
        proyecto = self.obtener_proyecto(id_proyecto)
        por_estado = {e.value: 0 for e in EstadoCaso}
        for caso in proyecto.casos.values():
            por_estado[caso.estado.value] += 1
        abiertos = [
            d for d in self.defectos.values() if d.esta_abierto and d.id_caso in proyecto.casos
        ]
        return {
            "total_casos": proyecto.total_casos,
            "casos_por_estado": por_estado,
            "cobertura": proyecto.calcular_cobertura(),
            "defectos_abiertos": len(abiertos),
            "abiertos_por_severidad": {
                s.value: sum(1 for d in abiertos if d.severidad is s) for s in Severidad
            },
        }

    def matriz_trazabilidad(self, id_proyecto: str) -> list[dict[str, Any]]:
        """Relaciona cada requisito con sus casos, su estado y sus defectos abiertos."""
        self.usuario_actual
        proyecto = self.obtener_proyecto(id_proyecto)
        por_requisito: dict[str, list[CasoPrueba]] = {}
        for caso in proyecto.casos.values():
            por_requisito.setdefault(caso.requisito, []).append(caso)
        matriz = []
        for requisito in sorted(por_requisito):
            casos = por_requisito[requisito]
            if any(c.estado is EstadoCaso.FALLIDO for c in casos):
                estado = EstadoCaso.FALLIDO
            elif all(c.estado is EstadoCaso.APROBADO for c in casos):
                estado = EstadoCaso.APROBADO
            else:
                estado = EstadoCaso.DISENADO
            ids = {c.id_caso for c in casos}
            matriz.append(
                {
                    "requisito": requisito,
                    "casos": [c.id_caso for c in casos],
                    "estado": estado.value,
                    "defectos_abiertos": sum(
                        1 for d in self.defectos.values() if d.esta_abierto and d.id_caso in ids
                    ),
                }
            )
        return matriz

    # ---------------------------------------------------------- serialización
    def a_dict(self) -> dict[str, Any]:
        """Estado completo del sistema listo para guardarse como JSON."""
        return {
            "contadores": self.contadores,
            "personas": [p.a_dict() for p in self.personas.values()],
            "proyectos": [p.a_dict() for p in self.proyectos.values()],
            "ejecuciones": [e.a_dict() for e in self.ejecuciones.values()],
            "defectos": [d.a_dict() for d in self.defectos.values()],
            "notificaciones": [n.a_dict() for n in self.notificaciones],
        }

    @staticmethod
    def desde_dict(datos: dict[str, Any]) -> "GestorQA":
        """Reconstruye el sistema a partir de ``a_dict``.

        Raises:
            ValidacionError: si faltan secciones o hay datos inválidos.
        """
        try:
            gestor = GestorQA()
            gestor.contadores.update(datos["contadores"])
            for p in datos["personas"]:
                persona = Persona.desde_dict(p)
                gestor.personas[persona.id_persona] = persona
            for p in datos["proyectos"]:
                proyecto = Proyecto.desde_dict(p)
                gestor.proyectos[proyecto.id_proyecto] = proyecto
            for e in datos["ejecuciones"]:
                ejecucion = EjecucionPrueba.desde_dict(e)
                gestor.ejecuciones[ejecucion.id_ejecucion] = ejecucion
            for d in datos["defectos"]:
                defecto = Defecto.desde_dict(d)
                gestor.defectos[defecto.id_defecto] = defecto
            gestor.notificaciones = [Notificacion.desde_dict(n) for n in datos["notificaciones"]]
        except (KeyError, TypeError, AttributeError) as error:
            raise ValidacionError(f"El archivo de datos está incompleto o dañado: {error}") from error
        return gestor
