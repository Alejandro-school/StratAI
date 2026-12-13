# Contexto de partida de un jugador

Contrato opt-in experimental, 10/11/2026. Propietarios:
`ai_coach.interpretation.replay_player_match` y
`ai_coach.interpretation.replay_player_transport_blocks`. El
[plan canónico](../../AI_COACH_IMPLEMENTATION_PLAN.md) conserva el estado real.
No modifica bundles, captura nativa o consumidores colectivos.

## Identidad, épocas y archivo

`stratai.player_match_index@1` necesita procedencia explícita de aliases globales
de partida. `M7` identifica a una persona dentro de esa fuente; T3/CT3 son roles
locales a una ronda. No son identidades globales ni se igualan por texto. Cada
época conserva inicio, fin, roster, bando y huecos; eventos anteriores al inicio
no determinan la vida de la nueva ronda. Un hueco sin muerte pública previa
se registra como no explicado, sin interpolar estado.

`stratai.player_match_round_archive@1` vincula el contexto individual completo,
su transporte reversible, todos los bindings, descriptor y SHA de origen. Se
verifican digest íntegro, restauración, rol/época/personas y equivalencia exacta
wire→paquete. La caché de admisión sólo guarda hashes íntegros ya comprobados;
un archivo cambiado y rehasheado debe superar de nuevo la decodificación.
Los hashes aseguran consistencia; el llamador fija la procedencia en su manifiesto.

## Antecedentes disponibles

`history_page` sólo admite rondas terminadas antes del inicio de la activa,
del mismo participante y fuente. Filtra fecha, destinatario y modalidad antes
de contar/paginar. Conserva políticas, mapa, unidades y `person_bindings` de la
ronda consultada. E actuales y H<ronda>:E históricos tienen ámbitos distintos;
contactos opacos y R no identifican automáticamente personas o posiciones actuales.

La página declara filtro, total, `more`, cursor ligado a ambos archivos/filtros,
referencia íntegra y los IDs entregados al modelo. No consultar una evidencia
no elimina su disponibilidad legítima para el jugador; recibirla el modelo no
prueba que el jugador la percibiera. Cada juicio sólo cita H entregadas en ese
juicio, con una cita actual y dependencias condicionales propias por afirmación.
El consumidor fija límites de consultas y declara cobertura parcial al agotarlos.

## Representación por bloques

`stratai.player_record_tick_blocks@1` factoriza fechas consecutivas idénticas
en representación canónica. Conserva IDs E explícitos, orden, streams, estado
inicial, parches/remociones, precisión y fechas históricas. Omite del encabezado
la identidad duplicada que ya está en el primer estado completo. Sus reglas de
herencia se entregan al modelo. Restaurar produce exactamente el transporte
[player_record_deltas@1](replay-player-transport-v1.md), cuya restauración recupera
el paquete individual íntegro. No es muestreo, selección o compresión binaria de
datos enviados al modelo. Menos bytes no prueba menos tokens ni comprensión.

## Descubrimiento y juicio

El descubrimiento puede revisar retrospectivamente toda la ronda, incluso si
el protagonista ya no aparece después de morir. Sus anclajes propios deben ser
anteriores a la muerte. Para valorar uno se recompila un prefijo causal fresco
con actor vivo; no se entrega motivo retrospectivo, selección o desenlace. Se
contrasta su época/bando/rol/fuente/participante con el archivo original. La
síntesis final sólo enlaza juicios con recomendaciones técnicamente admitidas.
Ninguna validación estructural acredita corrección táctica o detección exhaustiva.
