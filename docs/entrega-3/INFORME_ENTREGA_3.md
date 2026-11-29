# Lector+ — Informe incremental de Entrega 3

**Grupo 17 · ICI-324**  
**Estado:** implementación principal desplegada y probada, con monitoreo
UptimeRobot operativo según captura del titular y comprobación directa de la API.
Documentación y presentación acompañan este informe. El video se trabajará
por separado, por decisión del usuario; no se incluye en este cierre técnico.

## 1. Introducción y continuidad

Lector+ permite descubrir, guardar, reseñar y leer libros, artículos, tesis,
revistas y ensayos. La Etapa 1 definió el problema y el modelo relacional; la
Entrega 2 implementó catálogo, biblioteca, reseñas, lectura y progreso sobre
MongoDB. La Entrega 3 **continúa esa aplicación**, sin sustituir sus pantallas,
sus datos históricos ni los aportes de sus integrantes.

La ampliación agrega persistencia relacional efectiva para cuentas, sesiones,
ejemplares, préstamos y notificaciones. El catálogo y los flujos documentales
permanecen en MongoDB. Ambas bases se consultan desde la misma API REST y se
consumen desde el frontend existente.

### 1.1 Tecnologías y justificación

| Componente | Tecnología | Justificación |
|---|---|---|
| API | FastAPI, Pydantic, Python | Mantiene la arquitectura anterior y genera OpenAPI desde el código |
| Persistencia relacional | PostgreSQL en Neon, SQLAlchemy y asyncpg | Transacciones, integridad referencial y bloqueo de filas para préstamos |
| Persistencia documental | MongoDB Atlas, PyMongo Async | Conserva catálogo, etiquetas embebidas, reseñas, progreso y agregaciones |
| Frontend | React, TypeScript, Vite, TanStack Query | Reutiliza la interfaz y actualiza disponibilidad, préstamos y campana |
| Identidad | Argon2, JWT y cookies HttpOnly | Contraseñas hasheadas y tokens no accesibles desde JavaScript |
| Archivos activos | GridFS, react-pdf y epubjs | Conserva los PDF/EPUB anteriores y su lectura autenticada |
| Archivos propuestos | Cloudflare R2 mediante boto3 | Adaptador implementado; servicio todavía no activado por su suscripción |
| Despliegue | Render y Vercel | Conserva los dominios existentes y agrega proxy de API del mismo origen |
| Monitoreo | UptimeRobot gratuito | Monitor `/ready` cada 5 minutos, correo configurado y estado UP observado en captura del titular |

### 1.2 Alcance real

Implementado: registro, login, refresh, logout, perfil, catálogo, búsqueda,
biblioteca, recomendaciones, reseñas, lector PDF/EPUB, progreso, administración,
inventario, disponibilidad, préstamos, devoluciones y notificaciones internas
de creación/devolución de préstamos.

No implementado: flujo de reservas, sanciones, pagos, correo transaccional,
notificaciones push y avisos automáticos de vencimiento. La tabla `reservas`
es una preparación del esquema, no una funcionalidad terminada. R2 está
implementado como adaptador, pero **no integrado en producción**.

## 2. Requerimientos y trazabilidad

Los RF/RNF originales permanecen en los informes previos. Los siguientes códigos
E3 identifican la ampliación sin renumerarlos.

| Código | Requerimiento funcional | Implementación y evidencia |
|---|---|---|
| E3-F01 | Crear cuenta e iniciar/cerrar sesión | `/auth/*`, `socios` y `refresh_tokens` en SQL; registro y refresh probados en producción |
| E3-F02 | Consultar catálogo y leer archivos existentes | `/contents`, `/contents/{id}/file`; PDF real renderizado en navegador |
| E3-F03 | Mantener biblioteca, reseñas y progreso | Colecciones Mongo y endpoints anteriores, conservando IDs de usuarios |
| E3-F04 | Crear, listar, editar y retirar ejemplares | `/admin/inventory`; CRUD probado por API y por interfaz |
| E3-F05 | Mostrar stock y solicitar préstamos | Disponibilidad y `/loans`; comprueba duplicado, límite por socio y copia libre |
| E3-F06 | Consultar historial y devolver préstamos | `/loans/me`, `/loans/{id}/return`, pantalla `/mis-prestamos` |
| E3-F07 | Consultar y marcar notificaciones | `/notifications/*`, pantalla y campana; eventos de préstamo/devolución |
| E3-F08 | Gestionar roles y deshabilitar cuentas | `/admin/users`; cada petición autentica y consulta el estado SQL |
| E3-F09 | Demostrar consultas en ambos motores | Diez consultas Mongo y seis SQL; catálogo documentado y SQL ejecutado en Neon |

### 2.1 Continuidad de los cinco RF originales

| RF original | Cierre de Entrega 3 |
|---|---|
| RF01: búsqueda y filtros | Catálogo y búsqueda Mongo paginados; filtros opcionales para permitir explorar sin seleccionar todos los campos |
| RF02: colecciones | Biblioteca por socio, unicidad usuario/contenido, guardar/quitar y recomendaciones |
| RF03: mantenedor de cuentas | Alta desde panel admin y POST `/admin/users`, listado, cambios de rol/estado y baja lógica; protección de la propia cuenta admin |
| RF04: catálogo | Crear, leer y editar; archivo lógico por PATCH `status=archived`; DELETE conserva el borrado físico de Entrega 2 |
| RF05: autenticación/RBAC | Argon2, cookies HttpOnly, validación JWT y consulta de rol/estado vigente en PostgreSQL |

Reservas y sanciones no forman parte de estos cinco RF. Se excluyen del alcance
entregado y no se anuncian como operaciones disponibles. Los cambios de criterio
respecto a filtros obligatorios y borrado físico se explicitan, en vez de afirmar
que la implementación replica exactamente las reglas de la propuesta inicial.

| Código | Requerimiento no funcional | Criterio comprobable / límite |
|---|---|---|
| E3-N01 | Credenciales protegidas | Hash Argon2; login responde solo `{user}`; cookies HttpOnly y Secure en producción |
| E3-N02 | Autorización efectiva | Solo administradores modifican inventario/catálogo; rol y estado se leen en SQL |
| E3-N03 | Consultas seguras | Parámetros enlazados de SQLAlchemy; nunca ejecutar SQL recibido del cliente |
| E3-N04 | Consistencia de stock | Transacción de préstamo, bloqueo del socio y selección de ejemplar con `FOR UPDATE SKIP LOCKED` |
| E3-N05 | Despliegue verificable | `/ready` comprueba Atlas y PostgreSQL, no solo el proceso HTTP |
| E3-N06 | Interfaz usable | Carga, error, reintento y vacío; selector de catálogo y paginación de inventario |
| E3-N07 | Reproducibilidad | `.env.example`, Compose, pruebas y smoke test con limpieza de sus datos |
| E3-N08 | Disponibilidad transparente | Plan gratuito Render puede suspenderse; no se garantiza alta disponibilidad ni SLA |

## 3. Arquitectura y distribución de datos

```mermaid
flowchart LR
    U[Usuario en navegador] --> V[React en Vercel]
    V -->|API mismo origen /api/*| P[Proxy Vercel]
    P --> A[FastAPI en Render]
    A -->|SQL parametrizado| S[(PostgreSQL en Neon)]
    A -->|PyMongo y agregaciones| M[(MongoDB Atlas)]
    M --> G[GridFS: PDF y EPUB existentes]
    A -. adaptador pendiente de configurar .-> R[Cloudflare R2 privado]
```

PostgreSQL es la fuente de verdad de identidad, roles, estados, préstamos,
inventario y notificaciones. Mongo es la fuente de verdad del catálogo y de
las actividades documentales de lectura. El espejo `users` se conserva para
los perfiles y los `$lookup` existentes; no decide la autorización.

Los IDs de socios son **VARCHAR(24)** con el mismo valor que sus ObjectId
históricos en Mongo. Los IDs de préstamos, copias y notificaciones son UUID
representados como VARCHAR(36). Esto corrige el contrato preliminar, que
proponía UUID también para socios y habría roto las referencias existentes.

No existen claves foráneas entre motores. La API valida el contenido Mongo
antes de crear una copia o préstamo y compone título y datos SQL en Python.
Las operaciones entre PostgreSQL y el espejo Mongo no son una transacción
distribuida; una falla del espejo no debe interpretarse como autorización SQL.

## 4. Casos de uso

```mermaid
flowchart LR
    Visitante --> Catalogo[Consultar y buscar catálogo]
    Visitante --> Registro[Crear cuenta]
    Visitante --> Login[Iniciar sesión]
    Lector --> Catalogo
    Lector --> Biblioteca[Guardar y quitar contenidos]
    Lector --> Lectura[Leer PDF/EPUB y guardar progreso]
    Lector --> Resena[Crear, actualizar o eliminar reseña]
    Lector --> Prestamo[Solicitar y devolver préstamo]
    Lector --> Historial[Consultar mis préstamos]
    Lector --> Notificacion[Consultar y marcar notificaciones]
    Lector --> Perfil[Actualizar perfil y cerrar sesión]
    Admin[Administrador] --> CatalogoCRUD[CRUD de catálogo y archivos]
    Admin --> Inventario[CRUD de ejemplares]
    Admin --> Usuarios[Roles y estado de socios]
    Admin --> Dashboard[Dashboard y consultas SQL]
    Admin --> GestionPrestamos[Consultar y actualizar préstamos]
```

Los casos de uso de administrador requieren sesión y rol SQL `admin`. Un lector
no puede seleccionar otro `socio_id` para pedir o devolver préstamos: la API
lo toma de la identidad autenticada.

## 5. Diagramas de secuencia

### 5.1 Registro, login e hidratación de sesión

```mermaid
sequenceDiagram
    actor U as Usuario
    participant F as Frontend Vercel
    participant A as API Render
    participant S as PostgreSQL
    participant M as Espejo Mongo
    U->>F: Registrar nombre, email y contraseña
    F->>A: POST /auth/register
    A->>A: Validar datos y calcular hash Argon2
    A->>S: INSERT socio (email único)
    S-->>A: Cuenta creada
    A->>M: Upsert del espejo con mismo ID
    A-->>F: 201 usuario, sin contraseña ni tokens
    F->>A: POST /auth/login
    A->>S: SELECT socio y verificar credencial/estado
    A->>S: Guardar hash del refresh token
    A-->>F: 200 {user} y Set-Cookie HttpOnly
    F->>A: GET /auth/me con cookie
    A->>A: Verificar firma y tipo del JWT
    A->>S: Consultar socio, rol y estado actuales
    A-->>F: Usuario público
```

Refresh rota y revoca el token anterior en SQL. Logout revoca el refresh y
borra ambas cookies del navegador. El access token no se revoca individualmente
al cerrar sesión y puede durar hasta su expiración si se hubiese copiado fuera
del navegador; deshabilitar la cuenta sí bloquea las peticiones al consultar SQL.

### 5.2 Catálogo, biblioteca y reseñas

```mermaid
sequenceDiagram
    actor U as Lector
    participant F as Frontend
    participant A as API
    participant S as PostgreSQL
    participant M as MongoDB
    U->>F: Buscar o filtrar
    F->>A: GET /contents o /contents/search
    A->>M: Find/aggregate con filtros y paginación
    M-->>A: Contenidos y total
    A-->>F: data + meta
    U->>F: Guardar contenido o enviar reseña
    F->>A: POST /collections/{id} o /contents/{id}/reviews
    A->>S: Verificar usuario y estado
    A->>M: Validar contenido y escribir actividad
    A-->>F: Resultado
    F->>F: Invalidar consultas relacionadas
```

### 5.3 Lectura y progreso

```mermaid
sequenceDiagram
    actor U as Lector
    participant F as Visor React
    participant A as API
    participant S as PostgreSQL
    participant G as GridFS en Atlas
    U->>F: Abrir Leer ahora
    F->>A: GET /contents/{id}/file con cookie
    A->>S: Validar usuario activo
    A->>G: Abrir stream del archivo
    G-->>A: Fragmentos binarios
    A-->>F: PDF/EPUB autenticado
    F->>F: Crear Blob y renderizar visor
    U->>F: Cambiar página
    F->>A: PUT /users/me/progress/{id}
    A->>G: Upsert en reading_progress
    A-->>F: Progreso guardado
```

El diagrama representa el almacenamiento activo. Si se configura R2, el
servicio de archivos abre el objeto privado mediante boto3 y lo transmite por
la misma API; no devuelve tokens de sesión al visor ni exige bucket público.

### 5.4 Solicitud de préstamo y notificación

```mermaid
sequenceDiagram
    actor U as Lector
    participant F as Detalle del contenido
    participant A as API
    participant M as MongoDB
    participant S as PostgreSQL
    F->>A: GET /contents/{id}/availability
    A->>M: Validar existencia del contenido
    A->>S: Contar copias y disponibilidad
    A-->>F: total, available, reservable
    U->>F: Solicitar préstamo
    F->>A: POST /loans {content_id}
    A->>S: Bloquear socio y comprobar límite/duplicado
    A->>M: Consultar contenido
    A->>S: Seleccionar copia libre con bloqueo
    alt Existe copia libre
        A->>S: INSERT préstamo + UPDATE copia + INSERT notificación
        A->>S: COMMIT
        A-->>F: 201 préstamo
    else Sin copia o préstamo duplicado
        A-->>F: 409 con código de negocio
    end
    F->>F: Refrescar stock, préstamos y campana
```

`reservable` es un campo de compatibilidad y no habilita un flujo de reservas.
No debe presentarse como una reserva funcional.

### 5.5 Devolución, notificaciones y administración

```mermaid
sequenceDiagram
    actor U as Usuario
    participant F as Frontend
    participant A as API
    participant S as PostgreSQL
    U->>F: Devolver desde Mis préstamos
    F->>A: POST /loans/{id}/return
    A->>S: Bloquear préstamo y validar propietario
    A->>S: Marcar devuelto, liberar copia y crear notificación
    A->>S: COMMIT
    A-->>F: Préstamo devuelto
    F->>A: GET /notifications/unread-count
    A->>S: COUNT por socio
    A-->>F: Contador para campana
    U->>F: Marcar notificación como leída
    F->>A: PATCH /notifications/{id}/read
    A->>S: Validar propietario y actualizar leida
    A-->>F: Notificación actualizada
```

El CRUD administrativo de ejemplares requiere rol admin, valida el contenido
Mongo y escribe SQL. La baja cambia `estado` a `baja`; no elimina el historial.
Si hay préstamo activo o vencido, responde 409. El CRUD de catálogo usa Mongo;
la eliminación de un contenido puede dejar IDs históricos en SQL, cuyos títulos
se muestran como ID si el contenido ya no existe.

## 6. Modelo relacional implementado

```mermaid
erDiagram
    socios ||--o{ refresh_tokens : posee
    socios ||--o{ prestamos : solicita
    socios ||--o{ notificaciones : recibe
    socios ||--o{ reservas : preparacion
    ejemplares ||--o{ prestamos : historial
    socios {
        varchar24 id PK
        varchar100 nombre
        varchar150 email UK
        varchar255 password_hash
        varchar20 rol
        varchar20 estado
        varchar500 avatar_url
        varchar500 bio
        timestamptz created_at
        timestamptz updated_at
        timestamptz last_login_at
    }
    refresh_tokens {
        varchar36 id PK
        varchar24 socio_id FK
        varchar255 token_hash UK
        timestamptz expires_at
        timestamptz revoked_at
        timestamptz created_at
    }
    ejemplares {
        varchar36 id PK
        varchar24 contenido_id
        varchar50 codigo UK
        varchar100 ubicacion
        varchar20 estado
        timestamptz created_at
    }
    prestamos {
        varchar36 id PK
        varchar24 socio_id FK
        varchar36 ejemplar_id FK
        timestamptz fecha_prestamo
        timestamptz fecha_vencimiento
        timestamptz fecha_devolucion
        varchar20 estado
    }
    notificaciones {
        varchar36 id PK
        varchar24 socio_id FK
        varchar30 tipo
        varchar150 titulo
        text mensaje
        varchar500 link
        boolean leida
        timestamptz created_at
    }
    reservas {
        varchar36 id PK
        varchar24 socio_id FK
        varchar24 contenido_id
        timestamptz fecha_reserva
        timestamptz expira_at
        varchar20 estado
    }
```

### 6.1 Restricciones y estados

- Email de socio, hash de refresh y código de copia tienen unicidad en SQL.
- Préstamos referencian socios y ejemplares; la FK del ejemplar usa `RESTRICT`.
- `socios.rol`: `reader` o `admin`; `socios.estado`: `active` o `disabled`.
- Copias: `disponible`, `prestado`, `reservado`, `baja`. API/interfaz traducen a
  `available`, `loaned`, `reserved`, `retired`.
- Préstamos: `activo`, `devuelto`, `vencido`; la API también calcula `overdue`
  por fecha aunque el estado persistido siga siendo `activo`.
- La aplicación valida los estados; las columnas VARCHAR no tienen CHECK de
  dominio en la versión actual. No afirmar que SQL impide cualquier estado arbitrario.
- Nullable: avatar, bio, último login, revocación, ubicación, devolución y link.
- El esquema se crea con `create_all`; todavía no hay migraciones versionadas.

## 7. Estructura documental final

El ejemplo siguiente usa JSON extendido para representar los tipos BSON
ObjectId y fecha; no contiene credenciales reales.

```json
{
  "_id": {"$oid": "507f1f77bcf86cd799439011"},
  "title": "Ejemplo de lectura",
  "author": "Autora de ejemplo",
  "type": "book",
  "description": "Contenido de demostración",
  "cover_url": null,
  "external_url": null,
  "tags": ["lectura", "educacion"],
  "language": "es",
  "published_at": {"$date": "2026-01-01T00:00:00Z"},
  "status": "published",
  "popularity": 0,
  "rating_avg": 0.0,
  "rating_count": 0,
  "file_id": null,
  "r2_key": null,
  "file_type": null,
  "file_name": null,
  "file_size": null,
  "content_type": null,
  "created_by": {"$oid": "507f1f77bcf86cd799439012"},
  "created_at": {"$date": "2026-11-29T12:00:00Z"},
  "updated_at": {"$date": "2026-11-29T12:00:00Z"}
}
```

| Colección | Campos y tipos principales |
|---|---|
| `contents` | `_id`/`created_by`: ObjectId; título/autor/tipo/idioma/estado: string; tags: array de string; popularidad/reseñas/tamaño: enteros; promedio: número; fechas: BSON Date; archivo: ObjectId o null; datos R2: string o null |
| `collections` | `_id`, `user_id`, `content_id`: ObjectId; `added_at`: Date; unicidad usuario/contenido |
| `reviews` | `_id`, `user_id`, `content_id`: ObjectId; `rating`: entero 1–5; comentario: string; fechas: Date |
| `reading_progress` | usuario/contenido: ObjectId; páginas: enteros; porcentaje: número; ubicación: string/null; actualización: Date |
| `users` | Espejo histórico con el mismo ObjectId del socio SQL; nombre/email/rol/estado: string; perfil nullable y fechas Date |
| `pdfs.files`, `pdfs.chunks` | Estructura GridFS de metadatos y fragmentos binarios; no se envían como JSON del catálogo |
| `refresh_tokens` histórico | Puede permanecer en Mongo por compatibilidad histórica; las nuevas sesiones se gestionan en SQL |

La API serializa `_id` como `id` string y fechas como ISO 8601. `has_file` e
`is_saved` se calculan para la respuesta; no deben confundirse con claves
foráneas o propiedades obligatorias del documento almacenado.

## 8. Documentación de API REST

### 8.1 Introducción y endpoints

API: <https://lector-api-k2ak.onrender.com>  
Swagger: <https://lector-api-k2ak.onrender.com/docs>  
ReDoc: <https://lector-api-k2ak.onrender.com/redoc>  
Frontend: <https://frontend-nine-nu-92.vercel.app>

OpenAPI final: **57 operaciones sobre 45 rutas**,
incluyendo `/health` y `/ready`. El inventario exacto se obtiene del esquema
vivo, no de los conteos anteriores de Entrega 2.

| Recurso | Operaciones principales bajo `/api/v1` |
|---|---|
| Auth | POST `/auth/register`, `/auth/login`, `/auth/refresh`, `/auth/logout`; GET `/auth/me` |
| Perfil y progreso | GET/PATCH `/users/me`; GET `/users/{id}`; GET/PUT progreso |
| Catálogo | GET/POST `/contents`; GET/PATCH/DELETE `/contents/{id}`; búsqueda, populares, valorados y autores |
| Archivos | POST/GET/DELETE `/contents/{id}/file`; GET metadatos |
| Biblioteca | GET `/collections/me`; POST/DELETE `/collections/{id}`; GET recomendaciones |
| Reseñas | GET/POST `/contents/{id}/reviews`; DELETE `/contents/{id}/reviews/me` |
| Préstamos | GET `/loans/me`; POST `/loans`; POST `/loans/{id}/return`; GET disponibilidad |
| Notificaciones | GET lista/contador; PATCH lectura individual/todas |
| Inventario admin | GET/POST `/admin/inventory`; PATCH/DELETE `/admin/inventory/{id}` |
| Administración | Dashboard; usuarios GET/POST/PATCH; contenidos GET; préstamos GET/PATCH |
| Consultas | GET `/queries`, `/queries/sql` y `/queries/sql/{name}` |

`POST /admin/users` crea una cuenta lectora con autorización administrativa.
El rol puede modificarse después mediante el mantenedor existente. El registro
público `/auth/register` nunca acepta un rol administrativo enviado por el cliente.

### 8.2 Autenticación y autorización

El frontend usa `credentials: 'include'` y el proxy `/api/*` de Vercel. Login y
refresh responden `{user}`. El navegador recibe JWT únicamente en cookies
HttpOnly; no se guardan en localStorage, no se adjuntan a URLs ni se muestran
en pantalla. Se admite Bearer para clientes externos, sin un endpoint que
exponga tokens en el cuerpo para la aplicación web.

La firma JWT por sí sola no concede autorización: la API consulta `socios`,
requiere estado activo y utiliza el rol actual de SQL. La cookie refresh se
restringe a `/api/v1/auth`; la de acceso a `/api/v1`.

### 8.3 Errores

```json
{
  "error": {
    "code": "LOAN_NOT_AVAILABLE",
    "message": "No hay ejemplares disponibles",
    "details": null,
    "request_id": "identificador-de-solicitud"
  }
}
```

| HTTP | Casos demostrables |
|---|---|
| 401 | Falta de sesión, token inválido o refresh revocado |
| 403 | Rol insuficiente, cuenta deshabilitada, límite de préstamos u origen no autorizado |
| 404 | Recurso inexistente o préstamo/notificación de otro usuario |
| 409 | Email/código duplicado, préstamo duplicado, sin stock, baja con préstamo activo |
| 422 | Datos que no cumplen Pydantic |
| 429 | Límite de peticiones de login |

La comprobación de origen rechaza mutaciones con un encabezado Origin no
autorizado. Esa respuesta específica no contiene todos los campos opcionales
del ejemplo general. Las excepciones no controladas responden 500 sin detalle
interno en producción.

### 8.4 Ejemplos

Con una sesión de administrador obtenida mediante login y cookie jar:

```http
POST /api/v1/admin/inventory
Content-Type: application/json

{"content_id":"507f1f77bcf86cd799439011","codigo":"EJ-001","ubicacion":"Sala A"}
```

Con sesión lectora:

```http
POST /api/v1/loans
Content-Type: application/json

{"content_id":"507f1f77bcf86cd799439011"}
```

Se usa `content_id`, no `contenido_id`, en los cuerpos públicos. El segundo
nombre corresponde a la columna interna SQL. La disponibilidad responde
`{"total":1,"available":1,"reservable":false}` antes del préstamo.

### 8.5 Límites y cuotas

- Préstamos: máximo configurado por defecto de 3 activos por socio; plazo 14 días.
- Login: 10 solicitudes/minuto cuando rate limiting está habilitado.
- Catálogo general: máximo 50 elementos por página; inventario: 100.
- Archivos: PDF hasta 15 MB y EPUB hasta 30 MB, según configuración.
- Access token: 60 minutos; refresh: 7 días, según configuración.
- R2 tiene cuota gratuita y cobro por excedentes: no se activó la suscripción.
- Neon/Render/Vercel/Atlas se usan en planes de demostración; verificar las
  cuotas actuales en sus paneles, sin prometer capacidad ilimitada.

### 8.6 Seguridad

Contraseñas hasheadas, secretos solo en variables del backend, TLS en los
servicios públicos, parámetros SQL enlazados, validación Pydantic, autorización
por recurso y rol, control de origen para mutaciones y nombres de archivo
codificados en Content-Disposition. El streaming cierra el recurso al finalizar.

La cookie de acceso no es accesible por `document.cookie`. Esto no significa
que sea invisible en las herramientas de red del propietario del navegador:
HttpOnly impide leerla desde JavaScript de la página, no inspeccionarla localmente.

## 9. Consultas y correcciones respecto a Entrega 2

Se conservan las diez consultas Mongo documentadas en `/queries`: búsqueda
full-text, catálogo filtrado, populares, valorados, autores, etiquetas, más
guardados, biblioteca, recomendaciones y dashboard.

Se agregan seis consultas SQL: `loans_by_user`, `overdue_loans`,
`inventory_by_content`, `unread_notifications`, `loan_counts_by_status` y
`top_borrowed_contents`. Sus nombres están en una lista cerrada y sus valores
se vinculan mediante `text()` y parámetros; no admiten SQL arbitrario.

| Situación anterior | Corrección Entrega 3 |
|---|---|
| Usuario y sesión solo Mongo | SQL como fuente de verdad, con importación idempotente de cuentas históricas |
| Tokens accesibles desde localStorage | Cookies HttpOnly, hidratación con `/auth/me` y eliminación de almacenamiento antiguo |
| Catálogo sin stock | Ejemplares relacionales, disponibilidad y préstamos transaccionales |
| Sin campana funcional | Eventos de préstamo/devolución, contador, lista y lectura |
| Comunicación entre dominios dependiente de cookies de terceros | Proxy mismo origen en Vercel y API relativa fijada durante el build |
| Inventario inicialmente sin edición | Selector de catálogo, edición, paginación y errores/reintentos |
| Panel de cuentas inicialmente sin alta | Creación de cuentas lectoras con permiso admin y prueba de duplicados/permisos |
| Conteos de API de informes previos | OpenAPI final: 57 operaciones / 45 rutas |

## 10. Verificación y resultados

Pruebas locales: **34 aprobadas**, Ruff sin errores. Frontend: TypeScript/Vite
compila y ESLint sin errores. Vite advierte sobre tamaño de bundles; no es un
error de compilación y queda como mejora de rendimiento.

Prueba real reproducible:

```powershell
python tests/smoke_entrega3.py https://lector-api-k2ak.onrender.com
```

Resultado: readiness Atlas/PostgreSQL, login sin tokens en JSON, CRUD Mongo de
contenidos, CRUD SQL de ejemplares, registro, refresh, préstamo, errores 409,
devolución, notificaciones y seis consultas SQL: **OK**. La comprobación de
concurrencia envió dos solicitudes del mismo usuario: exactamente una devolvió
201 y la otra 409; solo quedó un préstamo. No constituye una prueba de carga ni
demuestra todos los posibles intercalados de distintos usuarios.

Recorrido real del frontend: login lector y admin; sesión conservada tras
recargar; lectura del PDF «Cien años de soledad»; creación/edición del ejemplar
`UI-E3-CIERRE-01`; solicitud desde el detalle; devolución desde Mis préstamos;
campana con dos avisos y baja posterior del ejemplar, cuyo estado final es
`retired`. No se imprimieron tokens ni se guardaron en localStorage.

El smoke test elimina únicamente el contenido creado por él y deshabilita su
cuenta/ejemplar de demostración. El historial SQL se conserva por diseño.

El alta administrativa también se verificó desde el formulario publicado: cuenta
lectora creada, contraseña oculta y campo limpiado tras el éxito. Se deshabilitó
únicamente esa cuenta de verificación; no se modificaron cuentas existentes.

## 11. Git y participación

Backend y frontend se mantienen en repositorios separados de la organización
`Plataforma-Lector-Api`. El PR frontend #2 conserva los cinco commits de Byron.
El PR backend #3 integra cinco commits funcionales de la Entrega 3; el PR #4
agrega evidencia reproducible. Los PR frontend #3–#5 integran sesión, préstamos,
proxy y mejoras de inventario sin sustituir el trabajo anterior.

Las integraciones usan merge commits y no reescriben autores, fechas o historial
de `main`. Los cambios previos no relacionados del README y la presentación
eliminada de Entrega 2 se mantienen fuera de estas integraciones.

## 12. Cierre técnico y límites de entrega

El servicio cloud adicional elegido, UptimeRobot, ya fue verificado: el titular
aportó capturas de configuración, incidente y recuperación a UP. Se corrigió
HTTP 405 agregando HEAD a los probes; GET y HEAD de `/ready` responden 200 en
producción. Los detalles y límites de esta evidencia están en `MONITOREO.md`.
R2 no se activó y no debe presentarse como almacenamiento externo desplegado.

1. **Reservas/sanciones/vencimientos:** fuera de los cinco RF originales y de este
   cierre. La tabla de reserva y el adaptador R2 no son capacidades operativas.
2. **Documentación y presentación:** fuentes y formatos entregables en esta carpeta,
   con diagramas renderizados y un generador reproducible. Revisar los nombres
   y enlaces antes de subirlos al aula.
3. **Video:** pendiente por decisión del usuario. Duración 10–15 minutos, todos
   participan, CRUD real SQL y NoSQL sin cortes dentro de cada operación,
   enlaces públicos y demostración de Git y frontend.

El cierre técnico excluye expresamente el video. La nota y la aceptación final
corresponden al docente; no se presenta como aprobado un entregable no evaluado.
