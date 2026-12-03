# Evaluación y refinamiento del prototipo — QA-TCMM

Este documento responde a la retroalimentación recibida en la entrega de la Actividad 4 y cierra el ciclo de vida del
prototipo: requisitos → diseño rápido → construcción → **evaluación** → **refinamiento** → entrega.

## 1. Retroalimentación de la docente (evaluación de la versión v0.2)

| # | Observación de la docente | Hallazgo | Causa | Respuesta en la v0.3 |
|---|---|---|---|---|
| E1 | «Se logró ingresar con el rol de desarrollador, pero no fue posible crear un caso de prueba. La interfaz observada presenta principalmente indicadores y reportes.» | Correcto. El perfil Desarrollador solo consulta casos y gestiona defectos; las acciones de creación son del Analista QA. La entrega no explicaba esa regla ni indicaba con qué cuenta probar la creación. | Regla de roles sin documentar y sin mensaje claro; el desarrollador entraba directo a indicadores. | (a) Matriz de permisos documentada (HU-02). (b) Ante un intento no permitido el sistema responde con un mensaje explícito, no con una pantalla vacía. (c) Al iniciar sesión el perfil Desarrollador recibe una explicación de lo que puede hacer. (d) Las instrucciones indican **con qué cuenta crear casos** (Analista QA) y con cuál gestionar defectos. (e) Pruebas automáticas de cada permiso (`PruebasPermisos`). |
| E2 | «No se documentan los resultados de la evaluación ni el refinamiento del prototipo.» | Correcto. La v0.2 solo describía pruebas internas, sin resultados por escenario ni comparación entre versiones. | Documentación incompleta. | Secciones 2, 3 y 4 de este documento, con resultados reales y trazables. |
| E3 | «Tampoco se incluyen las historias de usuario con sus criterios de aceptación, solicitadas durante las tutorías.» | Correcto. | Se pasó de requisitos a construcción sin historias. | `historias_usuario.md`: 13 historias con criterios Dado/Cuando/Entonces, prioridad, requisito (RF) y prueba que las verifica. |

## 2. Resultados de la evaluación automática

Se ejecutó la batería de pruebas unitarias con el comando verificable:

```
python -m unittest discover -s tests -v
```

Resultado completo en `docs/evidencias/resultado_pruebas.txt`: **75 pruebas, 0 fallos, 0 errores.**

| Grupo de pruebas | Qué verifica | Pruebas |
|---|---|:-:|
| Personas y autenticación | Clave con hash, correo válido, clase abstracta, ida y vuelta | 8 |
| Pasos y casos | Validaciones, versión, historial, duplicado | 11 |
| Proyecto | Cobertura y códigos repetidos | 3 |
| Ejecución y defecto (modelo) | Resultado, flujo de estados, transiciones inválidas | 9 |
| Sesión y permisos (gestor) | Sin sesión, mismo mensaje de error, matriz de roles | 8 |
| Casos (gestor) | Numeración sin huecos, búsqueda, edición, duplicado | 6 |
| Ejecución y defectos (gestor) | Aprobada/fallida, reincidencia, defecto ajeno | 9 |
| Usuarios, panel y trazabilidad | Correo repetido, panel, matriz | 4 |
| Persistencia | Ida y vuelta, archivo inexistente, dañado, incompleto | 5 |
| Reportes | CSV, escape de comas y comillas, resumen | 4 |
| Consola | Login erróneo, menú inválido, fin de entrada, errores controlados | 8 |

Cada grupo incluye pruebas de **rechazo** (datos inválidos), no solo de caso feliz.

## 3. Resultados de la evaluación con usuarios (UAT)

La validación con analistas QA reales corresponde a las semanas 10 y 11 del cronograma. **Pendiente de aplicar**: al
momento de este documento no se han registrado sesiones con usuarios, por lo que no se reportan resultados de
satisfacción. La plantilla para registrarlos está en `docs/plantilla_uat.md`; el criterio de aceptación del proyecto
es una satisfacción superior al 85 %.

## 4. Refinamiento: de la v0.2 a la v0.3

| Aspecto | v0.2 (Actividad 4, web) | v0.3 (Actividad 6, código POO) |
|---|---|---|
| Arquitectura | Un solo archivo HTML con funciones sueltas | Paquete `qa_tcmm` con clases del diagrama UML y capas separadas |
| Reglas de negocio | Mezcladas con la interfaz | Concentradas en `GestorQA`; la interfaz solo las invoca |
| Validación | Mensajes emergentes en algunos campos | Excepciones propias (`ValidacionError`, `PermisoDenegadoError`…) en todas las entradas |
| Flujo del defecto | Cualquier estado desde la lista | Transiciones permitidas definidas (Asignado → En corrección → Resuelto → Cerrado) |
| Permisos | Ocultaban botones | Se validan en el servicio: aunque se llame directo, se rechaza |
| Claves | Texto plano en datos de ejemplo | PBKDF2 con sal |
| Persistencia | `localStorage` del navegador | Archivo JSON con escritura atómica y validación al cargar |
| Pruebas | Manuales / Playwright | 75 pruebas unitarias con `unittest` |
| Documentación | Descripción general | Manual técnico, historias de usuario, este documento |
| Control de versiones | Una sola carga de archivos | Historial de commits ordenado |

## 5. Decisiones y límites conocidos

- **Lenguaje:** Python 3 (POO con clases, herencia, clases abstractas, composición, enumeraciones). Se eligió por su
  `unittest` integrado y porque permite ejecutar todo sin instalar dependencias.
- **Interfaz:** esta versión usa consola; los módulos del menú reproducen los de la interfaz web (Panel, Proyectos y
  usuarios, Casos, Ejecución, Defectos, Reportes, Notificaciones). El prototipo web de la Actividad 4 se conserva en
  `index.html` (y en GitHub Pages) como referencia de diseño; **no está conectado** a este código.
- **Evidencia:** se registra el nombre del archivo de evidencia, no su contenido.
- **Reporte PDF:** el diagrama de clases prevé `generarReportePDF()`. En esta versión el reporte es CSV y resumen en
  texto; el PDF queda para una siguiente iteración.
- **Concurrencia:** un solo usuario a la vez sobre un archivo local; no hay servidor multiusuario.
