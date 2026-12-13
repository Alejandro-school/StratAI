# Presentación factual y referencias del coach v1

Entrada `stratai.coach_evidence_input@1`; manifiesto local
`stratai.coach_evidence_bindings@1`. Productor:
`ai_coach/interpretation/replay_coach_evidence.py`. Consume una proyección causal
`stratai.team_replay_projection@13` o la [historia completa@14](replay-complete-history-v1.md)
ya admitida. @13conserva últimos informes; la reversión de ese objeto no prueba
que se hayan publicado todas las observaciones históricas. No reconstruye por sí mismo
percepción, comunicación o información disponible desde datos omniscientes.

## Identidades y conservación

Un roster público por ronda contiene únicamente alias opaco, equipo y seudónimo.
El código asigna T1–T5 y CT1–CT5 por orden estable de alias dentro del equipo.
Reescribe campos tipados de participantes, listas de receptores y sus nombres.
Rechaza personas desconocidas, contradicción de nombre/ID y roster ambiguo.
Los IDs de objetos, regiones y contactos sonoros anónimos conservan su dominio.
`audible-contact:4` no es CT4. Una identidad de tracking visual no acredita
reconocimiento personal del rival.

La entrada conserva toda la proyección y su historia con alias de juego y tags
de evidencia. El manifiesto local conserva las sustituciones y hashes. Se puede
restaurar exactamente el valor JSON original; no se promete identidad de bytes
de serialización. Un hash de la entrada completa detecta cambios posteriores,
incluidos resumen, roster y mapa. No es una firma ni acredita una fuente adversa.
El contrato de entrada nuevo envuelve la representación de origen; no cambia
el schema de las proyecciones nativas ni reinterpreta los bundles aprobados.

## Estado actual y señales recientes

`current_and_recent` ofrece estado propio, objetivo, bajas públicas, reloj y
observaciones fechadas. Una ventana de cinco segundos sólo organiza la lectura:
no certifica vigencia táctica. Los registros fuera de ella permanecen en
`source`. Contactos visuales históricos, posiciones sonoras y recepciones
posibles mantienen fuente y calificadores. No se convierten en posición actual
del enemigo ni comunicación realmente recibida.

Los sonidos localizados se agrupan por contacto opaco y último instante,
conservando todas las observaciones de ese instante y sus observadores,
emisores, posiciones y receptores. Las demás emisiones permanecen en el listado
reciente e historia. No se suman como censo de enemigos vivos ni se identifican
con una baja próxima por coordenadas. IC100 sigue permitiendo aportar posición
fuera de visión cuando la fuente ya admitida la habilita.

Los vivos sólo se derivan si el llamador atesta un ledger público completo de
bajas. Debe contrastarlo con el productor nativo: una lista vacía no acredita
integridad. Se deduplican víctimas y se comprueba el estado propio. Sin esa
atestación el conteo es desconocido. El último reloj registrado muestra edad y
precisión de presentación histórica; no sustituye al reloj actual ausente ni
extrapola segundos exactos entre muestras.

## Referencias seleccionadas y validación

Cada registro enlazable lleva `_evidence_id`. Su ID incorpora ámbito de fuente,
ronda, equipo, identidades, clase, contenido nativo y fecha; no depende del corte
final si el registro no cambia. El modelo debe seleccionar IDs presentes. El
código resuelve rutas de origen y hashes mediante el manifiesto local. No se
aceptan rutas inventadas, IDs desconocidos, referencias duplicadas o hechos
alterados. Los actores de acciones deben estar vivos y pertenecer al equipo
analizado. El validador no aprueba la prosa, la interpretación ni la táctica por
aceptar sus enlaces.

La preparación admite sólo los campos superiores de @13 y fechas no futuras.
Esa comprobación de forma no es una prueba completa de elegibilidad factual:
requiere el proyector admitido y su procedencia. Los tres casos reales usan
invariancia al retirar futuro. Notas humanas, respuestas anteriores, resultado
posterior y posiciones CT ocultas quedan fuera del constructor/instrumento.

El estado de entrega y siguiente acción pertenecen al plan. Preparar esta
representación no implica nueva llamada API ni mejora semántica de Luna.
