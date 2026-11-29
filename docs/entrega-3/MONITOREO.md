# Entrega 3 — servicio cloud adicional: monitoreo

## Decisión

El usuario eligió UptimeRobot gratuito como servicio adicional, en lugar de
activar una suscripción R2 que puede cobrar excedentes. Los archivos permanecen
en GridFS. El adaptador R2 queda disponible, pero no se presenta como desplegado.

**Estado actual: monitor creado por el titular, intervalo de 5 minutos y alerta
por correo configurados; recuperación a UP confirmada por captura del titular.**
Las capturas aportadas muestran un incidente HTTP 405. Se reprodujo que
`GET /ready` responde 200 y `HEAD /ready` responde 405 en la versión anterior.
Se agregó compatibilidad HEAD en `/ready` y `/health`, ejecutando las mismas
comprobaciones que GET. La captura posterior muestra estado UP, último chequeo
hace 17 segundos e intervalo de 5 minutos. La comprobación directa de la API
publicada confirma GET 200 con ambas bases listas y HEAD 200 sin cuerpo.

## Configuración verificada

| Campo | Valor |
|---|---|
| Tipo | HTTP(S) |
| Métodos admitidos por la corrección | GET y HEAD |
| Nombre observado | `lector-api-k2ak.onrender.com/ready` |
| URL | `https://lector-api-k2ak.onrender.com/ready` |
| Resultado esperado | HTTP 200 y JSON con `status: ready`, `mongodb` y `sql: postgresql` |
| Intervalo | 5 minutos, confirmado en el panel |
| Credenciales HTTP | Ninguna: `/ready` es público y no incluye secretos |
| Destino de avisos | Correo del titular seleccionado en su configuración; dirección omitida por privacidad |
| Plan | Gratuito, sin activar prueba o mejora pagada |

`/health` solo verifica que el proceso responde. `/ready` además hace ping a
MongoDB y ejecuta `SELECT 1` sobre SQL: detecta una dependencia caída aunque
el servidor HTTP continúe funcionando. No comprueba todos los flujos de negocio
ni equivale a una auditoría de integridad de datos.

## Evidencia y alcance de la verificación

- Evidencia aportada por el titular desde Safari: pantalla de configuración con
  URL `/ready`, intervalo de 5 minutos y correo seleccionado; incidente 405 y
  captura posterior con estado UP. No se tuvo acceso directo a su sesión Safari.
- La captura de recuperación muestra un incidente histórico de 14 min 29 s.
  El porcentaje bajo incluye ese incidente inicial; no representa una caída
  actual ni permite afirmar un porcentaje de disponibilidad a largo plazo.
- Una captura previa del incidente registra el envío de un correo. No se
  provocó una caída ni se enviaron alertas artificiales para la demostración.
- La hora visible del teléfono es 17:06; no se usa como timestamp UTC del
  proveedor ni como evidencia de sincronización de relojes.
- La captura fue compartida en la conversación. No se afirma que el archivo
  de imagen esté adjunto al repositorio ni que exista una página de estado pública.

## Límites

- Render gratuito puede suspender la instancia; un arranque en frío puede tardar
  más que el timeout del monitor. Registrar ese comportamiento, sin ocultarlo.
- El monitoreo detecta fallas: no garantiza disponibilidad, no reemplaza backups
  ni corrige por sí mismo la aplicación.
- No detener PostgreSQL, Atlas o el servicio productivo para simular una caída.
  Demostrar errores de negocio con datos demo y capturas de los chequeos reales.
- La aceptación académica debe referirse al requisito de servicio cloud
  adicional; no afirmar que el monitoreo satisface un requisito de almacenamiento
  externo si el docente exige específicamente ese tipo de servicio.
