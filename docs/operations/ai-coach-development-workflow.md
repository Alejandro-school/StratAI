# Procedimiento de desarrollo y validación del AI Coach

Versión 1.1 — 21/10/2026. Guía operativa para convertir el trabajo acordado en entregas comprobables. El [plan canónico](../AI_COACH_IMPLEMENTATION_PLAN.md) mantiene exclusivamente prioridades, estado, gates y siguiente acción; esta guía explica **cómo ejecutar** cada trabajo. No es otro roadmap ni acredita capacidades por describirlas. IC101 permite la revisión individual del usuario como referencia suficiente de desarrollo/evaluación asistida; las exigencias de reserva independiente sólo aplican cuando se realiza esa evaluación.

Aplica junto a [AGENTS.md](../../AGENTS.md), el [producto](../AI_COACH_PRODUCT_DEFINITION.md), el [contrato](../AI_COACH_CAPABILITY_AND_DATA_CONTRACT.md). Los números de etapa y corrección se consultan allí. No ejecutar scripts históricos de outputs como receta general.

## 1. Recorrido de una entrega

| Paso | Trabajo | Evidencia para avanzar |
|---|---|---|
| Preparar | Leer la siguiente acción, revisar el estado real y completar la ficha del apartado 2. | Alcance acotado, dependencias identificadas, criterios verificables y operaciones cubiertas por la autorización vigente. |
| Encuadrar | Presentar los criterios de juego/producto nuevos con ejemplos y excepciones. | Respuesta del usuario registrada antes de implementación dependiente; los criterios ya resueltos se reutilizan. |
| Construir | Implementar un bloque pequeño que pueda comprobarse por sí mismo. | Productor y consumidores compatibles; entradas, ausencias y fallos tratados; diferencia propia identificable. |
| Verificar | Ejecutar la matriz pertinente, revisar el cambio y aplicar el smoke cuando corresponda. | Comandos y resultados actuales; ningún control obligatorio pendiente se presenta como superado. |
| Evaluar | Contrastar calidad semántica y utilidad cuando la entrega haga esas afirmaciones. | Datos/revisores separados del ajuste, denominadores y límites explícitos. Una entrega sólo técnica conserva ese alcance. |
| Cerrar | Registrar resultado, límites y cambios documentales. | Plan con una sola siguiente acción. Conservar jugada, respuesta del coach, juicio experto y evidencia de replay. |

Dentro de una fase acordada se continúa con autonomía en decisiones técnicas y reparaciones. Una nueva fase recibe su encuadre propio. Si falta una dependencia, se detiene sólo el trabajo que depende de ella; se pueden completar documentación, diagnósticos y tareas independientes ya autorizadas. El siguiente bloque dependiente no se inicia dejando sin cierre el anterior; los bloques independientes de una misma fase pueden avanzar en paralelo y verificarse juntos al integrar.

Un cierre puede acreditar **diseño preparado**, **implementación verificada**, **capacidad evaluada** o **promoción realizada**, según la evidencia. Son afirmaciones distintas: preparar un diseño no lo aprueba, superar tests no valida coaching y evaluar una capacidad no publica una versión. El estado real se escribe en el plan.

## 2. Ficha mínima antes de implementar o experimentar

Incluir esta ficha en la propuesta de la fase o en su alcance enlazado desde el plan; no crear otro gestor de tareas. Puede ser una página. Las plantillas de esta guía son instrumentos, no prompts activos.

| Campo | Contenido mínimo |
|---|---|
| Identificación | Etapa/corrección del plan, responsable técnico y resultado observable que se busca. |
| Alcance | Comportamiento de entrada/salida, usuario o consumidor, exclusiones y nivel de afirmación: factual, interpretativo, prescriptivo o experimental. |
| Criterio experto | Acuerdos reutilizados con referencia; decisiones nuevas; ejemplo positivo, contraejemplo y caso de información insuficiente. Distinguir texto del usuario de propuesta técnica. |
| Dependencias | Fuentes elegibles, perspectiva/T0, contratos, productor y consumidores; qué está demostrado y qué falta. |
| Bloques | Pasos pequeños con dependencias, archivos o módulos probables y criterios de aceptación observables. Separar trabajos independientes o imposibles de verificar en una sesión razonable. |
| Verificación | Comandos de la matriz, comprobación de integración/browser si aplica, smoke aplicable o motivo de no aplicación, evaluación humana requerida. |
| Recursos y límites | Equipo, tiempo/esfuerzo y llamadas previstos, revisión disponible, operaciones autorizadas y criterio de parada. Un importe pendiente no es autorización de gasto. |
| Recuperación | Qué se conserva, cómo deshabilitar/revertir la versión candidata y qué evidencia haría reparar, rediseñar o detener el bloque. |

Congelar la ficha pertinente antes de observar el test. Los cambios posteriores llevan versión, motivo e impacto en comparabilidad; no adaptar el criterio para hacer pasar una salida. Los [mínimos de promoción](../ai-coach/AI_COACH_TECHNICAL_EVALUATION_PROTOCOL.md#mínimos-de-promoción) se conservan. No es necesario concretar todas las fases futuras para ejecutar una entrega pequeña.

## 3. Responsables y revisión del equipo

El responsable de producto decide criterios de juego/producto nuevos; el responsable técnico implementa y acredita contratos/pruebas. Un revisor técnico distinto del autor, humano o agente, inspecciona el cambio y su evidencia. Esa revisión técnica no sustituye la revisión experta ni la evaluación independiente del coach.

Modo individual vigente por IC101: el usuario aporta la revisión humana. No se necesita custodio,dos expertos,revisor externo o adjudicación entre personas para continuar por esa vía. Mantener originales,exposición,fuentes,fechas y límites. El revisor técnico distinto del autor,humano o agente,sigue comprobando cambios/evidencias; no es otro experto táctico que deba reclutarse. No se atribuye independencia o consenso al juicio individual.

Para una evaluación independiente que se retome explícitamente, este reparto de seis expertos es una **propuesta operativa a concretar en su diseño**, no una asignación ni un prerrequisito del modo individual:

| Participantes | Función propuesta |
|---|---|
| Usuario y profesionales 1–2 | Encuadre, casos de desarrollo, revisión formativa y práctica; registrar qué casos/prompts/etiquetas han influido en el ajuste. |
| Profesionales 3–4 | Dos juicios iniciales independientes de test; no participar en el ajuste de sus casos, prompts o etiquetas. |
| Profesional 5 | Custodia del test y adjudicación posterior de desacuerdos, sin intervenir en el ajuste. Puede combinar ambas funciones sólo si mantiene ocultos identidad del modelo y desenlace al adjudicar T0; si no es posible, reasignar adjudicación independiente o dejarla pendiente. |

En el diseño de evaluación independiente, antes de asignar casos comprobar disponibilidad y conflictos. Si no puede mantenerse la separación, conservar el resultado como evaluación de desarrollo. El revisor externo sólo condiciona aquella afirmación de independencia; pertenecer al grupo de amigos no la satisface ni la impide por sí solo. No dar por completado un gate por enumerar nombres. La vía individual no queda esperando esa organización.

Cada juicio conserva alias del caso/revisor, versión de rúbrica, evidencia visible hasta T0, exposición previa, orden de presentación, respuesta, alternativas, razón, incertidumbre y fecha. En modo individual se guarda el original del usuario sin inventar un segundo juicio. Para evaluación independiente,se guardan ambos juicios sin verse entre sí y ciegos respecto al modelo/desenlace al valorar T0; después,adjudicación y razones. Conservar desacuerdos legítimos y respuestas originales; una corrección añade una revisión sin sobrescribirlas. Registrar minutos efectivamente aportados aunque no haya honorarios.

## 4. Preparar el entorno y construir

1. Comprobar `git status --short` y los archivos afectados. Conservar una referencia de su estado previo cuando haya cambios existentes; `HEAD` solo no identifica una ejecución con cambios sin commit. No restablecer, limpiar ni mezclar trabajo ajeno.
2. Localizar productor, consumidores y pruebas mediante el grafo de código; indexar si falta el índice. Usar búsqueda textual para documentación/configuración/literales o huecos del grafo. Confirmar en la fuente actual cualquier dato desactualizado.
3. Revisar contrato y compatibilidad antes de cambiar una frontera Go → Node/FastAPI → motor → frontend. Identificar versiones, campos opcionales, lectores antiguos, cachés y datos materializados afectados. Una migración de datos publicados requiere su propio gate; no se deriva de cambiar un schema candidato.
4. Implementar lógica en el dominio propietario. Mantener los especialistas como responsabilidades lógicas; no añadir servicios, modelos residentes o coordinación adicional sin la comparación prevista en el plan. Conservar datos factuales, interpretación y presentación separados.
5. Para cambios funcionales, verificar comportamiento observable y regresiones relevantes: caso válido, ausencia/abstención y frontera causal o de contrato afectada. Una reparación debe reproducir el defecto; no rebajar asserts, omitir pruebas o rellenar ausencias para obtener un verde.
6. Repartir trabajo paralelo sólo entre archivos/responsabilidades independientes o después de fijar su contrato común. Un responsable integra y revisa el resultado conjunto. Las dependencias, migraciones y escrituras sobre el mismo artefacto se ejecutan en secuencia.

En una entrega de producto probar un recorrido completo pequeño: datos elegibles → análisis/abstención → evidencia comprensible → prioridad/práctica/seguimiento cuando formen parte del alcance. En una entrega de productor, verificar su consumidor inmediato; no exigir construir todo el coach para cerrar un hecho aislado. Preservar el arranque completo y el acceso a demos sin requisito de amistad ni bypass de interfaz.

## 5. Datos y experimentos reproducibles

Aplicar el [protocolo de evaluación](../ai-coach/AI_COACH_TECHNICAL_EVALUATION_PROTOCOL.md) y los gates del plan a la tarea concreta. Antes de lanzar un lote, conservar una ficha de experimento con:

- Pregunta e hipótesis, unidad de experiencia, perspectiva/historia/T0, objetivo observable, población, cobertura y exclusiones; distinguir predicción, interpretación y recomendación.
- Manifiesto de fuentes con aliases, hashes, procedencia, mapa/patch, duplicados y elegibilidad. Demos descargadas, bundles publicados y candidatos posteriores no se intercambian sin validación.
- Partición por partida antes de etiquetar/ajustar, control de participantes y solapes, custodia y registro de exposición. Desarrollo, validación y test tienen usos distintos; no contar frames correlacionados como muestras independientes.
- Referencia y variantes, datos/herramientas equivalentes, presupuesto de contexto/salida, número de llamadas y política de reintentos. Fijar qué cambia en cada comparación; probar por separado la contribución de recuperación, pesos o coordinación.
- Rúbrica, revisores, métricas, denominadores, exclusiones justificadas, intervalos agrupados y regla de decisión/parada, congelados antes de mirar el test. Mantener por separado semántica, citas/formato, causalidad, abstención, cobertura, latencia y coste.

Los casos reservados no se usan como ejemplos de prompt, experiencias recuperables, datos de ajuste ni cachés de respuestas. Durante la evaluación se entrega al candidato la entrada causal del caso actual y se permiten las consultas hasta T0 previstas por el protocolo; sus herramientas no acceden a etiquetas, desenlace reservado, juicios humanos ni respuestas de otros casos del test. El custodio conserva acceso y exposición; los resultados o casos usados para corregir dejan de servir como evidencia independiente de la versión corregida. Retener el test original como evidencia histórica y definir una nueva evaluación independiente cuando sea necesaria; no renombrarlo para fingir una reserva nueva. Los casos ya conocidos señalados en el plan permanecen en desarrollo.

Para inferencia local, realizar primero el preflight previsto en el diseño: artefacto/digest/cuantización, versión del runtime/controlador, backend/dispositivo y offload real, contexto, concurrencia, RAM/VRAM con los servicios activos. Registrar frío/caliente y duración completa del episodio y de la partida, no sólo tokens por segundo. No atribuir un resultado anterior a la GPU declarada sin recibo. Un candidato que no cabe o pierde evidencia necesaria se registra como no viable en esa configuración, sin ocultar offload, truncado o cambio de contexto.

Cada ejecución conserva ID, ficha/versiones, código y diferencia local relevante, hashes de datos/modelo/prompt/configuración, semilla si aplica, entradas/salidas, errores/reintentos, tiempos y contadores. No guardar secretos ni identidades directas en el recibo compartido. Registrar todos los intentos, incluidos fallidos; no elegir sólo la mejor respuesta de varios intentos sin declararlo. Un fallo de formato no equivale a un fallo táctico, pero sí cuenta en la fiabilidad operativa. Las abstenciones y oportunidades excluidas permanecen en sus denominadores declarados.

En desarrollo, empezar con el lote mínimo que permita resolver la hipótesis y los criterios fijados; ampliar sólo cuando el resultado justifique el siguiente lote. El tamaño y la parada del test se fijan antes de observar sus resultados: no añadir casos hasta obtener un resultado favorable, salvo un diseño secuencial predeclarado con sus controles estadísticos. Si falta soporte, registrar resultado inconcluso o refutación. El modelo auditor puede ayudar a detectar problemas, pero no es la única autoridad de verdad. La versión final cuantizada debe evaluarse aunque los pesos se ajusten fuera del equipo local. Este procedimiento no elige modelo, ejecuta entrenamiento ni contrata recursos.

## 6. Matriz de verificación

Seleccionar la fila por el efecto real del cambio, no por la extensión del archivo. Si se cruzan capas, se suman sus comprobaciones. Desde la raíz:

| Cambio | Comprobación mínima pertinente |
|---|---|
| Sólo documentación | `npm run check:docs`, revisión del diff propio y `git diff --check -- <rutas-editadas>`. Comprobar manualmente anchors/versiones/rutas nuevas y enlaces externos usados: el validador no los cubre todos. Sin demos, inferencia ni suite funcional por este motivo. |
| API/backend Python | `npm run lint:python` y `npm run test:python`; comprobar contrato con consumidores afectados. |
| Motor AI Coach | `npm run test:python -- ai_coach/tests` incluye backend y motor mediante el script raíz. Añadir `npm run lint:python -- ai_coach` para extender al motor la selección actual de Ruff (`E9,F63,F7,F82`); sin ese argumento el lint raíz sólo cubre backend. Registrar ambos alcances y los checks de los servicios modificados. |
| Steam, colas y Node | `npm run test:node`; si cambia Redis/colas, comprobar también integración real con Redis y registrar entorno. No confundir una suite local sin integración con la ejecución de CI que la activa. |
| Parser/productores Go | `npm run test:go`, validadores y consumidores afectados, seguidos del smoke obligatorio cuando aplica. |
| Interfaz/chat/replay | `npm run test:frontend` y `npm run build:frontend`; verificar en navegador el recorrido afectado, estados de carga/error/ausencia, consola y respuestas de red pertinentes. |
| Schema, exportador, hechos derivados o contrato runtime | Pruebas de productor y consumidores, compatibilidad de versiones, invariantes causales y smoke de una demo después de automatizados. Un archivo JSON también puede cambiar el comportamiento runtime. |
| Prompts/modelos/recuperación | Controles del adaptador y evaluación del experimento acordado; calidad semántica independiente. Un cambio de prompt no demuestra mejora por superar pruebas de formato. |
| Integración amplia | `npm run check:all`, suite del motor si afecta al coach, `npm run check:docs` y recorrido integrado pertinente. No repetir pruebas completas ya pasadas salvo nuevos cambios, fallos o dudas concretas. |

**Límite de la automatización actual:** `check:all` cubre frontend, backend Python, Node y Go; no incluye `ai_coach/tests` ni `check:docs`. La configuración de CI revisada también omite las pruebas/lint del motor y la comprobación documental. La corrección de automatización se mantiene en R08: esta guía aporta la ejecución explícita, no declara reparados los scripts o CI. En CI Linux usar los comandos equivalentes de su entorno y acreditar el mismo alcance; no copiar la ruta Windows del virtualenv. Un recibo local tampoco acredita una ejecución remota de CI.

Para cambios funcionales sujetos al smoke, seguir [AGENTS.md](../../AGENTS.md#one-demo-real-smoke-gate) y la [guía de validación aislada](ai-coach-validation.md): exactamente una partida aprobada por cierre, entrada y 44 bundles en sólo lectura, destino TEMP nuevo/vacío aislado y retenido. Ejecutar el productor cambiado y comprobar schema, causalidad, semántica, procedencia, registros afectados no vacíos, conteos, variantes reales y recálculo independiente cuando sea práctico. Registrar alias opacos, SHA-256, comando, versiones/build, duración, conteos, abstenciones e inventario de hashes. Si falla, corregir y repetir la misma partida en otra salida nueva; nunca sustituirla por una más conveniente. Un exit code cero o pruebas sintéticas no sustituyen esa evidencia. Este smoke no valida el corpus completo ni publica su salida.

## 7. Decidir ante fallos y promover una versión

| Situación | Acción |
|---|---|
| Regresión técnica o incompatibilidad | Reproducir, reparar dentro del alcance y repetir los controles afectados. Conservar salida fallida y causa; no bajar el gate. |
| Fuente ausente, futura o sin procedencia | Abstener la afirmación dependiente y registrar el déficit. Reparar la fuente/contrato antes de evaluar esa capacidad; otras observaciones acreditadas se conservan. |
| Error semántico con hechos correctos | Clasificar el error, revisar desarrollo y comparar una candidata nueva. No declarar fiable el consejo porque JSON/citas sean válidos. |
| Test expuesto al ajuste | Invalidar sólo la inferencia de independencia afectada, conservar historial y replanificar evaluación. |
| Desacuerdo legítimo entre revisores | Conservar ambos juicios y adjudicar según la rúbrica sin fabricar unanimidad. Por sí solo no invalida la independencia del test. |
| Modelo demasiado lento o sin memoria suficiente | Medir el cuello de botella y probar dentro del diseño acordado. Cambiar contexto exige evaluar pérdida de información; alquiler/API/gasto conserva su decisión separada. |
| No mejora, muestra insuficiente o límite de esfuerzo alcanzado | Informar refutación/inconcluso y proponer reparar, reducir alcance o parar el experimento. No ampliar datos/componentes por inercia. |
| Nueva decisión de juego/producto o ampliación material | Preparar opciones y evidencia para el usuario; esperar sólo el encuadre del trabajo dependiente. No volver a pedir decisiones ya resueltas. |

Antes de promover una capacidad, preparar un manifiesto candidato que vincule código, contratos, datos/split, rúbrica y evaluación, capacidades habilitadas/abstenciones y límites conocidos. Identificar los componentes realmente usados: reglas, revisión humana, modelo cuantizado, prompts o recuperación; marcar los restantes como no aplicables sin exigir un modelo a una capacidad resuelta con reglas o asistencia. Acreditar los gates de ese uso: habilitación interna asistida y beta pública son decisiones distintas, y esta última requiere además los criterios de lanzamiento congelados y su autorización. Ninguna media compensa una contradicción crítica detectada en una recomendación publicada. No añadir aquí umbrales nuevos ni inferir eficacia longitudinal de satisfacción o uso.

Definir la versión anterior recuperable y cómo deshabilitar la capacidad si falla, con una prueba de recuperación aislada apropiada al alcance. La [guía de publicación y rollback](canonical-publication-rollback.md) se aplica a exports; no acredita por sí sola promoción de modelos/coaching. Implementar el mecanismo que falte debe ser un bloque explícito de su fase. Perfil personal, memoria de experiencias y pesos tienen versiones/efectos separados; volver a un modelo anterior no debe borrar el historial del jugador.

La autorización de una operación ya recibida sigue vigente dentro de su alcance. Publicación, promoción, adquisición, reproceso masivo, entrenamiento o gasto conservan las decisiones separadas del plan; no pedirlas de nuevo si ya están cubiertas, ni inferirlas de una revisión documental. Preparar primero el candidato y su evidencia para que cualquier decisión pendiente recaiga sobre un resultado concreto.

## 8. Cierre y reanudación sin perder contexto

El informe del bloque debe poder leerse sin la conversación: problema y resultado, alcance realmente demostrado, decisiones expertas con referencia, archivos/versiones afectados, comandos exactos y resultados, revisión técnica y hallazgos resueltos/pendientes, evidencia enlazada, limitaciones y operaciones no acreditadas. Guardarlo en una entrega identificable conforme a [outputs/README.md](../../outputs/README.md); enlazar desde el plan sólo lo necesario. Los recibos de verificación distinguen «pasó», «falló» y «no ejecutado/no aplica» con motivo.

Antes de cerrar:

- Revisar el diff contra el estado previo de la tarea, incluidos archivos nuevos; preservar cambios ajenos, fuentes, bases de datos y outputs anteriores. Ningún secreto, demo, runtime o dependencia se convierte en código fuente para facilitar la entrega.
- Comprobar que cada criterio tiene evidencia o una limitación explícita. Un gate obligatorio pendiente deja pendiente el cierre correspondiente; el cierre documental puede acreditar sólo lo documental.
- Actualizar el estado y la siguiente acción en el plan. Registrar los acuerdos en el criterio de su dominio con ronda, tick, perspectiva, respuesta revisada, valoración, motivos y exposición. Preservar el original humano y sus aclaraciones.
- Al reanudar, leer el plan y el último cierre; comprobar qué cambió desde la evidencia anterior. Continuar lo autorizado y pendiente sin volver a pedir orientación, hardware o criterios ya acordados.

Esta guía se mantiene cuando una ejecución revele una carencia real. No se exige generar todos sus artefactos para una corrección documental: elegir los que corresponden al alcance y al nivel de afirmación que se pretende cerrar.
