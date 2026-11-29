# Entrega 3 — servicio cloud adicional: monitoreo

## Decisión

El usuario eligió UptimeRobot gratuito como servicio adicional, en lugar de
activar una suscripción R2 que puede cobrar excedentes. Los archivos permanecen
en GridFS. El adaptador R2 queda disponible, pero no se presenta como desplegado.

**Estado actual: monitor creado por el titular, intervalo de 5 minutos y alerta
por correo configurados; recuperación a UP pendiente de verificar.**
Las capturas aportadas muestran un incidente HTTP 405. Se reprodujo que
`GET /ready` responde 200 y `HEAD /ready` responde 405 en la versión anterior.
Se agregó compatibilidad HEAD en `/ready` y `/health`, ejecutando las mismas
comprobaciones que GET. No se considera recuperado hasta observar el chequeo
posterior del proveedor.

## Configuración prevista

| Campo | Valor |
|---|---|
| Tipo | HTTP(S) |
| Métodos admitidos por la corrección | GET y HEAD |
| Nombre | Lector+ Entrega 3 — API y ambas BD |
| URL | `https://lector-api-k2ak.onrender.com/ready` |
| Resultado esperado | HTTP 200 y JSON con `status: ready`, `mongodb` y `sql: postgresql` |
| Intervalo | Elegir el intervalo admitido por el plan gratuito; preferir 5 minutos si está disponible |
| Credenciales HTTP | Ninguna: `/ready` es público y no incluye secretos |
| Destino de avisos | Cuenta/contacto que confirme el titular; no agregar destinatarios ajenos |
| Plan | Gratuito, sin activar prueba o mejora pagada |

`/health` solo verifica que el proceso responde. `/ready` además hace ping a
MongoDB y ejecuta `SELECT 1` sobre SQL: detecta una dependencia caída aunque
el servidor HTTP continúe funcionando. No comprueba todos los flujos de negocio
ni equivale a una auditoría de integridad de datos.

## Verificación necesaria

1. Crear el monitor y comprobar URL, tipo, intervalo y plan real del panel.
2. Esperar un chequeo del proveedor y confirmar estado UP/HTTP 200.
3. Registrar hora y captura o enlace de estado que el proveedor permita compartir.
4. Confirmar el contacto de alertas con el titular. No disparar correo de prueba
   ni publicar la dirección sin autorización.
5. Actualizar `ESTADO_IMPLEMENTACION.md` e `INFORME_ENTREGA_3.md` solo después
   de observar el monitor real.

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
