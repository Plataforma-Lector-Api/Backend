# Entrega 3 — seguimiento verificable

Este documento continúa el proyecto Lector+ de las entregas anteriores. No es
un rediseño ni sustituye la pauta del curso.

## Criterios de aceptación

| Requisito | Implementación | Validación pendiente |
|---|---|---|
| API con SQL y NoSQL | FastAPI, PostgreSQL/Neon y MongoDB Atlas | Ejecutar peticiones en producción y verificar ambas BD |
| CRUD backend en SQL | Ejemplares: crear, listar, editar y baja lógica | Demostrar cambios en Neon y caso de error |
| CRUD backend en NoSQL | Contenidos, reseñas y colecciones existentes | Revalidar catálogo y CRUD en Atlas tras desplegar |
| Registro y autenticación | Socios SQL, JWT contrastado con SQL, cookies HttpOnly | Login y refresh desde el dominio final del frontend |
| Inventario/stock | Ejemplares y disponibilidad, bloqueo en PostgreSQL | Prueba de concurrencia real y CRUD desde UI |
| Préstamos | Solicitud, límite por socio, devolución e historial | Flujo desde frontend desplegado |
| Notificaciones | Creación/devolución, lista y marcas de lectura | Campana y lectura en producción |
| Consultas SQL | Seis consultas con parámetros enlazados | Ejecutar catálogo con PostgreSQL real |
| Servicio cloud adicional | Adaptador R2, privado y con streaming por API | No activado: requiere suscripción con posibles excedentes |
| Despliegue completo | Render + Vercel + Atlas + Neon | Publicación y smoke test de extremo a extremo |
| Git y aportes | Aportes de Byron integrados por PR #2; cambios backend en preparación | Registrar commits reales sin alterar autores ni reescribir historial |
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

## Rúbrica revisada

`Rubrica_Entrega_3_Video.xlsx`: API real SQL/NoSQL, CRUD en ambas bases, funciones
del proyecto, aportes Git, recorrido completo del frontend y calidad del video.
La presentación además exige requerimientos, casos de uso, secuencias, modelo
relacional, estructura JSON final, documentación API y correcciones previas.
La aprobación de tests no sustituye estas evidencias.
