# QA-TCMM · Plataforma para la gestión y documentación de casos de prueba

Proyecto de **Gestión de Proyectos de Software** — Corporación Universitaria Iberoamericana.
Autora: Lizeth Valentina Cuta Hernández (código 100225551) · Docente: Ana Mosquera.

QA-TCMM reemplaza las hojas de cálculo con las que las PYMEs colombianas gestionan sus pruebas: casos con requisito y
versiones, ejecución con evidencia, defectos automáticos, notificaciones, trazabilidad y reportes.

## Qué hay en este repositorio

| Entregable | Dónde |
|---|---|
| **Código fuente POO (Python)** | [`src/qa_tcmm/`](src/qa_tcmm) |
| **Pruebas unitarias (75)** | [`tests/`](tests) · resultado en [`docs/evidencias/resultado_pruebas.txt`](docs/evidencias/resultado_pruebas.txt) |
| **Manual técnico** | [`docs/manual_tecnico.md`](docs/manual_tecnico.md) |
| Historias de usuario y criterios de aceptación | [`docs/historias_usuario.md`](docs/historias_usuario.md) |
| Evaluación y refinamiento | [`docs/evaluacion_refinamiento.md`](docs/evaluacion_refinamiento.md) |
| Entregables previos (Actividades 2, ejecución y 4) | [`docs/entregables-previos/`](docs/entregables-previos) |
| Prototipo web de la Actividad 4 (diseño de interfaz) | [`index.html`](index.html) · [GitHub Pages](https://valet-4.github.io/QA-TCMM/) |

## Ejecutar

Requiere Python 3.10+ y no instala dependencias.

```bash
# Windows (PowerShell)
$env:PYTHONPATH="src"; python -m qa_tcmm
# Linux / macOS
PYTHONPATH=src python3 -m qa_tcmm
```

| Rol | Correo | Clave |
|---|---|---|
| Analista QA (crea casos, ejecuta, cierra defectos) | lizeth@qatcmm.co | qa2026 |
| Desarrollador (consulta y corrige defectos) | juan@qatcmm.co | dev2026 |

## Probar

```bash
python -m unittest discover -s tests -v
```

## Historial

```bash
git log --oneline
```
