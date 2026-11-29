# Guion de grabación — Entrega 3 de Lector+

**Grupo 17 · ICI-324**

**Duración objetivo:** 12:50 (rango permitido: 10–15 minutos)

**Integrantes:** Rodrigo Sances (API, SQL, Git y nube) · Byron Thomas Oñate Delgado (frontend, notificaciones, préstamos e inventario)

Fuente de la pauta: `Rubrica_Entrega_3_Video.xlsx` (hoja **Video**), el manual de Byron y `INFORME_ENTREGA_3.md`.

## Reglas que manda la pauta

- La demostración se hace con el **sistema en ejecución real**: API pública, frontend publicado y consolas de BD. No reemplazar operaciones por diapositivas ni capturas.
- **Sin cortes dentro de cada operación del CRUD**. Se puede cortar entre bloques, pero no entre “enviar petición” y “mostrar resultado en la BD”.
- **Todos los integrantes aparecen o narran**: Rodrigo abre y cierra; Byron conduce el bloque de frontend y muestra sus propios commits.
- Entregar un **enlace accesible** (YouTube no listado, Drive u otro) junto con los enlaces a los repositorios.
- No mostrar tokens, cookies con valor, `.env`, contraseñas en claro ni credenciales de Neon/Atlas/R2. La contraseña se escribe en un campo enmascarado.
- No presentar como implementado lo que no lo está: **reservas, sanciones, avisos automáticos de vencimiento ni R2 activo**. Las notificaciones son internas, no correo ni push.

## Mapa rápido contra la rúbrica

| Criterio de la rúbrica | Pts | Minutos del video | Evidencia que debe quedar vista |
|---|---:|---|---|
| API REST con NoSQL y SQL | 15 | 00:35–02:20 y 11:20–12:20 | Swagger ejecutando peticiones reales; `/ready` con ambas BD; `/auth/me` validado en SQL |
| CRUD backend en ambas BD | 20 | 02:20–06:50 | Crear/leer/actualizar/eliminar contenido Mongo y ejemplar SQL, con antes y después; un 404 y un 409 |
| Funcionalidades del objetivo | 20 | 06:50–10:20 | Catálogo, biblioteca, lectura, préstamos, notificaciones, cuentas e inventario, explicando para qué sirven |
| Uso de Git/repositorio | 10 | 10:20–11:20 | PRs mergeados, ramas y `git log --author=...` con aportes reales de ambos |
| Frontend | 25 | 06:50–10:20 | Recorrido continuo y funcional por la interfaz publicada, incluido un caso de error |
| Calidad y comunicación | 10 | Todo el video | Estructura intro–demo–cierre, 12:50, audio claro, zoom legible, ambos integrantes |

## Antes de grabar

1. Abrir y dejar listas estas pestañas, sin falta:
   - PPT: `Grupo17-Lector-Entrega3.pptx` (diapositivas 1, 3 y la de arquitectura).
   - Swagger: <https://lector-api-k2ak.onrender.com/docs>.
   - Frontend: <https://frontend-nine-nu-92.vercel.app>.
   - Consola SQL de Neon (editor de consultas) y consola Documents de Atlas.
   - GitHub: PRs de Backend y Frontend, pestaña *Commits*.
   - UptimeRobot con sesión iniciada, o el archivo `MONITOREO.md` como respaldo.
2. Elegir un sufijo único para los datos demo, por ejemplo `E3-<AAAAMMDD-HHMM>`. Úsalo en títulos y códigos para no chocar con datos anteriores.
3. Tener una sesión de **admin** y otra de **lector** ya iniciadas. Si se graba el login, escribir la contraseña con el campo enmascarado; nunca mostrar el valor en un `.env`, terminal ni captura.
4. En DevTools, si se muestra `Set-Cookie`, ocultar el valor: solo interesa que diga `HttpOnly`, `Secure` y `SameSite`. Nunca abrir *Application > Local Storage* buscando tokens: **no hay tokens en localStorage**.
5. Zoom del navegador al 125–150 %, resolución 1080p, notificaciones del sistema silenciadas y cronómetro visible fuera de pantalla.
6. Ensayar una vez. Si el montaje se pasa de 15:00, recortar el bloque 11:20–12:20, **nunca una operación del CRUD**.

---

## 00:00–00:35 · Apertura

**Habla Rodrigo.** En pantalla: portada del PPT.

> Hola, somos Rodrigo Sances y Byron Thomas Oñate Delgado, Grupo 17 de ICI-324. Presentamos la Entrega 3 de Lector+: continuamos la plataforma de lectura digital que ya veníamos desarrollando, no empezamos un proyecto nuevo.

**Habla Byron.**

> En los próximos trece minutos veremos la API real contra PostgreSQL y MongoDB, el CRUD completo en ambas bases, las funcionalidades del proyecto, el recorrido por la interfaz, los commits de cada integrante y el despliegue en la nube.

---

## 00:35–01:20 · Contexto y arquitectura desplegada

**Habla Rodrigo.** En pantalla: diapositiva de arquitectura del PPT y luego el navegador en `/ready`.

> Elegimos FastAPI porque nos permite tipar y documentar la API automáticamente; React para la interfaz; PostgreSQL/Neon para todo lo que necesita consistencia —usuarios, sesiones, ejemplares, préstamos y notificaciones—; y MongoDB Atlas para el catálogo, reseñas, biblioteca y progreso. Los archivos PDF y EPUB se sirven por la API desde GridFS. Como servicio cloud adicional tenemos UptimeRobot vigilando el endpoint de readiness.

Acción en vivo, sin corte:

```text
GET https://lector-api-k2ak.onrender.com/ready      → 200
HEAD https://lector-api-k2ak.onrender.com/ready     → 200
```

> Fíjense en la respuesta: `mongodb: lector_plus` y `sql: postgresql`. Al principio el monitor daba 405 porque usaba HEAD; agregamos HEAD a los probes y hoy ambas formas responden 200. R2 quedó como adaptador opcional, **no lo presentamos como activado**.

---

## 01:20–02:20 · API REST real con ambas bases

**Habla Rodrigo.** En pantalla: Swagger <https://lector-api-k2ak.onrender.com/docs>.

Ejecutar en vivo, en este orden:

```text
GET  /api/v1/queries/sql        → catálogo de 6 consultas SQL parametrizadas
GET  /api/v1/queries            → catálogo de las 10 consultas MongoDB
POST /api/v1/auth/login         → credencial demo; contraseña en campo enmascarado
GET  /api/v1/auth/me            → usuario leído desde PostgreSQL
GET  /api/v1/contents?limit=5   → catálogo leído desde MongoDB
GET  /api/v1/admin/inventory?limit=5 → ejemplares leídos desde PostgreSQL
```

> La respuesta del login contiene solamente `{ "user": ... }`. Los tokens viajan en cookies HttpOnly y se renuevan por `/auth/refresh`; no hay tokens en `localStorage`. En cada petición autenticada se consulta el rol y el estado vigente en PostgreSQL, así que una cuenta desactivada pierde el acceso aunque tenga una cookie antigua.

Mostrar brevemente el encabezado `Set-Cookie` con el valor tapado y decir:

> Aquí solo queremos ver el atributo HttpOnly, no el valor del token.

---

## 02:20–04:40 · CRUD real en MongoDB (NoSQL)

**Habla Rodrigo.** En pantalla: Swagger y, si está disponible, la colección `contents` de Atlas. Usar el sufijo elegido.

**Antes:** `GET /api/v1/contents?limit=20` o la vista de Documents en Atlas; decir cuántos documentos hay y que el título demo todavía no existe.

**Crear** — `POST /api/v1/contents` (botón *Try it out*):

```json
{
  "title": "Video E3 <SUFIJO>",
  "author": "Grupo 17",
  "type": "book",
  "description": "Creado durante la grabación",
  "tags": ["demo"],
  "status": "published"
}
```

> Respuesta 201 con un `id` de 24 caracteres hexadecimales. Ese `id` viene del ObjectId de MongoDB y la API lo convierte a string para el frontend. Copiar ese valor.

**Leer** — `GET /api/v1/contents/{id}` → mostrar el mismo título, autor y tags.

**Actualizar** — `PATCH /api/v1/contents/{id}`:

```json
{
  "description": "Actualizado durante la grabación",
  "tags": ["demo", "actualizado"]
}
```

> Respuesta 200: cambió la descripción y la lista de etiquetas. En Atlas se ve el mismo documento modificado.

**Eliminar** — `DELETE /api/v1/contents/{id}` → `200` con `{"message":"Contenido eliminado correctamente"}`.

**Después / caso de error:** volver a `GET /api/v1/contents/{id}` → `404 CONTENT_NOT_FOUND`. Si Atlas está abierto, recargar la colección y mostrar que el documento ya no está.

> Cuatro operaciones reales, sin corte dentro de ninguna: crear, leer, actualizar y eliminar, y la comprobación posterior confirma el cambio. El 404 no es un fallo oculto: es la forma en que la API avisa de que el recurso ya no existe.

---

## 04:40–06:50 · CRUD real en PostgreSQL (SQL)

**Habla Rodrigo.** En pantalla: Swagger y el editor SQL de Neon. Copiar de la API un `content_id` de 24 caracteres que **sí exista** (usar un contenido del catálogo, no el que se eliminó arriba).

**Antes** — en Neon:

```sql
SELECT count(*) FROM ejemplares WHERE codigo LIKE 'VIDEO-E3-%';
```

o en Swagger: `GET /api/v1/admin/inventory?content_id=<ID_DEL_CONTENIDO>`.

**Crear** — `POST /api/v1/admin/inventory`:

```json
{
  "content_id": "<ID_DEL_CONTENIDO>",
  "codigo": "VIDEO-E3-<SUFIJO>",
  "ubicacion": "Estante demo"
}
```

> 201 con un ID UUID. El `content_id` se valida contra MongoDB antes de insertar; la fila se guarda en PostgreSQL.

**Leer** — `GET /api/v1/admin/inventory?content_id=<ID_DEL_CONTENIDO>` → aparece el ejemplar nuevo con estado `available`. En Neon, el `SELECT` anterior ahora devuelve 1.

**Actualizar** — `PATCH /api/v1/admin/inventory/{id}`:

```json
{
  "ubicacion": "Estante actualizado",
  "status": "available"
}
```

> 200 con la ubicación cambiada. El estado `loaned` o `reserved` no se puede inventar desde aquí: la API devuelve 409 porque esos estados los gestiona el préstamo.

**Caso de error:** repetir el `POST` con el **mismo código** → `409 COPY_CODE_EXISTS`.

> El código del ejemplar es único. La base lo impide y la API transforma esa violación en un 409 con un mensaje claro, en vez de dejar escapar un error de base de datos.

**Eliminar / baja** — `DELETE /api/v1/admin/inventory/{id}` → 200 `{"message":"Ejemplar dado de baja correctamente"}`.

**Después** — `GET /api/v1/admin/inventory?content_id=<ID_DEL_CONTENIDO>` y en Neon:

```sql
SELECT codigo, estado FROM ejemplares WHERE codigo = 'VIDEO-E3-<SUFIJO>';
```

> La API muestra el estado `retired` y la base guarda `baja`. Es una **baja lógica**: conservamos el historial de préstamos, pero el ejemplar deja de estar disponible.

---

## 06:50–10:20 · Funcionalidades y recorrido completo del frontend

**Habla Byron.** En pantalla: <https://frontend-nine-nu-92.vercel.app>. Rodrigo solo interviene al final para enlazar con el bloque de Git.

### 06:50–07:25 · Catálogo, biblioteca y reseñas

1. Abrir `/catalogo`, buscar por título y aplicar filtros de tipo y etiqueta.
2. Abrir el detalle de un contenido: datos de MongoDB, calificación y botón de guardar.
3. Guardarlo en `/biblioteca` y, si da tiempo, publicar una reseña breve.

> El catálogo y la búsqueda cumplen el primer requerimiento original: encontrar material sin recorrer toda la lista. Guardar en la biblioteca vincula al socio con el contenido y evita duplicados; la reseña alimenta el promedio que se ve en el detalle.

### 07:25–08:20 · Préstamos y notificaciones, con caso de error

1. En el detalle, mostrar la tarjeta de disponibilidad: “X de Y ejemplares disponibles”.
2. Pulsar **Pedir prestado** sin cortar: esperar el toast y ver el préstamo creado.
3. Fijarse en la campana del navbar: el contador de no leídas aumenta.
4. Abrir `/notificaciones`, pulsar **Marcar leída** en el aviso de préstamo y mostrar que el contador baja.
5. Abrir `/mis-prestamos`, ver el préstamo activo y pulsar **Devolver**. Recargar `/notificaciones` y mostrar la notificación de devolución.
6. **Caso de error:** abrir un contenido sin stock y dejar el botón deshabilitado; o repetir `POST /loans` desde Swagger y mostrar `409 LOAN_ALREADY_ACTIVE`.

> Las notificaciones son avisos internos de la plataforma: avisan del préstamo y de la devolución. No son correos ni notificaciones push. El límite es de tres préstamos activos y el plazo es de catorce días. El 409 nos dice que ya existe un préstamo activo del mismo contenido, y la interfaz lo refleja deshabilitando la acción en vez de dejar fallar la petición.

### 08:20–09:10 · Lectura del archivo y progreso

1. Entrar en `/leer/<id>` con un contenido que tenga PDF.
2. Mostrar que el PDF se renderiza y cambiar de página.
3. Volver al detalle o consultar el progreso guardado.

> El archivo no está expuesto como URL pública: se descarga por la API con la cookie de sesión. El progreso de lectura se guarda en MongoDB y se recupera al volver a abrir el contenido.

### 09:10–10:20 · Administración: cuentas e inventario desde la UI

1. Cambiar a la cuenta admin (o abrir una ventana independiente).
2. `/admin/usuarios`: crear una cuenta lectora con el formulario, verla en la tabla y cambiar su rol o estado. Opcional: intentar desactivar la propia cuenta admin → `409 SELF_ADMIN_CHANGE`.
3. `/admin/inventario`: crear un ejemplar demo, editar su ubicación y darlo de baja.
4. Limpieza: deshabilitar la cuenta creada y dejar el ejemplar en baja.

> Esto cierra el mantenedor de cuentas de los requerimientos originales: alta, listado, cambio de rol y baja lógica. El registro público nunca permite pedir rol de administrador; solo el panel admin puede crear cuentas y cambiar roles. Todo lo que creamos aquí es demo y queda deshabilitado o dado de baja al terminar.

---

## 10:20–11:20 · Git, ramas y aportes reales

**Habla Rodrigo; Byron toma la palabra para sus propios commits.** En pantalla: GitHub y una terminal.

```text
https://github.com/Plataforma-Lector-Api/Backend
https://github.com/Plataforma-Lector-Api/Frontend

git log --oneline --decorate -12
git log --author="Byron" --oneline
git log --author="Rodrigo" --oneline
```

> Los cambios entraron por pull request y merge commits. No reescribimos `main`, no usamos `git push --force` y nadie firmó un commit por otra persona.

**Habla Byron, señalando su terminal o la pestaña Commits:**

> Estos son mis commits en el repositorio Frontend: contrato y bitácora, tipos y cliente de notificaciones, centro de notificaciones, préstamos y disponibilidad, inventario administrativo y pruebas. Cada uno pasó `npm run build` antes de subirse. Son los que se ven en la pestaña Commits de GitHub y están asociados a mi cuenta.

> Del lado del backend están los commits de autenticación SQL, inventario, préstamos, notificaciones, consultas y cierre de documentación. En total hay suficientes commits de ambos integrantes para cumplir el mínimo de cinco por persona.

Mostrar rápidamente la lista de PRs mergeados en ambos repositorios y volver al PPT.

---

## 11:20–12:20 · Consultas, monitoreo, evidencia y límites

**Habla Rodrigo.** En pantalla: Swagger, UptimeRobot y la carpeta `docs/entrega-3` en GitHub.

Ejecutar una consulta SQL parametrizada en vivo:

```text
GET /api/v1/queries/sql/loan_counts_by_status   → conteo real de préstamos por estado
```

> Este es un ejemplo de las seis consultas SQL parametrizadas. Las diez consultas MongoDB están documentadas en `/api/v1/queries` y varias se usan en las pantallas del catálogo y las estadísticas. Ninguna consulta toma SQL del cliente: los parámetros van enlazados.

Mostrar el monitor de UptimeRobot en estado **UP**, intervalo de 5 minutos y alerta por correo. Si no se quiere iniciar sesión, abrir `docs/entrega-3/MONITOREO.md`.

> El servicio adicional es UptimeRobot, no R2. El 405 inicial del monitor quedó corregido y hoy comprueba `/ready` cada cinco minutos. No prometemos un SLA; mostramos el estado observable y la evidencia del incidente y su recuperación.

Mostrar los archivos entregables en el repositorio: `Grupo17-Lector-Entrega3.pdf`, `.docx`, `.pptx`, `LEEME_ENTREGA.md`, `INFORME_ENTREGA_3.md` y `ESTADO_IMPLEMENTACION.md`.

> Cerramos con 34 pruebas locales aprobadas, build y lint del frontend correctos, y un smoke test real en producción que incluyó CRUD SQL/NoSQL, registro, login, refresh, préstamo, devolución, notificaciones y dos peticiones concurrentes: una 201 y una 409, con un solo préstamo creado. La API publicada tiene 57 operaciones en 45 rutas.

**Límites que deben decirse en voz alta, para no exagerar:**

> Reservas, sanciones y vencimientos automáticos no formaban parte de los cinco requerimientos funcionales originales y no los presentamos como implementados. Las notificaciones son internas. R2 está implementado como adaptador, pero no está activado ni cobrándose en este proyecto.

---

## 12:20–12:50 · Cierre

**Habla Byron.**

> Recorrimos el sistema completo: descubrir y guardar contenidos, leer el archivo, pedir y devolver préstamos, recibir notificaciones y administrar cuentas e inventario. Todo funcionando en la aplicación publicada, con PostgreSQL y MongoDB respondiendo en vivo.

**Habla Rodrigo.** En pantalla: diapositiva final con enlaces.

> Con esto queda cerrada la parte técnica y documental de la Entrega 3, incluido el video que faltaba. Dejamos el enlace no listado del video y los repositorios en la entrega del aula. Gracias.

Dejar visibles estos enlaces en la última diapositiva o en la descripción:

```text
Frontend:  https://frontend-nine-nu-92.vercel.app
API/Swagger: https://lector-api-k2ak.onrender.com/docs
Readiness: https://lector-api-k2ak.onrender.com/ready
Backend:   https://github.com/Plataforma-Lector-Api/Backend
Frontend:  https://github.com/Plataforma-Lector-Api/Frontend
```

---

## Texto sugerido para la descripción del video

```text
Lector+ — Entrega 3 · Grupo 17 · ICI-324
Participan: Rodrigo Sances y Byron Thomas Oñate Delgado.

Demostración real de la API REST con PostgreSQL/Neon y MongoDB Atlas, CRUD en ambas bases,
préstamos, notificaciones, inventario y recorrido por el frontend. No se muestran tokens
ni credenciales.

Frontend: https://frontend-nine-nu-92.vercel.app
Swagger: https://lector-api-k2ak.onrender.com/docs
Backend: https://github.com/Plataforma-Lector-Api/Backend
Frontend: https://github.com/Plataforma-Lector-Api/Frontend
```

## Checklist final del editor

- [ ] Duración entre 10:00 y 15:00; objetivo 12:50.
- [ ] Ninguna operación del CRUD está cortada entre petición y verificación en la BD.
- [ ] Se ven cuatro operaciones en Mongo y cuatro en PostgreSQL, con antes y después.
- [ ] Se ve al menos un 404 y un 409, con explicación de cómo se manejan.
- [ ] Aparecen o narran Rodrigo y Byron; Byron muestra sus propios commits.
- [ ] El recorrido del frontend es continuo y termina en la devolución o la baja del demo.
- [ ] No aparecen tokens, valores de cookies, contraseñas en claro ni `.env`.
- [ ] Se dice explícitamente que R2 no está activo y que reservas/sanciones quedan fuera de alcance.
- [ ] El enlace publicado tiene permisos para el docente y se entrega junto con los repositorios.
- [ ] Los datos demo creados quedaron eliminados, deshabilitados o dados de baja.
