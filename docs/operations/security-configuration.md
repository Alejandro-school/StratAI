# Configuración de seguridad y despliegue

Guía de configuración extraída de las [correcciones del 15/10/2026](../archive/security/security-hardening-2026-10-15.md). La instalación y las versiones de herramientas se mantienen en el [README principal](../../README.md); los valores configurables se consultan en los ejemplos de entorno de cada servicio. Esta reorganización no es una nueva auditoría ni valida un despliegue remoto.

## Desarrollo local

- Preparar dependencias y secretos con el README principal; usar el lock Python con verificación de hashes.
- Arrancar el pipeline completo mediante `npm run start:all`. Redis y la coherencia de configuración son requisitos del arranque; no usar una interfaz aislada como sustituto de la validación de Steam.
- Conservar secretos fuera de documentación, código y evidencia compartida. Los secretos compartidos entre servicios deben coincidir; los de sesión, comunicación interna y cifrado tienen funciones distintas.
- Mantener demos, exports y anotaciones bajo permisos de la cuenta del servicio. La validación de rutas no sustituye el aislamiento del proceso.

## Configuración del despliegue

| Área | Configuración que debe comprobarse |
|---|---|
| Redis y sesiones | Redis persistente y protegido, sin exposición pública. Sesiones revocables, inactividad y duración absoluta según `SESSION_MAX_AGE` y `SESSION_ABSOLUTE_MAX_AGE`. |
| Entorno | Coherencia entre `APP_ENV` y `NODE_ENV`; peticiones internas firmadas y `ALLOW_UNSIGNED_LOCAL_INTERNAL=false` en producción. |
| Servicios internos | Node y Go fuera del acceso público. En contenedores separados, configurar explícitamente la red privada; revisar `NODE_SERVICE_HOST` y `GO_SERVICE_ADDR`. |
| Frontend y API | HTTPS y origen configurado mediante `VITE_API_URL` al compilar. Aplicar a HTML y rutas SPA todas las cabeceras generadas en `frontend/build/security-headers.json`. |
| Almacenamiento y logs | Permisos de servicio, retención explícita y secretos redactados. Una corrección de logs no borra registros previos ni rota credenciales externas. |

La política de acceso acordada permite consultar estadísticas de otros jugadores con sesión autenticada. Replays, fragmentos y anotaciones requieren además participación en la partida; las anotaciones pertenecen a su autor. El informe fechado documenta las correcciones que respaldan esa política.

## Verificación y procedencia

Aplicar la [matriz de verificación](ai-coach-development-workflow.md#6-matriz-de-verificación) según el cambio. Los resultados locales, la ejecución remota de CI y la comprobación del despliegue son evidencias distintas.

El [informe de correcciones](../archive/security/security-hardening-2026-10-15.md) dejó **pendiente la validación final de aquella entrega** por modificaciones simultáneas de fuentes. Su historial de pruebas y smoke previsto se conserva sin declararlo completado ni ejecutarlo por esta limpieza. La [auditoría original](../archive/security/security-best-practices-report-2026-10-15.md) describe los hallazgos anteriores a las correcciones. Consultar esos registros cuando se retome ese alcance; no interpretar su estado fechado como una nueva instrucción.
