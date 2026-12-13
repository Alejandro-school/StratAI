# Contrato de capacidades y datos del AI Coach

Contrato humano v1.79, 11/11/2026. Describe el significado y los límites de la información para especialistas y coordinador. El [producto](AI_COACH_PRODUCT_DEFINITION.md) define la promesa; el [plan](AI_COACH_IMPLEMENTATION_PLAN.md) es la única fuente de estado, orden, gates por operación y siguiente acción. Conserva IC100, IC101 e IC109, historia causal completa@14, acceso individual e [identidad por ronda](contracts/context/replay-player-match-v1.md); añade [índice temporal parcial y ampliación de originales](contracts/context/replay-player-overview-v1.md), con citas ligadas a exposición y transporte tabular reversible del índice. No clasifica quietud o falta de eventos como error. No modifica schemas de bundles aprobados o elegibilidades factuales; la representación de entrada del coach se versiona por separado.

## Base contractual

- [Catálogo máquina](../ai_coach/contracts/capability_catalog.json): IDs estables de capacidades, decisiones, acciones, outcomes, campos y referencias. Las familias del producto no equivalen a agentes ya entrenados.
- [Bundle canónico 3.8](canonical-export-schema-v3.8.md) y [candidato espacial](canonical-spatial-candidate-v3.9.md): cada uno conserva su versión y alcance. Un candidato no se atribuye a un bundle antiguo.
- [Contexto factual común](canonical-common-factual-context-v1.md) y [contratos de contexto/replay](contracts/context/README.md): perspectiva, hechos, consulta, citas y representaciones.
- [Contratos económicos](contracts/economy/README.md) y [contratos de apoyo](contracts/support/README.md): productores, disponibilidad, filtros y limitaciones de cada tarea.

El [contrato v1.67 archivado](archive/ai-coach/AI_COACH_CAPABILITY_AND_DATA_CONTRACT_v1.67_2026-10-10.md) conserva las fichas y matrices históricas, sus conteos y sus informes de implementación. No sustituye la evaluación de disponibilidad del instrumento y tarea actuales. Sus flags de falta de datos no se convierten en observaciones positivas por esta reorganización.

**Deuda de reconciliación R01 del plan:** el catálogo máquina v1.7.0 conserva `LLM explains an approved Evidence Pack and never ranks actions`, `language_model: explanation only` y una secuencia histórica de modelos. Esas políticas no representan la arquitectura vigente; el diseño del especialista de situaciones sigue la definición de producto. Los IDs, campos, contratos de acciones y flags de elegibilidad siguen vigentes. Antes de que un nuevo runtime dependa de la política revisada, se deben localizar consumidores, versionar su reconciliación y verificar compatibilidad. Esta nota no cambia el catálogo, no habilita ranking automático ni levanta gates de entrenamiento o publicación.

## Capas de información

| Capa | Contenido | Uso permitido |
|---|---|---|
| Hechos disponibles | Datos propios/aliados, objetivo, acontecimientos e información rival recibida bajo el proxy aprobado, con fuente y disponibilidad hasta T0. | Entrada para interpretar y valorar bajo esa perspectiva. |
| Derivaciones y estimaciones | Zonas, contactos calculados, recepción sonora, trayectorias, geometría o cálculos con sus hipótesis y alcance. | Se utilizan como tales, sin afirmar percepción subjetiva o exactitud no acreditada. |
| Hipótesis | Explicaciones contextuales, alternativas, apoyos, contraevidencia y desconocidos. | Interpretación abierta, actualizable; nunca se reescribe como hecho observado. |
| Acción observada | Lo realizado y reconstruible con procedencia y parámetros. | Ejemplo de comportamiento; no etiqueta automática de buena decisión. |
| Resultados y observador | Desenlace posterior y estado completo u oculto, identificados por separado. | Targets o evaluación cuando la tarea lo permita, nunca completar su entrada retrospectivamente. |
| Revisión | Lectura humana o propuesta de modelo, autoría, versión, motivos, alternativas y desacuerdo. | Reutilización o entrenamiento sólo bajo el protocolo y split correspondientes. |
| Consejo | Alternativas viables y contraste respaldado, con incertidumbre y soporte. | Presentar prioridades o corrección cuando cumpla el contrato de producto. |

El coordinador puede integrar y razonar sobre estas capas, no solamente redactarlas. Debe mantener su separación y no reemplazar evidencia por consenso, prosa o confianza autodeclarada. Los hechos recomputables siguen verificados por código.

La [entrada individual del replay@1](contracts/context/replay-player-evidence-v1.md)
mantiene estado/acciones propios, información pública y utilidad propia fuera de
visión separados de señales ajenas y contexto colectivo condicional. Las citas
individuales no permiten acceder a frames agregados; una recomendación dependiente
de comunicación debe declarar esa condición. Descubrir un momento retrospectivo
no autoriza usar futuro en su juicio causal ni atribuir al protagonista acciones
que sólo otros controlan. Esta representación no acredita por sí sola calidad,
entrenamiento o un perfil aprendido; el plan conserva su estado comprobado.

El [transporte por estados y cambios](contracts/context/replay-player-transport-v1.md)
conserva todos los registros con sus modalidades, fechas, precisión e identidades.
Factorizar repeticiones o referencias opacas no autoriza borrar contexto o
promover comunicación posible a conocimiento confirmado. Sus bindings quedan
locales y sus citas visibles resuelven los registros originales. La reversión
exacta y reducción de bytes no prueban cabida nativa o comprensión del modelo.

## IC100: reconstruir el máximo conocimiento disponible

La replay completa es fuente para reconstruir información disponible al jugador/equipo en cada corte. La entrada de la IA debe aprovechar su precisión siempre que exista una acción, señal o antecedente que justifique ese conocimiento. La visibilidad directa es una vía de disponibilidad; no es un requisito universal. La incapacidad del modelo para percibir audio o imagen no elimina información que el jugador podía obtener por esas vías.

Una vista final con últimos informes no representa toda la ronda. La
[historia completa@14](contracts/context/replay-complete-history-v1.md) conserva
observaciones admitidas, receptores y snapshots causales de estado/objetivo/
reloj/utilidad propia; el modo habitual@13se conserva. Recodificar sin pérdida
una entrada incompleta no recupera lo que el productor descartó. El estado y
la evaluación de este recorrido permanecen exclusivamente en el plan.

La regla abarca todas las fuentes pertinentes: estado propio/aliado, visión y contactos, sonido, utilidad, objetivo, recursos, acontecimientos e historia. Humo propio sin visión y CT localizable por sonido son ejemplos expresos, no una lista cerrada. En el segundo caso se puede representar la posición real del CT registrado por Go al instante habilitado, con el alcance de la señal y la atribución comprobados; entregar sólo un origen sonoro no acredita por sí mismo esa representación. Un sonido remoto que localiza un objeto o efecto conserva esa atribución, sin colocar automáticamente a su dueño allí.

Para cada capacidad, el contrato debe explicar qué datos están disponibles, qué reconstrucción o derivación hace el código, fuente/fecha/motivo de disponibilidad, qué conserva como hipótesis y qué no entrega. La representación común debe servir al mapa, las herramientas y los modelos, con las mismas condiciones de conocimiento. Una versión compacta o un mapa discreto conserva acceso a los hechos pertinentes.

La verificación comprueba dos dimensiones: ausencia de información indebida y suficiencia de la información legítima. Incluye positivos sin visión directa, negativos sin fuente que habilite conocimiento, causalidad e invariancia frente al futuro. La evaluación del intérprete usa esa misma base disponible; un fallo de preparación de entrada no se atribuye sin más a capacidad del modelo. Las experiencias y el futuro aprendizaje conservan este criterio, con resultados posteriores separados.

La [variante@10 de origen sonoro](contracts/context/replay-available-sound-v1.md) documenta la implementación anterior verificada, no cumplimiento general de IC100. Su reconciliación funcional se registra sólo en el plan. [Aclaración confirmada por el usuario](../outputs/stratai-information-principle-20261020/ENCUADRE.md).

La [variante@11 de conocimiento disponible](ai-coach/AI_COACH_REPLAY_AVAILABLE_KNOWLEDGE_v0.1.md) distingue origen sonoro y posición real fechada del jugador atribuible a esa emisión. Usa la misma política compartida en productor y validador; entrega hechos protegidos a los seis adaptadores y al visor, conservando las demás fuentes. La forma válida del paquete no demuestra por sí sola autenticidad nativa o calidad interpretativa: sus comprobaciones se registran en la evidencia del plan.

## Invariantes

1. Perspectiva, instante de corte, fuente, versión e identidad opaca son comunes entre especialistas. Un mismo C4 no se duplica al combinar informes.
2. Toda entrada causal cumple disponibilidad hasta T0. Futuro, estados cuya disponibilidad para el jugador/equipo no se justifica y suplementos posteriores se conservan aparte. Estar fuera de visión directa no excluye por sí mismo un dato conocido por otra vía admitida.
3. Unknown no equivale a falso, cero o ausencia física. Un inventario de un muerto no es inventario actual utilizable. Un dato histórico conserva fecha/antigüedad.
4. Disparo no prueba impacto; lanzamiento no prueba efecto o percepción; proximidad no prueba apoyo efectivo; plantado y ganador no identifican por sí solos causa de victoria.
5. La información disponible sigue IC100 en todas sus fuentes. Contactos visuales/sonoros y comunicación posible conservan sus modelos, fecha y alcance, identificados como estimación o simulación cuando corresponda. El CT localizable por sonido puede representarse con su posición real al instante habilitado por esa señal. No se presume percepción subjetiva, identidad reconocida o seguimiento actual posterior sin nueva evidencia.
6. Una secuencia permite estudiar comportamiento y evolución. No acredita intención mental, superioridad de una decisión o desenlace de una acción alternativa no realizada.
7. Cada hipótesis conserva evidencia pertinente y alternativas cuando existan. Una laguna verdadera no justifica automáticamente abstención global. La ausencia de una intención única probada no impide una explicación compatible.
8. Cada capacidad mantiene contrato, cobertura, elegibilidad, pruebas y evaluación propios. Una mejora documental o de otro especialista no activa capacidades.

## Experiencias para aprendizaje

IC109,05/11: las lecturas del usuario son puntos de vista expertos, no etiquetas
únicas obligatorias. La dirección futura incluye comparar profesionales y
jugadores de menor nivel bajo contexto, información y recursos comparables.
Separar comportamiento observado, nivel, resultado y calidad de decisión;
declarar soporte, selección y límites de estimaciones. Frecuencia y éxito
observado no identifican por sí solos el efecto de alternativas no realizadas.
Primero se reparan los datos del ensayo actual; no se autoriza por este acuerdo
adquisición, entrenamiento o nuevas llamadas API.

La unidad de experiencia debe fijarse por tarea: situación e historia disponibles, perspectiva/T0, acción reconstruible si corresponde, resultados separados, fuentes y versiones, incertidumbre, procedencia y split. Horizonte, granularidad y criterios semánticos se diseñan antes de materializar el dataset dependiente. No se fijan aquí una ventana universal o etiquetas tácticas por coordenadas.

| Familia de objetivo | De dónde procede | Límite |
|---|---|---|
| Evolución observable | Secuencias y acontecimientos posteriores separados de la entrada. | Predecir una entrada posterior no demuestra intención previa. |
| Comportamiento | Acciones realizadas bajo su contexto disponible. | Imitar no equivale a recomendar la mejor acción. |
| Interpretación revisada | Casos seleccionados, motivos, alternativas y revisión con procedencia. | Un borrador de otro modelo o asentimiento no se autovalidan. |
| Comparación de acciones | Alternativas físicamente viables, evidencia, preferencias y estimaciones con soporte. | El futuro alternativo no fue observado; requiere evaluación específica. |
| Personalización y práctica | Historial anterior y registros de intervención/seguimiento. | Una demo sola no demuestra qué práctica recibió la persona ni su efecto causal. |

Inventariar y deduplicar antes de asignar particiones por partidas. Las ventanas del mismo match no se mezclan entre entrenamiento y evaluación. El número de frames o episodios no es número de partidas independientes. Exposición, ventanas solapadas, jugadores, fecha, patch y mapa se controlan según la tarea. Una reserva usada para ajustar pasa a desarrollo.

Guardar experiencias, recuperarlas durante una consulta y entrenar pesos son operaciones distintas. Cada dataset/modelo tiene lineage y versión; un análisis nuevo no actualiza silenciosamente el modelo en producción. Las banderas vigentes de los contratos máquina permanecen efectivas hasta satisfacer el gate correspondiente de la tarea.

## Especialistas y coordinador

La [presentación factual del coach v1](contracts/context/replay-coach-evidence-v1.md)
define alias de participantes, referencias seleccionables resueltas por código
y una vista reciente sin pérdida de historia. Los contactos sonoros conservan
dominio anónimo y fechas; conteos de vivos requieren ledger público completo
atestado. Esa presentación no aprueba interpretaciones o recomendaciones.

La [arquitectura](ai-coach/AI_COACH_MODEL_ARCHITECTURE.md) separa observación común, especialistas, coordinación y explicación, junto a perfil y práctica. El diseño de octubre de 2026 situaba primero la interpretación de situaciones. El [plan canónico](AI_COACH_IMPLEMENTATION_PLAN.md) indica qué capacidad se desarrolla ahora. Economía y mecánica/aim son otros ámbitos acordados. Las necesidades de cada capacidad determinan cómo agrupar los demás ámbitos.

Los informes intercambiados necesitan hechos utilizados, fuentes y fechas, hipótesis, alternativas/contraevidencia, desconocidos, alcance y versión. El coordinador conserva contradicciones no resueltas y solicita revisión o abstiene el juicio dependiente. Formato válido, coincidencia de citas y acuerdo entre agentes no acreditan verdad semántica. Una sola respuesta al usuario no implica fusión de pesos.

## Ground truth y evaluación

Los protocolos espaciales humanos v1/v2 siguen invalidados como etiquetas tácticas; se conservan como antecedentes y QA visual. No pueden ingerirse automáticamente por cambiar la arquitectura.

Para interpretación se admiten varias lecturas compatibles, preferencia justificada o abstención localizada. Para una corrección de acción se requiere contexto de T0, acción observada y alternativas parametrizadas físicamente viables; revisión puede preferir, declarar equivalencia, rechazar opciones o abstenerse. Razones, desacuerdo, procedencia, rúbrica, exposición y split se registran por separado.

La vía individual acordada en IC101 admite las revisiones del usuario para desarrollo y evaluación asistida. La adjudicación entre expertos y la custodia independiente se reservan al protocolo que las requiera. Para el trabajo vigente, el [plan canónico](AI_COACH_IMPLEMENTATION_PLAN.md) precisa quién evalúa las partidas reservadas y cómo se mide la mejora con el coach autónomo. No usar el mismo modelo generador como única prueba de verdad. Separar métricas de fidelidad factual, suficiencia contextual, alternativas, calidad de interpretación, formato/citas, calibración, coste y latencia.

IC101,21/10/2026: el usuario decide continuar con sus propias revisiones y retirar la organización de custodio/dos expertos del trabajo inmediato. Registrar autoría declarada,exposición,fecha,tiempo,razones,alternativas y límites de cada original. T0/T1 ya completados no se repiten o sobrescriben. Un juicio individual no acredita consenso,adjudicación o independencia; unknown/no_recall no demuestra ausencia de exposición. Los dos juicios,reserva y revisor externo quedan circunscritos al diseño de evaluación independiente,si se retoma explícitamente. Causalidad,procedencia y exclusión de información oculta/futura siguen siendo requisitos de cualquier modo.

Las probabilidades numéricas necesitan calibración; «posible» o «preferido» no son porcentajes aprendidos. Una recomendación prescriptiva conserva comparación respaldada y alternativas físicamente posibles. Ganar/perder o hacer una kill no bastan para etiquetar el consejo.

Para el MVP puede usarse una preferencia ordinal revisada, con razones y condiciones, sin inventar un delta numérico de valor. Esto no crea un campo runtime ni elimina requisitos de soporte o viabilidad. Los gates experimentales no bastan por sí solos para lanzamiento: el plan exige criterios adicionales por gravedad y capacidad, y no permite compensar contradicciones críticas detectadas con una media favorable.

## Perfil, memoria y práctica

Perfil personal, memoria conversacional, experiencias reutilizables y parámetros del modelo son registros distintos. La evaluación de una partida sólo puede usar el historial anterior pertinente; la partida actual actualiza el perfil después de cerrarse. Reutilizar demos personales para aprendizaje global requiere finalidad, consentimiento y controles propios.

Prioridades, prácticas, oportunidades y seguimiento se diseñan con la [definición del producto](AI_COACH_PRODUCT_DEFINITION.md). Los conceptos pedagógicos no crean nuevos campos máquina por esta revisión. La eficacia de una práctica se evalúa aparte del juicio táctico y de la realización declarada/verificada.

El primer ciclo asistido utiliza una capacidad cuyo soporte se acredite y puede revisarse antes de completar todos los especialistas. Sus datos, comparación, revisión, historial previo y seguimiento tienen criterios de entrada propios. La ejecución local, la ayuda humana y una etiqueta de beta no sustituyen esos requisitos.

## Verificación, corpus y conservación

Aplicar pruebas positivas/negativas/indisponibles, invariancia al futuro y separación de capas, validación física de acciones y trazabilidad de exclusiones. Reportar soporte por partidas y contextos, no sólo filas. Conservar desacuerdos, abstenciones e intentos fallidos.

Los 44 bundles aprobados mantienen referencia canónica 3.8.0 y sus hashes. Migrar o promover exige su gate explícito, no reinterpretarlos como si contuvieran candidatos nuevos. Toda modificación funcional del parsing, exportación, schema o hechos derivados cumple el [smoke de una demo aprobada](operations/ai-coach-validation.md) tras pruebas y en TEMP nuevo retenido. La reorganización documental no lo ejecuta ni sustituye.

El estado y siguiente acción se consultan exclusivamente en el plan. Este contrato no pone a ejecutar automáticamente las demos descargadas, no levanta gates de entrenamiento y no sustituye una revisión de criterios nuevos por copiar una receta histórica.
