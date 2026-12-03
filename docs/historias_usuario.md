# Historias de usuario y criterios de aceptación — QA-TCMM

Documento solicitado en las tutorías. Cada historia indica el requisito funcional (RF) de la Actividad 4 que
desarrolla, sus criterios de aceptación en formato *Dado / Cuando / Entonces* y la prueba automática que los verifica
(carpeta `tests/`). Los criterios cuantitativos (2 s de carga, 85 % de satisfacción) vienen del documento de
formulación y se validan con usuarios (ver `evaluacion_refinamiento.md`).

**Roles:** Analista QA (diseña, ejecuta y cierra), Desarrollador (corrige defectos), Líder de calidad (consulta
indicadores; en esta versión usa el perfil Analista QA).

**Prioridad (MoSCoW):** M = imprescindible, S = importante, C = deseable.

| ID | Historia | RF | Prioridad |
|---|---|---|---|
| HU-01 | Iniciar sesión | RF-01 | M |
| HU-02 | Limitar acciones por rol | RF-01 | M |
| HU-03 | Crear proyecto y usuarios | RF-02 | S |
| HU-04 | Crear caso de prueba | RF-03 | M |
| HU-05 | Versionar y duplicar casos | RF-04 | S |
| HU-06 | Buscar y filtrar casos | RF-05 | S |
| HU-07 | Ejecutar un caso con evidencia | RF-06, RF-07 | M |
| HU-08 | Registrar defectos automáticamente | RF-08 | M |
| HU-09 | Corregir y cerrar defectos | RF-09 | M |
| HU-10 | Recibir notificaciones | RF-09 | S |
| HU-11 | Ver el panel y la trazabilidad | RF-10, RF-11 | S |
| HU-12 | Exportar reportes | RF-12 | S |
| HU-13 | No perder datos ni bloquearse ante entradas inesperadas | RNF | M |

---

## HU-01 Iniciar sesión
**Como** usuario del equipo de pruebas **quiero** iniciar sesión con mi correo y clave **para** trabajar solo con las
acciones de mi rol.

- **Dado** que existo en el sistema, **cuando** escribo mi correo y clave correctos, **entonces** entro y veo mi nombre y rol.
- **Dado** un correo inexistente o una clave errónea, **cuando** intento entrar, **entonces** recibo el mismo mensaje
  «Correo o clave incorrectos» (no revela cuál falló) y puedo reintentar.
- **Dado** que no inicié sesión, **cuando** intento operar, **entonces** el sistema me pide iniciar sesión.
- Las claves se guardan con PBKDF2 y sal; nunca en texto plano.

*Pruebas:* `PruebasSesion`, `PruebasPersona.test_autentica_*`, `test_la_clave_no_se_guarda_en_texto_plano`,
`PruebasConsola.test_login_incorrecto_*`.

## HU-02 Limitar acciones por rol
**Como** líder de calidad **quiero** que cada rol solo haga lo que le corresponde **para** proteger la trazabilidad.

Matriz de permisos:

| Acción | Analista QA | Desarrollador |
|---|:-:|:-:|
| Consultar panel, casos, defectos, reportes | Sí | Sí |
| Crear proyectos y usuarios | Sí | No |
| Crear, editar, duplicar casos | Sí | No |
| Ejecutar casos | Sí | No |
| Pasar defecto a En corrección / Resuelto | No | Sí (solo los asignados a él) |
| Cerrar o reabrir defecto | Sí | No |

- **Dado** que soy Desarrollador, **cuando** intento crear un caso, **entonces** recibo «Esta acción es solo para el rol
  Analista QA. Tu sesión es de Desarrollador» y no se modifica nada.
- **Dado** que soy Desarrollador, **cuando** inicio sesión, **entonces** el sistema me explica qué puedo hacer en mi perfil.

*Pruebas:* `PruebasPermisos` (5 pruebas), `PruebasConsola.test_el_desarrollador_recibe_un_mensaje_claro_*`.

## HU-03 Crear proyecto y usuarios
**Como** Analista QA **quiero** crear proyectos y agregar usuarios con rol **para** organizar el trabajo del equipo.

- **Dado** un nombre válido, **cuando** creo un proyecto, **entonces** recibe el siguiente código (PRJ-xxxx).
- **Dado** un correo ya registrado (aunque cambien mayúsculas), **cuando** agrego un usuario, **entonces** se rechaza.
- **Dado** un correo sin formato válido, una clave de menos de 6 caracteres o un rol inexistente, **entonces** se rechaza con un mensaje claro.

*Pruebas:* `PruebasUsuariosYReportes.test_no_permite_correos_repetidos`, `test_rol_invalido_*`,
`PruebasPersona.test_rechaza_*`.

## HU-04 Crear caso de prueba
**Como** Analista QA **quiero** crear un caso con pasos y resultado esperado, ligado a un requisito **para** documentar
qué se prueba y por qué.

- **Dado** título, requisito (formato RF-01), precondiciones, prioridad y al menos un paso con resultado esperado,
  **cuando** lo creo, **entonces** queda en estado Diseñado, versión 1, con código consecutivo (TC-104…).
- **Dado** un título vacío, un requisito mal escrito, una prioridad desconocida, ningún paso o un paso sin resultado
  esperado, **cuando** intento crearlo, **entonces** se rechaza explicando el dato y **no se consume** un código.

*Pruebas:* `PruebasCasos.test_crear_caso_valido_*`, `test_un_intento_invalido_no_deja_huecos_*`,
`PruebasPasoYCaso.test_rechaza_*`, `PruebasConsola.test_crear_caso_desde_la_consola`.

## HU-05 Versionar y duplicar casos
**Como** Analista QA **quiero** que al editar un caso se guarde una nueva versión **para** saber qué cambió y cuándo.

- **Dado** un caso existente, **cuando** lo edito con datos válidos, **entonces** sube la versión, vuelve a Diseñado y
  queda una línea en el historial.
- **Dado** datos inválidos, **cuando** intento editarlo, **entonces** el caso queda exactamente como estaba.
- **Cuando** lo duplico, **entonces** obtengo una copia independiente (v1, «(copia)») sin afectar al original.

*Pruebas:* `test_editar_sube_version_*`, `test_editar_con_datos_invalidos_no_modifica_el_caso`,
`test_duplicar_crea_copia_independiente`.

## HU-06 Buscar y filtrar casos
**Como** Analista QA o Desarrollador **quiero** buscar por código, título o requisito y filtrar por estado **para**
encontrar un caso rápido.

- **Dado** un texto, **cuando** busco, **entonces** veo solo los casos que lo contienen (sin importar mayúsculas).
- **Dado** una búsqueda sin coincidencias, **entonces** el sistema lo dice en lugar de mostrar una pantalla vacía.
- **Dado** un estado inexistente, **entonces** se rechaza con la lista de estados válidos.

*Pruebas:* `test_busqueda_por_texto_y_por_estado`, `test_busqueda_con_estado_invalido_*`,
`PruebasConsola.test_texto_en_lugar_de_numero_*`.

## HU-07 Ejecutar un caso con evidencia
**Como** Analista QA **quiero** registrar el resultado de cada paso, observaciones y evidencia **para** dejar prueba
de lo que ocurrió.

- **Dado** que todos los pasos cumplen, **entonces** la ejecución es APROBADA y el caso pasa a Aprobado.
- **Dado** que algún paso no cumple, **entonces** la ejecución es FALLIDA y el caso pasa a Fallido.
- **Dado** una falla sin observaciones, **entonces** se rechaza y no se registra nada.
- **Dado** una cantidad de resultados distinta a la de pasos, un caso inexistente o una severidad inválida, **entonces** se rechaza.

*Pruebas:* `PruebasEjecucionYDefectos` (9 pruebas), `PruebasEjecucionYDefecto` en `test_modelos.py`.

## HU-08 Registrar defectos automáticamente
**Como** Analista QA **quiero** que una ejecución fallida genere el defecto **para** no copiar datos a mano.

- **Cuando** una ejecución falla, **entonces** se crea un defecto (DEF-xxx) ligado a la ejecución y al caso, con la
  severidad elegida, asignado a un desarrollador, y se le notifica.
- **Dado** que el caso ya tuvo un defecto cerrado, **cuando** vuelve a fallar, **entonces** el nuevo defecto se marca
  **reincidente**.

*Pruebas:* `test_ejecucion_fallida_crea_defecto_y_notifica_*`, `test_ciclo_completo_hasta_la_reincidencia`.

## HU-09 Corregir y cerrar defectos
**Como** Desarrollador **quiero** actualizar el estado de mis defectos **para** avisar que ya los corregí; **como**
Analista QA **quiero** cerrarlos tras verificar **para** volver a probar el caso.

- **Dado** un defecto Asignado, **cuando** el desarrollador asignado lo pasa a En corrección o Resuelto, **entonces** cambia y el analista es notificado al quedar Resuelto.
- **Dado** un defecto Resuelto, **cuando** el analista lo cierra, **entonces** el caso vuelve a Diseñado para reprobarse.
- **Dado** un salto no permitido (p. ej. Asignado → Cerrado) o un defecto Cerrado, **entonces** se rechaza.
- **Dado** otro desarrollador distinto al asignado, **entonces** no puede modificarlo.

*Pruebas:* `PruebasEjecucionYDefecto.test_defecto_*`, `test_otro_desarrollador_no_puede_tocar_un_defecto_ajeno`,
`test_el_desarrollador_no_puede_cerrar_defectos`.

## HU-10 Recibir notificaciones
**Como** usuario **quiero** ver avisos de asignaciones y resoluciones **para** no depender del correo.

- **Dado** una asignación o un cambio de estado, **entonces** el destinatario ve el aviso con fecha, más reciente primero.
- **Cuando** los marco como leídos, **entonces** el contador de no leídas vuelve a cero.

*Pruebas:* `test_marcar_notificaciones_leidas`, `test_ejecucion_fallida_crea_defecto_y_notifica_*`.

## HU-11 Ver el panel y la trazabilidad
**Como** líder de calidad **quiero** ver casos por estado, cobertura, defectos abiertos y la relación
requisito → casos → defectos **para** conocer la calidad de la entrega.

- **Entonces** el panel muestra total de casos, casos por estado, cobertura aprobada (%) y defectos abiertos por severidad.
- **Entonces** la matriz marca Fallido si algún caso del requisito falla, Aprobado si todos aprueban y Diseñado en los demás casos, con los defectos abiertos.

*Pruebas:* `test_panel_y_matriz_de_trazabilidad`, `test_cobertura_*`.

## HU-12 Exportar reportes
**Como** Analista QA **quiero** exportar las ejecuciones a CSV **para** compartirlas o abrirlas en Excel.

- **Entonces** el CSV tiene encabezado y una fila por ejecución con su defecto, abre bien en Excel (UTF-8 con BOM) y
  escapa comas y comillas en los títulos.

*Pruebas:* `PruebasReportes` (4 pruebas).

## HU-13 No perder datos ni bloquearse
**Como** usuario **quiero** que el sistema resista datos inesperados **para** poder confiar en él.

- **Dado** un texto donde se espera un número, una opción fuera de la lista o el fin de la entrada, **entonces** el
  programa muestra un mensaje y continúa (o termina con despedida), sin errores sin controlar.
- **Dado** un archivo de datos inexistente, dañado, incompleto o con otro formato, **entonces** se informa el problema
  y se ofrece restablecer los datos de ejemplo.
- Los datos se guardan después de cada cambio y la escritura es atómica (archivo temporal + reemplazo).

*Pruebas:* `PruebasRepositorio` (5), `PruebasConsola` (8).
