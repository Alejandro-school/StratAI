# Conocimiento disponible por acciones y sonido

**Alcance de esta versión:** describe la variante anterior@10/@12 de origen sonoro, verificada bajo IC99. La aclaración posterior IC100 del usuario fija un principio general para todas las fuentes y confirma la posición real del CT localizable por sonido. Entregar el origen de emisión no demuestra que esta versión ya cumpla ese criterio. Véanse el [contrato humano actualizado](../../AI_COACH_CAPABILITY_AND_DATA_CONTRACT.md) y el [plan](../../AI_COACH_IMPLEMENTATION_PLAN.md) para su reconciliación pendiente. Se conservan íntegros el comportamiento y la evidencia históricos; esta nota no cambia código o datos.

Encuadre experto del20/10/2026, registrado en la [ficha de alcance](../../../outputs/stratai-e2-b5-knowledge-clarity-20261020/ALCANCE.md). El [plan canónico](../../AI_COACH_IMPLEMENTATION_PLAN.md) conserva exclusivamente estado y siguiente acción.

La replay completa sirve para reconstruir información que el equipo puede tener por sus acciones o por recepción sonora admisible. Un humo propio lanzado fuera de visión directa puede estar disponible para mapa e intérprete. El seguimiento aliado existente conserva proyectil, efecto activo y acontecimientos de inicio/fin con fecha y procedencia. Un fin sólo se muestra cuando está disponible al corte; no se adelanta desde el futuro ni se inventa con un temporizador universal.

La variante experimental se activa mediante `availableSoundPositions:true`, junto a `soundInformation:true`, en `createTeamReplayProjector`. Usa proyección `stratai.team_replay_projection@12`, entrada `stratai.replay_context_input@10` y faceta `stratai.replay_sound_information@2`. Los defaults @11/@9/sonido@1 y los44 bundles conservan su significado. No es una migración o promoción del corpus.

| Campo nuevo | Significado y destino |
|---|---|
| `position_model` | `native_sound_origin_under_calculated_reception`, en la faceta sonora. |
| `source_position` | XYZ nativo de la emisión fechada. Pasa al hecho `sound_signal` del intérprete. |
| `receiver_position` | XYZ nativo del receptor para recomputar distancia. Sólo auditoría de entrada, excluido del contexto del modelo y del HTML humano. |
| `position_basis` | En el hecho del intérprete, declara el modelo que habilita ese punto. |
| `available_knowledge_model` | `own_actions_and_admitted_sound_origins@1`, en el contexto y su evidencia humana. |

Se reutilizan perfiles/radios fijados, fuente Go admitida, volumen positivo, observador aliado vivo y distancia euclídea3D estrictamente inferior al radio. La proyección comprueba el enlace emisión/observación/receptor nativo. Python valida campos, números finitos sin booleanos, rango, distancia, fechas y consistencia de una emisión entre receptores y muestras. Cada emisión conserva un origen único aunque tenga receptores diferentes. La autenticidad nativa requiere además el smoke real y su comparación independiente.

El origen es el del **sonido**. Una explosión remota no coloca al dueño de la granada donde explota. El punto no aporta identidad reconocida, número de enemigos, trayectoria continua o ubicación actual tras la emisión. `perception.exact_position=unknown` conserva el desconocimiento de la precisión percibida por la persona; no niega el punto nativo que el modelo acordado pone a disposición. Recepción individual calculada y comunicación posible simulada siguen diferenciadas. La compatibilidad exacta con el build y la escucha efectiva siguen sin acreditar.

Las seis variantes contextuales del adaptador reemplazan la exclusión sonora anterior sólo para esta entrada explícita. Las entradas históricas conservan sus prompts. Un cliente simulado verifica el recorrido completo hasta renderizado y comprobación causal, sin ejecutar un modelo o atribuir calidad táctica.

El mapa muestra puntos discretos y geometría de utilidad. Etiquetas y rastros anteriores son opcionales; seleccionar con ratón o teclado revela descripción, fecha y fuente. La vista limpia retira un origen sonoro tras1,5s sólo por presentación. «Rastros anteriores» permite inspeccionar los puntos antiguos aún entregados, conservando su fecha; no mueve el origen ni impone caducidad a la memoria factual. Rebobinar limpia la selección posterior. No se admite la ayuda antigua de posición del tirador basada únicamente en killfeed dentro de la nueva variante: necesita una fuente de perspectiva que habilite el punto.

Esto mejora la entrada factual y su revisión. No demuestra aún mejora del intérprete existente, etiquetas correctas, evaluación independiente o aprendizaje de parámetros. Preparar situaciones, evaluarlas y diseñar después entrenamiento con revisión humana siguen siendo operaciones distintas.
