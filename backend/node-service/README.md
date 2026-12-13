# Servicio Steam

Servicio Node.js responsable de la comunicación con Steam, la descarga de demos y la coordinación del pipeline de procesamiento.

## Responsabilidades

- Mantener las sesiones de los bots de Steam.
- Descubrir partidas y resolver URLs de demos.
- Descargar y validar archivos.
- Encolar y supervisar trabajos mediante Redis y BullMQ.
- Solicitar el análisis al servicio Go.
- Exponer a FastAPI el estado operativo del pipeline.

No es una API pública para el navegador.

## Cuenta técnica y amistad

La cuenta de Steam es una dependencia interna para resolver un sharecode mediante
el Game Coordinator. El usuario no necesita agregarla como amigo: el historial se
consulta con su código de autenticación y los sharecodes contienen los identificadores
y el token de la partida. Se han eliminado las invitaciones, las comprobaciones de
amistad y su caché en Redis. Las claves antiguas pueden caducar con su TTL existente.

`GET /steam/status` conserva el diagnóstico protegido por autenticación interna
(`logged_in`, `bot_steam_id`, `gc_session`, `redis_ready`); ya no publica
`friends_ready`. Las rutas internas `/steam/check-friend` y
`/steam/send-friend-request` ya no existen.

`test/steamGateway.test.js` ejecuta el resolver con un GC simulado que no permite
consultar relaciones sociales. Comprueba resolución, recuperación tras indisponibilidad
del GC y reutilización de URLs en caché. No realiza un inicio de sesión real en Steam.

## Estructura

```text
controllers/    Adaptadores HTTP
middleware/     Seguridad de las peticiones
services/       Steam, Redis, descargas y pipeline
test/           Pruebas unitarias y de integración
index.js        Composición y arranque del servicio
```

El arranque invoca `startPipelineV2`. Poner `PIPELINE_V2_ENABLED=false` desactiva estos workers. La [propuesta histórica de despliegue](../../docs/archive/project/pipeline-v2-rollout.md) conserva el contexto de los benchmarks de aquella transición.

## Desarrollo

Desde la raíz:

```powershell
npm --prefix backend/node-service ci
Copy-Item backend/node-service/.env.example backend/node-service/.env
npm run node-service
```

Requiere Redis y credenciales válidas de Steam. El puerto local predeterminado es `4000`.

`npm run start:all` inicia los cuatro servicios después de comprobar Redis y la
coherencia de sus secretos y namespace. `/ready` sólo devuelve éxito con Redis,
workers y una sesión real de GC disponibles. El onboarding importa la partida
aportada una vez que Steam valida el historial y mantiene el cursor de las siguientes.
El evento `discovery_completed` cierra el progreso de búsqueda; cada demo conserva
su identidad y progreso aunque haya varias en curso. El resolver libera solicitudes
y temporizadores tanto al terminar como al fallar o agotarse el tiempo de espera.
Si el CDN rechaza un enlace caducado, la resolución elimina su caché y consulta al
GC de nuevo. La cadena permite dos renovaciones antes de declarar la descarga no
disponible; no genera un ciclo infinito de trabajos. Un rechazo de los códigos
de historial publica un fallo para cerrar el progreso y pedir su renovación.

Para descargar una replay, el resolver consulta los enlaces de ambas estructuras
de rondas del Game Coordinator y da prioridad a los HTTPS originales. Si un
servidor rechaza la negociación TLS, el worker pide enlaces actualizados y prueba
otro origen admitido. Si Steam sólo devuelve los servidores que ya fallaron,
la partida termina con `cdn_tls_unavailable` para las cuentas con la configuración predeterminada.

El operador local puede permitir que una cuenta que lo solicita use el enlace HTTP
original de Valve tras ese fallo de TLS. Con HTTP, terceros en la ruta de red pueden
leer o modificar la descarga. El permiso se guarda por SteamID64 en el namespace de
Redis que utiliza el worker. Desde PowerShell, en la raíz del proyecto, introduce el
SteamID64 de la cuenta cuando se solicite.

```powershell
(Read-Host 'SteamID64') | node backend/node-service/scripts/replay-http.cjs enable
```

Para revocar el permiso de una cuenta, repite el comando con `disable`.
La siguiente búsqueda retoma las partidas que habían fallado por TLS. El worker
sólo usa una URL HTTP literal devuelta en una consulta nueva al Game Coordinator
cuando éste no ofrece HTTPS nativo y se agotaron los orígenes HTTPS admitidos.
La petición al CDN se limita al archivo de replay del juego 730 en un servidor
numerado de Valve, con resolución a IPv4 pública y sin credenciales ni redirecciones.

El descargador limita el tamaño y comprueba la cabecera de CS2. Go verifica la
huella SHA-256 local antes de analizar la demo. Los archivos y resultados HTTP
tienen identificadores privados por cuenta. El historial sólo incorpora la
partida cuando termina la validación del análisis, la cuenta figura en él y
la plantilla completa coincide con el registro del Game Coordinator. Estas
comprobaciones detectan inconsistencias. HTTP sigue permitiendo observar la
ruta de la demo o alterar bytes durante la transferencia.

## Partidas recientes desde Steam local en Windows

En un equipo de desarrollo con Steam iniciado, StratAI puede recuperar automáticamente
los códigos de las últimas ocho partidas que el Game Coordinator entrega al cliente
local. Comprueba que coincidan la sesión local, la cuenta de StratAI y la plantilla
de cada partida. Los códigos alimentan el mismo recorrido de historial. La antigüedad
del código inicial y la disponibilidad de la demo dependen de Valve.

1. Descarga el archivo `boiler-writter-win-1.7.0.zip` desde [la publicación v1.7.0 de boiler-writter](https://github.com/akiver/boiler-writter/releases/tag/v1.7.0).
2. Ejecuta `Get-FileHash -Algorithm SHA256 .\boiler-writter-win-1.7.0.zip`. La huella debe ser `eda6ce361215c4c0427332e55811ffd621755b264ae7df0f5385ef5916331141`.
3. Extrae su carpeta `bin` en `backend/data/tools/steam-history/v1.7.0/`. El directorio `bin` debe contener exactamente `boiler-writter.exe`, `steam_api64.dll` y `steam_appid.txt`. El servicio verifica los tres archivos antes de ejecutarlos.
4. Define `STRATAI_LOCAL_STEAM_HISTORY=true` en el entorno de desarrollo del servicio Node y reinicia StratAI. Deja Steam abierto en la cuenta que vas a sincronizar y cierra CS2 para que el cliente pueda consultar el historial.

La opción permanece desactivada por defecto, en CI y en producción. La consulta crea
un archivo temporal privado con los metadatos de Steam y lo elimina después de
extraer los códigos.

## Pruebas

```powershell
npm run test:node
```

Las pruebas de integración con Redis se activan en CI mediante `REDIS_INTEGRATION=true`.

Última revisión: 15 de octubre de 2026.
