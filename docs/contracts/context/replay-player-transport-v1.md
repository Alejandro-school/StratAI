# Transporte individual por estados y cambios

`stratai.player_record_deltas@1` transporta la
[entrada individual@1](replay-player-evidence-v1.md) sin cambiar su elegibilidad,
información, precisión o perspectiva. Su módulo propietario es
`ai_coach.interpretation.replay_player_transport`; no llama a proveedores.

## Contenido visible y bindings locales

`pack_player_input(packet)` devuelve `(encoded, bindings)`. Sólo `encoded` es
entrada del modelo. `bindings` conserva IDs originales, referencias y hashes
de integridad de la preparación. `unpack_player_input` reconstruye el mismo
valor JSON original; hashes no son firma/autenticidad de una fuente adversa.

Los metadatos individuales permanecen en `packet`. `fields` relaciona claves
cortas con rutas tipadas: string es clave de objeto, integer índice de array.
`streams` declara entidad/canal, destinatario, modalidad y fechas factorizadas.
No usa posición de array como identidad estable de un jugador u observador.

Cada fila de `rows`, en el orden original, es:

```text
[E_id, stream_index, tick_o_null, campos_cambiados?, campos_eliminados?]
```

Cada stream parte vacío. La primera fila suministra sus hojas iniciales; las
siguientes sólo cambian o eliminan hojas. Las demás heredan el último estado
de ese mismo stream, aunque haya otros intercalados. Una fila sin cambios
tampoco se borra: conserva su propia evidencia y fecha.

`null` en la columna de tick hereda el tick de la fila global anterior; el
primero debe ser explícito. Los null de valores de datos siguen siendo null
literales. `clock_fields` sólo se factoriza cuando la ruta está presente en
todos los registros del stream, su tipo es exactamente int y coincide con el
tick de observación. La recepción diferida o fecha histórica diferente queda
explícita. No se reconstruye una fecha ausente como actual.

Las hojas preservan presencia y tipo: ausencia, null, false,0,1,1.0 y contenedores
vacíos no se confunden. Los cambios escalar/objeto/lista y arrays truncados
eliminan hojas anteriores antes de reconstruir el árbol. No se rellenan tablas
densas con cientos de campos vacíos ni se redondea, muestrea o descarta historia.

## Citas y dominios

E# es visible en cada fila; su número coincide con el índice global uno-based.
El modelo puede citarlo directamente. El binding local lo relaciona con el ID
estable original, y las validaciones de actor/vida/dependencias del constructor
individual permanecen. Los E# son locales a cada caso y no se unen entre casos.

R# sólo acorta referencias opacas declaradas: `source.reference`,
`source.emission_reference`, IDs de observación/evento y enlaces
`observation_ids`. Mantiene source.kind y todos los calificadores. Los bindings
restauran la cadena original. No se sustituyen globalmente patrones de texto,
jugadores, objetos, regiones o contactos. Cadenas literales parecidas a R#/E#
fuera de esos campos conservan su dominio; una referencia vacía sigue vacía.

## Verificación y límites

Repacking del mismo JSON con otro orden de claves produce los mismos bytes
canónicos y bindings. El decoder rechaza aliases/rutas/streams desconocidos,
operaciones duplicadas/conflictivas, fechas inválidas, identidades de tipo
distinto y cambios del paquete. No repara datos o citas inventados.

La reversión debe comprobarse también en el consumidor inmediato: los registros
decodificados conservan fuente, receptor, disponibilidad e incertidumbre, y
resuelven sus citas originales. Cada juicio se construye desde un prefijo causal
nuevo; este codec no convierte descubrimiento retrospectivo en información a T0.

La comparación con tablas usa el mismo input y distingue bytes de tokens.
Reducción de bytes, pruebas de JSON y leyenda de lectura no acreditan cabida
nativa, comprensión de Luna o calidad de recomendaciones. No transforma
inferencia/almacenamiento en entrenamiento o perfil aprendido. Estado y
siguiente acción sólo en el [plan](../../AI_COACH_IMPLEMENTATION_PLAN.md).
