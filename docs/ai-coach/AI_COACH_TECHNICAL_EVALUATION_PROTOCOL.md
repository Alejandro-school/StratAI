# Evaluación y aprendizaje de especialistas

Protocolo de diseño actualizado el 18/10/2026. El [plan canónico](../AI_COACH_IMPLEMENTATION_PLAN.md) fija el estado, siguiente acción y gates. El [recorrido del 22/09 archivado](../archive/ai-coach/AI_COACH_TECHNICAL_EVALUATION_PROTOCOL_2026-09-22.md) conserva la optimización y selección de cinco partidas de aquella ejecución; no se reanuda como receta vigente.

## Definir la pregunta antes de los datos dependientes

Para cada experimento declarar tarea, historia/perspectiva/T0, unidad de experiencia, objetivos, horizontes cuando correspondan, cobertura y exclusiones. Distinguir objetivos observables automáticos de interpretación revisada y de comparación de acciones. Los requisitos son por tarea: un experimento de predicción no exige todas las fuentes de un recomendador prescriptivo.

## Calidad y particiones

Inventario, checksum, procedencia, duplicados, versiones de juego y mapa antes de materializar el lote. Asignar partidas completas a desarrollo/entrenamiento, validación/calibración y evaluación; controlar solapes y exposición previa. Las demos descargadas no están automáticamente procesadas o autorizadas como dataset. El número de filas no es número de observaciones independientes.

## Información equivalente

Comparar modelos o arquitecturas con la misma evidencia causal, declarar formatos, presupuestos y diferencias de herramientas. El futuro puede servir como objetivo de una tarea declarada, no como entrada de T0. Material usado para ajustar pasa a desarrollo. N01/N04/N10/W01 no son un test independiente nuevo.

## Métricas separadas

Medir hechos/contradicciones, integración contextual, alternativas y límites, suficiencia/abstención y calidad de interpretación mediante revisión semántica. Comprobar formato, referencias, causalidad y capacidad por separado. No atribuir verdad al protocolo ni usar al mismo modelo como única autoridad. Un juicio de acción exige soporte y alternativas viables; un predictor de evolución no lo demuestra.

## Especialistas y conjunto

Evaluar cada especialista y especialistas más coordinador frente a una referencia generalista. Conservar desacuerdos, errores, exclusiones y abstenciones. Medir costes y latencia; añadir complejidad cuando demuestre utilidad. Referencias, modelos tabulares, temporales o LLM se eligen por la tarea y una comparación justificada, sin un orden universal obligatorio.

## Mejora por versiones

Experiencias recuperadas, parámetros entrenados y perfil personal son capacidades distintas. Cada lote produce una versión candidata con lineage. Comprobar mejora y regresiones en datos separados antes de promoción. Las propuestas automáticas conservan su origen y no se autovalidan como intención o buena decisión porque coincidan con el desenlace. La revisión experta de juego y las condiciones de ejecución se aplican según el plan; este protocolo no inicia entrenamiento o reproceso.

## Mínimos de promoción

Antes de abrir el test final, fijar medidas, unidades, gravedad, umbrales por capacidad y regla de parada. Estos mínimos aplican a promoción prescriptiva. En desarrollo, el juicio individual del usuario basta para contrastar una jugada. El caso usado para ajustar queda en desarrollo.

| Medida | Condición acordada |
|---|---|
| Muestra y revisión formal | Por familia frecuente, al menos 100 prescripciones y dos revisores ciegos, uno externo. Justificar tamaño para familias raras e incluir abstenciones. |
| Fidelidad factual y del replay | ≥95 %, cero uso de futuro u oracle. Toda alternativa publicada supera la verificación física. |
| Correcciones válidas | ≥80 %, límite inferior del intervalo del 95 % ≥70 %. |
| Ejecutabilidad contextual | ≥85 %, límite inferior ≥75 %. |
| Preferencia frente a referencia | >60 %, límite inferior >50 %. |
| Cobertura | Hallazgo de alta confianza en ≥20 % de partidas elegibles. Informar también oportunidades y abstenciones. |
| Abstención esperada | ≥90 % en al menos 50 casos por familia con soporte insuficiente. |
| Aciertos reconocidos | ≥90 % correctos según revisión. |
| Utilidad percibida | ≥70 % del piloto encuentra al menos un consejo útil y accionable. Declarar muestra y límites. |
| Latencia y coste | Inferencia local p95 ≤2 min desde bundle disponible. Resumen ≤0,10 €/partida. Fijar límite mensual antes del piloto. Registrar hardware, contexto, concurrencia, extracción, tiempo humano, chat y almacenamiento por separado. |

Agrupar intervalos por partida y comprobar sensibilidad por jugador. Calibrar probabilidades sobre resultados observables. Para la beta pública acotada (9A, R06), congelar además las condiciones por gravedad y capacidad. Cualquier contradicción crítica sobre actor, bando, C4, recursos, corte o viabilidad impide publicar ese consejo. Se requiere decisión expresa de publicación.

Para Mirage integral (9B), la orientación longitudinal es un panel de 10–20 jugadores con ≥5 partidas cada uno y al menos seis con 15–20. Al menos cuatro de esos seis deben preferir la prioridad personalizada en comparación ciega, con una caída máxima de cinco puntos de exactitud frente a la global. Retorno de ≥60 % de invitados con otra partida. Para afirmar mejora del jugador, fijar antes práctica, retención, transferencia y oportunidades comparables. La mejora del coach requiere comparar versiones con herramientas equivalentes en partidas reservadas.

Los identificadores de los informes previos se leen así: 0 protección, 1A contrato, 1B hechos, 2 adquisición, 3 dataset, 4 comparaciones humanas, 5 modelos cuando aporten, 6 comparación de acciones, 7 perfil y práctica, 8 evidencia y conversación, 9A validación acotada y 9B Mirage integral. El [plan vigente](../AI_COACH_IMPLEMENTATION_PLAN.md) establece el orden de trabajo.
