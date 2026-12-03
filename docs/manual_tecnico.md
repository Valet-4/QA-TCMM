# Manual técnico — QA-TCMM (versión 0.3, código orientado a objetos)

Corporación Universitaria Iberoamericana · Ingeniería de Software · Autora: Lizeth Valentina Cuta Hernández (100225551)

## 1. Requisitos y ejecución

- Python 3.10 o superior. **No requiere instalar paquetes** (solo biblioteca estándar).
- Desde la raíz del repositorio:

```bash
# Windows (PowerShell)
$env:PYTHONPATH="src"; python -m qa_tcmm
# Linux / macOS
PYTHONPATH=src python3 -m qa_tcmm
```

Primera vez: se crean los datos de ejemplo en `datos/qatcmm.json`. Para volver a ellos: añadir `--restablecer`.

| Rol | Correo | Clave | Para qué usarlo |
|---|---|---|---|
| Analista QA | lizeth@qatcmm.co | qa2026 | **Crear proyectos, casos, ejecutar y cerrar defectos** |
| Desarrollador | juan@qatcmm.co | dev2026 | Consultar casos y pasar defectos a En corrección / Resuelto |

> El perfil Desarrollador **no crea casos** por diseño (matriz de permisos en `historias_usuario.md`, HU-02). Para probar
> la creación, use la cuenta de Analista QA.

### Pruebas

```bash
python -m unittest discover -s tests -v
```

Resultado esperado: `Ran 75 tests ... OK` (copia en `docs/evidencias/resultado_pruebas.txt`).

## 2. Estructura del repositorio

```
index.html, README.md        Prototipo web de la Actividad 4 (GitHub Pages) y presentación
src/qa_tcmm/
  errores.py                 Excepciones propias
  enumeraciones.py           Rol, Prioridad, EstadoCaso, Severidad, EstadoDefecto...
  modelos.py                 Clases del dominio (diagrama de clases)
  gestor.py                  GestorQA: reglas de negocio y permisos
  repositorio.py             Persistencia JSON
  reportes.py                Interfaz Reportable y ReporteProyecto (CSV / resumen)
  datos_ejemplo.py           Escenario del diagrama de objetos
  consola.py                 Interfaz de consola (un menú por módulo de la interfaz web)
  __main__.py                Punto de entrada
tests/                       75 pruebas unitarias (unittest)
docs/
  manual_tecnico.md          Este documento
  historias_usuario.md       Historias y criterios de aceptación
  evaluacion_refinamiento.md Evaluación y refinamiento del prototipo
  plantilla_uat.md           Formato para pruebas con usuarios
  evidencias/                Resultado de las pruebas
  entregables-previos/       Actividades 2, de ejecución y 4 (continuidad del proyecto)
  prototipo-web/             Capturas del prototipo web
```

## 3. Del diagrama de clases (Actividad 2) al código

| Diagrama UML | Código | Concepto POO |
|---|---|---|
| `Persona` (abstracta) | `modelos.Persona` (`ABC`, propiedad abstracta `rol`) | Abstracción, encapsulamiento (`_clave_hash`) |
| `AnalistaQA`, `Desarrollador` | `modelos.AnalistaQA`, `modelos.Desarrollador` | Herencia y polimorfismo |
| `Proyecto` | `modelos.Proyecto` (`calcular_cobertura`, `total_casos` derivado) | Agregación de casos |
| `CasoPrueba` | `modelos.CasoPrueba` (`editar`, `duplicar`) | Clase con invariantes y versión |
| `PasoPrueba` | `modelos.PasoPrueba` (`validar_resultado`) | **Composición**: los pasos nacen y mueren con el caso |
| `EjecucionPrueba` | `modelos.EjecucionPrueba` (`resultado` calculado) | Atributo derivado |
| `Defecto` | `modelos.Defecto` (`cambiar_estado`, `asignar_a_desarrollador`) | Máquina de estados |
| `«interface» IReportable` | `reportes.Reportable` (`ABC`), `ReporteProyecto` | Interfaz / realización |

Diferencias deliberadas respecto al diagrama: `generarReportePDF()` se sustituyó por `generar_resumen()` y
`exportar_csv()` (ver límites en `evaluacion_refinamiento.md`); `Persona.autenticar` recibe correo y clave y compara
con hash; se agregaron `Notificacion`, `ResultadoPaso` y las enumeraciones.

## 4. Arquitectura

```
Consola (consola.py)  ──►  GestorQA (gestor.py)  ──►  Modelos (modelos.py)
                                │
                                ├──► RepositorioJSON (repositorio.py)
                                └──► ReporteProyecto (reportes.py)
```

- **Consola:** solo lee entradas, llama al gestor y muestra mensajes; no contiene reglas de negocio.
- **GestorQA:** valida permisos (`_requerir_rol`), asigna códigos consecutivos, crea defectos y notificaciones.
- **Modelos:** validan sus propios datos en el constructor; un objeto inválido no llega a existir.
- Las dependencias van en un solo sentido (la consola conoce al gestor, nunca al revés), lo que permite cambiar la
  consola por una interfaz web sin tocar las reglas.

### Flujo de estados

```
Caso:     Diseñado ──ejecución OK──► Aprobado
             ▲ └─────ejecución con falla─► Fallido
             └── editar caso / cerrar defecto ◄──┘

Defecto:  Asignado ⇄ En corrección ──► Resuelto ──(QA)──► Cerrado
              └───────────────────────►   │ └─(QA reabre)─► Asignado
```

## 5. Buenas prácticas aplicadas (lista de verificación de clase)

| Práctica | Cómo se aplica | Dónde verlo |
|---|---|---|
| Nombres claros y convenciones | Clases en `PascalCase`, funciones y variables en `snake_case`, constantes en `MAYUSCULAS`; nombres que dicen su propósito (`calcular_cobertura`, `primer_paso_fallido`) | Todo `src/` |
| Sin duplicación | `texto_obligatorio` y `convertir_enum` validan en un solo lugar; `_asignar_datos` lo comparten el constructor y `editar`; `_requerir_rol` y `_nuevo_codigo` centralizan permisos y numeración | `modelos.py`, `enumeraciones.py`, `gestor.py` |
| Documentación y tipos | Docstrings en módulos, clases y métodos públicos (con `Args`/`Raises` donde aplica) y anotaciones de tipo en parámetros y retornos | Todo `src/` |
| Validaciones y errores | Excepciones propias; `ValidacionError` hereda de `ValueError`. Se rechaza dato vacío, largo excesivo, formato de correo/requisito, enumeraciones fuera de rango, transiciones inválidas, claves cortas | `errores.py`, `modelos.py` |
| Sin fallos silenciosos | Los errores se muestran en consola con «✗» y el programa continúa; los archivos dañados se informan | `consola._ejecutar`, `repositorio.cargar` |
| Entradas inesperadas | Texto donde va un número, opción fuera de lista, fin de entrada (Ctrl+D/Z), archivo JSON dañado | `PruebasConsola`, `PruebasRepositorio` |
| Pruebas unitarias | Casos válidos y de rechazo, ejecutables con `-v` | `tests/` |
| Seguridad básica | Claves con PBKDF2-HMAC-SHA256 y sal, comparación en tiempo constante, mismo mensaje para correo inexistente y clave errónea | `modelos.Persona`, `gestor.iniciar_sesion` |
| Atomicidad | El JSON se escribe a un archivo temporal y se reemplaza | `repositorio.guardar` |

## 6. Ejemplo de sesión (flujo completo)

1. Entrar como `lizeth@qatcmm.co` → **Casos de prueba → Crear caso** (título, requisito `RF-02`, precondiciones, prioridad, pasos).
2. **Ejecución y evidencias** → código del caso → marcar un paso con `n` y describir la falla → se crea `DEF-502` y se notifica al desarrollador.
3. Cerrar sesión, entrar como `juan@qatcmm.co` → **Notificaciones** → **Defectos** → `DEF-502` → `En corrección` → `Resuelto`.
4. Volver como Analista QA → **Defectos** → `DEF-502` → `Cerrado` (el caso queda listo para reprobar).
5. **Reportes → Exportar CSV**.

## 7. Cómo extender

- **Nueva interfaz (web/API):** reutilizar `GestorQA` y `RepositorioJSON`; las reglas ya están fuera de la consola.
- **Base de datos relacional:** implementar un repositorio con la misma interfaz (`guardar`/`cargar`) para reemplazar el JSON.
- **Reporte PDF:** añadir un método en `ReporteProyecto` que implemente la interfaz `Reportable` con una biblioteca de PDF.
