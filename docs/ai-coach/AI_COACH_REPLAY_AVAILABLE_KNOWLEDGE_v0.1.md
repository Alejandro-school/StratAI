# Representación del conocimiento disponible: IC100

Contrato experimental: `stratai.replay_context_input@11`, `stratai.team_replay_projection@13` y `stratai.replay_sound_information@3`. El [plan canónico](../AI_COACH_IMPLEMENTATION_PLAN.md) conserva estado, alcance autorizado y siguiente acción. Este documento describe la interfaz, no acredita comprensión táctica o aprendizaje.

Se usa la precisión de la demo completa para representar hechos legítimamente disponibles por perspectiva e instante: estado propio/aliado, contactos, sonido, utilidad, objetivo, recursos, acontecimientos e historia. La visión directa no es requisito universal. La utilidad propia conserva su seguimiento aunque esté fuera de pantalla. No se añade estado enemigo silencioso ni futuro por disponer de él en la demo.

El sonido mantiene las condiciones acordadas de perfil fijado, volumen, receptor vivo, rango estricto y distancia euclídea 3D desde el origen de la emisión al receptor. `source_position` localiza ese origen. `receiver_position` verifica la geometría y se excluye de los hechos enviados al modelo. La recepción y comunicación son posibles según el cálculo; la escucha subjetiva sigue desconocida.

`emitter_location` es una unión cerrada:

- `located`: `contact_id` opaco `audible-contact:N`, `position` finita XYZ del jugador en el mismo callback, `basis=native_player_at_admitted_sound_tick` y `emission_position_source` documentado. La fecha es `observation_tick=availability_tick` de la señal.
- `unavailable`: `reason=not_actor_attached_source` o `native_actor_unavailable`. Se conserva la señal y su origen; esta carencia no borra otros hechos conocidos.

La atribución exige vínculo directo nativo al jugador, bando conocido y un único snapshot del actor en esa emisión. No usa un propietario remoto ni posiciones de frames posteriores. No exige que el emisor siga vivo: una emisión de muerte también puede localizarlo en su fecha. El [predicado compartido](../../ai_coach/contracts/replay_actor_sound_policy.json) fija parejas fuente/position_source, familias del actor, exclusiones de impactos y perfiles exactos para familias mixtas. Explosiones, rebotes, bucles de fuego, puertas e impactos remotos no localizan automáticamente al dueño.

Los contactos se numeran por primera emisión admitida en orden causal; emisiones inaudibles o futuras no cambian los identificadores anteriores. La memoria distingue contactos del mismo tipo/región. Su continuidad expresa el vínculo técnico entre señales, sin atribuir reconocimiento humano de identidad, posición actual, seguimiento continuo ni censo completo de rivales. Los registros retenidos siguen fechados; los 1,5 segundos del mapa son una duración de presentación, no caducidad del conocimiento factual.

El lector protegido entrega ambas posiciones pertinentes a los seis adaptadores contextuales y al visor humano. El contexto de perspectiva del replay habilita explícitamente la variante nueva. El mapa coloca un punto discreto en la localización del actor cuando existe, o en el origen del efecto si falta atribución; el detalle se abre por selección. Conserva muestras históricas, límites y procedencia. El retroceso limpia la selección posterior. No usa la ayuda histórica del mapa basada sólo en killfeed.

Las variantes anteriores permanecen seleccionables sin la opción `availableKnowledge:true`. La variante nueva no modifica el corpus ni migra datos anteriores. La validación Python verifica forma, perfiles, geometría, causalidad y consistencia de una emisión entre receptores/muestras. La autenticidad del vínculo nativo requiere la comprobación independiente sobre el smoke real; un identificador opaco por sí solo no la demuestra.

Esto prepara hechos y situaciones para revisar y evaluar al intérprete existente. No ejecuta inferencia, recuperación de experiencias ni entrenamiento de parámetros. El diseño posterior del aprendizaje autónomo deberá conservar estas versiones y vías de disponibilidad, revisión humana y evaluación independiente por partidas.
