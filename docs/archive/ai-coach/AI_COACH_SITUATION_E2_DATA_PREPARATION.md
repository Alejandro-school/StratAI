> Propuesta histórica, archivada el 16/11/2026 durante la limpieza estructural. Conserva criterios e instrumentos; no es una hoja de ruta activa. Consultar el [plan vigente](../../AI_COACH_IMPLEMENTATION_PLAN.md).

# E2/R03-A: ficha técnica de fuentes y experiencias interpretativas

Versión 0.9 — 21/10/2026. Preparación técnica bajo IC97 e IC101: interpretar con revisión individual del usuario suficiente para desarrollo/evaluación asistida. El [plan canónico](../../AI_COACH_IMPLEMENTATION_PLAN.md) conserva estado, secuencia y siguiente acción; esta ficha concreta sus dependencias. No es un dataset materializado ni autoriza ejecutar todos sus bloques al leerlos.

## 1. Decisión técnica y alcance

IC101 retira B5-C1/custodio/dos expertos/revisor externo como requisito de la continuación individual. Las exigencias de30nuevas/12–6–12,reserva y doble juicio que aparecen en el diseño de lote y sus cierres históricos sólo condicionan una evaluación independiente futura. No se utilizan para bloquear referencias individuales de desarrollo conocido; tampoco se declaran satisfechas por retirarlas de esa vía. Causalidad,identidad,procedencia,exposición,disponibilidad factual y verificación técnica siguen siendo necesarias. E001 T0/T1 ya revisado se conserva sin otra lectura,otro original o adjudicación inventados.

Recomiendo **inventariar primero las fuentes locales y comprobar después un episodio de desarrollo con el recorrido actual del replay**. Se reutilizan productores y proyección; no se reconstruye información a partir de comentarios ni se convierte el bundle 3.8 en otro contrato. Los 30 matches y el reparto 12/6/12 de [E1](AI_COACH_SITUATION_E1_DESIGN.md) siguen como objetivo diagnóstico condicionado a disponibilidad e independencia.

| Campo | Alcance concreto |
|---|---|
| Consumidor | Preparador de datos y revisores de interpretación; sin recomendación de acciones, etiquetas buena/mala decisión o prioridad de práctica. |
| Unidad | Una partida/grupo de duplicados; un episodio T preplantado con prefijo causal y dos cortes T0/T1 cuando sea posible. Los cortes no cuentan como partidas independientes. |
| Instrumento | Esta ficha, matriz de fuentes/campos, carencias, separación de operaciones, verificaciones y bloques acotados. Resultados de ejecución y siguiente bloque se consultan en el plan. |
| Responsabilidades | Responsable técnico construye/manifiesta/valida; custodio controla exposición y reserva; dos expertos comparan lecturas independientemente. La asignación real de personas sigue por concretar antes del lote humano. |
| Límites | Cada bloque necesita su alcance autorizado; la ficha no ejecuta inventario, parsing, inferencia, entrenamiento, descarga o promoción. No leer credenciales ni cargar configuración con efectos laterales. |
| Recuperación | Fuentes y corpus sólo lectura. Salidas futuras aisladas y retenidas, versión anterior conservada; fallo de validación rechaza la candidata sin borrar originales ni cambiar punteros. |

No aparecen criterios de juego nuevos que requieran volver a preguntar interpretación frente a recomendación, W01, avance/espera o información aceptada. La capacidad y misión E3-P permanecen para su revisión propia; no bloquean esta tarea.

## 2. Fuentes y rutas: significado de lo inspeccionado

El usuario confirma `E:/Carpeta compartida/Proyecto IA/Faceit-Demos` como repositorio de referencia y permite descargar más demos si hacen falta, con selección por requisitos. El [recibo de esta entrega](../../../outputs/stratai-e2-data-preparation-20261018/ENCUADRE_FUENTES.json) conserva el literal. La necesidad de nuevas demos se determina después del inventario; no se ha ejecutado esa autorización condicional ni implica presupuesto aprobado.

| Fuente | Ruta/contrato identificado | Uso y límite |
|---|---|---|
| Demos locales FACEIT | Raíz confirmada; `demos/<match_id>.dem` es el default de `DEMOS_DIR` en `faceit_downloader_api.py`. | Inventariar bajo cuotas explícitas; no deducir un censo de un prefijo. Rutas efectivas, hashes y límites de ejecuciones se consultan en la evidencia enlazada por el plan. |
| Bundles del descargador | Default `analyzed_demos/<match_id>/`; `ANALYZED_DIR` configurable. README declara manifests, catálogo y lineage. | Metadatos para identificar fuentes y los 44 publicados; no dar por válidos los bytes actuales ni usar su caché como certificación. No modificar ni invocar validadores que escriban cachés durante el inventario. |
| Bundle de StratAI | [Contrato 3.8](../../canonical-export-schema-v3.8.md): `backend/data/exports/match_<id>/canonical/`, con catálogos, estados/eventos y `presentation/replay/round_NNN.json.gz`. | Ruta contractual, no nuevo inventario físico. Los 44 aprobados y sus fuentes permanecen protegidos; no se equiparan dos ubicaciones por tener el mismo nombre. |
| Contexto histórico | `candidate_context@1` / `common_factual_context@1`, con packet @5/@9 y suplementos vinculados por hash. | Regresión y desarrollo expuesto, con historial limitado al intervalo del packet. Su @9 no es `replay_context_input@9`; versiones de familias distintas. |
| Replay actual | Go → `teamReplayProjection.js` → `replay_reading_context.py`; perfil `contextual_decision@1`. | Recorrido recomendado para nuevas experiencias. El lector actual admite input @9/proyección @11 con información, utilidad y sonido optativos; las opciones no materializan fuentes ausentes. |
| Evidencia anterior | N01/N04/N10/W01, notas y recibos conservados. | Desarrollo y comprobación de compatibilidad; nunca reserva nueva ni etiqueta experta automática. Exposición se aplica a toda su partida/duplicados. |

No se presume un dataset reutilizable de 2.000 partidas, ni que un export antiguo incluya todos los candidatos posteriores. El conteo comunicado y los conteos históricos siguen atribuidos a sus fuentes.

### Expediente de identidad mediante metadatos

`ai_coach.audits.source_metadata_dossier` reutiliza el inventario B1 fijado por hash y sus controles de filesystem. Identidad acreditada significa un vínculo consistente entre hash de demo B1 e identidad explícita en metadatos; sin ancla queda propuesta, sin soporte desconocida y con afirmaciones incompatibles contradictoria. Un nombre sólo propone relación y no une componentes. Distintos hashes de demos con un mismo match pueden documentar representaciones diferentes, sin acreditar recodificación ni igualdad de contenido. Un hash asociado a matches incompatibles conserva la contradicción.

Los hashes completos observados sirven para duplicados exactos incluso si el JSON es inválido o su integridad respecto a B1 falla; esos bytes no adquieren vínculos semánticos acreditados. Mapa, build/patch del juego, build de productor, proveedor y disponibilidad de metadatos permanecen separados y no se completan desde nombres o filtros. Cada hecho conserva campo de origen y known/unknown/contradictory. La versión y el estado de validación declarados no validan artefactos ni replay.

El expediente portable conserva alias; la custodia local conserva IDs/rutas y referencias restringidas, sin seguir URLs ni artefactos. Exposición unknown no autoriza test: los registros conocidos sólo se marcan para desarrollo cuando se acredita el enlace, y la ausencia de registro no demuestra ausencia de exposición. No asignar split o custodia personal por construir este informe.

Para el bloque B2 autorizado se fijan como máximos 29 manifests y 15 acompañantes ya incluidos en B1, 2 MiB por JSON, 64 MiB acumulados incluyendo inventario y 30 minutos cooperativos. Conservar parciales y no reabrir demos ni ampliar por recursión. Si esos campos no están documentados, preparar aparte la lista de metadatos/catálogos necesarios antes de leerlos o plantear parsing; la carencia por sí sola no autoriza descargas. [Cierre B2 y evidencia](../../../outputs/stratai-e2-b2-metadata-20261019/RESULTADO.md); sólo el plan decide el trabajo siguiente.

Se registra la versión realmente producida: un input protegido @6–@8 no se renombra @9 para ocultar que falta una extensión. La cobertura y límites van en el manifiesto; E3 fijará información equivalente por comparación y medirá pérdida de cobertura. El contrato más reciente no es un requisito indiscriminado para describir un hecho independiente que ya tenga soporte.

### Descargador: autorización y comportamiento verificado

Se inspeccionan README, `Config.from_args`, `build_parser` y `_local_demo` del repositorio confirmado; no se ejecutan. El flujo normal descarga, descomprime, procesa con Go y publica; la demo nueva puede eliminarse después de publicar si no se solicita conservación. `--keep-demo`, `--max-demos`, `--map`, `--region`, `--top-players`, `--top-players-offset` y `--matches-per-player` están definidos en la CLI examinada.

**No usar ese comando normal como inventario ni como descarga aislada.** Para una adquisición futura deben fijarse déficit, número, filtros, destino aislado, conservación de fuentes y ausencia de promoción de corpus/punteros protegidos. El offset de ranking no es un filtro de ELO; la CLI examinada no expone un argumento de intervalo ELO. Una capacidad adicional de filtrado requiere inspección/implementación propia, sin inventar flags ni dar por comprobada la calidad del filtro.

La autorización condicional del usuario se conserva: no pedirla otra vez si posteriormente se acredita la necesidad y la operación cabe en ese alcance. Gastos, ampliaciones y mutaciones de publicaciones existentes mantienen sus decisiones propias. Aquí no se construye una release, no se actualiza `CURRENT`, no se arranca Go ni se consulta FACEIT.

## 3. Matriz mínima de datos por experiencia

Las columnas describen contratos/código inspeccionados, no disponibilidad certificada en un match nuevo. Todo dato conserva fuente, momento observado, disponibilidad, estado e identidad opaca local.

| Necesidad | Productor/lector actual | Condición para usarla |
|---|---|---|
| Identidad de fuente | Manifests/catálogos y hash de la demo; `candidate_context.load` verifica pares ruta/hash. `ReplayReadingSession.receipt` registra hashes de input/packet. | Distinguir hash de demo, artefacto y packet: no intercambiarlos. Origen real, match/duplicados y enlace al replay deben verificarse. |
| Mapa, lado, ronda/instancia | Metadatos y `round_context`; el lector actual exige T/Mirage y referencia de zonas. | Mapa/lado/instancia y corte coherentes obligatorios. Build/patch desconocidos se registran como tales; no se declara compatibilidad exacta de geometría por disponer de una zona estimada. |
| Inicio de historia y tiempo | `start_tick`, `cut_tick`, `tick_rate`, `views`, `freeze_end_tick`, fases/relojes nativos. | Conservar primer prefijo disponible de ronda y origen de tiempo activo acreditado. El lector acepta intervalos: no certifica por sí solo que se haya capturado desde inicio. Pausas, gaps y reset se registran; no rellenar con reloj legacy. |
| C4 | Tracker/proyección de objetivo y eventos `bomb_*`, validados en el lector factual. | Tenencia única y fecha de estado; posición del portador, posición física e histórica separadas. Unknown no prueba caída; planta posterior no entra en T0. |
| Propios/aliados | Frames, `own_player`, `own_life`, `own_inventory`; Go captura inventario nativo. | Fechas por faceta; muerto no conserva inventario actual utilizable. Salud/armadura pueden estar presentes en replay aunque falten en el contexto histórico; no usar esa diferencia para enriquecer una ficha humana antigua. |
| Zonas y distribución | `projectReplayPlaces`, referencia 3D local y `checked_place`. | Medición estimada con límites de build. Extremos muestreados no acreditan ruta continua, apoyo efectivo ni intención. |
| Contactos rivales | `replayInformation.js`, visión calculada @2 y `checked_information`. | Observador/receptores, fuente y antigüedad; current/last_observed separados. No convertir identidad de seguimiento en reconocimiento, ni ausencia de contacto en zona despejada. |
| Granadas y sonido | Proyecciones optativas @10/@11 y validadores Python específicos. | Política/receptores/estimación explícitos; no coordenadas nativas ocultas del emisor en la entrada. Fuentes no suministradas limitan la afirmación dependiente, no toda la situación. |
| Acontecimientos | Callback, `event_context`, bajas, objetivo y disponibilidad por prefijo. | IDs/tipos/fechas inmutables y orden acreditado; lanzamiento, efecto, daño y eficacia no se intercambian. |
| Resultados/oracle | Particiones y resúmenes posteriores conservados aparte. | Prohibidos en entrada, selección dirigida por desenlace y herramientas de T0/T1. No se necesita ganador para etiquetar una interpretación compatible. |
| Revisión humana | Instrumento del lote tras congelar split. Un ensayo técnico local puede construirse antes sobre una fuente ya expuesta de desarrollo, con alcance propio. | Dos juicios originales, razones, alternativas interpretativas, límites y adjudicación. El ensayo no acredita independencia o cierre del lote. Notas/modelos son propuestas con autoría, no ground truth automático. |

Mínimo duro para admitir un episodio: fuente/identidad, mapa/lado/instancia, frontera y prefijo trazables, fase preplantado elegible, información entregada legal y estados de ausencia explícitos. Una contradicción de identidad/T0 bloquea el episodio. Una carencia de munición, contacto o recurso no bloquea automáticamente toda interpretación: se conserva para revisión de suficiencia localizada. No completar equipo enemigo, patrón entre rondas o percepción subjetiva.

## 4. Precisiones técnicas respecto a E1

### Historia y selección de cortes

El archivo `ReplayReadingSession` se construye sólo con `views` recibidas y declara muestras discretas. `ContextualReadingSession` entrega el inicio y permite consultar otras muestras; no entrega automáticamente los últimos 15 segundos detallados propuestos en E1. Por ello se separan dos comprobaciones: **captura del prefijo suficiente** en E2 y **política de presentación/contexto** en E3. No afirmar que una ventana corta reconstruye toda la ronda ni cambiar silenciosamente el adaptador de referencia.

T0 usa la parrilla propuesta de cinco segundos desde origen de ronda activa acreditado, sólo con elegibilidad del prefijo. El constructor trabaja en ticks enteros con tickrate observado: conserva objetivo nominal y corte real. Si falta una muestra exactamente en el objetivo, usar el último corte admisible no posterior y registrar desfase; deduplicar objetivos que den el mismo corte. Nunca avanzar hasta una muestra futura para aparentar coincidencia. No introducir relojes exactos como conocimiento subjetivo.

T1 mantiene la regla de E1: mínimo de siguiente señal admitida, T0+10 segundos y fin de ronda. Sobre datos discretos, su vista efectiva tampoco puede superar esa frontera. Registrar instante de señal, disponibilidad, corte efectivo y si la señal llegó a ser observable en ese corte. Si no existe segundo corte posterior a T0 dentro del límite, conservar T0 y marcar par no evaluable; no sustituir el caso por otro favorable. Plantado/fin generan transición o cierre limitado, no táctica postplantado.

En la implementación actual, los IDs de observaciones visuales incluyen tick/observador/rival; un ID nuevo en cada muestra no acredita un nuevo episodio de contacto. **No activar ese disparador de T1 sólo por cambiar el ID.** Mientras una fuente no acredite el inicio de contacto bajo un contrato verificable, se usa otro evento permitido o deadline, tal como admite E1. Cambios de coordenadas, refrescos y trayectoria de la misma granada tampoco disparan T1. La derivación de episodios de contacto, si se necesita, será un bloque separado con pruebas/smoke; no un umbral táctico inventado.

Muestrear un primer episodio por partida con semilla, registro de candidatos y probabilidades dentro de la población realmente examinada. El tamaño máximo de 60 fuentes no representa una muestra aleatoria de todo el archivo comunicado. No seleccionar por muerte posterior, victoria, calidad del modelo o revisión humana. Los estratos temporales son organizativos; la selección no utiliza duración final de preplantado.

### Frontera de entrada y de auditoría

Recomiendo tres almacenes lógicos: fuentes protegidas; expediente de procedencia/exposición para custodia; paquetes causales para modelo/revisor. El manifest no es un prompt. Rutas, Steam IDs, ELO, hash global, split, predicciones, comentarios y ganador no se convierten en características del modelo. Alias P01…P10 enlazan entidades dentro del episodio; el enlace entre partidas se conserva restringido para controlar solapes.

Cada corte se reconstruye desde su prefijo, no recortando una lectura de T1. Conservar IDs/orden causal de la misma secuencia para los dos cortes y validar que lo ya entregado no cambia. Alterar futuro/oracle debe dejar iguales los hechos/payload causal de T0; hashes globales de auditoría pueden cambiar, sin entrar en el modelo. Comprobar también el comportamiento si se retira una fuente local o cambia el orden de callbacks admitidos.

La pertenencia propia de un actor histórico se acredita a fecha del acontecimiento, no exigiendo que todavía aparezca en el frame actual. En los inputs con información validada, reutilizar su roster propio fechado: la primera observación debe preceder o coincidir con el evento, con la observación visual que lo respalda o con el origen de utilidad. El origen de utilidad también debe ser propio y no posterior a su snapshot. Desaparición, estado actual y conocimiento histórico permanecen separados; no rellenar jugadores ausentes ni autorizar identidades desde observaciones futuras. El [adaptador de desarrollo](../../../ai_coach/README.md#materialización-factual-de-desarrollo) conserva los campos contractuales y reserva conjuntamente escritura/lectura; su muestreo técnico no selecciona episodios.

### Constructor causal de desarrollo

El [constructor offline](../../../ai_coach/README.md#experiencias-causales-de-desarrollo)
reutiliza la proyección y el lector actuales. Su manifiesto de auditoría
`stratai.replay_development_experiences@1` conserva población, semilla, prioridades,
desfases, exclusiones y frontera; los paquetes separados siguen input @9 y no
reciben esos campos de custodia o futuro. El tiempo/estrato efectivo se calcula
desde el corte real; el nominal se conserva aparte. Son ticks desde freeze-end,
no tiempo activo exacto acreditado por esa resta.

Cada muestra usada para seleccionar T0 o buscar una señal T1 se normaliza desde
su propio prefijo raw. T1 debe comenzar con la lista exacta de vistas de T0 y
conservar sus hechos/IDs; comprobar sólo pertenencia por tick permitiría insertar
muestras antiguas y renumerar la historia. Cuando un cambio requiere un testigo
adquirido después de T0, se retiene esa vista nativa adicional en T1. La fecha del
hecho y el tick nativo que lo acredita permanecen separados, sin redondear hacia
una muestra futura o insertar vistas dentro del prefijo de T0.

Cambios de estado/tenencia C4 incluyen `planting`. La transición acreditada de
fase preplantado a plantado conserva valor aunque una faceta de posesión siga
unknown. Un cambio de vida del mismo T con procedencia y fecha puede acreditar
una señal sin callback de baja; desaparición y vida desconocida no equivalen a
muerte. Los testigos ya conocidos se buscan en la historia disponible, sin
rellenar desconocidos. Una señal observable se contrasta con los hechos del
segundo paquete. Si queda fuera del corte efectivo o sólo hay frontera terminal,
su declaración en el manifiesto conserva `external_witness_required` hasta
contrastar la fuente externa pertinente. El fin terminal no entrega un resultado
de ronda como segunda lectura del modelo. Ausencia de candidato y par no
evaluable se conservan sin elegir reemplazo.

El manifiesto nuevo es diagnóstico y queda fuera del runtime del modelo; no es
un contrato de entrenamiento o publicación. El estado de su ejecución y el
siguiente bloque pertenecen exclusivamente al plan.

## 5. Manifiesto conceptual y frontera de auditoría

| Registro | Campos y uso |
|---|---|
| Fuente | Alias, ruta resuelta restringida, clase (`dem`, transporte, bundle, replay), bytes, SHA-256 cuando se calcule, procedencia/fecha y estado de lectura. Comprimido y descomprimido tienen hashes distintos; no contar ambos como partidas. |
| Match y duplicados | Match de origen si está acreditado, hash de demo, componentes de duplicados/reencodings/series, participantes seudonimizados para custodia; mapa/build/patch con fuente/unknown. |
| Exposición | Usos anteriores: revisión, depuración, prompt, banco de ejemplos, anotaciones, entrenamiento o resultado de modelo; quién accedió a qué contenido y cuándo. Exposición desconocida no habilita test. |
| Partición | Desarrollo/validación/test, componente completo, algoritmo/semilla, razón, custodio, fecha/hash del bloqueo y control de acceso. |
| Experiencia | Match/ronda/instancia, perspectiva, origen, T0/T1 nominales/reales, señal o deadline, censura, inventario de fuentes/facetas y motivos de ausencia/exclusión. |
| Paquete | Versiones de productor/proyección/input, contratos y hash/diff del código, parámetros de extracción, hashes de bytes y evidencia admitida. Flags de no entrenamiento/no producto conservados. |
| Revisión | Rúbrica/versión, alias revisor, exposición, juicio original por corte, tiempo, incertidumbre, adjudicación y desacuerdo. Se almacena separada del input. |

Los campos no disponibles aún permanecen ausentes/unknown con razón; no se rellenan desde nombres de archivo. La ficha no crea un contrato de entrenamiento ni adapta los gates a un manifest nuevo.

## 6. Bloques pequeños, dependencias y verificaciones

Son alcances de ejecución posteriores; el estado y siguiente bloque se escriben sólo en el plan.

| Bloque | Operación y salida | Cierre verificable |
|---|---|---|
| B1. Inventario local acotado | Resolver sólo rutas no secretas `DEMOS_DIR`/`ANALYZED_DIR` bajo la raíz confirmada, sin importar `Config` ni cargar credenciales. Examinar hasta 60 entradas de un listado local definido, registrar orden/límite/rutas/clase/tamaño. SHA-256 de fuentes dentro de topes; sin parser ni red. Escribir sólo informe nuevo dentro de StratAI. | Resolver rutas y rechazar enlaces/escapes, no sobrescribir, registrar errores/parciales y presupuesto. Manifest de metadatos, sin declarar mapa/patch/identidad no acreditados. Test de filesystem aislado, lectura/hash deterministas y ausencia de escrituras en fuentes/red. |
| B2. Identidad y calidad de fuentes | Después de B1, vincular manifests existentes sin ejecutar pipelines con efectos; si falta identidad/mapa, preparar extracción acotada con Go, separada de inventario. No procesar todo por tener archivos. | Duplicados por hash y match, mapa/patch conocidos o unknown, faltantes y exposición. Parser o productor modificado exige pruebas y exactamente una demo aprobada antes del lote. Si falta fuente positiva, conservar déficit. |
| B3. Custodia y split | Con identidad/duplicados controlados, asignar 12/6/12 cuando haya 30 partidas candidatas admisibles por metadatos; agrupar componentes y controlar jugadores/equipos/serie. La elegibilidad de la experiencia aún depende de B4. | Bloqueo del lote nuevo antes de etiquetas, prompts/inferencia y selección semántica de sus casos. Partidas conocidas a desarrollo; separar acceso de autor y custodio. No impide preparar un diagnóstico técnico en una fuente ya expuesta de desarrollo, fuera de las 30 nuevas, con alcance propio. Fallos posteriores de materialización/episodio reducen el lote y se informan, sin rellenar con casos de otro split o buscar un resultado favorable. No abrir reserva para demostrar que hay ejemplos bonitos. |
| B4a. Materialización factual | Primero una fuente de desarrollo, después sólo fuentes del lote acordado. Reutilizar replay existente si acredita requisitos; si falta, ejecutar el Go versionado de StratAI sobre la demo de sólo lectura, aunque su mapa/identidad ya fueran conocidos. Conservar replay y fuentes de contactos/objetivo/eventos/información/sonido bajo destino TEMP nuevo/vacío por fuente, con observador restringido al custodio. Ejecutar el adaptador de `teamReplayProjection.js` sin navegador y generar input protegido con la versión realmente soportada. No usar contexto histórico para suplir este recorrido. | Registrar comando/build/diff y contratos efectivos, artefactos crudos/proyectados, hashes, conteos positivos y ausencias; validar productor → proyección → lector Python. No construir/promover release o CURRENT. Si cambia productor, derivación, schema o runtime, pruebas y smoke de exactamente una aprobada antes del lote. Una ejecución correcta no certifica semántica ni materializa fuentes que el productor no aporta. |
| B4b. Constructor de experiencia | Sobre la materialización B4a ya validada: prefijo, alias, selección y cortes reproducibles, primero en desarrollo. Módulos de dominio bajo `ai_coach/interpretation/` o `datasets/` según responsabilidad; salida causal separada de observador/outcomes y custodia. | Lector productor/consumidor, hechos no vacíos, causalidad, ausencia local, T0/T1, presupuesto y reconstrucción. Tests/lint de motor y del JS afectado; si cambia derivación/schema/runtime, smoke de una demo aprobada, TEMP nuevo/vacío y retenido. |
| B5. Lote y revisión | Sólo después de validar B4a/B4b y congelar selección/split; máximo propuesto 30 experiencias, un episodio/match. Materializar las fuentes restantes del lote mediante B4a y construir cada paquete mediante B4b, sin modelo. | Inventario de aceptados/rechazados/censurados, denominadores completos, hashes, dos juicios independientes y test oculto. Etiquetas de test las custodia alguien separado del ajuste; no observación táctica de sus paquetes por el desarrollador. |

Si la identificación requiere parseo técnico previo al split, se hace sin emitir ni revisar narrativa/outcomes ni etiquetas, bajo custodia y con exposición registrada; metadatos restringidos pueden servir al agrupamiento. No se usa un split provisional por nombre de fichero como si fuera definitivo. Un duplicado descubierto después obliga a reconciliar componentes antes de evaluación; si hubo exposición, los casos afectados dejan de ser reserva válida.

La primera comprobación B4a sobre una fuente conocida de desarrollo puede acotarse antes de completar la reserva B3. Debe acreditar su propia identidad, recorrido factual, privacidad, destino y verificación, sin tratarla como partida nueva o abrir candidatos desconocidos. Los responsables independientes y 30 nuevas/12–6–12 se exigen al lote de evaluación que depende de ellos; una candidatura de fuente no autoriza parsing o certifica un episodio. Patch desconocido y organización/serie ausentes se conservan como límites: la compatibilidad se exige a la operación o afirmación que la necesita, y los solapes al diseño de evaluación aplicable, sin veto universal por campo ausente. El plan fija el único trabajo autorizado en cada momento.

**Dependencias R01–R08:** B1 no necesita cambiar política de LLM ni chat. R01 antecede a un consumidor nuevo que dependa de la política revisada y conserva IDs/flags. R08 automatiza después la cobertura pendiente; entretanto se ejecutan explícitamente checks reales del motor/documentación. R03 es este control de fuentes/split/revisión. R04/selección de modelos llegan en E3, no durante inventario. R02 es requisito del chat de E3-P; R05–R07 y publicación conservan sus fases. No convertir todas las correcciones en prerrequisitos del informe de archivos.

## 7. Recursos, conservación y aceptación de esta preparación

Para B1 propongo hasta 60 entradas, 20 GiB de lectura acumulada para hashes y 30 minutos de ejecución, con salida parcial si se alcanza cualquier límite. El presupuesto se contabiliza antes de abrir cada archivo; no fragmentar una demo para presentar un SHA-256 completo. El orden/población examinada se registra; no buscar un resultado favorable ampliando por inercia. Estos topes son técnicos propuestos, no una estimación de cuánto hay ni una autorización de gasto.

El total de E2 conserva el límite propuesto en E1 de 20 horas técnicas y hasta 30 partidas seleccionadas; cada etapa debe caber o declarar su déficit. Disco para salidas se estima desde B1 antes de parsear, sin copiar todo el archivo. Inferencia, entrenamiento y evaluación de calidad de modelos quedan fuera. Descargas condicionalmente autorizadas sólo se concretan ante un déficit que impida el lote, con procedencia/filtros/conservación explícitos y sin mutar los 44 aprobados.

Pruebas funcionales futuras: scripts raíz pertinentes, `npm run test:python -- ai_coach/tests`, `npm run lint:python -- ai_coach`, más tests del productor JS/Go si cambian. `check:all` no cubre automáticamente motor/documentación. El inventario puro de metadatos no cambia parsing, hechos del juego ni contratos runtime y no requiere parsear una demo por sí mismo; si el bloque incorpora esas operaciones, aplica el smoke de AGENTS.md. Los smoke y salidas rechazadas se retienen; ninguno promueve ni sustituye migración 44/44.

Esta preparación se acepta técnicamente al comprobar: correspondencia de fuentes con código actual, separación de operaciones, manifest conceptual, bloque B1 implementable, carencias explícitas, causalidad/split y verificación, sin criterios de juego nuevos inventados. `npm run check:docs`, diff propio, enlaces/anchors y revisión técnica distinta del autor verifican sólo documentación. Se conserva Excel v71/IC97 como antecedente y v72/IC98 como libro vigente: la confirmación de ruta y autorización condicional son información operativa registrada en el plan/recibo, sin nueva etiqueta táctica en B2.

Esta ficha no acredita existencia o validez de fuentes por describir una ruta, disponibilidad de @11 por partida, mapa/ELO/patch del archivo completo, elegibilidad de 30 partidas, independencia de revisores o resultados de modelos. Cada ejecución acredita sólo sus fuentes, campos y controles expresos; los déficits no se rellenan con el tamaño comunicado del archivo. El plan enlaza resultados y fija el único siguiente trabajo.

## 8. Alcance B2-C: complementar metadatos y exposición

### Preguntas, población y custodia

La unidad sigue siendo el componente de identidad B2, no una partida independiente certificada. La preparación utiliza exclusivamente el dossier y custodia B2 fijados por sus SHA-256; deriva una lista cerrada de fuentes candidatas sin abrirlas, comprobar su existencia ni resolver rutas nuevas. [Lista portable](../../../outputs/stratai-e2-b2c-scope-20261019/scope-sources.json) y `sources.local.json` restringido en esa entrega. Son un alcance de auditoría, nunca entradas del modelo ni un contrato runtime.

| Grupo | Lista cerrada para una ejecución posterior | Pregunta y límite |
|---|---|---|
| M001–M029 | Exactamente los 29 `canonical/manifest.json` declarados por los manifests B2, con hash esperado y descriptor padre. Rutas directas sólo en custodia local. | ¿Concuerdan identidad/hash declarado con B2? ¿Qué mapa, productor, versiones y procedencia documenta lineage? No abre artefactos descendientes. |
| X001 | `outputs/stratai-replay-refinement-20261006/selection.json`. Contrato de escritura: `export_cases.mjs`, líneas 37–43. | Fuente/selección de desarrollo y casos conocidos N01/N04/N10. Extracción limitada a identidad/hash y aliases de casos; no contenido de ventanas. |
| X002 | `outputs/stratai-interpretation-audit-20261017/comparison-sampled/batch-declaration.json`. Contrato de copia/consumo: `compare_sampled.py`, líneas 69–81. | Referencias de inputs conocidos N01/N04/N10/W01 y hash de declaración anterior; no respuestas, configuración de proveedor, prompts o métricas semánticas. Los hashes de inputs no son hashes de demo. |

El máximo es **31 JSON fuente nuevos**, sin recursión, expansión por nombres o lectura de destinos declarados. M se deriva de 13 componentes con ancla B1 y 16 propuestos. C013 y C015 no tienen manifest en B2 y quedan fuera de esa complementación; no buscar sus bundles o acompañantes automáticamente. X001/X002 son evidencia histórica citada por su productor, no otra población de demos. La lista no certifica existencia, hash actual o completitud del historial de exposición.

M conserva SHA-256 esperado desde el descriptor B2; una discrepancia impide usar sus campos. X001/X002 no tienen hash previo acreditado en esta preparación: su primera lectura futura fijará hash/bytes y estabilidad, con integridad `first_read_capture`, sin atribuir validación retrospectiva o autenticidad externa. Una versión posterior debe conservar el recibo anterior y no sustituirlo silenciosamente.

### Campos admitidos y reglas de enlace

| Fuente | Proyección permitida | Inferencia prohibida |
|---|---|---|
| Manifest canónico | `schema_id`, `match_id`, `demo_checksum_sha256`, `parser_version`, `export_format_version`; `lineage.{demo_checksum_sha256,map_name,parser_version,demoinfocs_version,export_format_version,validator_version}`; `lineage.build_identifier.{value,status,source}`; versiones de transformación/algoritmos/schema y hashes de configuración/input estrictamente necesarios. | `build_identifier` es build del productor: no se convierte en build/patch del juego ni prueba compatibilidad espacial. Hash de artefacto/configuración tampoco identifica bytes de demo. |
| Procedencia canónica | `lineage.metadata_source.{source,endpoint,queried_at,version,checksum_sha256}` según `CanonicalSourceProvenance` actual. Campo/source, hash y estado de ausencia explícitos. | El contrato actual no aporta un campo `metadata_source.status`: no inventarlo. Endpoint/fecha de consulta no acreditan fecha de partida, proveedor o patch por sí solos. |
| Calidad declarada | `lineage.quality_flags` sólo como identificadores/estados permitidos, con fuente; contar `lineage.warnings`/`lineage.abstentions` sin emitir su texto. | Ningún flag, `passed` o manifest válido certifica semántica de artefactos, replay @11 o elegibilidad. No revisar narrativas/outcomes para completar datos. |
| X001 | `source_alias`, `source_sha256`, `independent_evaluation`, `cases[].case_id`; filtrar casos pertinentes sin emitir rondas/cortes o contenido táctico. | Un alias o nombre coincidente no prueba match. Un valor `false` de independencia conserva desarrollo; no reasigna split. |
| X002 | `inputs.<caso>.{path,sha256}` para los cuatro casos conocidos y `source_declaration_sha256`. Rutas/IDs sólo en custodia local. | No seguir `inputs.*.path` o la declaración anterior; no abrir inputs causales, transcript, resultados o modelos. Una referencia de input sin identidad de demo mantiene exposición no reconciliada. |

Cada hecho conserva campo, alias fuente, SHA-256 observado y `known/unknown/contradictory`; no completar valores ausentes desde filtros, nombres o versiones similares. Las observaciones de build/patch del juego que no tengan campo/contrato documentado siguen unknown. Un estado `unavailable` de lineage no se transforma en observación porque haya una cadena no nula incompatible con ese estado: registrar conflicto y abstener el campo dependiente.

Separar tres anclajes: **declaración de match**, **integridad de artefacto metadata** y **bytes físicos de demo**. El enlace canónico consistente refuerza los dos primeros. Los 16 componentes propuestos no ganan una verificación física de demo al leer otro JSON; conservan esa carencia hasta una operación binaria separada y autorizada. Un mismo match con hashes de demo distintos es vínculo lógico de contenido no verificado, no independencia ni contradicción por sí solo. Un hash con matches incompatibles o valores internos incompatibles conserva cuarentena.

La exposición positiva requiere un vínculo acreditado por identidad/hash pertinente, no igualdad de nombres o de hashes de familias diferentes. Propagarla a todo el componente afectado y marcarlo sólo para desarrollo, sin asignar split/custodio personal. Una coincidencia propuesta conserva riesgo y bloqueo de reserva sin afirmar vínculo acreditado. No enlace o fuente ausente implica unknown, nunca `unexposed`. X002 puede aportar referencias sin resolver la partida; no ampliar automáticamente para eliminarlas. La ejecución no promete reconciliar W01 o todo el historial por disponer de dos catálogos.

### Implementación posterior, límites y recuperación

El dominio propietario sigue siendo `ai_coach/audits`. Reutilizar `MetadataReader` y controles de filesystem B1/B2; añadir un módulo enfocado para proyección canónica, reconciliación y exposición si evita mezclar contratos en el lector B2. No invocar `candidate_context.load`, `context_comparison_io.materialize/validate` o lectores completos de datasets: abren inputs/artefactos adicionales o generan paquetes. El grafo orienta y la fuente actual confirma; la generación 09/10 no incluye los módulos nuevos y no certifica completitud.

Mantener **2 MiB por JSON, 64 MiB acumulados y 1.800 segundos cooperativos**, en un único ledger de sesión para B2, listas y todos los intentos de lectura de M/X; no reiniciar cuotas entre grupos. Tamaño antes de abrir, rechazo léxico antes de `lstat/resolve`, enlaces/reparse y cambios durante lectura. No resolver URLs, usar red o importar configuración del descargador. Retener parciales al vencer presupuesto, fallar integridad o faltar fuente; un fallo no habilita otra fuente o partida. Una fuente sólo se interpreta tras comprobar su integridad aplicable.

Escritura exclusiva en una entrega nueva y subdirectorio nuevo/vacío bajo `outputs`, fuera de fuentes/publicaciones. Nunca reutilizar salida B2 o esta preparación. Conservar original, fallidos, inventarios y temporales; no borrar o promover. URLs de procedencia quedan sin userinfo/query/fragment; referencias sensibles e IDs se conservan restringidos, con alias en portable. No asignar personas a custodia ni congelar split.

### Verificación y criterio de cierre

La **preparación** exige comprobar determinísticamente que 29 destinos M derivan de descriptores B2 y dos X de contratos históricos inspeccionados, sus pins, componentes, campos permitidos, exclusiones y ausencia de nuevas lecturas. Revisión distinta del autor, `npm run check:docs`, diff propio y enlaces. No cambia runtime/productores: no requiere repetir suites funcionales o smoke por documentarla.

La **implementación/ejecución posterior** exige pruebas de lector/proyección: M válido/inválido/sobredimensionado, hash discrepante y parcial; ausencia/estado incompatible de lineage; productor frente a build del juego; mezcla de hashes; contradicción/cuarentena; exposición positiva acreditada y propagada, propuesta y unknown; no seguir referencias de X ni artefactos; rutas/reparse y conservación de fuentes/destino ocupado. Scripts raíz de backend/motor y lint, más documentación, con temporales nuevos según cierre B2. Después, una ejecución real sobre la lista cerrada y comprobación independiente de conteos/aliases/hashes sin revisar táctica. Un audit de metadatos sin cambios de productores/hechos/schema/runtime no exige parsing smoke; si se cambia ese efecto, aplica el gate correspondiente fuera de este alcance.

Cerrar por campos/fuentes realmente acreditados, registrando desconocidos y no ejecutados. B3 necesita todavía suficientes identidades, duplicados/exposición y condiciones de custodia; no se habilita por tener 31 registros. Solapes de participantes/equipos/serie, integridad de nuevas demos, metadata no listada, lectura de inputs o parsing requieren alcance separado antes de ejecución. No hay descarga automática, entrenamiento, inferencia o prueba de aprendizaje. IC97–IC98 y Excel v72 se conservan: no hay criterio táctico nuevo en esta preparación.

## 9. Comprobación de entrada B3 y expediente de custodia

El usuario solicita el 19/10 trabajar en B2-C y el bloque siguiente B3. Se cierra y revisa B2-C antes de esta comprobación. Se reutilizan los criterios de E1 §4–5 y E2 §6; no se añade una regla de juego ni se cambia el mínimo de 30 partidas nuevas o el objetivo 12/6/12. El estado efectivo se registra sólo en el plan.

La entrada de esta comprobación es el complemento B2-C portable fijado por SHA-256, no sus fuentes, inputs o artefactos. Una entrega nueva registra matriz por componente, conteos de soporte/carencias y una decisión verificable de gate. Se conservan los tres anclajes y la exposición positiva en todo el componente. La ausencia de exposición registrada no acredita una reserva nueva; los cuatro casos históricos mantienen su restricción de desarrollo incluso si todavía no se reconcilia toda su identidad.

El expediente de custodia distingue roles propuestos de personas confirmadas y controles efectivos de acceso. Registra pendientes de disponibilidad/conflictos, dos juicios independientes, revisor externo al desarrollo y custodio separado del ajuste; no inventa nombres, firmas, ACL o independencia humana. No se entrega al autor contenido reservado para demostrar que existe. Identidades de participantes/equipos/series se mantendrían restringidas para agrupamiento/sensibilidad, nunca como características del modelo.

Si las dependencias no están acreditadas, emitir bloqueo con denominadores, evidencia necesaria y particiones vacías. No implementar o ejecutar una asignación que sólo pueda fingir cumplimiento; no rebajar el lote, reasignar casos expuestos, seleccionar episodios, abrir más fuentes o ejecutar B4 para rellenar el déficit. Map/build/patch desconocidos se conservan y la compatibilidad pertinente queda pendiente: esta comprobación no inventa un umbral de patch.

Verificación: recomputación sobre la evidencia fijada, controles sintéticos de rechazo de pins/estado incompleto y de no confundir ancla documental/física o unknown/no expuesto; revisión técnica distinta del autor, documentación y diff propio. Si sólo se añade una herramienta fechada para esta comprobación y documentación, la suite íntegra/lint de los módulos B2-C conserva su recibo sin repetirla por inercia. Un futuro asignador mantenido requerirá sus propias pruebas. No aplica parsing smoke. Límites de lectura de la comprobación: 2 MiB por JSON, 64 MiB acumulados, 1.800 s cooperativos y ninguna fuente nueva del corpus; salida nueva/vacía retenida, sin modelos, descargas, entrenamiento o promoción.

## 10. Resolución acotada de carencias B3

El usuario pide ejecutar los tres bloques siguientes. Se preparan y cierran secuencialmente: alcance de carencias; implementación/verificación y colección acotada; conciliación de evidencia nueva y custodia/gate B3. No se dispensa la independencia humana o se inicia B4 por completar tres entregas. Se reutilizan IC97–IC98 y el lote E1; no hay criterio de juego nuevo. Esta petición permite continuar al bloque técnico siguiente tras cada cierre revisado, con las operaciones concretas siguientes separadas de la preparación.

La [lista cerrada v2](../../../outputs/stratai-e2-b3-deficits-scope-20261019/scope-v2.json) deriva de seis expedientes fijados; `sources-v2.local.json` contiene rutas/identidades restringidas. Son los mismos 31 componentes de B2, sin añadir partidas. La preparación no abre, stat o enumera los destinos. Los candidatos preliminares y scope v1 de esa entrega no son listas ejecutables.

| Operación posterior | Población cerrada | Proyección/control |
|---|---|---|
| Hash físico | 16 demos propuestas C016–C031, ruta derivada del directorio B1 y match explícito B2; hash esperado declarado B2. | SHA-256 completo estable, discrepancia/cuarentena/duplicados; no releer los 15 binarios B1, descomprimir o parsear. Hash válido puede aportar el anclaje físico pendiente, no independencia/exposición. |
| Participantes/fechas | 58 JSON `canonical/core/{participants,match_metadata}.json` de los 29 padres B2, con SHA-256 de descriptor. | Match explícito debe concordar. Participantes: sólo player_id/steam_id/team_id para seudónimos y solapes, sin display_name. Fechas played_at/origin_date con su estado/fuente; versiones/procedencia realmente documentadas, sin warnings narrativos, ELO o resultados. |
| C013/C015 | Dos manifests raíz de primera captura y seis hijos exactos: canonical manifest, core/participants y core/match_metadata por componente. | No hay hash previo de raíz; primera lectura estable no acredita autenticidad retrospectiva. Hijos sólo se abren con pin de descriptor exacto del padre seleccionado, tras concordar identidad/hash con el ancla heredada B1. Descriptor ausente implica abstención sin buscar otro archivo. |
| W01 | `smoke-summary.json` y `final-smoke-summary.json` del audit del 17/10, primera captura. | Sólo source_sha256, root/capture e inventory path/hash para el input W01 conocido. Exigir raíz/ruta lexical y hash de input X002 concordantes; no seguir TEMP/input, leer narrativa/outputs/modelos o suponer que todos los smoke pertenecen al mismo run. Si no acredita cadena, conservar unknown. |

`team_a/team_b` son IDs locales de rosters según el productor actual, no organizaciones persistentes. Compartir Steam ID acredita solape de participante; rosters idénticos acreditan identidad de conjuntos de jugadores, no serie o equipo organizacional. La custodia restringida conserva el enlace; el portable sólo aliases/conteos y agrupaciones. Describir componentes de solape no decide por sí solo una partición. Serie/organización o patch ausentes siguen unknown.

Límites de la ejecución posterior: 2 MiB por JSON, 48 MiB para el ledger de entradas/lista y fuentes, reserva administrativa de 16 MiB dentro de 64 MiB de JSON; hasta 20 GiB de bytes binarios completos y 1.800 segundos cooperativos compartidos entre ambas clases. No reiniciar reloj/cuotas entre grupos. Tamaño/escape/reparse/estabilidad antes de uso, sin URLs/red/configuración del descargador. Fallos conservan recibos/parciales y toda la lista, sin sustitutos o expansión. El reloj no interrumpe una syscall bloqueada. Salida nueva/vacía exclusiva, todos los temporales retenidos.

Reutilizar lector y primitivas filesystem B1/B2 en audits, con módulo enfocado de colección y proyección. Pruebas de pins/JSON/campos, hash completo/mismatch/cambio, familias de hash, dependencia cerrada, alias/privacidad/solapes, fechas con estado, W01 con otra raíz/hash y no seguimiento de input, presupuesto único y destino ocupado/reparse. Suite raíz backend/motor y lint antes de ejecución real, docs/diff y revisor técnico distinto del autor. No aplica parsing smoke porque no cambia productor/hechos/schema/runtime. La conciliación posterior usa sólo los nuevos recibos fijados y base heredada: recalcula identidad/mapa/exposición/solapes, conserva discrepancias, roles sin nombramiento y particiones vacías si no se habilitan 30 nuevas. No declara aprendizaje, parseabilidad, paquetes causales, reserva independiente o custodia por leer metadatos.

## 11. Clasificación de carencias por operación

La auditoría de bloqueos solicitada por el usuario distingue tres resultados: candidato para preparar un alcance técnico de desarrollo, experiencia causal validada y partida admitida para evaluación independiente. El primero no demuestra los otros dos. El informe fechado B3 conserva sus hechos y cero admisiones acreditadas; sus campos `blockers` no se reutilizan como veto indiscriminado a toda operación posterior.

`audits.source_preparation_readiness.assess_preparation` consume la conciliación portable y propone únicamente fuentes con identidad/ancla acreditadas, Mirage conocido, sin cuarentena y exposición positiva de desarrollo. Recalcula esos requisitos desde hechos, sin convertir unknown en no expuesto o heredar todos los bloqueos del test. Devuelve que no autoriza ejecución, split, nombramientos o validación causal. Patch/versión/geometría se comprueban cuando una operación dependa de ello; organización/serie y cobertura de participantes se conservan para el control de solapes y sensibilidad de la evaluación. No exige un nombre de organización o serie a cada partida.

Los recibos de nuevas lecturas `source_rejected` añaden `failure.reason` (`not_found`, `permission_denied`, `filesystem_error` o `safety_or_stability_rejected`) y códigos errno/winerror numéricos disponibles. Nunca serializan mensajes de excepción, paths o credenciales en el portable; los recibos históricos permanecen originales. La proyección de fechas distingue falta de estado/fuente de una afirmación explícitamente incompatible: el primer caso conserva unknown, el segundo contradictory. No infiere fechas o patch desde filesystem/build del productor.

La auditoría y sus reparaciones no habilitan automáticamente B4: la materialización concreta mantiene fuente/lista cerrada, destino TEMP nuevo/vacío, contratos reales, controles causales y scripts pertinentes. Si cambian productores/hechos/schema/runtime, aplica el smoke obligatorio de una demo aprobada. No hay modelos o aprendizaje por corregir esta separación. El resultado y la siguiente acción sólo se registran en el plan.
