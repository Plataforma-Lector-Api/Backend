# Entrega 3 — archivos y verificación

## Archivos para entregar

1. **Informe:** [Grupo17-Lector-Entrega3.pdf](Grupo17-Lector-Entrega3.pdf).
2. **Presentación:** [Grupo17-Lector-Entrega3.pptx](Grupo17-Lector-Entrega3.pptx).
3. **Editable:** [Grupo17-Lector-Entrega3.docx](Grupo17-Lector-Entrega3.docx).
4. **Fuentes:** [informe Markdown](INFORME_ENTREGA_3.md) y ocho diagramas en `figuras/`.
5. **Guion de grabación:** [GUION_VIDEO_ENTREGA_3.md](GUION_VIDEO_ENTREGA_3.md).

Para ver las diapositivas sin PowerPoint:
[presentación PDF](Grupo17-Lector-Entrega3-Presentacion.pdf).

El video todavía no está grabado; ya hay un guion de 12:50 basado en la
rúbrica `Rubrica_Entrega_3_Video.xlsx`. No se ha subido ningún archivo al aula
ni se afirma una calificación académica.

## Sistema publicado

- Frontend: <https://frontend-nine-nu-92.vercel.app>.
- API y Swagger: <https://lector-api-k2ak.onrender.com/docs>.
- Ambas BD y monitoreo: <https://lector-api-k2ak.onrender.com/ready>.
- Backend: <https://github.com/Plataforma-Lector-Api/Backend>.
- Frontend: <https://github.com/Plataforma-Lector-Api/Frontend>.

PostgreSQL/Neon y Atlas están en uso real. UptimeRobot vigila `/ready` cada
5 minutos y el titular aportó captura UP. El 405 inicial quedó corregido con
soporte GET/HEAD. Los archivos existentes permanecen en GridFS; no hay R2 activo.

## Verificación realizada

- 34 pruebas locales y Ruff sin errores; build TypeScript/Vite y ESLint OK.
- CRUD real de contenidos Mongo y ejemplares SQL, alta administrativa, registro,
  refresh, préstamo/devolución, notificaciones y seis consultas SQL en producción.
- Dos solicitudes concurrentes del mismo socio: un 201 y un 409, un solo préstamo.
- UI: PDF real, inventario crear/editar/baja, préstamo/devolución, campana y alta de cuentas.
- OpenAPI final: 57 operaciones y 45 rutas documentadas; HEAD se oculta del catálogo.

Script de verificación: `python tests/smoke_entrega3.py URL_API`. Genera datos
demo propios, elimina su contenido y deshabilita sus cuentas/ejemplar; conserva
el historial SQL. No ejecutarlo como si fuera una prueba sin escrituras.

## Regenerar los documentos

Desde la raíz del backend:

```powershell
python -m pip install -r docs/entrega-3/requirements-docs.txt
python docs/entrega-3/generar_entregables.py
```

Requiere Arial en Windows o DejaVu Sans en Linux. Genera PNG locales sin
servicios de imágenes externos. El texto y diagramas son fuentes editables;
los diagramas embebidos en PDF/DOCX/PPTX son imágenes renderizadas.

## Alcance y documentos anteriores

La entrega continúa los cinco RF de las etapas anteriores y agrega stock,
préstamos y notificaciones internas. Reservas, sanciones y avisos programados
no forman parte de este cierre y no se anuncian como implementados.

`CONTRATO_API_ENTREGA_3.md` y los planes de contribución son material preliminar.
Para tipos, endpoints y alcance definitivos usar este informe y OpenAPI vivo.
Los informes anteriores se conservan como antecedentes, no como descripción
del esquema actual. El Control 3 es un trabajo distinto: su análisis de carga,
presupuesto y variante requiere el escenario enviado al grupo; no se inventa
esa información en este paquete de Entrega 3.
