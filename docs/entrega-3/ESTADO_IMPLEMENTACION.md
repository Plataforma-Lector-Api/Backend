# Entrega 3 — seguimiento verificable

Este documento continúa el proyecto Lector+ de las entregas anteriores. No es
un rediseño ni sustituye la pauta del curso.

## Criterios de aceptación

| Requisito | Implementación | Validación pendiente |
|---|---|---|
| API con SQL y NoSQL | FastAPI, PostgreSQL/Neon y MongoDB Atlas | Smoke test real de ambas BD aprobado |
| CRUD backend en SQL | Ejemplares: crear, listar, editar y baja lógica | Smoke test aprobado, incluidos errores 409; falta evidencia para video |
| CRUD backend en NoSQL | Contenidos, reseñas y colecciones existentes | CRUD real de contenidos aprobado; falta evidencia para video |
| Registro y autenticación | Socios SQL, JWT contrastado con SQL, cookies HttpOnly | Registro, login y refresh aprobados en backend; proxy Vercel responde correctamente |
| Mantenedor de cuentas RF03 | POST `/admin/users`, alta desde UI, roles y baja lógica | 34 tests; alta administrativa real API/UI, duplicados y protección de la propia cuenta admin aprobados |
| Inventario/stock | Ejemplares y disponibilidad, bloqueo en PostgreSQL | CRUD visual aprobado; dos solicitudes simultáneas del mismo socio: un 201 y un 409 |
| Préstamos | Solicitud, límite por socio, devolución e historial | API real y recorrido UI de solicitud y devolución aprobados |
| Notificaciones | Creación/devolución, lista y marcas de lectura | API aprobada; campana UI mostró los dos eventos de préstamo/devolución |
| Consultas SQL | Seis consultas con parámetros enlazados | Las seis consultas aprobaron con PostgreSQL real |
| Servicio cloud adicional | UptimeRobot: chequeo cada 5 minutos y correo configurado | Captura del titular confirma UP; GET y HEAD de `/ready` responden 200 en producción |
| Despliegue completo | Render + Vercel + Atlas + Neon + UptimeRobot | Backend, proxy, recorrido UI y monitoreo verificados |
| Git y aportes | Aportes de Byron integrados por PR #2; cinco commits backend y PR #3 integrados | Historial conservado sin alterar autores; integración frontend en PR #3 y #4 |
| Video | Se mantiene pendiente por decisión del usuario | 10–15 min, CRUD real sin cortes y participación de todos |

## Alcance real y límites

- PostgreSQL es la fuente de verdad de autenticación, roles, estado, préstamos,
  ejemplares y notificaciones. Mongo conserva catálogo, reseñas, progreso y
  colecciones; el espejo de usuarios mantiene los IDs históricos.
- Las pruebas locales usan MongoDB de tests y SQLite en memoria. No prueban los
  bloqueos de PostgreSQL. R2 se prueba con un cliente simulado, no con una cuenta real.
- La tabla de reservas existe, pero su flujo y las sanciones del contrato
  preliminar no están implementados. Tampoco los avisos programados de vencimiento.
- El borrado de ejemplares es lógico para conservar el historial de préstamos.
- El backend crea tablas con `create_all`; no hay migraciones Alembic versionadas.
- La documentación y presentación final deben reflejar los modelos realmente
  implementados, no presentar como terminadas las propuestas del contrato preliminar.

## Infraestructura preparada

- Neon: proyecto `lector-plus-entrega-3`, región AWS Oregon, plan Free.
- Render: servicio existente `lector-api`, con `DATABASE_URL` y cookies configuradas.
- Vercel: el frontend incluye proxy `/api/*` al backend; debe usarse
  `VITE_API_URL=/api/v1`. No guardar secretos en variables `VITE_*`.
- R2: no se activó la suscripción; no debe marcarse como integrado en producción.
- Servicio adicional elegido: UptimeRobot gratuito, sin sustituir GridFS.
  Estado UP confirmado por captura del titular; ver [MONITOREO.md](MONITOREO.md).

## Evidencia reproducible de API en producción

Comando ejecutado: `python tests/smoke_entrega3.py https://lector-api-k2ak.onrender.com`.

Resultado: readiness MongoDB + PostgreSQL, login sin tokens en respuesta, CRUD de
contenidos e inventario, registro, refresh, préstamo, errores 409, devolución,
notificaciones y las seis consultas SQL: **OK**.

La prueba crea datos propios identificados como demo, elimina el contenido y da
de baja su ejemplar y cuenta. Conserva el historial relacional por diseño. No
borra ni modifica cuentas o contenidos anteriores a la ejecución.

Prueba adicional del proxy de producción en Vercel: login 200 con cookies y
`/auth/me`, `/loans/me`, `/notifications/unread-count` responden 200 usando la
misma sesión HTTP.

Recorrido visual verificado en el frontend público: login lector, sesión
conservada al recargar, `/mis-prestamos`, `/notificaciones` y lectura real del PDF
«Cien años de soledad» (canvas renderizado, 6 páginas). El navegador no tiene
tokens en localStorage y `document.cookie` no expone la cookie de acceso.
Validación visual administrativa: creación y edición de `UI-E3-CIERRE-01`,
solicitud del préstamo desde el detalle, devolución desde Mis préstamos,
campana con dos avisos y baja del ejemplar. Se comprobó el estado final
`retired`; un timeout al buscar el toast no representó una falla de la baja.

La prueba real adicional de concurrencia envió dos solicitudes del mismo socio:
exactamente una respondió 201 y la otra 409. No es una prueba de carga ni cubre
todos los intercalados de diferentes usuarios.

Informe incremental: [INFORME_ENTREGA_3.md](INFORME_ENTREGA_3.md), con requerimientos,
diagramas, modelos, documentación de API y pendientes explícitos.

## Cierre documental (video separado)

- PDF y DOCX: `Grupo17-Lector-Entrega3.pdf` y `Grupo17-Lector-Entrega3.docx`.
- Presentación: `Grupo17-Lector-Entrega3.pptx`, 17 diapositivas.
- Ocho diagramas renderizados en `figuras/` y fuentes Mermaid dentro del informe.
- Generación reproducible: `generar_entregables.py` y `requirements-docs.txt`.
- Reservas, sanciones y avisos programados se excluyen de los cinco RF originales;
  el adaptador R2 permanece opcional y no activado. No se prometen como funciones.
- El video queda expresamente pendiente por decisión del usuario.

## Rúbrica revisada

`Rubrica_Entrega_3_Video.xlsx`: API real SQL/NoSQL, CRUD en ambas bases, funciones
del proyecto, aportes Git, recorrido completo del frontend y calidad del video.
La presentación además exige requerimientos, casos de uso, secuencias, modelo
relacional, estructura JSON final, documentación API y correcciones previas.
La aprobación de tests no sustituye estas evidencias.
