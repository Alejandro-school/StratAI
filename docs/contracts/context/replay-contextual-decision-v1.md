# Decisión contextual y contrato visible @1

Instrumento optativo `stratai.replay_contextual_decision@1`, adaptador 1.13. Extiende
el contraste de premisas @1 conservando los contratos y recibos anteriores. La
entrada original completa sigue usando la codificación reversible @3. El índice
legible duplica hechos fechados y acontecimientos; no selecciona intención ni
elimina datos originales. Qwen y sus presupuestos permanecen separados del contrato.

Cada petición incluye un mensaje `output_contract` que presenta los campos,
opciones literales y acciones realmente permitidos. El esquema de `format` sigue
validando la salida; ya no se presupone que ese esquema se lea como parte del
prompt. Los objetos mecánicos de auditoría se presentan completos y sus decisiones
abiertas conservan fuente, contraste y veredicto asistido.

Antes de permitir otra consulta se reservan llamadas para redactar, revisar al
menos una hipótesis y revisar la decisión. Esto conserva las opciones
`hypotheses` e `insufficient` cuando se debe terminar. No obliga a una hipótesis.
Si la configuración no permite esa reserva se rechaza por presupuesto de ejecución;
no se fabrica una insuficiencia de información de juego. Los límites de consultas,
contexto, fuentes entregadas y reserva nativa de salida permanecen activos.

Ambas decisiones requieren `contextual_basis`, justificación breve de relevancia,
y `context_evidence`, referencias positivas efectivamente entregadas. Los IDs son
únicos y no pueden corresponder sólo a hechos desconocidos. El texto conserva las
guardas de cantidades. No se solicita una cadena de pensamiento: se guarda una
explicación corta que permite revisar la decisión junto a sus fuentes.

`missing_information` conserva su selección mecánica de una laguna local. Esa
comprobación no aprueba la decisión global. En la auditoría de `decision`,
`contextual_basis` es un campo abierto separado, con cita de fuente enlazada,
contraste y veredicto condicional. Para insuficiencia se revisa por qué la
información positiva no permitiría ninguna explicación contextual compatible.
Desconocer intención exacta, posiciones ocultas o un total no basta automáticamente.
La comprobación usa el mismo modelo: puede equivocarse y no constituye evaluación
independiente ni certificación táctica.

Los campos abiertos de auditoría usan `source_check.source_quotes`, una lista de
objetos exactos `{fact_id,text}` del catálogo entregado. El conjunto de IDs de esas
citas debe coincidir con el de `evidence`; cada texto se enlaza a su fuente real.
Se contrasta la unión de fuentes: una sola cita no tiene que contener toda una
explicación que relaciona varios hechos. Esta cobertura es una comprobación de
procedencia, no una demostración automática de compatibilidad o causalidad.
Las referencias numéricas pertenecen a los campos de referencias; la gramática
del fundamento conserva la protección de cantidades e identificadores en prosa.

Las explicaciones permanecen libres, con alternativas y límites. No hay catálogo
táctico, posición→intención, obligación de atacar B o porcentajes calibrados. Las
fuentes C4, fases, vidas, cronología y recursos siguen siendo hechos protegidos.
La redacción de una hipótesis no convierte una premisa física falsa en válida.

`persistent_review_memory=not_connected` y `model_weights_updated=false` describen
el estado real de este recorrido. Las notas del visor permanecen locales/exportables
y separadas de la inferencia. Este incremento no activa recuperación de revisiones,
entrenamiento, observación continua del replay o promoción de datos de desarrollo.
La memoria y aprendizaje propuestos requieren su fase y verificación propias.

## Configuración de inferencia explícita

`Config` admite `temperature`, `presence_penalty`, `top_p`, `top_k`, `min_p` y
`repeat_penalty`. Los defaults de temperatura/presencia siguen siendo cero y los
otros campos se omiten de la petición si son `None`, conservando las opciones
originales de los recibos. Se comprueban tipos, finitud y rangos; temperatura y
presencia no aceptan `None`. La configuración registrada permite reconstruir
exactamente las opciones usadas y detectar modificaciones posteriores.

Los perfiles nuevos se declaran antes de la comparación. El perfil recomendado
por Qwen para razonamiento general se contrasta con el mismo modelo, entradas,
contexto, reserva, llamadas y semilla; se conservan también modos que fallan.
Cambiar muestreo no entrena el modelo ni calibra probabilidades de acciones. La
calidad contextual requiere su evaluación, separada de la ausencia de bucles y
de la validez de JSON.
