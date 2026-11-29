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
| Inventario/stock | Ejemplares y disponibilidad, bloqueo en PostgreSQL | Prueba de concurrencia real y CRUD desde UI |
| Préstamos | Solicitud, límite por socio, devolución e historial | Solicitud, duplicado 409, historial y devolución aprobados en API real; revisar recorrido UI |
| Notificaciones | Creación/devolución, lista y marcas de lectura | Contador, lista y lectura aprobados en API real; revisar campana UI |
| Consultas SQL | Seis consultas con parámetros enlazados | Las seis consultas aprobaron con PostgreSQL real |
| Servicio cloud adicional | Adaptador R2, privado y con streaming por API | No activado: requiere suscripción con posibles excedentes |
| Despliegue completo | Render + Vercel + Atlas + Neon | Backend publicado y proxy verificado; recorrido UI y servicio adicional pendientes |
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
La edición de inventario se incorporó después por PR #4; su validación visual
final sigue pendiente.

## Rúbrica revisada

`Rubrica_Entrega_3_Video.xlsx`: API real SQL/NoSQL, CRUD en ambas bases, funciones
del proyecto, aportes Git, recorrido completo del frontend y calidad del video.
La presentación además exige requerimientos, casos de uso, secuencias, modelo
relacional, estructura JSON final, documentación API y correcciones previas.
La aprobación de tests no sustituye estas evidencias.
