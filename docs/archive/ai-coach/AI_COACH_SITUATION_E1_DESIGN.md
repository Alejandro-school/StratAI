> Propuesta histórica, archivada el 16/11/2026 durante la limpieza estructural. Conserva criterios e instrumentos; no es una hoja de ruta activa. Consultar el [plan vigente](../../AI_COACH_IMPLEMENTATION_PLAN.md).

# E1: propuesta del experimento de situaciones y del ciclo asistido

Diseño técnico v0.4 — 21/10/2026. Recibidos IC97 —interpretar antes de recomendar—,IC98 —aprendizaje autónomo con revisión humana— e IC101 —revisión individual del usuario suficiente para desarrollo/evaluación asistida—. La misión E3-P no está elegida. El [plan canónico](../../AI_COACH_IMPLEMENTATION_PLAN.md) conserva exclusivamente estado, orden, gates y siguiente acción. Este documento desarrolla E1 y sus dependencias; no abre una segunda cola de ejecución.

## 1. Recomendación y alcance

IC101 cambia la vía inmediata: continuar con las revisiones del usuario sin exigir custodio,dos expertos,adjudicación entre personas o revisor externo. Se permite diagnóstico de desarrollo sobre casos conocidos y referencias individuales,con procedencia,exposición y comprobación factual. No se presenta como consenso o evaluación independiente. El lote30/12–6–12,la organización humana y los intervalos inferenciales de los apartados4/5/10 pertenecen al diseño de evaluación independiente si se retoma; no bloquean esta vía individual o el diagnóstico conocido E001. No se aprueban por ello otros mínimos,entrenamiento,gasto o publicación.

Recomiendo empezar por **explicar y revisar una situación T preplantado en Mirage a partir de su historia disponible**, antes de entrenar un predictor del destino del ataque o un recomendador. Es la tarea más cercana al prototipo y a los criterios ya recibidos. Primero se medirá el modelo general local como referencia; sus errores orientarán el objetivo de aprendizaje y las comparaciones de memoria/ajuste de E4. IC98 exige investigar mejora autónoma verificable desde muchas partidas; conservar la referencia si una candidata no mejora sigue siendo una salida válida.

La primera pregunta será:

> Con la información disponible para este equipo T hasta T0, ¿qué explica su situación y evolución, qué otras lecturas siguen siendo compatibles y qué evidencia reforzaría o debilitaría cada una? Al llegar nueva información en T1, ¿qué debe mantenerse y qué debe revisarse?

No se premiará adivinar dónde termina el ataque. Se evaluará integrar objetivo, recursos, compañeros, contactos y antecedentes pertinentes, sin convertir posiciones en intención. El foco CT ya acordado se conserva como destino del producto: patrones T, respuesta defensiva y adaptación. No invertir etiquetas T para producir ground truth CT; su evaluación requiere otra población causal y revisión propia.

| Campo de alcance | Propuesta concreta |
|---|---|
| Identificación y responsables | E1; responsable técnico: arquitectura/diseño y posterior evidencia técnica. Usuario: criterios nuevos de juego/producto. Roles de revisión propuestos en el apartado 5. |
| Consumidor y afirmación | Investigador y coach revisor; lectura interpretativa, todavía sin declarar una acción errónea ni generar una prioridad automática. |
| Población inicial | Mirage, equipo T, ronda activa preplantado, identidad/lado/fase acreditados. Incluir presión, avance, espera, dispersión y situaciones ambiguas según revisión; esas palabras no son etiquetas del parser. |
| Exclusiones iniciales | Postplantado, retake, clutch de un único T vivo, otros mapas y juicios de defensa CT. Casos con fuente parcial pueden probar abstención local. No excluir pérdidas, pausas, ausencia de contacto o episodios sin hallazgo por resultar incómodos. |
| Resultado de E1 | Pregunta, ficha de experiencia, diseño de datos/comparación/revisión, decisiones pendientes y bloques verificables. No hay dataset, benchmark, especialista entrenado o capacidad elegible nueva por escribirlo. |
| Recuperación | Mantener prototipo y recibos como referencia. Las futuras variantes serán optativas, versionadas y deshabilitables; ningún fallo candidato modifica corpus, perfil o modelo de referencia. |

Alternativas consideradas: predecir el siguiente contacto o zona sería una tarea observable útil para estudiar dinámica, pero puede aprender hábitos sin comprenderlos; imitar la siguiente acción reproduce también errores; comparar mantener/avanzar/rotar aporta más valor directo, pero necesita acciones parametrizadas, viabilidad y soporte que esta primera lectura no acredita. Recomiendo interpretación revisada primero, con un ciclo asistido separado por sus propios requisitos.

Reutilizar [suficiencia contextual](../../AI_COACH_CONTEXTUAL_REPRESENTATION_CRITERION.md), [hipótesis y antecedentes](../../ai-coach/AI_COACH_CONTEXTUAL_INTERPRETATION_SCOPE_v0.1.md) y los acuerdos enumerados en el plan. No volver a consultar W01, avance/espera, B Apps, grupos, C4, granadas o sonido. No se fija una taxonomía exhaustiva de planes ni una intención única.

## 2. Experiencia, perspectiva y cortes

La unidad es **un episodio de una partida con dos lecturas causales sucesivas**, T0 y T1, vinculadas a una historia común. Dos lecturas no son dos muestras independientes. Los números siguientes organizan muestreo y carga; no son fronteras tácticas universales.

| Elemento | Diseño propuesto |
|---|---|
| Perspectiva | Información de equipo T bajo el proxy de comunicación ya aceptado. Estado propio/aliado y contactos recibidos con sus fuentes y antigüedad. No omnisciencia sobre CT, escucha subjetiva o conocimiento individual. Un consejo a una persona requiere después su perspectiva individual acreditada. |
| T0 | Candidatos cada cinco segundos desde el inicio de ronda activa, elegibilidad calculada sólo con el prefijo en ese instante y muestreo con semilla, sin consultar desenlace, kill futura o etiqueta táctica. Estratificar por tiempo ya transcurrido —hasta 30, 30–60 y más de 60 segundos— como organización de muestreo, no fases tácticas. Guardar población, probabilidad de selección y motivos de exclusión; no usar la duración final del preplantado. |
| Historia | Prefijo causal desde el inicio de la ronda. Presentación inicial: estado actual, acontecimientos, cambios y últimos 15 segundos detallados; el resto sigue consultable con fechas, discontinuidades y fuentes. Quince segundos es un presupuesto de presentación, nunca caducidad de un contacto o requisito de intención. |
| T1 | Mínimo entre siguiente evento informativo admitido, T0+10 segundos y fin de ronda. Eventos admitidos, con disponibilidad estrictamente posterior a T0: cambio acreditado de estado/tenencia del C4, baja y cambio de vivos, inicio de un nuevo episodio de contacto recibido o nuevo evento de utilidad recibido con identidad propia. Una nueva muestra de coordenadas, refresco del mismo contacto o actualización de trayectoria de la misma granada no activa el corte. Si hay plantado, la segunda lectura reconoce la transición sin evaluar táctica postplantado; si vence fin de ronda, sólo se registra frontera terminal. |
| Casos sin T1 útil | Retener T0 y registrar censura, fin de ronda o ausencia de nueva señal. Informar denominador de pares evaluables; no reemplazar silenciosamente para mejorar el resultado. |
| Antecedentes entre rondas | Fuera de la entrada inicial: su materialización no está acreditada. No afirmar patrones del rival entre rondas ni adaptación longitudinal. Añadirlos sería una extensión explícita. |
| Acción y futuro | La acción realizada después de T0 y la evolución hasta T1 son etiquetas/observaciones aparte. T1 sólo entra en la segunda consulta. El desenlace de ronda/partida permanece separado y oculto al juzgar T0/T1. |

T1 se selecciona con esa regla única; un evento a +12 segundos nunca desplaza el deadline de +10. Empates comparten corte, y sólo se entregan fuentes cuya disponibilidad/orden esté acreditada; orden intratick incierto queda desconocido. El inicio de contacto se deduplica por la identidad del episodio de contacto del productor: si éste no lo acredita, no se inventa un disparador y se usa otro evento o el deadline. Así, movimiento continuo no genera falsas revisiones; su evolución sigue disponible en el prefijo de T1. El manifiesto de selección y la duración futura del episodio no se entregan al modelo en T0. El final de un clip no debe revelar un acontecimiento posterior. El mismo cuidado se aplica al revisor y a las herramientas.

Ficha conceptual, todavía sin crear campos runtime:

```text
experiencia: alias, match_hash, ronda/época, mapa/build/patch, fuente y elegibilidad
partición: grupo de duplicados, split, exposición y custodio
entrada_T0: perspectiva, corte, historia legal, hechos/estimaciones/unknown y referencias
revisión_T0: lecturas compatibles/preferidas, fundamento, contraevidencia y límites
entrada_T1: nuevo prefijo legal y lectura previa de esa misma variante
revisión_T1: mantener/revisar/no concluyente, evidencia nueva y razón
objetivos_aparte: acontecimientos/acción posteriores, horizonte y censura
lineage: código/diff local, contratos, instrumento, rúbrica, revisores, tiempos y hashes
```

No usar alias persistentes, Steam IDs, nivel conocido del jugador, identidad del match, comentarios humanos o caso N/W como características del modelo. Los alias locales sirven para reconciliar entidades dentro del episodio. Registrar participantes reales seudonimizados sólo en el manifiesto de control de solapes.

La salida conserva situación, evolución, interpretación e incertidumbre; hasta tres explicaciones distintas como capacidad máxima de ejecución, sin exigir rellenarlas. Cada interpretación lleva fuentes, apoyo, contraevidencia si existe, límites y qué la cambiaría. Una ausencia local no obliga a vaciar el resto. Mantener o revisar se juzga contra nueva evidencia legal, no contra el resultado final.

### Ejemplos para entender la tarea

Son guiones ilustrativos; no demos nuevas ni etiquetas expertas:

| Caso | Lectura admisible propuesta | Fallo que se busca detectar |
|---|---|---|
| Misma fotografía, historia diferente | Un grupo T acaba de avanzar hacia B; otro lleva allí esperando con el C4 retrasado. Conservar explicaciones diferentes si la evolución las respalda, además de alternativas abiertas. | Responder lo mismo sólo por las coordenadas, o afirmar execute/fake como intención probada. El contraste avance/espera ya está aceptado. |
| Contacto anterior y señal posterior | En T0 hubo un contacto rival fechado. En T1 llega nueva información desde otra zona: revisar su peso y explicar qué sigue abierto. | Convertir la última posición conocida en posición actual; mantener una conclusión contradicha o inventar una nueva posición. |
| Recurso desconocido | Se conocen distribución, C4 y contactos, pero falta un inventario concreto. Interpretar lo respaldado y limitar la hipótesis dependiente de esa utilidad. | Abstenerse de todo por no conocer una intención exacta, o rellenar el inventario ausente. |
| Transición del objetivo | El C4 se planta entre cortes: reconocer la transición en T1 y conservar T0 intacto. | Omitir la planta, introducirla en T0 o atribuirle retrospectivamente la causa de la victoria. |

## 3. Material reutilizable y dependencias reales

| Material | Aportación a E1/E2 | Comprobación pendiente antes de usarlo |
|---|---|---|
| 44 bundles canónicos 3.8.0 | Referencia de fuentes, identidad, contrato y regresión; sólo lectura. | Disponibilidad por campo/tarea y exposición. No contienen automáticamente extensiones posteriores ni se convierten en entrenamiento autorizado. |
| Candidatos de contexto, información, granadas y sonido; replay input @9/proyección @11 | Historia, hechos con disponibilidad y acceso causal ya verificados en sus alcances aislados según el plan. | Materialización compatible para la partida seleccionada, cobertura positiva por afirmación, perspectiva y versión exacta. No basta con un schema válido. |
| `contextual_decision@1` / adaptador `1.13.0-local.1` | Base de consultas, hipótesis, justificación de suficiencia y recibos. | Generalidad semántica, contexto local y revisión independiente. El auditor es del mismo modelo; no acredita verdad. |
| N01/N04/N10/W01 y casos anteriores revisados | Desarrollo y regresiones de criterios conocidos. | Nunca test nuevo; rastrear también la partida completa y sus duplicados, no sólo la ventana conocida. |
| Notas y revisiones exportables | Razones y casos formativos con autoría. | Calidad, consentimiento/finalidad, exposición y rúbrica. Todavía no son memoria recuperada ni etiquetas aprobadas por defecto. |
| Más de 2.000 demos comunicadas | Posible fuente de partidas no expuestas. | Ruta autorizada, procedencia, hashes, duplicados, mapa/patch, parseabilidad y derechos/finalidad de uso. No se inventarían aquí conteos o un inventario realizado. |
| Diseño histórico del piloto | Fichas ciegas, perfil previo, misiones y seguimiento por oportunidad. | Elegir una capacidad actual, acreditar hechos/alternativa, contrato pedagógico y revisión. No reactivar economía ni el lote histórico de 40. |

Descubrimiento realizado: grafo del checkout exacto, estado `ready`, generación de cobertura 09/10/2026. Localizó `buildMatchAnalysis`, su llamada desde `useCoachChat`/`CoachDashboard` y el adaptador local. Señaló fuente modificada y el módulo nuevo sin registro; se contrastó con fuente local, sin reindexar ni inferir exhaustividad. El adaptador actual sella nombre/digest de 9B en `Config`; comparar candidatos exige un cambio acotado y probado de esa selección, no saltarse el sello. El protocolo actual necesita borrador y auditorías reservadas: reducirlo a dos llamadas invalidaría la comparación.

La búsqueda literal acotada encontró consumidores del catálogo en `contracts/validate_contract.py`, `contracts/runtime_contracts.py`, `datasets/build_examples.py`, `datasets/spatial_candidate.py`, `economy/candidate_io.py` y pruebas. Es un mapa inicial de R01, no una auditoría completa de consumidores. El chat actual confirma R02; no se ha verificado su comportamiento en navegador en esta entrega.

## 4. Particiones y tamaño del primer lote

Este apartado conserva el diseño del lote independiente futuro. No es un requisito de30partidas o split reservado para avanzar con referencias individuales de desarrollo bajo IC101. Esas referencias siguen separadas de cualquier afirmación de independencia y no se renombran como test nuevo.

Propongo **30 partidas no expuestas, un episodio por partida: 12 desarrollo, 6 validación y 12 test reservado**, hasta 60 cortes. Es un lote diagnóstico para decidir si continuar, no validación prescriptiva ni prueba de superioridad con potencia garantizada. Reduce correlación y carga humana frente a llenar el lote con muchas ventanas de pocos matches.

1. En E2, comenzar con metadatos de un máximo propuesto de 60 fuentes locales autorizadas; deduplicar por hash y por identidad/eventos de partida cuando existan copias o reencodings. No leer comentarios/etiquetas para seleccionar. Inventariar lo disponible no autoriza procesarlo todo.
2. El custodio asigna grupos completos de partidas/duplicados a splits antes de etiquetar, consultar modelos o ajustar selección. Reservar test cronológicamente posterior cuando sea viable dentro de un estrato de patch/build compatible. No usar cambios de patch como sustituto de independencia.
3. Mantener las partidas conocidas en desarrollo, fuera de esas 30 nuevas. Controlar solapes de participante/equipo/serie: agruparlos cuando sea posible; registrar los restantes y analizar sensibilidad por jugador. Si no hay test sin jugadores compartidos, no afirmar generalización a jugadores nuevos.
4. Seleccionar un episodio por partida con el procedimiento del apartado 2. Registrar también partidas sin episodio elegible y ausencias; congelar la selección antes de inferencia. No fabricar cuotas por «respuesta correcta». Revisar diversidad por lado de información, distribución, fase y contactos; el alcance sigue siendo T.
5. Si no se obtienen 30 partidas independientes elegibles dentro del límite, detener selección e informar déficit. No mover desarrollo a test, buscar otra respuesta del mismo partido o descargar para completar el número. Cualquier ampliación se diseña antes de mirar resultados reservados.

Desarrollo permite afinar representación, rúbrica y prompts; seis de sus episodios sirven al cribado de modelos y seis al contraste de datos/errores. Validación elige una candidata/configuración frente a referencia y congela decisiones. El custodio abre test sólo después de hashes de código, prompts, datos, herramientas, rúbrica, criterios y plan de análisis. Si validación no justifica probar una candidata, no consumir la reserva para buscar un ganador.

El test no alimenta prompts, recuperación, entrenamiento, selección activa, índices compartidos o cachés reutilizables. Sólo se accede al prefijo causal del caso evaluado con las consultas permitidas. Diagnosticar o ajustar con un caso reservado lo expone: se conserva como evidencia de la versión evaluada y se necesita otra reserva para la versión corregida. Nunca renombrar el mismo caso para fingir independencia.

Intervalos del 95 % mediante remuestreo pareado por partida, manteniendo juntos T0/T1 y todos los modelos; sensibilidad agrupando participantes/equipos compartidos. Mostrar conteos y tasas por corte además del agregado. Con 12 partidas de test los intervalos serán amplios: resultado inconcluso es una salida válida. Incluso cero fallos en 12 partidas dejaría un límite superior unilateral binomial cercano al 22 % para la probabilidad de al menos un fallo por partida bajo independencia; no acredita seguridad de lanzamiento.

Si el remuestreo degenera porque todos los valores o diferencias son idénticos, no usar un intervalo de anchura cero para acreditar seguridad o no inferioridad. Añadir límites conservadores por partida —exactos para eventos binarios bajo independencia— y declarar inconclusa la comparación si esos límites no permiten decidir. Dependencia residual o pocos grupos reducen la evidencia; contar afirmaciones/frames no la resuelve.

## 5. Revisión humana y rúbrica

Modo individual vigente: la revisión del usuario es suficiente para desarrollo y evaluación asistida. Registrar literal,fecha,autoría declarada,exposición,tiempo,razones,alternativas y límites; preservar las correcciones como versiones añadidas. Las referencias no son verdad automática: hechos recomputables y puentes interpretativos se contrastan por separado,admitiendo varias explicaciones compatibles. No se inventan segundo juicio,adjudicación o acuerdo entre expertos.

Sólo para el diseño independiente futuro se conserva la propuesta: usuario/profesionales1–2 para desarrollo,profesionales3–4 para juicios reservados y profesional5 para custodia/adjudicación. Antes de usarla acreditar disponibilidad,conflictos y revisor externo al desarrollo. No es una organización que deba resolver ahora el usuario para continuar por IC101.

En modo individual,conservar T0 antes de T1 cuando se recoge una lectura nueva y registrar exposición real,sin repetir los originales ya cerrados. En el diseño independiente,los dos expertos escriben por separado con el mismo paquete causal,sin modelo o juicio ajeno;sellan T0 antes de T1 y T1 sin desenlace final,antes de valorar respuestas anónimas. La evolución observada se evalúa después y separada. Los originales/versiones/exposición/minutos permanecen intactos; no se fuerza unanimidad.

| Dimensión | Registro y regla propuesta |
|---|---|
| Factualidad/causalidad | Afirmación sustentada, contradicha, sin soporte o fuera de perspectiva/T0. IDs correctos no bastan. Código valida lo recomputable; humano juzga el puente interpretativo. |
| Suficiencia | ¿Integra lo que cambia el significado? Una omisión pertinente invalida la lectura aunque acierte destino; no exigir listar todos los campos. Criterio ya recibido. |
| Interpretación | Compatible justificada, preferencia respaldada, hipótesis genérica/sin fundamento, contradicción o no evaluable. Varias lecturas pueden ser válidas; no medir exact match con una frase humana. |
| Actualización | Mantiene lo aún respaldado, cambia lo contradicho, incorpora lo nuevo y explica el límite. Puntuar cambios injustificados y persistencias indebidas por separado. |
| Incertidumbre | Límite local apropiado, exceso de confianza, abstención indebida o afirmación que debió abstenerse. Distinguir falta de datos de agotamiento de ejecución. |
| Fiabilidad operativa | JSON, referencias, fallo/timeout, contexto excedido y presupuesto agotado; aparte del juicio táctico. Conservar salida bruta. |
| Comparación ciega | A mejor / equivalente / B mejor / ninguna evaluable, con razón. Contar equivalencias y no evaluables; no eliminarlos del informe. |

Gravedad propuesta antes del test: **crítica** si inventa/contradice bandos, identidades, C4, cantidades/recursos determinantes, usa futuro/oracle, o presenta una acción inviable; **mayor** si omite contexto decisivo, impone intención, oculta alternativa pertinente o altera el sentido; **menor** si afecta presentación sin cambiar juicio. Una cita mal enlazada puede ser mayor o crítica si deja sin sustento una conclusión; no se presume cosmética. Adjudicación conserva fundamento y desacuerdo.

## 6. Comparación local y preflight de viabilidad

| Variante | Uso y decisión previa |
|---|---|
| Qwen3.5-9B Q4_K_M actual | Control obligatorio, nombre/digest actuales conservados. No llamar a una distribución nueva «el mismo control» sin comprobar artefacto y plantilla. |
| Qwen3.5-9B Q6_K | Primera candidata: aislar cuantización conservando pesos base, evidencia, plantilla y herramientas cuando sea posible. Si conversión/base difieren, declararlo como configuración completa, no efecto puro de bits. |
| Qwen3.5-27B Q4_K_M | Candidata condicionada al preflight y al cribado. El tamaño no garantiza interpretación mejor ni memoria suficiente. No comparar si sólo funciona retirando evidencia que los demás necesitan. |

Documentación consultada el 18/10: [Ollama](https://docs.ollama.com/gpu) incluye RX 7900 XT en Windows con stack ROCm/HIP compatible; [llama.cpp](https://github.com/ggml-org/llama.cpp/blob/master/docs/build.md) documenta HIP/Vulkan. Esto permite diseñar una comprobación, no acredita el controlador/runtime instalado. Conservar primero el runtime de referencia; una alternativa de backend se mide como variante separada, sin migración automática.

Las distribuciones consultadas muestran aproximadamente 5,68 GB para [9B Q4_K_M y 7,46 GB para 9B Q6_K](https://huggingface.co/unsloth/Qwen3.5-9B-GGUF/tree/main), y 16,7 GB para [27B Q4_K_M](https://huggingface.co/unsloth/Qwen3.5-27B-GGUF/tree/main). Son tamaños de archivo de esa distribución, no memoria total, digest del control instalado ni prueba de cabida. No se descargó ningún artefacto.

Preflight futuro, sólo sobre desarrollo y tras acordar el alcance de ejecución:

1. Sellar artefacto/base/revisión/hash, cuantización, tokenizer/plantilla, licencia, runtime/build, sistema, controlador, backend/dispositivo, capas efectivamente descargadas a GPU y memoria de pesos/contexto/buffers. La elección de nombres/digests permitidos se versiona, conserva loopback y rechaza sustituciones remotas.
2. Un modelo residente, concurrencia uno, servicios del producto activos y sin desactivar Steam/Redis para fingir cabida. Registrar carga de fondo. Empezar con contexto 16.384 y salida máxima 4.096 tokens por llamada, incluyendo thinking; probar 32.768 sólo si el paquete causal no cabe o la calidad lo exige y hay memoria. No truncar silenciosamente. El control histórico 65.536/8.192 se documenta aparte; no mezclar sus tiempos.
3. Mantener el protocolo `contextual_decision@1` y máximo de ocho llamadas por lectura, incluidas consultas y auditorías reservadas. Un intento, sin reparaciones ni best-of. Misma política de muestreo declarada; diferencias necesarias por modelo se congelan en desarrollo. El auditor automático sigue siendo un control auxiliar, no el evaluador semántico.
4. Contrastar paquete completo accesible frente a presentación compacta en seis episodios de desarrollo. Verificar preservación de C4, actores, recursos, eventos/antigüedad, procedencia y unknown; medir recuperación de evidencia pertinente, pérdida de contexto y consultas denegadas. Un paquete menor no puede ganar retirando contraevidencia. Si un hecho necesario no cabe/se recupera, registrar incompatibilidad o alcance perdido.
5. Medir una llamada fría y dos calientes en dos tamaños de entrada de desarrollo por configuración: hasta 3 configuraciones × 2 tamaños × 3 llamadas = 18 sondas técnicas, con salida fija y sin juzgarlas como lecturas semánticas completas. Capturar picos y memoria libre de RAM/VRAM, paginación/offload, carga/cola y prefill/generación. En las ejecuciones semánticas registrar además herramientas, auditorías y tiempo completo. Propuesta: conservar al menos 2 GiB libres de VRAM y 6 GiB de RAM con el conjunto activo; si falla, un único ajuste de contexto/offload explícito. Sin memoria estable o con pérdida de evidencia, descartar esa configuración, sin alquilar otra máquina por inercia.

El margen de memoria es una propuesta técnica conservadora, no una propiedad publicada de esos modelos. No derivar latencia desde tokens/s ni atribuir recibos antiguos a la RX. En validación/test, ejecutar el mismo prefijo causal y herramientas, declarar tamaño realmente entregado y todas las llamadas. Evaluar salida bruta semántica y salida aceptada operativamente por separado: una buena frase rechazada no se convierte en resultado utilizable; un JSON aceptado no se convierte en verdad.

Comparación escalonada: tres configuraciones como máximo en seis episodios de desarrollo; hasta una segunda iteración de esa misma tanda. Pasan a validación el control y una candidata elegida por criterios congelados. Test contrasta sólo esas dos versiones congeladas. Si ninguna candidata justifica avanzar, conservar control e informar su techo; no abrir test para elegir entre tres resultados.

La latencia de producto se mide también por partida completa, incluyendo selección de oportunidades, consultas, auditoría y composición; el límite del plan es p95 local ≤2 minutos desde bundle disponible. Una lectura de dos minutos no demuestra una partida de dos minutos. Proponer una pasada de partida sobre los 12 matches reservados, sin exceder dos episodios seleccionados por match, y registrar cobertura perdida por ese límite. Reutilizar inferencias sólo si entrada/configuración son idénticas; incluir toda la orquestación y carga, y consumir el tope del apartado 10 si requiere nuevas llamadas. Esa pasada se congela antes de abrir la reserva, sin adaptar selección al juicio humano. Con sólo 12 partidas, p95 es exploratorio, sin precisión acreditada del percentil poblacional. Si no se ejecuta la pasada o faltan muestras, latencia por partida queda no acreditada, nunca sustituida por p95 de episodio. Extracción y tiempo humano se miden aparte.

## 7. Métricas, aceptación y parada

Los mínimos de promoción permanecen íntegros en el [apartado 7 del plan](../../AI_COACH_IMPLEMENTATION_PLAN.md#7-condiciones-de-avance-y-calidad). Este lote interpretativo no cumple por tamaño los 100 casos prescriptivos por familia frecuente ni los 50 de abstención. Tampoco prueba cobertura de toda una partida o aprendizaje. No redefine esos mínimos para que el lote pase.

| Pregunta | Numerador / denominador y uso |
|---|---|
| ¿Es utilizable una lectura? | Lecturas sin error crítico/mayor, suficientes y con al menos una interpretación justificada cuando hay soporte / todos los cortes asignados. Fallos operativos cuentan como no utilizables; reportar además semántica de salidas que se puedan leer. |
| ¿Los hechos y citas son fieles? | Afirmaciones sustentadas / afirmaciones evaluadas, más porcentaje de cortes con cualquier contradicción y conteos por gravedad. Cortes sin afirmaciones no obtienen precisión perfecta ficticia. |
| ¿Se actualiza con criterio? | Pares con mantenimiento/revisión adecuados / pares adjudicables. Reportar cambios requeridos, cambios no requeridos y censurados por separado. |
| ¿Abstiene donde debe? | Afirmaciones dependientes correctamente limitadas / dependencias insuficientes adjudicadas; exceso de abstención en episodios con soporte y cobertura por separado. Sin casos suficientes, no estimar una tasa estable. |
| ¿Mejora frente al control? | Victorias, equivalencias, derrotas y no evaluables pareadas por partida. Preferencia estricta = victorias / todas las comparaciones adjudicables, incluidas equivalencias; ninguna evaluable se informa aparte y reduce utilidad operativa. |
| ¿Cuánto cuesta? | Tiempo completo por corte/episodio/partida; energía medida × tarifa pendiente, hardware asignado, almacenamiento y minutos humanos. Factura API cero no equivale a coste total cero. |

Propuesta de criterio exploratorio, a congelar tras el encuadre: al menos 80 % de cortes utilizables y 75 % de pares actualizados adecuadamente tanto en el estrato que requiere revisar como en el que requiere mantener, cero contradicciones críticas detectadas y ausencia de fuga de futuro. Si falta un estrato, la actualización queda inconclusa; no compensar fallos de revisión con muchos pares sin nueva señal. Son señales para **continuar investigando**, no calidad suficiente de coaching. Para preferir candidata: además de esos requisitos, mejora de al menos 10 puntos en lecturas utilizables y límite inferior del intervalo pareado del 95 % de la diferencia >0; o no inferioridad —límite inferior >−5 puntos— y reducción de al menos 25 % de tiempo completo. Con muestra insuficiente no declarar no inferioridad/ganador: resultado inconcluso y conservar referencia sin promoverla. Si ya se alcanza un techo, no exigir artificialmente 10 puntos: evaluar la vía de no inferioridad/recursos o no cambiar.

La evaluación formal de un consejo conserva: fidelidad ≥95 %, cero oracle/futuro y 100 % de alternativas con filtro físico; correcciones ≥80 % y límite inferior 95 % ≥70 %; ejecutabilidad contextual ≥85 % y límite inferior ≥75 %; preferencia >60 % y límite inferior >50 %; cobertura ≥20 % de partidas elegibles con hallazgo de confianza alta; abstención ≥90 % en ≥50 casos por familia; positivas ≥90 %; utilidad ≥70 % de usuarios; latencia/coste y tamaños del plan. El umbral de coste de resumen ≤0,10 EUR/partida y el límite mensual antes del piloto se conservan como objetivos pendientes de medición/presupuesto, no desembolso aprobado. No omitir mínimos de perfil/transferencia y Gate 9B al ampliar el alcance integral.

Para una beta pública acotada, R06 deberá congelar evaluación adicional por gravedad y capacidad: propuesta inicial cero críticas detectadas, límite superior unilateral 95 % <1 % de partidas con error crítico, y límite inferior 95 % ≥90 % de correcciones sin error mayor/crítico, además de todos los mínimos existentes. Con cero errores, el primer requisito estadístico necesitaría al menos 299 partidas independientes bajo un modelo binomial; agrupaciones reducen evidencia efectiva. No se presenta esta cifra como muestra ya encargada o suficiente para todo lanzamiento. El usuario debe encuadrar tolerancia de producto antes de ese test; E1 no necesita resolver ahora la beta pública.

Parar el bloque dependiente ante fuga de futuro, identidad/C4 contradichos, fuente sin procedencia, pérdida de evidencia por compactación, imposibilidad de revisión independiente o datos fuera de autorización. Reparaciones se hacen en desarrollo y se conserva el fallo. Máximo dos iteraciones de cribado; si no se sostiene la tarea, localizar déficit factual frente a semántico y reducir/rediseñar alcance antes de ampliar datos o modelos. El tamaño de test no aumenta tras mirar resultados; ninguna puntuación media compensa errores críticos.

## 8. Primer ciclo de coaching asistido: propuesta R05 / E3-P

Tras el encuadre del apartado 11, esta sección queda como diseño posterior pendiente de elección de capacidad. La segunda pregunta no fue comprendida por el usuario; no existe aprobación de S2 ni de una misión. Revisar esa elección con un ejemplo concreto cuando se prepare E3-P, sin exigirla para preparar datos de interpretación. La separación es una decisión técnica de secuencia, no una respuesta atribuida al usuario.

Primera capacidad recomendada: **preparar conexión con el compañero antes de comprometer una entrada** (caso S2 del diseño de piloto), con una sola prioridad. Es una propuesta nueva de elección de producto: aún no está elegible por este diseño. Aporta un vínculo claro entre entender la situación y actuar; evita que el primer valor se limite a un relato retrospectivo.

Requisitos: anclaje anterior al compromiso, perspectiva individual y contactos legales, estado de ambos jugadores/armas, ruta, visibilidad/cobertura y margen cualitativo, objetivo y alternativa parametrizada. El anclaje actual en una muerte no demuestra S2. Reutilizar el [protocolo preentrada](../../ai-coach/AI_COACH_SUPPORT_PRE_ENTRY_PROTOCOL.md) y sus [dependencias](../../ai-coach/AI_COACH_SUPPORT_C0_DEPENDENCIES.md), acreditando positivos. No hacer que el humano certifique geometría que el sistema no puede probar.

Ejemplo condicional de consejo, sólo después de filtros y revisión: «Antes de cruzar este paso existía la opción de esperar en esta cobertura para conectar con tu compañero. Bajo estos contactos y margen, los revisores prefieren esa opción a entrar aislado. Si esperar deja escapar un objetivo urgente o rompe otra función respaldada, no se aplica». La acción incluye origen, lugar de espera, condición para entrar y salida si cambia la información. Una pausa sin parámetros no acredita alternativa viable. No deducir error de morir ni acierto de hacer una kill.

| Componente | Primera prueba propuesta |
|---|---|
| Cohorte | Seis jugadores adultos de Mirage que declaren querer trabajar entradas/apoyo, puedan aportar historial anterior y partidas posteriores y presenten oportunidades elegibles; no reclutar por K/D o diagnóstico supuesto. Registrar nivel/contexto y mezcla de equipos. No es el panel formal de Gate 9B. |
| Perfil previo | Objetivo y carga declarados separados de evidencia. Congelar las partidas anteriores por fecha real de juego antes de evaluar la actual. Con primera observación no afirmar hábito; usar numerador/denominador/contexto e incertidumbre. |
| Prioridad | Una conducta de conexión elegida con coach, sólo si existe hallazgo aprobado. Mantener fortaleza o «sin prioridad correctiva» si no lo hay. No generar una misión para llenar la pantalla. |
| Práctica | Tres clips legales detenidos antes de la acción: elegir entrar/esperar/mantener y explicar condición y excepción; bloque propuesto de 5–10 minutos revisado por coach. Son ejercicios, no eficacia demostrada. No medir «miró radar» o «habló» desde la demo. |
| Seguimiento | Dos partidas previas cuando existan, dos posteriores con misión y una posterior sin recordatorio a los 7–14 días. Cinco oportunidades comparables como mínimo propuesto para describir aplicación, sin sustituir diversidad de partidas. Si no aparecen, registrar sin oportunidad y resultado inconcluso, sin cambiar misión sólo para obtenerlas. |
| Medidas | Comprensión mediante explicación de condición/acción/excepción con palabras propias; práctica ofrecida/aceptada/declarada/verificada; elección respaldada / todas las oportunidades elegibles; excepciones, sin datos y daño al objetivo aparte. Registrar invitados, retornos, abandonos y minutos de jugador/coach por sesión. |

Propuesta de éxito exploratorio de uso: al menos 5/6 comprenden la condición y excepción sin corrección del coach, al menos 5/6 consideran un consejo útil/accionable —conserva el mínimo de utilidad ≥70 %— y al menos 4/6 aportan partida posterior. Se informan faltantes entre los seis invitados. No son pruebas de transferencia. Evaluar aplicación por oportunidad y cambio por jugador con intervalos; sin oportunidades suficientes, no declarar mejoría. Registro de retención sin recordatorio y transferencia a contexto nuevo va separado. Atribuir efecto causal a la práctica requerirá otro diseño, por ejemplo inicio escalonado, congelado antes de ejecutarlo.

La vía asistida puede avanzar sin E3 si humanos comparan alternativas elegibles y revisan cada consejo, sin usar juicio automatizado. E3 sí es requisito de cualquier juicio automatizado de situaciones que intervenga en el consejo; E4/E6 no son requisitos universales. R02 y los contratos/filtros de la capacidad sí anteceden al uso del chat como coach. La revisión humana no levanta flags ni sustituye aprobación prescriptiva: antes de esa aprobación sólo sesiones de comprensión con ejercicios identificados, sin atribuir errores al jugador.

Si S2 sigue bloqueada, recomiendo conservar la tarea interpretativa y hacer esa prueba de comprensión; no anunciar E3-P prescriptivo abierto. Alternativas para revisar por sus hechos propios: M1 de movimiento/tiro necesita resolución/estado de arma y viabilidad de estabilizar; reparto económico requiere snapshot previo, compras itemizadas y reglas/aceptación. Ninguna está demostrada elegible ni se cambia automáticamente a ella por parecer sencilla.

## 9. Bloques verificables y R01–R08

Los bloques describen dependencias y archivos probables, no trabajo autorizado a ejecutar hoy. Dividir implementación por contrato/productor/consumidor cuando un bloque exceda una sesión. Las rutas propuestas como nuevas se decidirán en su fase; no se crea un framework o servicio adicional.

| Bloque del plan | Dependencias y archivos probables | Cierre/verification esperada |
|---|---|---|
| E1 documental | Documentos leídos, propuesta actual, plan y único prompt. | Diseño preparado, criterios pendientes visibles, `check:docs` y diff propio; sin smoke porque no cambia runtime. |
| R08-A: cobertura automatizada | Tras cierre/encuadre pertinente; `package.json`, `.github/workflows/quality.yml`, guías. Independiente del modelo. | Gate incluye explícitamente tests/lint de `ai_coach` y documentación; prueba de que se ejecutan y propagan fallos. No afirmar CI remoto por un recibo local. No necesita smoke si sólo cambia automatización. |
| R01: contrato y política | Antes de consumidor/runtime nuevo; `capability_catalog.json`, `validate_contract.py`, `runtime_contracts.py`, constructores/lectores y pruebas detectados. | Versionar política arquitectónica separada de IDs/datos/elegibilidad; compatibilidad con consumidores existentes, flags intactos. Tests del motor/backend y lint. Si afecta contrato runtime, smoke de una demo aprobada. |
| R02: chat fiel | Antes de chat real en E3-P; `frontend/src/features/coach/hooks/useCoachChat.js`, `frontend/src/pages/CoachDashboard.jsx`, pruebas pertinentes. Puede prepararse sin esperar E3. | Sin evidencia: resumen factual o ausencia explícita; no consejos de rondas/estilo desde marcador. Casos con distinto resultado y mismos hechos, sin datos y errores de carga. `test:frontend`, `build:frontend` y navegador real/consola/red, preservando pipeline completo. |
| E2 + R03-A: fuentes y splits | Encuadre E1, autorización acotada de datos, custodia; `ai_coach/datasets/`, validadores y contratos de contexto. Manifiesto nuevo aislado. | Inventario/duplicados/exposición, split congelado y ejemplos reconstruibles sin oracle. Tests/lint de motor; si cambia hechos derivados/materializador/schema/runtime, smoke de exactamente una demo antes del lote acordado. Sin tocar los 44 bundles. |
| R03-B: referencias humanas | Paquetes E2 causales y roles; rúbrica y recibos versionados. | Dos juicios previos independientes, adjudicación/exposición, test oculto y denominadores. Ensayar rúbrica sólo en desarrollo; no delegar verdad al auditor LLM. |
| E3 + R04 | R01 cuando cambie consumidor/política, E2/R03 y R08-A; `context_comparison_ollama.py`, sesiones `replay_contextual_decision.py` y sus pruebas; recibos experimentales aislados. | Selección local sellada, causalidad y presupuestos, preflight/contexto/compactación, evaluación semántica y tiempo completo. No basta pasar tests de formato; smoke si cambia contrato runtime/hechos. |
| E3-P + R05 | Encuadre nuevo de capacidad/cohorte, sus hechos/alternativas/gates, R02, R08 y revisión. E3 sólo para juicio automatizado. `ai_coach/support/`, contratos perfil/práctica a diseñar, chat/replay. | Ciclo completo acotado con perfil anterior, una prioridad, práctica, oportunidad/ausencia y revisión; tests de capas afectadas, integración/browser y smoke si cambia productor/runtime. Medir comprensión, aplicación, retorno y carga; no declarar aprendizaje por satisfacción. |
| R06: salida pública | Después de evidencia del alcance; nunca por cerrar E1/E3-P. Producto, protocolo y manifiesto candidato. | Congelar severidad/tamaño/intervalos antes de su test; mínimos íntegros, cero críticas publicadas, ciclo integrado y decisión propia de publicación. No activa beta hoy. |
| R07: aprendizaje/arquitectura | Errores E3, en E4/E6; sesiones/modelos, datasets y evaluación de variantes. | Base vs recuperación; base vs ajuste; generalista con mismas herramientas vs especialistas/coordinador. Aislar aportaciones, límites de llamadas y coste; sin mejora proporcionada, conservar solución más simple. |
| R08-B: recursos/inversión | Medidas de E2/E3/E3-P antes de ampliar; recibos y plan. | Horas técnicas/humanas y gasto separados, coste total por jugador activo, retorno y criterio de parada. Presupuesto, precio/disposición a pagar y límite mensual siguen pendientes; no derivar gasto de este diseño. |

Orden propuesto dentro del plan: encuadre E1 → preparación R08/R01 y R02 independientes → E2/R03 → R04/E3. La rama de E3-P puede avanzar en paralelo sólo tras sus hechos/gates y R02, sin esperar memoria/pesos/coordinador. R06 se aplica antes de beta; R07 se diseña desde errores observados, sin añadir agentes por anticipado. Cerrar cada bloque antes de su dependiente y encuadrar cada fase nueva conforme a AGENTS.md.

En cada cierre que cambie parsing/exportación/hechos/schema/runtime: pruebas primero y exactamente una partida aprobada en TEMP nuevo, vacío y retenido; validar productor, consumidor, semántica, disponibilidad, procedencia, conteos, variantes y hashes. Repetir la misma partida ante fallo. Ese smoke no autoriza el lote, migración 44/44, promoción o entrenamiento.

## 10. Esfuerzo y límites propuestos

Son límites de investigación para revisar, no horas comprometidas, precios o autorización de gasto. Registrar esfuerzo real y cerrar inconcluso al agotarlos; no ampliar por inercia.

| Hito | Tope inicial propuesto y salida |
|---|---|
| E1 | Una entrega documental y una ronda de encuadre de los puntos siguientes. Si hay cambio material, versionar antes de ejecutar; sin dinero, modelos o demos. |
| E2 | Hasta 60 fuentes en inventario de metadatos y 30 partidas seleccionadas; hasta 20 horas técnicas. Si faltan fuentes/roles/hechos, informe de déficit y parada del dependiente. No es un reproceso masivo autorizado. |
| E3 | Hasta 16 horas técnicas y 12 horas de cómputo local medido, con 18 llamadas de sondas y hasta dos tandas de desarrollo. Un modelo residente. Sin candidato viable, conservar referencia y documentar el límite. |
| Revisión E2/E3 | Modo individual IC101: registrar esfuerzo real del usuario sin compromiso de terceros. El diseño independiente conserva60cortes×dos expertos×6min=12h de referencias y tope propuesto38h globales de revisión E2/E3; no son horas aceptadas o prerrequisito de la vía individual. Antes de abrir aquel test,calibrar carga y mantener sus dos revisores. |
| E3-P | Hasta seis participantes, tres sesiones de revisión de 20 min = 6 h de contacto; hasta 12 h adicionales de coach/preparación/seguimiento y 16 h técnicas del instrumento acotado, excluyendo reparaciones factuales grandes. Si exige éstas, cerrar diseño y preparar su fase antes de prometer piloto. |

Presupuesto de inferencia interpretativa: cribado 6 episodios × 2 cortes × 3 configuraciones = 36 ejecuciones; una segunda tanda como máximo = otras 36; validación 6 × 2 × 2 = 24; test 12 × 2 × 2 = 48. Total máximo 144 ejecuciones, hasta 1.152 llamadas a ocho por ejecución, más las 18 sondas técnicas. Una pasada de partida puede reutilizar recibos idénticos, pero nuevas inferencias consumen el mismo tope; no tiene cupo extra. Los fallos cuentan. Tiempo máximo manda antes que completar llamadas; no llenar el presupuesto si se resuelve antes. Son topes conservadores, no predicción de duración.

Separar desembolso externo —no autorizado—, electricidad/almacenamiento/amortización, horas técnicas y revisión aportada. No asignar tarifas ficticias ni presupuesto mensual sin retomarlo con el usuario. Ni cero API ni revisión sin honorarios equivalen a operación gratis. Entrenamiento, descargas, inferencia externa, adquisición, publicación y promoción conservan sus decisiones propias.

Memoria de experiencias, pesos, perfil y conversación quedan separados: E3 usa referencia sin recuperación/ajuste; E4 diseñará un mecanismo de aprendizaje autónomo por lotes con datos/revisión suficientes, comparando por separado recuperación y adaptación de un componente aprendible. Los errores medidos determinan el primer objetivo; no se presume necesario o viable ajustar todo el LLM. La referencia tiene mismas herramientas/evidencia; test excluido de memoria/ajuste. Evaluar el artefacto local cuantizado final aunque el ajuste se hiciera fuera. Perfil actualiza historia personal sólo después de cerrar cada partida; conversación conserva declaraciones con autoría, sin reescribir T0.

## 11. Encuadre recibido y decisiones posteriores

Respuesta literal del usuario el 18/10/2026:

> Es mejor empezar por interpretar la situación sin todavia sugerir que era lo mejor. La segunda pregunta no se a que te refieres

**Encuadre recibido:** interpretar qué ocurre, sus antecedentes y las hipótesis compatibles; todavía no sugerir qué acción era mejor. Las alternativas de esta primera tarea son explicaciones posibles, no órdenes al jugador. No pedir de nuevo elegir entre interpretación y recomendación. La respuesta no aprueba automáticamente todos los números, fuentes, particiones o configuraciones propuestos.

**Aclaración de la segunda pregunta:** se refería a un ejercicio futuro de coaching, por ejemplo practicar cuándo entrar junto a un compañero y cuándo esperar. No preguntaba por un criterio necesario para interpretar esta primera situación. Se había adelantado la elección de misión; S2 continúa siendo una propuesta, sin conducta ni excepciones aprobadas. Se revisará en E3-P con un caso concreto y lenguaje comprensible, manteniendo el objetivo de probar pronto perfil, prioridad, práctica y seguimiento.

El deadline de 10 segundos, tamaños, memorias, reparto operativo y análisis estadístico son decisiones técnicas propuestas; no requieren convertirlos en reglas de juego. Se ajustan con datos de desarrollo dentro del alcance que se acuerde y se congelan antes del test. Los requisitos públicos adicionales se revisarán en R06, no se exige resolver hoy una beta futura.

El [recibo del encuadre](../../../outputs/stratai-e1-framing-20261018/ENCUADRE.json), el plan y IC97 del Excel v71 registran literal y alcance; v70 e IC90–IC96 se conservan. Cierra el alcance documental de E1 para interpretación, sin seleccionar la capacidad E3-P ni acreditar ejecución. La continuación es preparar la ficha acotada de E2/R03-A para fuentes y experiencias interpretativas, con verificación y operaciones separadas antes de ejecutarlas. No se inicia por esta respuesta ningún benchmark, demo, descarga, entrenamiento, gasto o publicación.

## 12. Aprendizaje autónomo con revisión humana — IC98

El 19/10 el usuario reitera que haya revisión humana y que el sistema vaya aprendiendo por sí solo desde muchas partidas para mejorar las interpretaciones. [Literal y separación del encuadre/propuesta](../../../outputs/stratai-autonomous-learning-framing-20261019/ENCUADRE.json). Este objetivo queda registrado en Excel v72; IC97 y las respuestas previas se conservan. No se eligen por esa declaración algoritmo, señal de recompensa, tamaño/frecuencia de lotes, presupuesto o tolerancia de error.

Propuesta técnica a concretar en la fase de aprendizaje: combinar señales automáticas trazables de las demos con revisión semántica selectiva y evaluación independiente. Los expertos no tienen que redactar manualmente todas las entradas para que exista una vía escalable; la cobertura mínima de revisión y su muestra de control se fijarán antes del experimento. El futuro puede ser objetivo separado de una tarea auxiliar, nunca información del input anterior ni certificado de intención. Una salida propia es candidata, no referencia automática; ninguna unanimidad del mismo modelo reemplaza criterio independiente.

El código correcto y los hechos suficientes son dependencias. Hace falta además un componente ajustable, objetivos de aprendizaje, actualización persistente y evidencia de mejora en partidas no usadas para ajustar, incluidas regresiones sobre capacidades previas. La recuperación de casos se compara aparte; guardar notas o repetir inferencia no satisface por sí solo el objetivo de aprendizaje autónomo. Primero referencia y datos, después experimento acotado y evaluación por versiones; no entrenamiento continuo sin control o promoción silenciosa. La capacidad local se comprobará, no se deduce de que quepa inferencia.

Este encuadre no cambia la pregunta interpretativa o la siguiente acción del plan, ni habilita entrenamiento, reproceso masivo, gasto o publicación. B2 sigue siendo el bloque de metadatos; su expediente debe conservar procedencia, duplicados y exposición que necesitará el aprendizaje posterior.
