# Índice temporal individual y ampliación

Contrato opt-in experimental,11/11/2026. Módulos propietarios:
`replay_player_overview` y `replay_player_overview_transport`. El
[plan canónico](../../AI_COACH_IMPLEMENTATION_PLAN.md) mantiene estado/gates.
No modifica bundles, captura nativa ni consumidores existentes.

`stratai.player_round_overview@1` se construye sólo desde un
[archivo individual admitido](replay-player-match-v1.md). Incluye todas las
franjas entre el primer dato admitido/inicio y el corte, también vacías. El
ancho inicial10s organiza lectura; no es umbral de error ni caducidad de hechos.
Intervalos `[from_tick,before_tick)`: `cut+1` es límite exclusivo, no observación
futura. Datos negativos o más de4096celdas se rechazan antes de materializar.

Cada celda cuenta registros por clase/acceso/condición y resume estados propios
y aliados mediante muestras inicial/final y extremos observados. Conserva
fechas, IDs, modalidad y condición de cada grupo. Posiciones/extremos no son
rutas, distancias o ángulos seguros; conteos no son enemigos, acciones o presión.
Relojes son muestras fechadas, no extrapolaciones actuales. El índice enumera
campos disponibles e incluidos y declara que omisiones no borran conocimiento
legítimo del jugador. No emite error, intención, espera inútil o falta de presión.

`stratai.player_round_evidence_page@1` amplía los originales completos. Filtra
destinatario/modalidad/fechas y consulta antes de contar/paginar. Límites:
100registros y64KiB por página, sin cortar un registro; el índice tiene su propia
cuota y también falla en vez de truncar. Cursores ligados al archivo íntegro,
consulta, corte y configuración. Conserva políticas, unidades, mapa, roles y
E originales, con alias reversibles R por dominio. Una consulta vacía o parcial
no prueba ausencia de presión, información o decisiones relevantes.

El llamador registra IDs realmente entregados y archivo por juicio; nunca
acepta ese mapa de exposición como argumento del modelo. Una referencia del
índice sola no autoriza una afirmación: `resolve_expanded_claim` requiere
ampliación recibida, máximo12citas y valida procedencia, actor fijo vivo,
`purpose=judgment` y dependencias condicionales propias. No comprueba por sí
misma la verdad de la prosa o la alternativa táctica. Un juicio necesita
prefijo recompilado fresco; filtrar el índice retrospectivo no lo sustituye.

`stratai.player_overview_tables@1` transporta índices retrospectivos en tablas
legibles de campos, modalidades, condiciones y metadatos compartidos. Conserva
precisión, null frente a ausencia, orden, muestras, fechas, roles y referencias
por ronda. Las reglas completas acompañan datos. Sólo admite descubrimiento,
no mezcla juicios causales. La admisión decodifica y verifica el digest original
antes de devolver: un campo no representable se rechaza. La restauración es
exacta respecto al **índice parcial**, no reconstruye de él todo el replay.
Los registros íntegros siguen locales y consultables. Hash no es autenticación.

Reducir bytes no acredita tokens, comprensión del formato, calidad/omisiones,
presión evaluada o coste0,10€. IC117 elige tiempo sin generar presión como
familia de prueba; no etiqueta un caso positivo ni fija reglas de segundos.
