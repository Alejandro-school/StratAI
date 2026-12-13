# Contraste de premisas @1

Instrumento optativo `stratai.replay_premise_review@1`, adaptador 1.12. Extiende la
cronología @1 y conserva versiones anteriores, entrada íntegra reversible @3,
consultas causales, Qwen/digest y presupuestos. No introduce etiquetas tácticas.

La redacción separa los hechos canónicos de las hipótesis abiertas. Cada hipótesis
empieza por «Podría», «Podrían» o «Es compatible con». Esta condición de forma no
demuestra compatibilidad: una premisa física falsa sigue siendo inadmisible. El
auditor no puede declarar una hipótesis abierta como hecho observado `supported`;
sólo puede considerarla `conditional_inference`, rechazarla o abstenerse.

`would_change` selecciona un método de observación con alcance explícito. Con ronda
terminada o fase desconocida sólo se ofrece una fuente adicional fechada sobre el
episodio; no cambia los hechos ya registrados. En preplant/planted se ofrecen
también nuevas muestras propias, acontecimientos C4 o contactos estimados. Ninguna
frase confirma intención, ruta o apoyo efectivo. No se permite redactar un desarme
antes del plantado ni convertir un sonido/explosión genérico en prueba de plantado.
Este catálogo limita cómo se solicita más evidencia, no las interpretaciones.

El resumen destaca las descripciones canónicas de ronda/C4; el estado `resolved`
incluye su límite de causalidad original. No se añade una causa de victoria ausente
de la fuente ni se confunde preplant con intención de plantar.

Cada campo abierto auditado exige, antes del veredicto, una cita literal de fuente, qué
añade la afirmación, una alternativa o contraste y si coinciden sus premisas. Se
ofrecen descripciones completas de fuentes relevantes de hasta 800 caracteres;
las demás fuentes permanecen íntegramente disponibles en los datos originales.
El verificador comprueba que la cita pertenece a uno de los IDs citados y bloquea
una discrepancia declarada aunque el modelo también haya emitido aprobación. Se
retienen respuestas y comprobaciones fallidas. No se deduplican referencias ni se
relajan límites para aceptar una respuesta.

Los campos cerrados `limits`, `missing_information` y `would_change` llevan una
comprobación exacta del programa, identificada por `validation_origin=mechanical_catalogue`.
La respuesta debe copiar el objeto completo del esquema, incluida su procedencia;
no puede sustituirlo por un juicio del modelo. Las lagunas conservan ID, ruta y
valor originales o su alcance contractual. Los métodos de actualización conservan
la fase y el ID de ronda que delimitan su uso. Esto evita que el auditor contradiga
un límite ya comprobado, como «posición no disponible». No transforma la relevancia
de ese límite en una evaluación táctica ni certifica la elección de insuficiencia.

La coincidencia literal y el modo condicional son comprobaciones mecánicas. La
pertinencia y compatibilidad semántica del resto de la prosa siguen dependiendo del
modelo y de revisión: citar una fuente no prueba una conclusión. El booleano de
coincidencia es un juicio del mismo Qwen, no una prueba independiente. Se mantienen
`unverified_model_inference` y `contextual_factual_integrity=not_mechanically_established`.
La comparación completa de desarrollo y las regresiones no autorizan entrenamiento,
acciones, probabilidades calibradas o aprobación táctica global.
