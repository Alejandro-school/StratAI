# Arquitectura del AI Coach por especialistas

Versión 3.4, 21/10/2026. La orientación por especialistas y coordinador está acordada con el usuario. Este documento concreta el diseño y sus límites; el [plan canónico](../AI_COACH_IMPLEMENTATION_PLAN.md) contiene el estado, orden, dependencias y siguiente acción. La [definición de producto](../AI_COACH_PRODUCT_DEFINITION.md) conserva la promesa y el [contrato](../AI_COACH_CAPABILITY_AND_DATA_CONTRACT.md) fija la separación de datos. Conserva IC100 para todos los agentes/modelos e incorpora IC101 para revisión individual de desarrollo/evaluación asistida; no describe componentes ya entrenados ni implementación general ya verificada.

## Responsabilidades

```mermaid
flowchart TD
    D[Demo validada] --> F[Hechos compartidos y experiencias causales]
    F --> S[Especialista de situaciones]
    F --> E[Especialista de economia]
    F --> M[Especialista de mecanica y aim]
    F --> O[Otros especialistas por capacidad]
    S --> C[Coordinador con evidencia y desacuerdos]
    E --> C
    M --> C
    O --> C
    C --> U[Respuesta unica y prioridades para el usuario]
```

| Responsabilidad | Aportación | Límite |
|---|---|---|
| Observación común | Identidades opacas, C4, tiempos, recursos, acontecimientos, perspectiva y disponibilidad. | No inventa lo que la demo no acredita. |
| Situaciones | Integra antecedentes y evolución; propone explicaciones compatibles y qué las reforzaría o debilitaría. | Posición no determina intención; una laguna local no invalida todo el contexto. |
| Economía | Recursos, opciones legales y consecuencias por contexto y entre rondas. | Elegibilidad, reglas y acción itemizada deben estar acreditadas para el juicio dependiente. |
| Mecánica y aim | Ejecución observable de duelos, mira, movimiento y disparos. | No inventa entradas de ratón, atención o precisión temporal ausentes. |
| Otras familias | Utilidad, apoyo/equipo, información y demás capacidades del producto, según agrupación que se diseñe. | Los nombres de ámbitos no obligan a un agente, modelo o servicio por cada ID. |
| Coordinador | Contrasta especialistas, conserva incertidumbre, resuelve incompatibilidades o las muestra y prioriza una respuesta global. | No decide por mayoría ni convierte una frase convincente en evidencia. |
| Perfil y práctica | Historial anterior del jugador, prioridades, ejercicios y seguimiento. | Aprender patrones del juego y demostrar eficacia de una práctica son tareas distintas. |

Un especialista puede combinar cálculo, modelos temporales, recuperación de experiencias y un LLM con herramientas. Su especialización procede de objetivos, datos y evaluación, no sólo de nombrarlo «experto». No se seleccionan aquí tamaños de modelos, proveedores o frameworks. Los servicios existentes se conservan; esta organización no exige varios servidores o GPUs permanentes.

## Configuración inicial local a validar

El usuario declara una AMD Radeon RX 7900 XT de 20 GB, un Ryzen 7 5800X3D y 32 GB de RAM. El MVP prioriza ese equipo local para reducir desembolso y probar la utilidad antes de ampliar infraestructura. La declaración de hardware no acredita todavía compatibilidad del runtime, capacidad de contexto, latencia ni viabilidad de entrenamiento.

Los especialistas se implementarán como responsabilidades lógicas con contratos de entrada/salida, herramientas, reglas y modelos cuando aporten valor. La configuración inicial a medir ejecuta las llamadas secuencialmente con un modelo residente cada vez; no presupone un proceso, modelo distinto o GPU por especialista. Un mismo modelo puede desempeñar varios roles sin que eso demuestre especialización aprendida. CPU y GPU se asignarán según las mediciones, sin imponer CPU como requisito artificial.

La propuesta de octubre de 2026 contemplaba comparar modelos de 9B y 27B. Para estimar si un modelo cabe en el equipo hay que contar la memoria que consumen los pesos, el contexto y la ejecución. El [plan vigente](../AI_COACH_IMPLEMENTATION_PLAN.md#decisión-sobre-modelos-y-entrenamiento) identifica los candidatos y las pruebas de calidad, memoria y latencia. Ajustar sus pesos requiere comprobar por separado el coste de entrenamiento y la mejora del consejo.

La orquestación debe acotar llamadas, contexto y reintentos por partida, consultar sólo ámbitos pertinentes y conservar los desacuerdos. Se comparará el conjunto con un generalista sobre la misma evidencia; si la coordinación no mejora calidad o utilidad de forma proporcionada a su coste, se simplifica. El presupuesto y las decisiones de gasto siguen pendientes en el plan; esta configuración no autoriza descargas, compras, entrenamiento o servicios externos.

## Información compartida y salidas de los especialistas

IC100 exige aprovechar toda la replay para reconstruir el máximo conocimiento disponible al jugador/equipo al corte. La preparación factual resuelve por código la traducción de acciones, señales y antecedentes a una representación que el modelo pueda utilizar. No exige que el modelo escuche el audio o vea el efecto para recibir información que el jugador podía obtener. Humo propio fuera de visión y posición real fechada de un CT localizable por sonido son ejemplos de un principio que se aplica a todas las fuentes pertinentes.

La capa compartida acredita fuente y disponibilidad; las herramientas permiten consultar sus hechos/derivaciones; cada especialista recibe el contexto pertinente y conserva sus hipótesis; el coordinador integra sobre esa misma referencia. La presentación usa la misma base, con detalles accesibles sin saturar el mapa. No se confunde un objeto o efecto remoto con la ubicación de su dueño ni una observación histórica con seguimiento actual.

Los contratos de entrada y la evaluación deben detectar también omisiones de conocimiento legítimo, además de filtraciones de información desconocida o futura. Se verifican casos donde el jugador conoce algo fuera de visión directa. Preparación de experiencias, comparación de modelos y entrenamiento posterior usan la misma política, con resultados y referencias reservadas separados. Una representación más completa necesita validación causal y semántica antes de atribuir mejoras al intérprete.

Todos consumen la misma referencia factual versionada, perspectiva y corte. Pueden consultar antecedentes pertinentes sin copiar el mundo a contextos incompatibles. Una conclusión registra fuentes y fechas, hechos utilizados, hipótesis y alternativas, desconocidos, ámbito, versión y límites. Probabilidades numéricas requieren una evaluación de calibración; la confianza autodeclarada por un LLM no basta.

El coordinador puede pedir contraste o datos adicionales dentro del alcance causal permitido. La validación de IDs/cantidades se realiza por código cuando sea recomputable. Interpretaciones y preferencias requieren evaluación semántica; un segundo agente no es automáticamente un juez independiente.

Ejemplo: una muerte de entrada puede acompañar una ejecución mecánica mejorable y, a la vez, permitir un trade útil. El coordinador conserva ambas facetas y la incertidumbre; no etiqueta la jugada sólo por la muerte, la kill posterior o una votación de especialistas. Es un ejemplo de diseño, no una regla táctica implementada.

## Aprender de las demos

```text
Archivo de demos
  -> inventario, procedencia, duplicados y calidad
  -> partición por partidas y contextos relevantes
  -> experiencias con historia disponible, acción y resultados separados
  -> objetivos observables automáticos y revisiones semánticas identificadas
  -> entrenamiento de candidatos por tarea y memoria de casos
  -> evaluación en partidas nuevas y comparación con el modelo base
  -> promoción versionada sólo si demuestra mejora
```

Las demos pueden proporcionar objetivos automáticos de evolución, acciones y resultados observados. Aprender a imitar o anticipar una secuencia no demuestra que esa acción fuera preferible. Intención mental, efectos de una práctica y futuros alternativos no se obtienen como verdades mirando el desenlace. Revisiones humanas y propuestas de modelos conservan autoría, motivos, alternativas y desacuerdos.

IC98 establece como objetivo mejorar con autonomía a partir de muchas partidas, conservando revisión humana. La propuesta técnica es un ciclo por lotes: extraer señales verificables, producir ejemplos candidatos con procedencia, seleccionar revisión experta por criterios congelados y una muestra de control, ajustar una versión candidata y evaluarla frente a la referencia en partidas no usadas para ajustar. La revisión semántica independiente conserva sus requisitos. La frecuencia, volumen, criterios de selección, objetivos y componente ajustable siguen por diseñar y medir; no se elige aquí un método de entrenamiento ni se promete cabida local.

Las señales automáticas y las interpretaciones propuestas mantienen niveles de evidencia distintos. El experimento de interpretación de octubre de 2026 admitía la predicción de hechos como tarea auxiliar y evaluaba por separado la interpretación. Recomendar acciones o atribuir intenciones quedaba fuera de aquella pregunta. Confianza autodeclarada, acuerdo entre copias del mismo modelo o acierto del desenlace no son por sí solos un criterio de verdad semántica. Los pseudoetiquetados, si se usan, se separan de referencias humanas y datos observados, con filtros, exposición y peso documentados. Se conservarán fuentes reales y versiones previas para detectar regresiones y refuerzo de errores.

La memoria recupera experiencias para una inferencia posterior. El entrenamiento modifica parámetros de un componente ajustable. Un análisis o informe de agentes no realiza por sí mismo ninguna de esas operaciones. Los nuevos lotes generan versiones candidatas que se evalúan también sobre capacidades anteriores; la producción no cambia silenciosamente tras cada demo.

<a id="primer-especialista-situaciones"></a>

## Interpretación de situaciones en el diseño de octubre de 2026

La representación debe abarcar situación, evolución, interpretación e incertidumbre. Los datos C4, zonas, ronda, acontecimientos, información disponible, granadas y sonido son insumos de este especialista y de otros ámbitos. Las hipótesis se justifican por el episodio y pueden mantenerse, competir o revisarse sin una etiqueta única obligatoria.

El experimento propuesto distinguía dos tareas con etiquetas y métricas propias. Una consistía en anticipar una evolución observable y la otra en revisar una interpretación. El diseño requería concretar la historia necesaria, las exclusiones, la cobertura y, para una predicción, el horizonte temporal.

Se compara capacidad semántica separada de formato, referencias, latencia y coste. El modelo general actual es una referencia de desarrollo, no una elección permanente. Una comparación debe conservar hechos y perspectivas equivalentes y declarar formatos y presupuestos; no enseñar al candidato las correcciones o el futuro del caso reservado.

## Integración y respuesta única

El coordinador puede razonar sobre las contribuciones, alternativas y prioridades, con respaldo trazable y posibilidad de abstención. La evaluación de una acción y su ejecución permanecen separadas. Una recomendación de error exige una alternativa viable mejor respaldada con la información de entonces; el texto final no puede sustituir ese contraste.

La comparación conserva el criterio de valor esperado respaldado. En el MVP puede expresarse como preferencia ordinal explicada, equivalencia o evidencia insuficiente sin inventar probabilidades o deltas numéricos. Los números requieren objetivo y evaluación propios, incluida calibración cuando corresponda; los valores no estimados permanecen explícitamente no disponibles bajo un contrato runtime validado.

Converger en una respuesta es orquestación. Converger en un único conjunto de pesos requeriría entrenamiento conjunto o destilación y evaluación adicionales. Esa segunda opción no está elegida ni ocurre automáticamente por intercambiar informes.

## Ciclo de coaching desde una capacidad elegible

El diseño del 21/10/2026 proponía empezar por la interpretación de situaciones y permitía estudiar el ciclo partida → perfil previo → prioridad → práctica → seguimiento con una capacidad elegible. Aquel piloto asistido exigía hechos, alternativas viables y revisión humana de cada consejo entregado. Cuando faltaba esa base, sólo cabía explorar la situación y conservar la incertidumbre sobre cualquier supuesto error.

En IC101 (21/10/2026) el usuario acordó aportar por sí mismo las revisiones de desarrollo y evaluación asistida. Los cinco amigos profesionales declarados quedaron como recurso opcional. Para esas revisiones se registran horas, autoría, exposición y procedencia. Una referencia individual acredita el juicio de su autor. La evaluación independiente sigue las condiciones del plan. Esta decisión no convierte registros de revisión en aprendizaje de pesos o perfil.

El diseño de octubre contemplaba cubrir Mirage de forma integral y admitía una primera beta de alcance limitado. La publicación exige capacidades aprobadas, alcance explícito, evaluación del ciclo y una decisión propia. Según el [plan vigente](../AI_COACH_IMPLEMENTATION_PLAN.md), tanto el piloto que mide la mejora del jugador como la experiencia en producción entregan el consejo de forma autónoma. La revisión experta se realiza durante el desarrollo y la evaluación, fuera de la entrega al jugador.

## Evaluación y alcance

Medir cada especialista y la combinación frente a una referencia generalista. La arquitectura debe justificar su coste, coordinación y latencia. La cantidad de agentes no es una métrica de calidad. Un desacuerdo puede exigir revisión o abstención, no desaparecer en una síntesis fluida.

La viabilidad experimental y la aptitud para lanzamiento se evalúan por separado. Superar un experimento no acredita recomendaciones públicas: antes de abrir su test se concretan los criterios de lanzamiento y los gates de cada capacidad. Esta revisión no introduce umbrales numéricos nuevos ni rebaja los vigentes. La evaluación debe distinguir calidad semántica, fidelidad factual, errores críticos, cobertura/abstención y utilidad del ciclo; el formato correcto no sustituye esas comprobaciones.

Separar desarrollo, validación/calibración y evaluación por partidas; controlar duplicados, ventanas solapadas, participantes y cambios de juego según la tarea. El test no se usa para seleccionar prompts, entrenar o adjudicar decisiones de desarrollo. Las acciones no observadas mantienen incertidumbre y soporte explícitos.

Perfil personal, memoria de experiencias, conversación y datos de aprendizaje global son registros distintos. La reutilización de demos del usuario requiere su finalidad y consentimiento. La [arquitectura v2.1 archivada](../archive/ai-coach/AI_COACH_MODEL_ARCHITECTURE_v2.1_2026-09-17.md) conserva las decisiones anteriores; las restricciones de un LLM exclusivamente redactor y del entrenamiento excluido por principio no rigen este diseño.
