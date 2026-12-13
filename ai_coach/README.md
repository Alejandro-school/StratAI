# Motor AI Coach

Paquete Python para contratos, validación, preparación de datos e interpretación del coach. Es una biblioteca y un conjunto de herramientas; no es un quinto servidor HTTP. Su presencia en el repositorio no acredita que todas las capacidades del producto estén implementadas o validadas.

Consulta la [definición del producto](../docs/AI_COACH_PRODUCT_DEFINITION.md) y el [plan canónico](../docs/AI_COACH_IMPLEMENTATION_PLAN.md) para conocer el alcance y la siguiente acción. El [índice de diseño](../docs/ai-coach/README.md) y el [índice de contratos](../docs/contracts/README.md) permiten profundizar por tema.

## Uso dentro de la arquitectura por especialistas

Los módulos de observación y contexto alimentan una base factual común. Un módulo existente no equivale a un especialista entrenado. La generación experimental con un modelo general, la memoria recuperada y el entrenamiento con demos son capacidades distintas; su estado y siguiente trabajo están en el plan. El coordinador futuro integra evidencia e hipótesis de los especialistas bajo la [arquitectura vigente](../docs/ai-coach/AI_COACH_MODEL_ARCHITECTURE.md).

## Módulos

| Carpeta | Responsabilidad | Cuándo entrar |
|---|---|---|
| [contracts/](contracts/) | Catálogo máquina, schemas y validadores | IDs, estructura, restricciones y validación de artefactos |
| [datasets/](datasets/) | Acceso a bundles y preparación de ejemplos y candidatos | Construir entradas a partir de datos existentes |
| [economy/](economy/) | Observación y reconstrucción económica | Compras, objetos, tenencia y conciliación |
| [support/](support/) | Anclajes y contextos factuales de apoyo y preparación | Cortes causales, recursos propios/aliados y dependencias |
| [spatial/](spatial/) | Datos y revisión espacial | Candidatos espaciales y sus límites |
| [interpretation/](interpretation/) | Contexto, descripción e interpretación temporal | Separar hechos, hipótesis, incertidumbre y revisión |
| [coaching/](coaching/) | Preparación de partidas, acceso a originales y coordinación de revisiones | Camino mantenido de datos; sin transporte HTTP ni credenciales implícitos |
| [audits/](audits/) | Inventario local y auditoría de bundles | Comprobar disponibilidad y coherencia de fuentes |
| [tests/](tests/) | Pruebas del paquete | Verificar reglas, causalidad, validadores y regresiones |

Go produce las observaciones a partir de demos. Este paquete consume y valida datos, y construye las representaciones de cada dominio. FastAPI y React tienen sus propios adaptadores; no debe trasladarse el parsing de demos a la interfaz.

## Datos de una partida individual

Los dos comandos de tempo documentan cómo reproducir el experimento de Mirage con Luna y la partida C004 del 28/11/2026. Para empezar trabajo nuevo, consultar la siguiente acción del [plan canónico](../docs/AI_COACH_IMPLEMENTATION_PLAN.md).

Para preparar las lecturas de aquel experimento, `python -m ai_coach.coaching.tempo_requests --help` muestra los argumentos. Recibe el replay con alias de partida y SHA-256 fijado, el jugador y una lista JSON de pares `[ronda, tick]`. Cada tick debe coincidir con una muestra del jugador vivo. El destino debe ser un directorio TEMP dedicado y vacío. Se crea una solicitud de Luna independiente por corte y se guardan por separado las fuentes locales. [Ejercicio reproducible de C004](../outputs/stratai-tempo-perspectiva-20261128/RESULTADO.md).

Desde la versión 2 del manifiesto, `marcador_publico.ref` cita el número de vivos en ambos bandos. `movimiento.ref` cita el recorrido horizontal muestreado y la distancia neta entre inicio y fin. Cada identificador pertenece a un solo corte. En `sources.local.json`, su entrada en `fuentes` lleva a la plantilla y las bajas públicas o a la secuencia de muestras propias. `punteros_a_proyeccion` permite abrir los registros usados en `projection/projection.json`. El manifiesto fija los hashes de las fuentes locales, la proyección y el registro de bajas. [Comprobación de las citas en C004](../outputs/stratai-tempo-citas-C004-20261128/RESULTADO.md).

Tras obtener las lecturas, `python -m ai_coach.coaching.tempo_ranking --help` permite preparar su comparación. Por cada solicitud `R03-21580/request.json`, el directorio de respuestas debe contener `R03-21580.json` con `request_sha256` y la respuesta original de la API en `response`. El comparador exige que estén todas, valida las citas expuestas en cada lectura y conserva la incertidumbre al ordenar. Ambos comandos funcionan localmente.

El camino mantenido es `coaching.preparation` → `MatchStore` → `flow.run_match`.
La preparación recibe un replay aprobado con alias globales de partida, comprueba
su SHA-256, conserva todas las rondas y genera archivos causales, un manifiesto
de datos y un índice compacto reversible. No carga claves ni llama al modelo:

```powershell
npm run prepare:coach -- --source "<replay-aprobado.json>" --sha256 "<SHA-256>" --target "<id-local>" --source-alias "<alias-partida>" --output "<TEMP-nuevo-vacío>"
npm run test:coach-projection
```

Para revisar un instante concreto de una partida personal ya importada en la aplicación, usa el SHA-256 de su demo y un tick exacto de la replay. El comando identifica al titular, verifica los archivos publicados y prepara en TEMP una entrada individual fechada y su recibo. La salida contiene el archivo `model-input.json`. Si hay varios titulares registrados para la partida, se puede seleccionar el alias local con `--owner-alias`.

```powershell
npm run prepare:coach:cut -- --demo-sha256 <SHA-256> --source-alias <alias-partida> --round 29 --tick 180334
```

Una publicación antigua puede carecer de observaciones visuales de las granadas o de emisiones de sonido. Para incorporar esos canales desde la misma demo, el comando admite `--capture-bundle <directorio-de-recaptura-en-TEMP>`. La revisión mantiene la fecha y el destinatario de las señales, y trata la comunicación entre compañeros como condicional. [Caso de Anubis y límites de la fuente](../docs/ai-coach/primera-revision-apoyo-a-una-entrada.md#qué-información-llega-al-coach-en-la-jugada-d)

Para obtener esa recaptura, desde `backend/go-service` y con un directorio dedicado vacío bajo TEMP:

```text
go run ./cmd/canonical-export --player-context --demo <archivo.dem> --output <TEMP-vacío> --alias demo-<primeros-20-del-SHA> --checksum <SHA-256> --maps-root ../data/maps
```

La carpeta que recibe `--capture-bundle` es `<TEMP-vacío>/smoke_run_<alias>/match_<alias>`.

El destino debe existir, estar vacío y ser un directorio dedicado dentro de TEMP.
No se sobrescriben datos, no se promueve el resultado y los fallos se conservan.
El manifiesto fija fuente, identidad, límites de ronda, tamaños y hashes; no
hereda presupuestos o autorizaciones de los experimentos anteriores.

`run_match` usa por defecto el compilador causal y el contexto factual de este
paquete. Programa originales de todas las celdas temporales antes de comparar
candidatos globalmente; un recorrido incompleto no genera prioridades. La decisión
causal y el tramo observado del replay son distintos: el juicio no recibe el
final futuro ni la motivación retrospectiva del selector. Recibe un
cliente y un control de ejecución explícitos. No existe un comando de generación
automática ni conexión de este motor al dashboard. Para una ejecución real se
deben conservar los contadores y reservas del ciclo correspondiente; crear un
`Meter` nuevo no concede presupuesto. Las pruebas con clientes simulados verifican
el recorrido técnico, no la calidad del coach.

`survey.build_survey_plan` permite inspeccionar offline unidades, originales y
pendientes. `survey.build_screening_plan` prepara el transporte de tablas
independientes usado por el coordinador: conserva la selección y comprueba la
restitución exacta de todos los campos e IDs antes de crear un cliente.
`prepared` sólo indica preparación factual. El coordinador rechaza
antes de crear un cliente los planes que exceden sus lotes o presupuesto y declara
`execution_plan_status=blocked`; no omite rondas para poder continuar. La cabida
en bytes tampoco sustituye al conteo nativo ni a la evaluación de omisiones.

El [contrato del recorrido](../docs/contracts/context/replay-player-coaching-v1.md)
distingue índice, originales preparados, recepción confirmada y revisión parcial.
Hasta tres prioridades y cero consejos siguen siendo salidas válidas; una búsqueda
insuficiente no acredita ausencia de errores. Los scripts fechados en `outputs/`
son evidencia histórica; el paquete mantenido no los importa.

## Desarrollo y pruebas

Utiliza el entorno Python descrito en el [README principal](../README.md#preparación-local) y ejecuta desde la raíz:

```powershell
npm run test:python -- ai_coach/tests
npm run lint:python -- ai_coach
```

El primer comando cubre `backend/tests/` y `ai_coach/tests/`; el segundo extiende al motor la selección de Ruff del script raíz. Sin esos argumentos, los scripts Python sólo cubren backend. `npm run check:all` no incluye las pruebas del motor ni `check:docs`.

Sigue el [procedimiento de desarrollo y validación](../docs/operations/ai-coach-development-workflow.md) para preparar el alcance, elegir las comprobaciones adicionales y cerrar el trabajo. Su matriz distingue pruebas técnicas, integración, smoke y evaluación del coaching; documentarla no corrige por sí sola la cobertura pendiente de scripts o CI.

No ejecutes módulos de materialización o validación sobre el corpus por exploración. Sus entradas, salidas y gates se describen en el contrato correspondiente y en la [guía de validación aislada](../docs/operations/ai-coach-validation.md).

## Materialización factual de desarrollo

El adaptador [replay-development.mjs](../scripts/replay-development.mjs) usa `normalizeRound` y `createTeamReplayProjector` actuales sin navegador ni modelo. Recibe un replay de desarrollo autorizado, su SHA-256 y el de la demo, y escribe exclusivamente en un TEMP dedicado nuevo/vacío. No busca demos, selecciona episodios o asigna splits.

```powershell
npm run test:replay-development
npm run materialize:replay-development -- --source "<replay-autorizado>" --replay-sha256 "<SHA-256-replay>" --demo-sha256 "<SHA-256-demo>" --output "<TEMP-nuevo-vacío>"
```

Produce un paquete protegido `replay_context_input@9` por ronda, con proyecciones `team_replay_projection@11`, y un recibo de dependencias/hashes. Conserva muestras nativas separadas dos segundos por defecto (`--sample-interval-seconds`, mínimo1 s), más los límites inicial/final; el último intervalo puede ser menor. El replay completo queda en custodia. Cada vista contiene sus hechos y facetas fechadas; no repite todo el historial nativo. Los probes de quitar futuro parten de los datos anteriores a la normalización. El lector Python actual debe verificar los paquetes antes de cualquier uso posterior.

Topes: replay512 MiB, paquete64 MiB,64 rondas,200.000 frames,4.096 vistas/ronda,2 GiB de JSON leídos/escritos y1.800 s cooperativos. `--prior-json-bytes` arrastra el consumo anterior cuando forma parte de una ejecución mayor. Cada escritura reserva también la lectura posterior del paquete/manifest dentro de la misma cuota. El recibo distingue el volumen anterior a su propia escritura; la CLI entrega su pin/tamaño, reserva y el total que incluye esa escritura. Retener fallos/temporales y registrar todos los intentos. El adaptador verifica integridad de replay y alias local, no acredita por sí solo aprobación de la demo, compatibilidad exacta del patch, calidad táctica o independencia: esas dependencias se fijan en la ficha autorizada. Una ronda diagnóstica completa tampoco es un episodio T preplantado elegible.

El lector con información histórica validada conserva los actores propios de eventos anteriores aunque abandonen el frame actual. Usa la primera pertenencia propia acreditada antes del evento, de la observación visual o del origen de utilidad, según corresponda. Una presencia posterior no autoriza retrospectivamente un evento; rivales actuales y desconocidos siguen excluidos. Conservar un evento histórico tampoco crea un jugador o una posición actuales. Los instrumentos anteriores sin ese historial mantienen su validación correspondiente.

## Experiencias causales de desarrollo

`npm run test:replay-experiences` comprueba el selector y el constructor offline.
`scripts/replay-experiences.mjs` reutiliza las guardas, lecturas fijadas y proyección
de B4a. Requiere alcance/fuente autorizados y un TEMP nuevo/vacío:

```powershell
npm run materialize:replay-experiences -- --source "<raw-autorizado>" --replay-sha256 "<SHA-256-raw>" --demo-sha256 "<SHA-256-demo>" --seed "<semilla-fijada-antes-de-datos>" --prior-json-bytes "<cargo-previo>" --output "<TEMP-nuevo-vacío>"
```

Registra candidatos T preplantado en parrilla de cinco segundos, último corte
nativo no posterior, desfase, exclusiones y prioridad SHA-256 con semilla. Selecciona
un episodio por partida dentro de la población examinada. El manifiesto externo
`experiences.json` contiene custodia, selección y frontera T1; no es entrada del modelo.
Los paquetes `E001-T0.json` y, si corresponde, `E001-T1.json` conservan input @9.
Cada corte y cada muestra usada para buscar señales se reconstruyen desde raw
truncado antes de normalizar. T1 conserva el prefijo exacto de T0 y sus IDs, además
del testigo nativo posterior necesario para acreditar un cambio. Contactos por
frame y refrescos de una granada no disparan cortes; desaparición no prueba muerte.
Un fin terminal queda fuera de la segunda lectura del modelo.

`datasets.replay_experiences.validate_experiences` contrasta selección, fronteras,
testigos observables, prefijo e IDs mediante el lector contextual existente, sin
llamar modelos. Una señal no observable en el corte o una frontera terminal
conservan `external_witness_required`; la declaración del manifest no acredita
por sí sola ese hecho. La ausencia de candidato se registra y no se sustituye.
Topes:512 MiB raw,64 MiB/paquete,2 MiB/manifest,2 GiB de JSON con reserva de lectura,
1.800 s cooperativos,64 rondas/200.000 frames/4.096 candidatos o vistas por corte.
El alcance concreto debe arrastrar los cargos de preparación, smoke y lectores.
No habilita entrenamiento, producto, reserva, revisión táctica o aprendizaje.

## Inventario de archivos sin parsing

`audits.local_source_inventory` registra tamaños y SHA-256 completos de fuentes locales sin importar el descargador, descomprimir demos ni interpretar bundles. Su informe es evidencia local de auditoría, no un contrato de juego o una validación de partidas. Para una ejecución autorizada, crea antes la carpeta de entrega bajo `outputs/` y elige un subdirectorio de salida nuevo o vacío:

```powershell
.\backend\venv\Scripts\python.exe -B -m ai_coach.audits.local_source_inventory --source-root "E:/Carpeta compartida/Proyecto IA/Faceit-Demos" --output "E:/Carpeta compartida/Proyecto IA/StratAI/outputs/<entrega>/inventory"
```

Sólo resuelve `DEMOS_DIR` y `ANALYZED_DIR`, con entorno sobre ajustes literales del archivo de rutas `.env` y defaults `demos`/`analyzed_demos`. No carga otras opciones o credenciales. Rechaza rutas fuera de la raíz, enlaces y reparse points. Las fuentes se abren en lectura; el destino dedicado debe estar bajo `outputs/`, fuera de las fuentes, y no admite sobrescritura.

Los topes máximos son 60 entradas, 20 GiB para hashes y 1.800 segundos; se pueden reducir con `--max-entries`, `--max-bytes` y `--max-seconds`. Se reserva media cuota para entradas inmediatas de demos y media para bundles: captura un prefijo del orden del filesystem y después lo ordena por nombre. Las exclusiones consumen cuota; no recorre subcarpetas de demos ni busca recursivamente manifests. Por bundle sólo lee el `manifest.json` inmediato. Conserva informes parciales y sus motivos; el plazo se comprueba entre operaciones/chunks, sin garantizar la interrupción de una llamada de disco bloqueada.

El resultado `inventory.json` distingue demo, transporte comprimido y manifest; dos SHA-256 iguales acreditan bytes idénticos de esa clase. No acreditan identidad o independencia de partidas, mapa, ELO, patch, validez de bundles, elegibilidad de entrenamiento ni cobertura del archivo completo. Su estado debe leerse aunque la CLI termine sin error.

## Expediente B2 de metadatos

`audits.source_metadata_dossier` consume un informe B1 fijado por SHA-256 y lee únicamente sus manifests y acompañantes `.dem.download.json`. Reutiliza los hashes B1 de demos sin abrir binarios. Límite superior: 29 manifests, 15 acompañantes, 2 MiB por JSON, 64 MiB acumulados incluyendo inventario y 1.800 segundos cooperativos. No recorre fuentes nuevas ni abre artefactos declarados.

```powershell
.\backend\venv\Scripts\python.exe -B -m ai_coach.audits.source_metadata_dossier --inventory "<informe-B1-dentro-del-workspace>" --inventory-sha256 "<SHA-256-completo>" --source-root "E:/Carpeta compartida/Proyecto IA/Faceit-Demos" --output "E:/Carpeta compartida/Proyecto IA/StratAI/outputs/<entrega-nueva>/metadata"
```

El destino debe ser nuevo/vacío y su padre existir. `dossier.json` conserva alias, integridad, hechos con campo de origen, vínculos acreditados/propuestos/rechazados, componentes, contradicciones y duplicados exactos. `custody.local.json` conserva identidades/rutas y referencias restringidas, fuera del input del modelo; el dossier tampoco es un paquete causal para modelos. Un nombre sólo propone vínculo; mismo match no exige mismos bytes y un hash de artefacto no identifica una demo. Build del productor y build/patch del juego permanecen separados. Exposición desconocida no habilita test. La herramienta no acredita artefactos, replay, compatibilidad, split o elegibilidad por leer un manifest; los fallos/parciales se evalúan en el informe aunque la CLI termine con cero.

## Complemento B2-C de metadatos

`audits.source_metadata_complement` contrasta los cuatro inputs B2/lista fijados por hash y deriva de sus descriptores exactamente 29 manifests canónicos y dos catálogos históricos de exposición. Reutiliza el lector B2 con un ledger único de 2 MiB por JSON, 64 MiB acumulados y 1.800 segundos cooperativos. No sigue artefactos, inputs o URLs ni abre demos; los catálogos fijan hash en su primera lectura estable.

```powershell
.\backend\venv\Scripts\python.exe -B -m ai_coach.audits.source_metadata_complement --source-root "E:/Carpeta compartida/Proyecto IA/Faceit-Demos" --output "E:/Carpeta compartida/Proyecto IA/StratAI/outputs/<entrega-nueva>/metadata"
```

El padre del destino debe existir y el destino ser nuevo/vacío. `complement.json` conserva recibos, aliases, proyección canónica y reconciliación; `custody.local.json` contiene referencias restringidas. Ninguno es input del modelo. Un fallo de pin, lectura, presupuesto o alcance conserva un parcial sin ampliar fuentes; hay que examinar su estado aunque la CLI termine con cero. La identidad documental consistente no verifica los bytes de demos sin ancla B1. Build del productor no es patch del juego; calidad declarada no valida artefactos o replay. Una exposición acreditada afecta al componente completo y sólo permite desarrollo; unknown o un hash de input sin enlace a demo nunca habilitan test. Este audit no asigna split, custodia personal o elegibilidad B3.

## Colección cerrada de identidad B3

`audits.source_identity_collection` consume una lista pública fijada por SHA-256 y su custodia concordante. Su alcance cerrado admite los mismos 31 componentes de B2: 16 hashes físicos nuevos y 68 JSON exactos. Reutiliza las 15 anclas binarias B1 sin releerlas. Los hijos sin pin previo requieren el descriptor del padre seleccionado y acreditado; no busca fuentes sustitutas. La lista concreta y las operaciones autorizadas se fijan en E2 §10 y el plan.

```powershell
.\backend\venv\Scripts\python.exe -B -m ai_coach.audits.source_identity_collection --scope "<scope-v2-dentro-de-outputs>" --scope-sha256 "<SHA-256-completo>" --source-root "E:/Carpeta compartida/Proyecto IA/Faceit-Demos" --output "E:/Carpeta compartida/Proyecto IA/StratAI/outputs/<entrega-nueva>/evidence"
```

El padre debe existir y el destino ser nuevo/vacío. Comparte un reloj cooperativo de 1.800 segundos entre JSON y binarios: 2 MiB por JSON, 48 MiB acumulados de lectura y 20 GiB binarios. La entrega reserva otros 16 MiB para administración dentro de 64 MiB. Un hash completo discrepante se conserva como evidencia y no acredita identidad. No parsea demos ni sigue referencias de inputs, artefactos o URLs.

`collection.json` conserva recibos, anclas, proyecciones mínimas y alias de participantes; `custody.local.json` conserva rutas y enlaces restringidos. No son inputs del modelo. Compartir un alias acredita solape de jugador; team_a/b es local a la partida y no identifica organización o serie. Un W01 enlazado sólo acredita exposición de desarrollo. Unknown no significa no expuesto; la herramienta no asigna personas, split o elegibilidad B3. Hay que revisar el estado y los recibos aunque la CLI termine con cero.

## Preparación de desarrollo y reserva de evaluación

`audits.source_preparation_readiness.assess_preparation` clasifica las fuentes de una conciliación B3 portable para preparar un alcance técnico. Sólo propone identidad/ancla acreditadas, Mirage documentado, sin cuarentena y exposición positiva de desarrollo. No selecciona episodios ni autoriza parsing, split o acceso a reserva. El protocolo B3 de octubre de 2026 exigía treinta casos nuevos y revisión y custodia independientes para su propio lote de evaluación. Cuando se desconoce el parche, la organización o la serie, los controles de B3 dependen de la operación. Para preparar partidas de la estrategia vigente, usar la muestra y las particiones del [plan canónico](../docs/AI_COACH_IMPLEMENTATION_PLAN.md).

Los lectores conservan `source_rejected` y añaden un diagnóstico seguro en `failure.reason`, sin mensajes de excepción o rutas: ausencia, permiso, otro error filesystem o rechazo de seguridad/estabilidad. Las fechas sin procedencia suficiente conservan unknown; las afirmaciones incompatibles siguen contradictory. Los outputs históricos no se reescriben por estas reparaciones.

## Revisión local por etapas

`npm run review:replay -- start --input <T0.json> --sha256 <SHA-256> --output <TEMP-nuevo-vacío>` crea `T0/review.html`, su recurso `save.js` fijado por SRI y un directorio privado `coordinator`. La página muestra hechos protegidos e historia discreta del lector existente; no ejecuta modelos. Los IDs automáticos identifican entregas, no personas.

Para T0, `npm run review:replay:serve -- --root <TEMP>` abre un receptor en `127.0.0.1` e imprime un enlace privado de esa entrega. El revisor pulsa **Guardar mi lectura**: se conservan bytes, hash y acuse sin trasladar un JSON. El navegador verifica el hash del original enviado antes de confirmar. La exportación es una copia opcional. El recurso JS está fijado en el HTML; el receptor sirve exactamente esos bytes. El enlace dura hasta30minutos; se puede reiniciar el mismo comando sobre la misma entrega sin sobrescribir originales. No distribuir `coordinator` o enlaces de otros revisores.

El receptor admite sólo HTML/recurso/acuse/original de un T0 elegido, con token aleatorio, Host/Origin exactos, sin rutas de filesystem del cliente. JSON estricto, cuerpo512KiB,16POST/8MiB, timeout absoluto10s por solicitud y5s por lectura. Reintentar los mismos bytes devuelve el acuse revalidado; otro original o un registro parcial se rechaza. Se contabilizan solicitudes y lecturas JSON/presentación por separado; cada lector conserva su límite8MiB. Es una herramienta local acotada, no un servicio público.

El flujo de archivo sigue disponible: `npm run review:replay -- seal --root <TEMP> --response <original.json>` conserva los bytes exactos. La exportación sola no acredita recepción. Los controles automatizados deben usar `--synthetic` también al servir; esa clasificación se hereda en T1. Una declaración humana tampoco acredita autoría verificada o evaluación independiente.

Sólo después del registro, `npm run review:replay -- advance --root <TEMP> --input <T1.json> --sha256 <SHA-256>` comprueba el prefijo histórico y crea `T1/review.html` con la propia lectura anterior. Registra su respuesta con `seal --stage T1`. Otra entrega no puede reutilizar ese original. La herramienta rechaza cambios de hashes, controles privados incoherentes y destinos ocupados, conserva fallos y limita cada operación a 2 MiB por JSON, 8 MiB de lectura total y 1.800 segundos cooperativos. HTML hasta 4 MiB. La cuota conjunta y los pins autorizados corresponden al alcance de cada ejecución.

El flujo es local y el operador controla los archivos; no implementa permisos de aislamiento, identidad humana autenticada o test reservado. El alcance verificado es Mirage, perspectiva T, un E001 conocido de desarrollo. No habilita entrenamiento, evaluación independiente o promoción. Las banderas privadas alteradas se rechazan; no son una firma criptográfica contra la reescritura completa por el operador.

La historia humana usa el lector público sobre cada prefijo causal completo, incluidos sus acontecimientos disponibles: conserva inicio, alias, IDs y orden; no recorta muestras para caber en un prompt. El mapa distingue proyectiles en vuelo, humo activo con radio registrado y geometría de fuego; muestra inicio y fin disponibles sin sustituirlos por duraciones fijas. Una última posición de proyectil no acredita una nube activa. Las consultas del modelo conservan sus límites propios. `npm run test:review-replay` comprueba enlace nativo y JavaScript con DOM simulado (sin navegador); la inspección visual es una verificación aparte.

Una revisión de desarrollo puede adjuntar `--map-review <adjunto.json> --map-sha256 <hash>` al comando `start`. El adjunto `stratai.replay_review_map@1` contiene posiciones nativas del tirador vinculadas de forma única al mismo ID/tick/autor/víctima de una baja pública, ambas coordenadas explícitas, pins y corte. Se prepara sólo con las fuentes y cuota autorizadas de esa entrega. Es ayuda histórica de demo, separada de `evidence` y del modelo; no acredita posición actual ni percepción. Su contenido queda ligado al hash del HTML y al acuse. Una revisión posterior T1 conserva exactamente esa ayuda T0, sin leer nuevos orígenes nativos. Esas lecturas tienen exposición adicional y no son automáticamente comparables con una evaluación ciega.

## Límites entre módulos

Conserva los IDs del [catálogo](contracts/capability_catalog.json), la disponibilidad causal y la procedencia de los hechos. Una capa posterior no puede transformar una ausencia en observación ni una hipótesis en hecho. Los lectores y validadores deben conservar la distinción entre datos publicados, candidatos y resultados de revisión.

Añade lógica en el dominio propietario, con pruebas en `tests/`. Si una herramienta fechada en `outputs/` resulta reutilizable, extrae su responsabilidad al módulo adecuado y conserva el artefacto histórico original.
