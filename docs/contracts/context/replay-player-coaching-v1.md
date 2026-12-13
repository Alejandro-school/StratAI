# Recorrido mantenido de datos de una partida individual

Versión 1.6, 12/12/2026. Implementación en `ai_coach/coaching/`. El
[plan canónico](../../AI_COACH_IMPLEMENTATION_PLAN.md) mantiene estado, próxima
acción y gates de calidad. Este contrato no acredita un coach completo ni autoriza
una ejecución externa.

## Preparación y procedencia

`prepare:coach` consume un replay de desarrollo aprobado, su SHA-256, el alias
de partida y el ID local global del jugador. Verifica identidad entre rondas,
cambio de lado, ausencia explicada por muerte pública y fechas. Hasta 64 rondas;
la cantidad se obtiene de la fuente. Un hash acredita integridad, no aprobación
de la demo ni procedencia de los alias.

El replay está limitado a 512 MiB. Sólo escribe en un TEMP dedicado existente
y vacío, sin enlaces ni sobrescrituras. Cada ronda conserva fuente individual,
proyección, recibo del compilador y archivo de evidencia completo. El proyector
actual se compila desde el código mantenido y contrasta el resultado con la fuente
truncada al corte antes de normalizar. Un fallo detiene y conserva la salida.

Cada fuente individual de ronda está limitada a 64 MiB antes de abrirla en el
compilador predeterminado, y su lectura también se acota. Estos límites miden
archivos serializados; no equivalen a un techo de RAM del proceso, que además
mantiene estructuras decodificadas, proyecciones y transporte.

`stratai.coach_match_manifest@1` fija `source_alias`, `participant_ref`,
`index_path`, `index_sha256` y una lista ordenada `rounds`. Cada informe fija
`round`, `archive_path`, `archive_file_sha256`, `archive_sha256`,
`archive_bytes_gzip`, `archive_bytes_uncompressed`, `records`, `target_label`,
`source_path` y `source_sha256`. Los campos de control económico o modelo de
manifiestos experimentales anteriores no son configuración del cargador.

`MatchStore` verifica los tamaños antes de leer/descomprimir (64 MiB comprimidos,
512 MiB expandidos), hashes, identidad y descriptor. La admisión del archivo
reconstruye la perspectiva individual desde el contexto fuente validado. Rehacer
hashes o transporte no permite cambiar hechos o fechas. La caché conserva dos
rondas por defecto y verifica el contenido en cada acceso; las vistas públicas
no pueden redefinir sus pines internos.

Los archivos nuevos conservan `context.bindings.source_roster` sólo en los
bindings locales y lo contrastan con el descriptor completo. La readmisión
reconstruye además el contexto de equipo: también los archivos legacy ligan los
IDs y roles a sus referencias de evidencia. Un nombre legacy nunca representado
en la proyección carece de testigo interno; su integridad depende del pin externo.

`verify_initial` comprueba también que índice, descriptores, informes, alias y
orden de rondas públicos coincidan con las copias aprobadas. El flujo repite la
verificación tras el control del llamador, entre conteo y generación, antes de
cada consulta y antes de aceptar una respuesta final. Una mutación detiene el
recorrido; no se incorpora como nueva información de la partida.

## Índice, acceso y exposición

El índice compacto conserva los resúmenes exactamente, pero éstos sólo orientan.
`verify_initial` los compara contra los archivos admitidos. No acredita revisión
de originales, calidad táctica o percepción humana confirmada.

`evidence.lookup` y `batch_lookup` separan tipos de registro y modalidades de acceso.
Un filtro desconocido es un error, no una página vacía. El cursor liga fuente,
consulta y corte; puede continuarse con otro tamaño de página. Un original nunca
se recorta para caber. `partial` y `deferred` declaran pendientes y continuación;
una fuente ausente y un presupuesto agotado no significan lo mismo.

Las páginas usan `prepared_evidence_ids` y `originals_prepared`. Sólo una respuesta
válida del transporte confirma exposición en el recibo de la etapa. Se conservan
por separado preparación, intento y confirmación. El uso de un cliente simulado
sigue siendo una prueba técnica local y debe declararse como tal.

## Juicio causal y prioridades

El recorrido predeterminado es un barrido factual programado, comparación global,
juicios causales y síntesis. La búsqueda discrecional anterior permanece como
primitiva compatible, pero ya no coordina por defecto una partida completa.

`stratai.player_round_survey@1` inventaría todas las celdas temporales del índice,
incluidos periodos sin combate. Conserva cada acción propia y daño recibido,
estados de frontera y primeros/últimos originales por fuente, entidad, acceso y
condición. Se mantienen separadas las modalidades y las personas. Una celda de
diez segundos es una unidad de transporte. La duración de la celda no establece
un plazo de reacción ni delimita una decisión.

El barrido incorpora originales intermedios sin alterar los campos de salida.

- En la C4 guarda cada cambio registrado de estado o portador.
- En el equipo conserva la primera zona fechada y sus cambios para cada jugador
  vivo. Un hueco deja abierta la hora exacta del cruce. Si cambia un compañero,
  incorpora también el estado simultáneo del titular cuando está disponible.
  Cuando cambia el titular, mantiene las muestras simultáneas de sus compañeros.
- Para cada pareja de titular y compañero vivo compara solo observaciones con
  iguales fechas de observación y disponibilidad. Si ambas posiciones 3D están
  completas, toma el desplazamiento del compañero respecto al titular. Guarda
  ambas muestras al cambiar ese vector al menos el mayor de dos valores, 64
  unidades de replay o la mitad de la separación de referencia. La referencia
  se inicia con la primera pareja válida de la celda y se renueva tras seleccionar
  un cambio de zona o un desplazamiento suficiente. Un par sin posición válida
  interrumpe la comparación. Las tolerancias regulan el volumen de datos y no
  determinan si se podía ayudar.

Las muestras del compañero conservan su condición de acceso. El muestreo
puede omitir movimientos pequeños o paralelos. No reconstruye la ruta completa
ni confirma percepción, intención o apoyo. Los juicios requieren un corte nuevo.

Los registros seleccionados conservan todos sus campos y sus aliases E/R dentro
del archivo original. La cobertura declara originales disponibles, seleccionados
y pendientes por familia. Las filas omitidas siguen pendientes. Un agregado
grande sólo puede diferirse si existen observaciones admitidas representando su
misma familia, acceso y condición; no equivale a haber enviado todo su contenido.
No se descarta información legítima por estar fuera de la visión actual.

`stratai.player_survey_plan@1` reparte todas las celdas y partes consecutivas en
lotes. Si un original indispensable no cabe, el plan queda bloqueado: no lo
recorta ni elimina una ronda. Cada respuesta declara una disposición por parte.
El código verifica referencias y completitud del inventario, no atención ni
comprensión del modelo. Una celda realmente vacía puede reconocerse sin inventar
citas; su vacío se contrasta con el archivo completo y no prueba buen juego.

`build_survey_plan` conserva el plan literal compatible. El coordinador usa
`build_screening_plan`, con paquetes de hasta 524.288 bytes y cuatro rondas por
paquete. El límite de cuerpo de petición de 8 MiB y los caps nativos siguen
vigentes. El formato v2 permite volver a 512 KiB. La cabida en bytes no acredita
cabida en tokens nativos.

`stratai.survey_original_tables@2` comparte rutas de campos y constantes entre
filas de igual forma. Cada fila conserva su E-ID original; cada tabla declara
su ronda, columnas, constantes y base. Las rutas distinguen claves de objetos e
índices de arrays. Personas, objetos, condiciones y referencias E/R permanecen
literales y con el ámbito del archivo original. Ninguna fila hereda otra fila
ni una petición anterior. Los tipos, nulos y contenedores vacíos se restituyen
exactamente. Si el JSON literal ocupa menos, se usa ese formato.

El lector conserva compatibilidad con `@1`; el encoder sólo publica `@2`.
`same_as` representa columnas con valores canónicos idénticos en cada fila,
siempre dentro de la misma tabla, sin ciclos ni herencia entre filas. No declara
identidades o conocimientos equivalentes. `numbers` comparte literales float
exactos y repetidos; únicamente las columnas `number_columns` interpretan `N#`
como referencia. No se redondean ni escalan coordenadas, fechas o medidas. Un
string literal `N0` en otro campo permanece literal. Bool, int, float y null se
mantienen distintos.

`prepared_evidence_numbers` contiene los sufijos de los E-IDs originales, que
siguen visibles en las filas; no renumera originales. `coverage.family_rows`
declara columnas familia/disponibles/seleccionados/pendientes/motivos. Las celdas
usan `stratai.player_overview_cells@1`, que comparte el codec de índices ya
existente. Un punto de primera/última observación puede referenciar los campos
de su original del mismo paquete y ronda sólo tras igualdad exacta de valores
y fechas. Si no se acredita esa igualdad, conserva el punto completo.

La restitución exige el hash de toda la entrada, incluidos celdas, cobertura,
condiciones y originales. Los resúmenes no crean recepción de nuevos originales.
Las estimaciones locales con tokenizadores públicos son diagnóstico; no hay un
mapeo oficial confirmado para Luna en la biblioteca pública usada. El conteo
nativo sigue siendo obligatorio antes de generar y puede detener el recorrido.

Antes de crear el cliente, el coordinador decodifica el paquete y exige igualdad
canónica con todos los originales preparados. Los hashes y bytes del plan
distinguen paquete lógico y transporte enviado. Una preparación válida no
confirma recepción por el modelo; el recibo mantiene esa distinción. La
agrupación técnica de filas no une identidades ni cambia la selección factual.

La comparación global sólo se inicia después de todas las partes válidas, sin
disposiciones insuficientes. Cada lote puede aportar hasta tres candidatos por
ronda; el conjunto global puede superar tres. Si una ronda se divide entre lotes,
ese máximo se aplica a cada respuesta, sin truncar después el conjunto reunido.
El comparador vuelve a recibir los originales que respaldan cada candidato y
declara todos los IDs considerados antes de elegir de cero a tres. Dos candidatos
con el mismo corte no pueden ocupar dos prioridades. La declaración de comparación
no acredita que sean los peores errores de la partida.

La selección global puede proponer hasta tres momentos. Cada juicio recompila
la ronda en su corte y recibe el mismo jugador, registros causales y una pregunta
neutral. `review_scope` satisface `start_tick <= end_tick == cut_tick`;
`continuation` requiere duración positiva y `instant` un único instante. El
intervalo de replay `observed_window` puede terminar después de la decisión,
incluso después de la muerte. Ese final, las observaciones posteriores y la razón
retrospectiva del selector quedan fuera del juicio fresco y de la síntesis.
La información posterior no justifica decisiones anteriores. Si se revisa la
continuación de una ráfaga, se puede anclar una decisión intermedia y conservar
el episodio completo como ventana del replay. No se inventa orden dentro de un
tick ni se interpreta automáticamente una ventana corta como error.

`stratai.player_decision_context@1` entrega hasta 32.768 bytes de originales
completos con metadatos compartidos. Prioriza estados propios de límite, objetivo,
acciones propias y daño recibido hasta el corte, seguido de información disponible
diversa. Declara horizonte y pendientes. Conserva fuente, fecha, incertidumbre y
dependencias; utilidad propia fuera de visión o sonido admitido no se descartan
por exigir visión actual. No inventa munición donde el productor no la exporta.

Un evento puede conservar todos sus testigos en `observations`, con un testigo
principal compatible en `observation`. Sólo un testigo individual acreditado
autoriza acceso directo; los restantes accesos conservan la condición colectiva.

El coordinador mantiene `change`, `maintain` y `abstain`, sintetiza sólo casos con
recomendaciones respaldadas y entrega hasta tres prioridades. Recibir todos los
índices no activa `exhaustive_review_verified`. Cero prioridades por revisión
insuficiente se registra como tal. El límite de tres juicios es experimental y
no demuestra que hayan sido seleccionados los peores errores de la partida.

Los prompts exigen contrastar una alternativa concreta con recursos, información,
tiempo, exposición y contraevidencia; daño o muerte no son etiquetas automáticas
de error. La viabilidad de una ruta, cobertura o lanzamiento no se demuestra por
cumplir un schema. Una recomendación sigue necesitando evaluación táctica.

Una entrega válida del transporte confirma originales aunque la respuesta falle
después al parsear o validar. La disposición de esa unidad sigue pendiente. Si
una llamada falla antes de confirmar entrega, sólo quedan preparado e intento.
El resumen conserva ambos casos sin convertirlos en una revisión completa.

## Acompañamiento a una entrada en ataque

La revisión local de esta misión se invoca desde [entry_support.py](../../../ai_coach/coaching/entry_support.py). Opera en memoria sobre un archivo individual admitido. Las tres funciones siguientes permiten obtener primero el resultado sin anotaciones y contrastarlo después con una revisión atribuida.

1. `detect_entries(archive)` construye el barrido de descubrimiento de toda la ronda T. Examina las zonas fechadas de compañeros vivos del mismo bando, con el destinatario y el acceso del archivo. Cada transición registrada a BombsiteA o BombsiteB conserva su referencia E en el archivo, las fechas, la zona anterior y el acceso condicional. Si la pareja simultánea del titular falta en la selección, la busca en los originales completos por las dos fechas. Conserva los demás cambios de zona para localizar intentos cancelados en revisión asistida. Ninguna marca del titular interviene en la búsqueda.
2. `review_entries(scan, assessments)` da estado y motivo a cada ficha. Sin valoraciones, queda pendiente el juicio de los cruces elegibles. Faltan datos si se desconoce la aproximación, el estado propio o el orden de los hechos. Quedan fuera las aproximaciones iniciadas después del plantado o con el titular ya muerto. Una lectura asistida identifica el archivo, la señal, el revisor, el corte, el motivo y, cuando se valora una conducta, la acción observada. Un fallo o una alternativa válida requieren además la alternativa considerada.
3. `summarize_entries(cards)` cuenta las cumplidas y fallidas, separa las alternativas válidas, exclusiones, dudas y pendientes y devuelve «sin medición» si el denominador es cero. Solo destaca los tres primeros fallos en el orden de revisión. Es una selección interna y cronológica. La prioridad pedagógica queda sin evaluar. No se combinan archivos, ni se suman dos resultados en el mismo corte del titular.

La ventana retrospectiva parte de la primera muestra de la zona previa y sigue hasta la salida registrada del compañero de ese punto, su muerte observada, el plantado o el final de ronda, según proceda. El corte asistido se limita al tramo entre la aproximación y el cruce. Una decisión anterior puede quedar fuera de este indicador. Las dos referencias de la decisión se separan de los hechos posteriores. La condición de acceso al compañero sigue vigente. La cercanía y el cambio de zona por sí solos nunca otorgan un acierto. La ficha de descubrimiento no se entrega a ningún modelo como contexto causal.

**Pausa y reinicio.** Esperar una flash o un apoyo mantiene la entrada. Los cruces repetidos del mismo compañero al mismo punto se conservan juntos mientras falte una nueva decisión documentada. Para dividirlos, el revisor fecha la cancelación, fecha la nueva decisión y explica el reinicio. Puede identificar sobre otra transición conservada un intento cancelado antes de llegar al punto indicando destino y fecha de cancelación. Un cruce posterior sin juicio queda pendiente y nunca hereda el resultado de ese intento. La regla no identifica por sí sola todas las cancelaciones ni resuelve si dos compañeros en cortes próximos comparten una oportunidad.

Esta vía asistida conserva todos los casos sin usar la comparación global. El ensayo generativo descrito en la sección anterior mantiene sus límites de candidatos y juicios y no calcula esta medición. [Controles del registro](../../../ai_coach/tests/test_coaching_entry_support.py) y [referencia del titular](../../ai-coach/primera-revision-apoyo-a-una-entrada.md#pausa-y-reinicio-t4).

### Comprobación y presentación interna

[entry_review.review_round](../../../ai_coach/coaching/entry_review.py) recibe un archivo de descubrimiento, valoraciones atribuidas, premisas por señal y un compilador local de cortes individuales. Es una ruta de desarrollo asistida. Genera las fichas antes de seleccionar hasta tres ejemplos y conserva también descartes y abstenciones. El inventario previo se reconstruye sin usar razones o textos del experto como datos de entrada al descubrimiento.

- Para un juicio personal, el archivo de `judgment` ha de corresponder a la fuente, participante, ronda, bando, asignación de jugadores y tick. Se cotejan la vida y salud del titular, el estado del compañero, las zonas registradas y la C4 en la última muestra disponible. Se comprueba también si otro jugador figura con la C4. Las referencias E incluyen el archivo, las fechas, el tipo de acceso y la condición. El contexto condicional del equipo conserva esa condición.
- `supported` recoge el apoyo confirmado por la revisión. Para excluir otro cruce por `same_decision` se exige un vínculo explícito con un apoyo verificado en ventanas coincidentes. El vínculo es retrospectivo. El contenido de un corte posterior queda fuera de las premisas del anterior. `no_opportunity` identifica un descarte experto.
- En `missed` y `covered` se exige además una valoración humana de la viabilidad de acompañar, con revisor, archivo, actor, compañero, fecha y comparación. Solo una opción mejor permite una candidata a corrección. La alternativa equivalente se cuenta aparte. La ruta no calcula de forma autónoma la viabilidad de una trayectoria, la intención o la recepción de una llamada.
- Si falta revisión o no se pudo preparar el corte, queda pendiente. Si hay una premisa ausente, incoherente o sin respaldo, se marca insuficiente. La ficha mantiene el motivo y las referencias de descubrimiento disponibles hasta su marca, separadas por `scope` de las verificadas para un juicio. Un inventario inválido se rechaza.
- El resumen personal devuelve una lista vacía cuando no hay corrección comprobada. No se formula una pregunta al jugador para compensar la incertidumbre. Solo se generan plantillas acotadas. El texto libre de una valoración, aunque cite registros válidos, no se reenvía. El validador histórico de texto libre sigue sin garantizar la verdad de una frase.

[ReplayRoundReview](../../../frontend/src/features/replay2d/components/ReplayRoundReview.jsx) admite una revisión local opcional. Comprueba el destinatario, la fuente, la ronda y las fichas para la presentación. La verificación de hechos pertenece al productor. Cada salto recupera el foco del titular y pausa el visor. Las marcas retrospectivas ayudan al revisor y nunca se pasan al compilador. El visor no publica avisos ni actualiza perfiles. [Pruebas de la comprobación](../../../ai_coach/tests/test_coaching_entry_review.py).

## Límites operativos

El paquete no importa scripts de experimentos, no carga credenciales y no ofrece
transporte HTTP. Los topes de investigación del coordinador son guardas técnicas,
no un permiso de gasto ni el coste validado del producto. Una nueva ejecución real
requiere un llamador revisado, presupuesto vigente y arrastre de los intentos,
reservas y costes previos. No reiniciar contadores por cambiar de módulo.

La planificación reserva hasta ocho barridos, un comparador, tres juicios y una
síntesis: catorce conteos y catorce generaciones como máximo. Con hasta seis
barridos se reservan seis turnos de juicio; con siete, cinco; con ocho, cuatro.
Cada juicio recibe al menos un turno y como máximo dos. Los turnos extra se
consumen en orden de prioridad, reservando siempre los juicios restantes y la
síntesis. Con ocho lecturas y tres candidatos, si el primero consume dos turnos,
los siguientes reciben uno cada uno, sin herramientas adicionales. Su contexto
inicial sigue siendo factual, fresco y causal; no se declara equivalente a una
revisión con dos turnos para cada candidato.

La cota conservadora de ocho barridos es 0,4868128 US$, incluida una provisión de
0,10 para conteos, dentro del techo técnico de 0,50. La configuración de seis
conserva su cota de 0,4478128. Son reservas, no factura ni coste esperado.
Los caps nativos de entrada son 200.000 para barrido/comparación,
70.000 para juicio y 40.000 para síntesis; salida máxima 8.192. No se truncan
peticiones para superar un cap. Bytes preparados no acreditan tokens nativos,
cabida, calidad o la economía de aproximadamente 0,10 € por partida.

La integración web de resultados, evaluación de calidad, personalización por
historial y objetivo económico siguen sus gates del plan. Procesar datos, guardar
experiencias y entrenar pesos son operaciones distintas.
