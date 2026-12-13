# Contexto individual del replay

`stratai.player_evidence_input@1` es una entrada opt-in del módulo
`ai_coach.interpretation.replay_player_evidence`. Requiere proyección causal
[@14](replay-complete-history-v1.md) y roster local opaco; conserva la
[presentación colectiva](replay-coach-evidence-v1.md) como procedencia **local**.
No modifica los consumidores colectivos o el visor ni llama a un proveedor.

## Registros y acceso

Cada registro del modelo tiene ID propio `p_…`, tipo, destinatario, fecha de
observación/disponibilidad, restricción y datos de origen. Los frames completos
no se exponen ni se pueden citar. El reloj selecciona sólo tick y valor; una
referencia de reloj no permite incorporar posiciones ocultas en ese frame.

- `self_state` / `self_action`: estado o acción propios. El daño propio conserva
  valores nativos sin revelar automáticamente al atacante observado por otro.
- `individual_proxy`: observación cuyo origen es el protagonista y con receptor
  explícito. Mantiene incertidumbre visual/sonora y no prueba atención o escucha.
- `own_utility_tracking`: utilidad con ownership del protagonista acreditado en
  el productor. IC100 conserva su trayectoria/efecto aunque esté fuera de LOS;
  no equivale a eficacia táctica o visión confirmadas.
- `public_killfeed`, `public_clock`, `public_or_objective_proxy`: sólo hechos ya
  admitidos por sus productores. Killfeed usa lista de campos públicos sin
  coordenadas/HP; C4 conserva las restricciones de perspectiva ya acordadas del
  proyector de objetivo, incluido conocimiento T de C4 en suelo. No se adapta
  directamente un estado omnisciente ni se declara público todo callback.
- `communication_conditional`: observación ajena o estimación derivada con
  T3 como receptor admitido y fecha explícita. Depende de comunicación posible,
  nunca recibida con certeza.
- `team_context_conditional`: estados/acciones aliados y agregados admitidos
  al equipo, sin prueba automática de conocimiento individual. Las posiciones
  de marcadores de muerte permanecen aquí, separadas del killfeed.

La historia propia no desaparece por un informe posterior de otro compañero.
Se conserva cada observación sin ventana de olvido; un registro histórico no
se transforma en contacto actual. Las estimaciones combinadas exigen que todas
sus observaciones base admitan al destinatario. Fuentes sin receptor o base
válida quedan sólo en procedencia local con razón de exclusión. Los índices
por jugador y marcadores redundantes no se duplican como nuevas observaciones.

En una partida personal publicada se pueden incorporar observaciones propias de
ceguera y la última zona nominal fechada de cada compañero. Un efecto de flash
requiere una víctima vinculada al proyectil y una muestra propia de ceguera en
el primer frame desde la detonación. Su disponibilidad comienza en ese frame.
El destinatario recibe su efecto como `self_state`. Para sus compañeros es
`communication_conditional`. La identidad del lanzador y el recorrido de la
granada requieren evidencias independientes. La preparación también admite los
canales nativos de visión de utilidad y sonido de una recaptura vinculada a la
misma demo. En la historia completa, la observación sonora puede incluir
`sound_cue` con `flashbang_detonation` o `grenade_bounce`, y
`sound_cue_basis: native_profile_estimate`. La primera pista describe el
perfil de detonación de flash capturado. La segunda conserva el rebote genérico.
El destinatario, la fecha y el origen de la emisión se mantienen para que el
coach explique qué se podía oír y con qué precisión. [Preparar un corte personal](../../../ai_coach/README.md)

## Causalidad y uso

`purpose=discovery` permite localizar hasta dos momentos propios de forma
retrospectiva, sin marcas/notas humanas. `resolve_player_candidates` acepta
anclajes propios existentes y anteriores a la muerte causal. Devuelve sólo ID
y corte; los motivos retrospectivos no pasan al juicio. Cero anclajes es válido.

Si el snapshot actual ya no contiene al protagonista, `discovery` sólo continúa
con una muerte pública admitida y fechada hasta el corte. `target_life` declara
`absent_after_public_death`, `snapshot_alive:null` y `can_act:false`; no fabrica
posición, vida o equipamiento actuales. La historia anterior se conserva. Una
ausencia viva o una muerte meramente condicional no autorizan esta excepción.
`judgment` sigue exigiendo presencia y vida al corte. La
[extensión de partida](replay-player-match-v1.md) conserva esos límites.

Cada `purpose=judgment` se reconstruye desde el proyector admitido en su T0;
filtrar la salida final no basta. Muerte entre frames bloquea acciones desde
el tick del kill, aunque el snapshot anterior aún muestre vida. No se infiere
error por morir ni se ordenan acciones al protagonista muerto. Compañeros
pueden intervenir como coordinación propuesta, sin control garantizado.

`resolve_player_evidence` acepta sólo el protagonista vivo y IDs de esta
entrada. Cada cita condicional debe figurar también en
`conditional_evidence_ids` de la recomendación dependiente. Se rechazan IDs
colectivos, inventados, duplicados y cambios posteriores del paquete. Bindings
vinculan campos/vistas individuales a rutas y hashes locales; la proyección
original se restaura sin mutación. Hashes acreditan integridad de esta
preparación, no autenticidad ante una fuente adversa.

El último reloj conserva fecha, edad y precisión histórica; no extrapola un
segundo actual exacto. Conteos de vivos siguen necesitando ledger público
completo contrastado por el llamador. La validación de citas, fechas y actores
no comprueba la prosa, las alternativas o la utilidad del consejo.

El estado y siguiente acción están exclusivamente en el
[plan canónico](../../AI_COACH_IMPLEMENTATION_PLAN.md). Este contrato no
acredita entrenamiento, hábitos aprendidos, selección ejecutada por Luna,
calidad táctica, ahorro medido o integración productiva.
