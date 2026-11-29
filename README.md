# Lector+ API

## Entrega 3 — configuración actual

La versión desplegada usa **PostgreSQL/Neon + MongoDB Atlas**, con monitoreo
UptimeRobot. GET y HEAD de `/ready` responden 200 y comprueban ambas bases.
Las secciones de Entrega 2 que siguen se conservan como referencia histórica.

Entregables: [informe PDF](docs/entrega-3/Grupo17-Lector-Entrega3.pdf),
[informe editable](docs/entrega-3/Grupo17-Lector-Entrega3.docx),
[presentación](docs/entrega-3/Grupo17-Lector-Entrega3.pptx) y
[fuente con evidencia](docs/entrega-3/INFORME_ENTREGA_3.md).
El video se realizará por separado.

- **PostgreSQL/Neon:** `socios`, `refresh_tokens`, `ejemplares`, `prestamos`,
  `reservas` y `notificaciones`. SQLAlchemy usa consultas enlazadas; el catálogo
  de consultas SQL usa parámetros `:nombre`, nunca SQL recibido del cliente.
- **MongoDB:** catálogo, reseñas, colecciones y progreso. El espejo de usuarios
  conserva los IDs históricos. Al iniciar, se importan a SQL solo las cuentas
  que todavía no existen; nunca se sobrescriben roles o contraseñas de SQL.
- **Autenticación:** login y refresh devuelven solo `{ user }`; los tokens van
  en cookies HttpOnly. Cada petición autenticada consulta el usuario y su estado
  en SQL. El frontend usa `credentials: 'include'`, sin tokens en localStorage.
- **Archivos:** Cloudflare R2 cuando está configurado; GridFS para archivos
  existentes y como alternativa local.
- **Servicio cloud adicional activo:** UptimeRobot, cada 5 minutos sobre `/ready`,
  con estado UP verificado. R2 no está activado; se conserva como adaptador opcional.

### Inicio local

1. Instalar `requirements.txt` y copiar `.env.example` a `.env`.
2. Con Docker: `docker compose up --build` (MongoDB + PostgreSQL + API).
3. Sin PostgreSQL, solo para desarrollo/pruebas:
   `DATABASE_URL=sqlite+aiosqlite:///./lector_dev.db` y MongoDB local.
4. Iniciar con `uvicorn app.main:app --reload`. El esquema se crea con
   `AUTO_CREATE_SQL=true`; no hay migraciones Alembic versionadas todavía.
5. Para datos demo, ejecutar `python -m app.scripts.seed --keep` y reiniciar la
   API para importar las cuentas a SQL. El seed de Entrega 2 modifica MongoDB,
   no reemplaza las cuentas relacionales existentes.

### Despliegue Render + Neon + R2

- Configurar `DATABASE_URL` con la conexión Neon. Se aceptan
  `postgresql://...?...sslmode=require` y `postgresql+asyncpg://...`.
  **Producción rechaza SQLite.**
- Conservar `MONGO_URI`, `MONGO_DB` y un `JWT_SECRET` privado.
- Configurar `CORS_ORIGINS` con el origen exacto del frontend,
  `COOKIE_SECURE=true` y `COOKIE_SAMESITE=none` para dominios distintos.
  Las mutaciones rechazan los encabezados Origin no autorizados.
- Configurar `R2_ACCOUNT_ID`, `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY` y
  `R2_BUCKET`. Las claves deben permanecer solo en Render, nunca en Git ni
  variables `VITE_*`. La API transmite los archivos desde R2: el bucket puede
  permanecer privado y el lector no requiere CORS de R2.
- Las cookies entre Vercel y Render son de terceros y algunos navegadores las
  bloquean. Para un despliegue estable se recomienda frontend y API bajo el
  mismo dominio registrable o un proxy de API del frontend. El frontend incluye
  ese proxy en `vercel.json`; usar `VITE_API_URL=/api/v1` en Vercel (eliminar o
  reemplazar cualquier valor anterior que apunte directamente a Render).
- `/health` comprueba el proceso; `/ready` comprueba **ambas bases**.
  Verificar además registro, login, inventario, préstamo, devolución,
  notificaciones y subida/lectura de archivos después de desplegar.

### Endpoints nuevos

| Función | Rutas |
|---|---|
| Préstamos | `GET /api/v1/loans/me`, `POST /api/v1/loans`, `POST /api/v1/loans/{id}/return` |
| Disponibilidad | `GET /api/v1/contents/{id}/availability` |
| Inventario (admin) | `GET/POST /api/v1/admin/inventory`, `PATCH/DELETE /api/v1/admin/inventory/{id}` |
| Notificaciones | `GET /api/v1/notifications`, `GET /api/v1/notifications/unread-count`, `PATCH /api/v1/notifications/{id}/read`, `PATCH /api/v1/notifications/read-all` |
| Consultas SQL | `GET /api/v1/queries/sql`, `GET /api/v1/queries/sql/{name}` (ejecución admin) |

Se notifican los préstamos y devoluciones. Las reservas y los avisos programados
de vencimiento aún no tienen un flujo implementado.

Pruebas: `python -m pytest -q` usa MongoDB local en `lector_plus_test` y SQLite
en memoria. Esa base Mongo es exclusiva de tests y se limpia durante la ejecución.
Esto no sustituye las pruebas de concurrencia con PostgreSQL ni las pruebas reales
con R2. Calidad: `python -m ruff check app tests`.

---

API REST para una plataforma de lectura digital construida con **FastAPI + MongoDB**. Incluye autenticación JWT, catálogo, búsqueda full-text, biblioteca personal, reseñas, progreso de lectura, panel administrativo, almacenamiento de PDFs en **GridFS** y **10 consultas MongoDB** demostrables desde Swagger.

> Repositorio backend del proyecto **Plataforma Lector API**. El frontend vive en un repositorio separado (`Frontend`).

## Demo en vivo

| Servicio | URL |
|---|---|
| API | <https://lector-api-k2ak.onrender.com> |
| Swagger UI | <https://lector-api-k2ak.onrender.com/docs> |
| Frontend | <https://frontend-nine-nu-92.vercel.app> |

Credenciales de demostración: `admin@lector.com` / `Admin123!` (admin) y `lector@lector.com` / `Lector123!` (lector).

> El backend corre en el plan free de Render: se suspende tras 15 minutos sin tráfico y la primera petición puede tardar ~50 s.

## Documentación de la Entrega 2

- Informe final: [`docs/entrega-2/Grupo17-plataforma-lector-api.pdf`](docs/entrega-2/Grupo17-plataforma-lector-api.pdf)
- Presentación: [`docs/entrega-2/Grupo17-plataforma-lector-api-entrega2.pptx`](docs/entrega-2/Grupo17-plataforma-lector-api-entrega2.pptx)
- Fuente del informe: [`docs/entrega-2/INFORME_ENTREGA_2.md`](docs/entrega-2/INFORME_ENTREGA_2.md)
- Documento de la Etapa 1: [`docs/entrega-1/Grupo17-plataforma-lector-api-etapa1.pdf`](docs/entrega-1/Grupo17-plataforma-lector-api-etapa1.pdf)

---

## Stack

| Capa | Tecnología |
|---|---|
| Lenguaje | Python 3.12+ |
| Framework | FastAPI + Pydantic v2 |
| Base de datos | MongoDB 7/8/9 (local o Atlas) |
| Driver | PyMongo Async (`AsyncMongoClient`) |
| Autenticación | JWT (PyJWT) + Argon2 (`pwdlib`) |
| Archivos | MongoDB GridFS (`pdfs.files` / `pdfs.chunks`) |
| Rate limiting | SlowAPI |
| Documentación | Swagger UI (`/docs`) + ReDoc (`/redoc`) |
| Calidad | Ruff + Pytest |

---

## Arquitectura

```
app/
├── api/
│   ├── deps.py                 # JWT, usuario actual, RBAC
│   └── v1/
│       ├── router.py
│       └── endpoints/          # auth, users, contents, collections,
│                               # reviews, stats, admin, queries
├── core/                       # config, database, security, errors, rate limit
├── repositories/               # acceso a MongoDB y pipelines de agregación
├── schemas/                    # modelos Pydantic de entrada/salida
├── scripts/
│   ├── indexes.py              # creación idempotente de índices
│   └── seed.py                 # datos demo + PDFs en GridFS
├── services/                   # lógica de negocio
├── utils/                      # serialización, paginación, helper async
└── main.py                     # app FastAPI, CORS, middleware, health checks
```

Flujo: **endpoint → service → repository → MongoDB**. Los endpoints validan con Pydantic, los servicios aplican reglas de negocio y los repositorios contienen las consultas.

### Colecciones

| Colección | Propósito |
|---|---|
| `users` | Usuarios, roles (`reader`/`admin`) y estado |
| `contents` | Catálogo de libros, artículos, tesis, revistas y ensayos |
| `collections` | Biblioteca personal (guardados por usuario) |
| `reviews` | Reseñas y calificaciones (1 por usuario/contenido) |
| `reading_progress` | Progreso de lectura por usuario/contenido |
| `refresh_tokens` | Refresh tokens con revocación y TTL |
| `pdfs.files` / `pdfs.chunks` | PDFs reales almacenados en GridFS |

---

## Las 10 consultas MongoDB

Todas están documentadas en Swagger bajo el tag **Consultas MongoDB** y disponibles en `GET /api/v1/queries`.

| # | Consulta | Endpoint | Operadores principales |
|---|---|---|---|
| 1 | Búsqueda full-text | `GET /api/v1/contents/search?q=algebra` | `$text`, `$meta: textScore`, `$facet` |
| 2 | Catálogo filtrado y paginado | `GET /api/v1/contents?tags=matematicas&type=book` | `$match`, `$in`, `$facet`, `$sort` |
| 3 | Contenidos populares | `GET /api/v1/contents/popular` | `$sort`, `$limit` |
| 4 | Mejor valorados | `GET /api/v1/contents/top-rated?min_reviews=2` | `$group`, `$avg`, `$lookup`, `$unwind` |
| 5 | Agrupados por autor | `GET /api/v1/contents/by-author` | `$group`, `$sum`, `$avg`, `$push` |
| 6 | Estadísticas por etiqueta | `GET /api/v1/stats/tags` | `$unwind`, `$group`, `$avg`, `$sum` |
| 7 | Más guardados | `GET /api/v1/stats/most-saved` | `$group`, `$sum`, `$lookup` |
| 8 | Mi biblioteca | `GET /api/v1/collections/me` | `$match`, `$lookup`, `$facet` |
| 9 | Recomendaciones | `GET /api/v1/collections/me/recommendations` | `$lookup` con pipeline, `$setIntersection`, `$reduce` |
| 10 | Dashboard admin | `GET /api/v1/admin/dashboard` | `$group`, `$dateToString`, `$facet`, `$lookup` |

Los índices que soportan estas consultas se crean automáticamente al arrancar (`app/scripts/indexes.py`): índice de texto con pesos, índices compuestos para filtros, multikey para etiquetas, únicos para guardados/reseñas/progreso y TTL para refresh tokens.

---

## Credenciales demo

| Rol | Correo | Contraseña |
|---|---|---|
| Admin | `admin@lector.com` | `Admin123!` |
| Lector | `lector@lector.com` | `Lector123!` |

El seed crea además 5 lectores, 26 contenidos, 43 reseñas, 37 guardados, 17 progresos y 3 PDFs reales en GridFS.

---

## Ejecución local

### 1. Requisitos

- Python 3.12+
- MongoDB local o una cadena de conexión de MongoDB Atlas

### 2. Instalar dependencias

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# Linux/macOS
source .venv/bin/activate

pip install -r requirements.txt
```

### 3. Configurar variables de entorno

```bash
copy .env.example .env   # Windows
cp .env.example .env     # Linux/macOS
```

Edita `.env` con tu `MONGO_URI` y un `JWT_SECRET` seguro.

### 4. Cargar datos demo

```bash
python -m app.scripts.seed
```

### 5. Arrancar la API

```bash
uvicorn app.main:app --reload --port 8000
```

- Swagger: <http://localhost:8000/docs>
- ReDoc: <http://localhost:8000/redoc>
- Health: <http://localhost:8000/health>
- Readiness (MongoDB): <http://localhost:8000/ready>

### Docker

```bash
docker compose up --build
```

Esto levanta MongoDB y la API. Después ejecuta el seed dentro del contenedor:

```bash
docker compose exec api python -m app.scripts.seed
```

---

## Pruebas

```bash
# Lint y formato
ruff check app tests
ruff format --check app tests

# Tests unitarios e integración
pytest

# Smoke test end-to-end contra una API en ejecución
python tests/smoke_live.py
```

El smoke test verifica 46 comprobaciones: salud, Swagger, autenticación, las 10 consultas, CRUD, GridFS, reseñas, progreso y permisos.

---

## Despliegue gratuito

Arquitectura recomendada:

```
Vercel (React)  ──HTTPS──▶  Render (FastAPI)  ──TLS──▶  MongoDB Atlas M0
```

### MongoDB Atlas (M0 gratis)

1. Crea una cuenta en <https://www.mongodb.com/cloud/atlas/register>.
2. Crea un clúster **M0 Free** en la región más cercana.
3. En **Database Access**, crea un usuario con contraseña (rol `readWriteAnyDatabase` o `readWrite` sobre la base).
4. En **Network Access**, agrega `0.0.0.0/0` (Render no ofrece IP fija en el plan free).
5. En **Connect → Drivers**, copia la cadena `mongodb+srv://...` y añade el nombre de la base: `.../lector_plus?retryWrites=true&w=majority`.

### Render (free)

1. Crea una cuenta en <https://render.com> y conecta GitHub.
2. **New → Blueprint** y selecciona el repositorio `Plataforma-Lector-Api/Backend` (usa `render.yaml`).
3. Configura las variables:
   - `MONGO_URI`: cadena de Atlas.
   - `CORS_ORIGINS`: URL de Vercel, por ejemplo `https://frontend-nine-nu-92.vercel.app`.
   - `JWT_SECRET`: se genera automáticamente con el Blueprint.
4. Tras el primer despliegue, ejecuta el seed desde la consola de Render:

   ```bash
   python -m app.scripts.seed
   ```

5. Verifica `https://lector-api-k2ak.onrender.com/health` y `/docs`.

> El plan free de Render suspende el servicio tras 15 minutos sin tráfico. La primera petición puede tardar ~50 s. Puedes usar UptimeRobot para mantenerlo activo.

### Vercel (frontend)

1. Crea una cuenta en <https://vercel.com> y conecta GitHub.
2. **Add New → Project** y selecciona `Plataforma-Lector-Api/Frontend`.
3. Variable de entorno: `VITE_API_URL=https://lector-api-k2ak.onrender.com/api/v1`.
4. Deploy. Después actualiza `CORS_ORIGINS` en Render con la URL final de Vercel.

---

## Variables de entorno

| Variable | Descripción | Default |
|---|---|---|
| `ENV` | `development` o `production` | `development` |
| `MONGO_URI` | Cadena de conexión de MongoDB | `mongodb://localhost:27017` |
| `MONGO_DB` | Nombre de la base de datos | `lector_plus` |
| `JWT_SECRET` | Secreto para firmar JWT | valor inseguro de desarrollo |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Vida del access token | `60` |
| `REFRESH_TOKEN_EXPIRE_DAYS` | Vida del refresh token | `7` |
| `CORS_ORIGINS` | Orígenes permitidos, separados por coma | `http://localhost:5173` |
| `RATE_LIMIT_ENABLED` | Activa el límite de peticiones | `true` |
| `MAX_PDF_MB` | Tamaño máximo de PDF | `15` |

---

## Endpoints principales

| Método | Ruta | Descripción |
|---|---|---|
| `POST` | `/api/v1/auth/register` | Registro |
| `POST` | `/api/v1/auth/login` | Login y tokens |
| `POST` | `/api/v1/auth/refresh` | Renovar access token |
| `POST` | `/api/v1/auth/logout` | Revocar refresh token |
| `GET` | `/api/v1/auth/me` | Usuario autenticado |
| `GET/PATCH` | `/api/v1/users/me` | Perfil |
| `GET/PUT` | `/api/v1/users/me/progress/{content_id}` | Progreso de lectura |
| `GET` | `/api/v1/contents` | Catálogo filtrado |
| `GET` | `/api/v1/contents/search` | Búsqueda full-text |
| `GET` | `/api/v1/contents/{id}` | Detalle |
| `POST/PATCH/DELETE` | `/api/v1/contents` | CRUD (admin) |
| `POST` | `/api/v1/contents/{id}/file` | Subir PDF (admin) |
| `GET` | `/api/v1/contents/{id}/file` | Leer/descargar PDF |
| `GET/POST/DELETE` | `/api/v1/contents/{id}/reviews` | Reseñas |
| `GET` | `/api/v1/collections/me` | Mi biblioteca |
| `POST/DELETE` | `/api/v1/collections/{content_id}` | Guardar/quitar |
| `GET` | `/api/v1/collections/me/recommendations` | Recomendaciones |
| `GET` | `/api/v1/admin/dashboard` | Dashboard (admin) |
| `GET` | `/api/v1/admin/users` | Usuarios (admin) |
| `GET` | `/api/v1/queries` | Catálogo de las 10 consultas |

La documentación completa e interactiva está en `/docs`.

---

## Seguridad

- Contraseñas con **Argon2**.
- Access tokens de 60 minutos y refresh tokens de 7 días con rotación y revocación.
- Refresh tokens almacenados como hash SHA-256, con índice TTL.
- Autorización por roles (`reader` / `admin`).
- Validación estricta con Pydantic v2.
- Rate limiting en login y endpoints sensibles.
- CORS restringido por variable de entorno.
- PDFs validados por extensión, firma `%PDF-` y tamaño máximo.
- Respuestas de error uniformes con `request_id`.

---

## Flujo de trabajo Git

- `main`: versión estable / producción.
- `feature/*`: nuevas funcionalidades.
- `docs/*`: documentación y entregables.
- Commits con Conventional Commits (`feat:`, `fix:`, `docs:`).
- Cada entrega se cierra con un Pull Request y un tag (`entrega-2` para el código y `entrega-2-final` para los entregables).

---

## Licencia

MIT.
