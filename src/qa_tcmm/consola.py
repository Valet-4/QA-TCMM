"""Interfaz de consola de QA-TCMM.

Cada opción del menú corresponde a un módulo de la interfaz web de la Actividad 4:
Panel, Proyectos y usuarios, Casos de prueba, Ejecución y evidencias, Defectos,
Reportes y Notificaciones. Los errores controlados se muestran como mensajes y
nunca cierran el programa.
"""

from __future__ import annotations

from typing import Callable

from .enumeraciones import EstadoDefecto, Rol
from .errores import QATCMMError
from .gestor import GestorQA
from .modelos import ResultadoPaso
from .reportes import ReporteProyecto
from .repositorio import RepositorioJSON


class _FinEntrada(Exception):
    """Se acabó la entrada (Ctrl+D / Ctrl+Z) o el usuario pidió salir."""


class ConsolaQA:
    """Menú interactivo sobre ``GestorQA``.

    Args:
        gestor: Lógica de negocio.
        repositorio: Donde se guardan los cambios (``None`` para no guardar).
        entrada: Función que lee una línea (se reemplaza en las pruebas).
        salida: Función que muestra una línea (se reemplaza en las pruebas).
    """

    def __init__(
        self,
        gestor: GestorQA,
        repositorio: RepositorioJSON | None = None,
        entrada: Callable[[str], str] = input,
        salida: Callable[[str], None] = print,
    ) -> None:
        self.gestor = gestor
        self.repositorio = repositorio
        self._entrada = entrada
        self._salida = salida
        self.id_proyecto: str | None = None

    # -------------------------------------------------------------- utilidades
    def _decir(self, texto: str = "") -> None:
        self._salida(texto)

    def _leer(self, pregunta: str) -> str:
        try:
            return self._entrada(f"{pregunta}: ").strip()
        except EOFError:
            raise _FinEntrada from None

    def _elegir(self, titulo: str, opciones: list[str], salir: str = "Volver") -> int | None:
        """Muestra opciones numeradas y devuelve el índice elegido (``None`` si es inválido)."""
        self._decir(f"\n== {titulo} ==")
        for numero, texto in enumerate(opciones, start=1):
            self._decir(f"  {numero}. {texto}")
        self._decir(f"  0. {salir}")
        respuesta = self._leer("Elige una opción")
        if respuesta == "0":
            return None
        if respuesta.isdigit() and 1 <= int(respuesta) <= len(opciones):
            return int(respuesta) - 1
        self._decir("✗ Opción no válida. Escribe el número de una opción de la lista.")
        return -1

    def _guardar(self) -> None:
        if self.repositorio is not None:
            self.repositorio.guardar(self.gestor)

    def _ejecutar(self, accion: Callable[[], None]) -> None:
        """Corre una acción mostrando los errores controlados como mensaje."""
        try:
            accion()
        except QATCMMError as error:
            self._decir(f"✗ {error}")
        except ValueError as error:
            self._decir(f"✗ Dato no válido: {error}")

    def _proyecto_activo(self) -> str:
        """Devuelve el proyecto elegido; si no hay ninguno, usa el primero."""
        if self.id_proyecto not in self.gestor.proyectos:
            if not self.gestor.proyectos:
                raise QATCMMError("Aún no hay proyectos. Un Analista QA debe crear uno.")
            self.id_proyecto = next(iter(self.gestor.proyectos))
        return self.id_proyecto

    # ------------------------------------------------------------------ flujo
    def ejecutar(self) -> None:
        """Bucle principal: inicio de sesión y menú. Termina con 'salir' o fin de entrada."""
        self._decir("QA-TCMM · Gestión y documentación de casos de prueba")
        try:
            while True:
                if not self.gestor.hay_sesion:
                    if not self._pantalla_login():
                        return
                else:
                    self._menu_principal()
        except _FinEntrada:
            self._decir("\nHasta pronto.")

    def _pantalla_login(self) -> bool:
        correo = self._leer("\nCorreo (o 'salir')")
        if correo.lower() == "salir":
            self._decir("Hasta pronto.")
            return False
        clave = self._leer("Clave")
        self._ejecutar(lambda: self._iniciar(correo, clave))
        return True

    def _iniciar(self, correo: str, clave: str) -> None:
        usuario = self.gestor.iniciar_sesion(correo, clave)
        self._decir(f"✓ Bienvenida/o {usuario.nombre} ({usuario.rol.value}).")
        if usuario.rol is Rol.DESARROLLADOR:
            self._decir("  Tu perfil consulta casos y actualiza el estado de los defectos que te asignan.")

    def _menu_principal(self) -> None:
        modulos = {
            0: self._panel,
            1: self._proyectos_y_usuarios,
            2: self._casos,
            3: self._ejecucion,
            4: self._defectos,
            5: self._reportes,
            6: self._notificaciones,
        }
        usuario = self.gestor.usuario_actual
        sin_leer = sum(1 for n in self.gestor.notificaciones_de() if not n.leida)
        opciones = [
            "Panel", "Proyectos y usuarios", "Casos de prueba", "Ejecución y evidencias",
            "Defectos", "Reportes", f"Notificaciones ({sin_leer} sin leer)",
        ]
        self._decir(f"\nSesión: {usuario.nombre} · {usuario.rol.value}")
        eleccion = self._elegir("Menú principal", opciones, salir="Cerrar sesión")
        if eleccion is None:
            self.gestor.cerrar_sesion()
            self._decir("Sesión cerrada.")
        elif eleccion >= 0:
            self._ejecutar(modulos[eleccion])

    # ----------------------------------------------------------------- módulos
    def _panel(self) -> None:
        panel = self.gestor.panel(self._proyecto_activo())
        self._decir(f"\nPanel · proyecto {self.id_proyecto}")
        self._decir(f"  Casos: {panel['total_casos']} · Cobertura aprobada: {panel['cobertura']}%")
        self._decir("  Por estado: " + ", ".join(f"{k} {v}" for k, v in panel["casos_por_estado"].items()))
        self._decir(f"  Defectos abiertos: {panel['defectos_abiertos']} "
                    + str({k: v for k, v in panel["abiertos_por_severidad"].items() if v}))

    def _proyectos_y_usuarios(self) -> None:
        eleccion = self._elegir(
            "Proyectos y usuarios", ["Listar proyectos", "Crear proyecto", "Listar usuarios", "Agregar usuario"]
        )
        if eleccion == 0:
            for p in self.gestor.proyectos.values():
                self._decir(f"  {p.id_proyecto} · {p.nombre} · {p.total_casos} casos · {p.calcular_cobertura()}%")
        elif eleccion == 1:
            proyecto = self.gestor.crear_proyecto(self._leer("Nombre"), self._leer("Descripción"))
            self.id_proyecto = proyecto.id_proyecto
            self._guardar()
            self._decir(f"✓ Proyecto {proyecto.id_proyecto} creado.")
        elif eleccion == 2:
            for p in self.gestor.personas.values():
                self._decir(f"  {p.id_persona} · {p.nombre} · {p.email} · {p.rol.value}")
        elif eleccion == 3:
            persona = self.gestor.agregar_usuario(
                self._leer("Nombre"), self._leer("Correo"), self._leer("Clave inicial"),
                self._leer("Rol (Analista QA / Desarrollador)"),
            )
            self._guardar()
            self._decir(f"✓ Usuario {persona.id_persona} agregado.")

    def _casos(self) -> None:
        eleccion = self._elegir(
            "Casos de prueba", ["Buscar y listar", "Crear caso", "Editar caso (nueva versión)", "Duplicar caso", "Ver historial"]
        )
        if eleccion == 0:
            casos = self.gestor.buscar_casos(
                self._proyecto_activo(), self._leer("Texto a buscar (vacío = todos)"),
                self._leer("Estado (vacío = todos)") or None,
            )
            for c in casos:
                self._decir(f"  {c.id_caso} · {c.titulo} · {c.requisito} · {c.prioridad.value} · {c.estado.value} · v{c.version}")
            if not casos:
                self._decir("  Ningún caso coincide con la búsqueda.")
        elif eleccion == 1:
            caso = self.gestor.crear_caso(self._proyecto_activo(), *self._pedir_datos_caso())
            self._guardar()
            self._decir(f"✓ Caso {caso.id_caso} creado.")
        elif eleccion == 2:
            caso = self.gestor.editar_caso(self._leer("Código del caso"), *self._pedir_datos_caso())
            self._guardar()
            self._decir(f"✓ {caso.id_caso} guardado como versión {caso.version}.")
        elif eleccion == 3:
            copia = self.gestor.duplicar_caso(self._leer("Código del caso"))
            self._guardar()
            self._decir(f"✓ Caso duplicado como {copia.id_caso}.")
        elif eleccion == 4:
            _, caso = self.gestor.obtener_caso(self._leer("Código del caso"))
            for h in caso.historial:
                self._decir(f"  v{h['version']} · {h['fecha']} · {h['nota']}")

    def _pedir_datos_caso(self) -> tuple[str, str, str, str, list[tuple[str, str]]]:
        titulo = self._leer("Título")
        requisito = self._leer("Requisito asociado (ej. RF-01)")
        precondiciones = self._leer("Precondiciones")
        prioridad = self._leer("Prioridad (Alta / Media / Baja)")
        pasos: list[tuple[str, str]] = []
        self._decir("Pasos: escribe la acción y el resultado esperado. Deja la acción vacía para terminar.")
        while True:
            accion = self._leer(f"  Paso {len(pasos) + 1} - acción")
            if not accion:
                break
            pasos.append((accion, self._leer(f"  Paso {len(pasos) + 1} - resultado esperado")))
        return titulo, requisito, precondiciones, prioridad, pasos

    def _ejecucion(self) -> None:
        id_caso = self._leer("Código del caso a ejecutar")
        _, caso = self.gestor.obtener_caso(id_caso)
        self._decir(f"{caso.id_caso} · versión {caso.version} · Precondiciones: {caso.precondiciones}")
        resultados: list[ResultadoPaso] = []
        for paso in caso.pasos:
            self._decir(f"  Paso {paso.numero}: {paso.accion} -> esperado: {paso.resultado_esperado}")
            cumple = self._leer_si_no("  ¿Cumple? (s/n)")
            resultados.append(ResultadoPaso(cumple, self._leer("  Resultado obtenido")))
        severidad = self._leer("Severidad si hay falla (Crítica/Alta/Media/Baja)") or "Media"
        observaciones = self._leer("Observaciones (obligatorio si hay falla)")
        evidencia = self._leer("Evidencia (nombre del archivo, opcional)")
        ejecucion, defecto = self.gestor.ejecutar_caso(id_caso, resultados, severidad, observaciones, evidencia)
        self._guardar()
        self._decir(f"✓ {ejecucion.id_ejecucion}: {ejecucion.resultado.value}.")
        if defecto:
            aviso = " (REINCIDENTE)" if defecto.reincidente else ""
            self._decir(f"  Se creó {defecto.id_defecto}{aviso} y se notificó al desarrollador.")

    def _leer_si_no(self, pregunta: str) -> bool:
        while True:
            respuesta = self._leer(pregunta).lower()
            if respuesta in ("s", "si", "sí"):
                return True
            if respuesta in ("n", "no"):
                return False
            self._decir("✗ Responde 's' o 'n'.")

    def _defectos(self) -> None:
        usuario = self.gestor.usuario_actual
        for d in self.gestor.defectos.values():
            marca = " [REINCIDENTE]" if d.reincidente else ""
            self._decir(f"  {d.id_defecto} · {d.resumen} · {d.severidad.value} · {d.estado.value}{marca}")
        if not self.gestor.defectos:
            self._decir("  No hay defectos.")
            return
        if usuario.rol is Rol.DESARROLLADOR:
            validos = f"{EstadoDefecto.EN_CORRECCION.value} / {EstadoDefecto.RESUELTO.value}"
        else:
            validos = f"{EstadoDefecto.CERRADO.value} / {EstadoDefecto.ASIGNADO.value} (reabrir)"
        id_defecto = self._leer("Código del defecto a actualizar (vacío = volver)")
        if id_defecto:
            self.gestor.cambiar_estado_defecto(id_defecto, self._leer(f"Nuevo estado ({validos})"))
            self._guardar()
            self._decir("✓ Estado actualizado.")

    def _reportes(self) -> None:
        reporte = ReporteProyecto(self.gestor, self._proyecto_activo())
        eleccion = self._elegir("Reportes", ["Ver resumen y trazabilidad", "Exportar CSV"])
        if eleccion == 0:
            self._decir(reporte.generar_resumen())
        elif eleccion == 1:
            ruta = self._leer("Archivo de destino (ej. reporte.csv)") or "reporte.csv"
            self._decir(f"✓ Reporte guardado en {reporte.guardar_csv(ruta)}")

    def _notificaciones(self) -> None:
        notificaciones = self.gestor.notificaciones_de()
        for n in notificaciones:
            self._decir(f"  {'  ' if n.leida else '● '}{n.fecha} · {n.texto}")
        if not notificaciones:
            self._decir("  No tienes notificaciones.")
        elif any(not n.leida for n in notificaciones):
            if self._leer_si_no("¿Marcar todas como leídas? (s/n)"):
                self.gestor.marcar_notificaciones_leidas()
                self._guardar()
