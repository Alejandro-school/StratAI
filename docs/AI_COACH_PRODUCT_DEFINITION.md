# Definición canónica del producto: AI Coach de CS2

| Campo | Valor |
|---|---|
| Estado | Canónico |
| Versión | 2.0 |
| Fecha | 1 de diciembre de 2026 |
| Equipo objetivo | Dos personas |
| Inversión | Por etapas según evidencia de utilidad; presupuesto ampliable sin autorización automática de gasto |
| Documento de ejecución | [AI_COACH_IMPLEMENTATION_PLAN.md](AI_COACH_IMPLEMENTATION_PLAN.md) |

## Cómo usar este documento

Este fichero define qué producto estamos construyendo, qué promete al usuario y qué límites debe respetar. Debe leerse antes del plan de implementación.

No contiene el backlog ni refleja el estado diario del desarrollo. Esas cuestiones pertenecen al documento de implementación. Si ambos documentos entran en conflicto, este documento decide el comportamiento del producto y el plan decide únicamente cómo construirlo.

Sustituye como fuente de verdad a:

- `AI_COACH_ARCHITECTURE.md`;
- `docs/AI_COACH_MASTER_PLAN.md`;
- `docs/AI_COACH_ML_DATA_AND_TRAINING_ARCHITECTURE.md`.

Los informes de auditoría y contratos de datos permanecen como evidencia técnica, pero no pueden ampliar por sí solos el alcance del producto.

---

## 1. Decisión de producto

**Definición validada el 01/12/2026.** StratAI es el entrenador pospartida autónomo de un jugador de CS2 con poca experiencia que quiere tener más impacto en la siguiente partida. Al abrir su replay, el jugador encuentra las decisiones y ejecuciones que merece la pena revisar, entiende qué repetir o cambiar y puede llevarse una misión. En partidas posteriores ve si la aplicó cuando tuvo la oportunidad. En producción, el coach selecciona, juzga y entrega por sí mismo. La revisión experta sirve para diseñar, desarrollar y evaluar el producto.

La revisión abarca la partida completa. Posición, agresividad o pasividad, cobertura y apoyo, economía, utilidad, mecánica y objetivo son ejemplos de decisiones que pueden relacionarse. Una mala ráfaga con causa acreditada merece una corrección aunque el momento elegido para asomar fuese bueno. Si el rival ganó una situación bien jugada y ninguna conducta requiere atención, el coach pasa a otra jugada. Si desconoce la causa de un supuesto fallo, omite ese diagnóstico de la revisión automática.

**Orientación acordada el 18/10/2026.** Los especialistas por ámbitos comparten una base factual y un coordinador integra sus aportaciones en una única respuesta. El prototipo contextual exploró la interpretación de situaciones. El sistema debe poder mejorar con experiencias de demos procesadas y revisiones, mediante datasets, memoria y entrenamiento por versiones evaluadas. La [hoja de ruta](AI_COACH_IMPLEMENTATION_PLAN.md) fija la habilidad inicial y cómo se compararán los métodos.

**IC109, aclaración del 05/11/2026:** la decisión del usuario es una referencia
experta que admite otras alternativas defendibles. La dirección de aprendizaje
incluye comparar profesionales y jugadores de menor nivel en situaciones
comparables, con soporte medido para estimar qué suele funcionar. Frecuencia,
imitación o resultado favorable no acreditan por sí solos la mejor decisión.
Una probabilidad numérica requiere calibración; puede haber equivalencia o
información insuficiente. Registrar esta dirección no implementa aprendizaje
ni convierte notas de revisión en una única respuesta correcta.

**Prioridad reiterada el 19/10/2026 — IC98:** el especialista debe aprender de muchas partidas y mejorar sus interpretaciones con autonomía, manteniendo revisión humana. El diseño buscará aprovechar señales automáticas de las demos y concentrar el trabajo experto donde aporta criterio; el reparto y los objetivos concretos se definirán en el experimento. Una interpretación generada no se convierte por sí sola en etiqueta correcta. La autonomía debe demostrarse mediante actualizaciones persistentes de un componente aprendible y mejora en partidas separadas del ajuste; procesar más demos o guardar notas no acredita ese resultado. La memoria recuperada conserva su evaluación propia. Las nuevas versiones requieren comparación y control de regresiones antes de sustituir a la referencia. Este objetivo no acredita un mecanismo implementado ni autoriza ejecutar entrenamiento o ampliar datos por sí mismo.

**Fuente del análisis, reiterada por el usuario el 22/09/2026:** la replay de la
partida real (`.dem`), descargada o ya disponible. Este recorrido no incorpora
grabación de pantalla en la web, no exige vídeos personales de los jugadores y
no genera partidas o muestras artificiales para obtenerlos. Los clips o vistas
de evidencia mencionados en este documento deben proceder de la replay. Cuando
una información concreta no pueda acreditarse desde las fuentes admitidas, se
conserva su incertidumbre sin convertir una grabación del jugador en requisito
del producto. Esta restricción no modifica los hechos ni autoriza inferencias
de percepción, entrenamiento o adquisiciones masivas.

El ciclo de producto será:

**Partida → perfil contextual → una o dos prioridades → práctica y misiones → verificación en oportunidades posteriores → ajuste del plan.**

Cada prioridad unirá una observación verificable, una conducta que merezca mantener o cambiar, una explicación adaptada al jugador y una forma de practicar y comprobar su evolución. El coach distinguirá entre comprender una decisión, poder ejecutarla y mantener el hábito en partidas reales. Completar un ejercicio no prueba por sí solo que se haya aprendido.

El usuario debe sentir que el coach ha visto su partida y comprende sus hábitos, no que está recitando reglas genéricas.

El producto tendrá dos flujos distintos que compartirán exactamente el mismo contrato canónico de Go:

1. **Demos FACEIT para aprendizaje:** no tienen un jugador principal por defecto; sirven para construir datasets, referencias y modelos globales.
2. **Demos del usuario para coaching:** tienen un jugador principal identificado de forma segura; sirven para aplicar los modelos, construir su perfil y generar recomendaciones.

Las demos del usuario no entrarán automáticamente en el entrenamiento global. Su reutilización exigirá consentimiento, anonimización, controles de calidad, versionado y posibilidad de retirada.

Un **piloto privado asistido de Mirage** puede servir como instrumento de investigación para probar una prioridad, práctica y seguimiento. Se registra qué trabajo aportó una persona. Para medir el efecto del producto autónomo, se usan los consejos emitidos por la versión evaluada tal como los recibe el jugador. Economía, apoyo al compañero y mecánica observable conservan sus casos de diseño. El mapa y las partidas del banco inicial se eligen según la [primera entrega del plan](AI_COACH_IMPLEMENTATION_PLAN.md#primera-entrega-para-revisión-experta).

El **coach integral de Mirage** se mantiene como objetivo del primer mapa. Una **beta de alcance limitado** podrá ofrecer coaching autónomo en las capacidades que hayan superado sus pruebas, con el mapa y los límites visibles y una decisión propia de publicación. La evaluación humana de una versión ocurre fuera del recorrido de uso. Cada consejo conserva los requisitos de evidencia, viabilidad y abstención de su capacidad.

El catálogo final de capacidades y sus necesidades de datos se diseña completo. Su ejecución por etapas no reduce ese alcance ni autoriza por sí sola entrenamiento, adquisición o publicación.

---

## 2. Promesa central

> **No hay error sin una acción mejor respaldada.**

Si el sistema no puede identificar una alternativa disponible con un valor esperado superior, no puede presentar la acción observada como un error. Podrá describir el evento, señalar riesgo o pedir más contexto, pero deberá abstenerse de corregirlo.

Toda corrección prescriptiva responderá:

1. ¿Qué hizo el jugador?
2. ¿Qué muestra el proxy como observable o razonablemente inferible en `T0`?
3. ¿Qué alternativas eran físicamente y tácticamente posibles?
4. ¿Cuál es la mejor alternativa estimada?
5. ¿Dónde y cuándo debía ejecutarse?
6. ¿Por qué tiene más valor esperado?
7. ¿Qué diferencia estimada existe?
8. ¿Qué evidencia y situaciones comparables la respaldan?
9. ¿Con qué confianza se afirma?
10. ¿Qué información haría cambiar la recomendación?

Una observación sin alternativa accionable no ocupará uno de los hallazgos principales de la partida.

El producto no puede reconstruir la mente, la atención ni la comunicación del jugador. Usará un `observable_proxy`: visión reconstruida, información de objetivo, estados propios y aliados, contactos previos y demás hechos cuya disponibilidad pueda probarse. La recepción sonora puede reconstruirse como estimación bajo el alcance aprobado; voz, escucha subjetiva e intención mental no se acreditan como hechos. Las intenciones pueden proponerse como hipótesis contextuales, sin afirmar conocimiento subjetivo. La redacción dirá «información disponible según la demo» y no «sabías» cuando no exista evidencia de conocimiento subjetivo.

### Principio general de información disponible: IC100

La demo completa se utiliza para reconstruir con la mayor precisión posible toda la información que el jugador o equipo podía tener en cada instante. Este principio guía el desarrollo de todos los especialistas, agentes y modelos. Los ejemplos de humo propio fuera de visión y CT localizable por sonido ilustran la regla; no limitan su alcance a esas dos fuentes.

Cuando una acción, señal o antecedente justifica ese conocimiento, se aprovechan los datos reales de la demo para representarlo y entregarlo a la IA. Un humo propio puede incluir su ubicación y estado aunque no se vea. Si una emisión cumple el alcance sonoro acordado y permite localizar al CT, se utiliza la posición real de ese CT en aquel instante registrada por Go. La dificultad del modelo para interpretar audio o visión se resuelve preparando esa información; no se convierte en ignorancia artificial del jugador.

El mismo criterio se aplica a estados propios y aliados, contactos, utilidad, objetivo, recursos, acontecimientos e historia pertinentes. Cada dato conserva su fuente, fecha y motivo de disponibilidad. Los hechos disponibles y las inferencias justificadas se distinguen de hipótesis de intención. Los estados que el jugador no podía conocer y el futuro permanecen fuera de su entrada. El diseño busca suficiencia contextual: evitar tanto información indebida como omitir información legítima necesaria para interpretar bien.

El [contrato de datos](AI_COACH_CAPABILITY_AND_DATA_CONTRACT.md) concreta la regla y la [arquitectura](ai-coach/AI_COACH_MODEL_ARCHITECTURE.md) la traslada a las responsabilidades del sistema. Su implementación y verificación efectivas se consultan en el plan; aceptar este principio no acredita por sí solo que el runtime actual ya lo cumpla.

---

## 3. Qué significa «la mejor jugada»

La mejor jugada no es la acción perfecta reconstruida después de conocer la posición real de todos los enemigos. Es la acción con mayor valor esperado entre las alternativas respaldadas, dadas:

- la información observable o razonablemente inferible en `T0`;
- la geometría y el tiempo disponible;
- el inventario y la economía;
- la posición y capacidad de apoyo de los compañeros;
- el nivel de incertidumbre;
- la capacidad de ejecución estimada del jugador;
- la cobertura existente en los datos.

En estos documentos, «causal» significa que la información era legal en `T0` y que no existe fuga de futuro. No significa que una demo observacional demuestre por sí sola qué habría ocurrido al intervenir y elegir otra acción. El valor será inicialmente una estimación condicional respaldada por soporte, overlap, reglas y revisión humana; nunca se presentará como un futuro alternativo observado.

En el MVP, esa comparación puede expresarse como una preferencia ordinal explicada —preferible, equivalente o evidencia insuficiente— con sus condiciones, fundamento y soporte. No exige inventar una probabilidad de victoria ni un delta numérico para que una alternativa esté mejor respaldada. Si se ofrecen probabilidades o diferencias numéricas, necesitan objetivo, método y evaluación propios, incluida calibración cuando corresponda. Una preferencia humana o del modelo no se convierte por sí sola en una magnitud calibrada.

La selección se formaliza como:

$$
a^* = \arg\max_{a \in A_{soportadas}(s)}
\left[V(s,a,p)-\lambda_u U(s,a)-\lambda_o OOD(s,a)\right]
$$

Donde:

- `s` es el estado observable o belief state en `T0`;
- `a` es una acción candidata viable;
- `p` es el perfil de ejecución del jugador;
- `V` es el valor esperado;
- `U` es la incertidumbre;
- `OOD` penaliza acciones fuera del soporte del dataset.

### 3.1 Tres resultados posibles

El recomendador podrá concluir:

1. **Una acción claramente superior:** se ofrece como recomendación principal.
2. **Dos o más acciones equivalentes.** El sistema conserva la equivalencia. Si el jugador eligió una de ellas y perdió sin un error demostrable, omite la jugada del resumen. En una consulta directa puede explicar qué condiciones favorecían cada opción.
3. **Cobertura insuficiente.** El sistema omite la corrección del resumen. Si el jugador pregunta expresamente, identifica qué evidencia falta.

### 3.2 Recomendaciones condicionales

La táctica no siempre es una orden cerrada. El coach podrá producir políticas sencillas:

> Explica qué hipótesis respaldan mantener o rotar, qué información podría cambiar su peso y qué alternativas siguen siendo viables. La recomendación concreta depende del contexto; un número de contactos o una utilidad no imponen una acción universal.

### 3.3 Personalización de la acción óptima

Una jugada de alto valor para un profesional puede no ser la de mayor valor para otro jugador. El coach ajustará el ranking por:

- probabilidad personal de ganar ese tipo de duelo;
- arma y situación;
- consistencia mecánica;
- rutas y posiciones dominadas;
- uso de utilidad;
- errores de ejecución recurrentes.

La recomendación debe ser ambiciosa pero ejecutable para la persona que la recibe.

La alternativa apropiada para jugar hoy y la habilidad que conviene desarrollar son decisiones distintas. El plan puede enseñar una acción todavía difícil para el jugador sin recomendar que la fuerce durante una ronda. El perfil describe capacidades y patrones por contexto; no encasilla a la persona en un rol, estilo o nivel permanente.

### 3.4 Dónde interviene el criterio humano

La máquina acredita hechos recomputables: geometría y colisiones, visibilidad física, FOV/humo, estado de arma, NAV, conectividad, recorridos, inventario y outcomes observados. Una persona no certifica rayos, polígonos o distancias que el sistema puede validar automáticamente.

El ground truth humano compara decisiones tácticas completas. El revisor recibe sólo la información legal en `T0`, la acción realizada y alternativas ya filtradas como físicamente viables; puede preferir una, declararlas equivalentes, rechazar todas o abstenerse por contexto insuficiente, y registra razones y confianza. Se crea una muestra inicial antes del primer recomendador y, más adelante, se añaden lotes seleccionados por incertidumbre, desacuerdo, rareza y OOD junto con una cuota aleatoria.

Las respuestas se versionan y controlan antes de un reentrenamiento offline. No existe aprendizaje online directo desde un clic, y el test humano bloqueado nunca se reutiliza para entrenar, seleccionar casos o ajustar thresholds.

---

## 4. Resultado esperado para el usuario

Después de procesar una partida, el producto mostrará como máximo tres correcciones prioritarias, hasta dos acciones positivas cuando estén respaldadas y un patrón longitudinal cuando haya suficiente historial.

El resumen da acceso a los demás hallazgos claros de las capacidades cubiertas. Si el mismo error aparece tres veces, un solo consejo enlaza las tres jugadas. Para mecánica se eligen tres o cuatro ejemplos de mayor impacto cuando los hay. Varios clips pueden ilustrar una misma corrección. Reconocer el timing correcto dentro de un duelo permite al jugador cambiar la ejecución y conservar la buena decisión.

De esa revisión saldrán como máximo una o dos prioridades activas, acordes con el tiempo disponible y los objetivos del jugador. Cada una tendrá práctica o misión, criterio de oportunidad y una próxima revisión. Puede mantenerse una prioridad entre partidas; el sistema no inventará un problema nuevo para renovar el informe.

Cada misión define qué ocasión cuenta y qué constituye cumplirla. En una misión de acompañar la entrada, llegar a tiempo y en disposición de apoyar cuenta incluso si el compañero no encuentra rival o el jugador falla después. Una misión de conseguir una baja de entrada exige la baja. El seguimiento distingue cumplimiento, fallo, falta de oportunidad y datos insuficientes.

Cada corrección incluirá:

- ronda y momento exacto como localizador del clip, no como afirmación de que el jugador conocía ese reloj exacto;
- acción observada;
- mejor acción estimada;
- lugar, margen temporal cualitativo y condición de ejecución;
- diferencia de valor o categoría comparativa;
- separación entre decisión y ejecución;
- clip, replay o eventos de evidencia;
- recurrencia personal;
- confianza y limitaciones;
- regla práctica o ejercicio.

Ejemplo de salida objetivo:

> **Entrada sin conexión en connector, ronda 18.** La flash del compañero ya estaba en vuelo y era observable en `T0`; la mejor alternativa estimada era esperar brevemente para entrar con ella. El peek inmediato te exponía a dos ángulos y dejaba al compañero demasiado lejos para un trade limpio. Aunque ganaste el primer duelo, la decisión tenía menor valor esperado. Este patrón aparece seis veces en tus últimas ocho partidas de Mirage. Confianza media-alta.

Los relojes exactos de la demo y los cálculos de ETA —*estimated time of arrival*, tiempo estimado de llegada— pueden existir como señales internas. No representan lo que el jugador sabía con precisión ni predicen cuánto tardará realmente entre paradas, combates, limpieza de ángulos, aceleración o cambios de arma. El coach no dirá «tardabas exactamente 15 segundos» ni deducirá automáticamente «debías guardar» a partir de esa cifra. Comunicará margen amplio, suficiente, ajustado, crítico, inviable o desconocido, de forma condicional. Una referencia optimista que ya excede el margen puede ayudar a descartar una acción; que una referencia optimista quepa en el margen no demuestra por sí sola que la acción fuese viable. Si la conclusión cambia con supuestos razonables, se expresa con incertidumbre o se abstiene.

---

## 5. Cobertura integral y orden de incorporación

StratAI debe llegar a valorar todas las áreas relevantes que una demo permita observar con seguridad. El alcance se diseña completo desde el principio, aunque sus especialistas se construyan y validen por etapas.

«Valorar todo» no significa inventar lo que la demo no contiene. Significa cubrir todo lo observable, indicar la confianza y abstenerse en lo que dependa de intención, voz, atención mental, entrada exacta de teclado o ratón, sonido subjetivo o futuros que no ocurrieron.

| Entrega | Propósito | Cuándo termina |
|---|---|---|
| Contrato integral | Definir todas las capacidades, decisiones, acciones, datos, límites y modelos | Cada familia tiene contrato y matriz de datos, aunque todavía no esté implementada |
| Piloto privado | Comprobar el ciclo autónomo de una capacidad elegible en Mirage, con perfil, práctica y seguimiento | Se miden por separado el consejo emitido y la aplicación posterior de la misión |
| Beta de alcance limitado | Ofrecer coaching autónomo en capacidades evaluadas con alcance explícito | Cada capacidad supera sus pruebas y se aprueba la publicación de ese alcance |
| Coach integral de Mirage | Cubrir el núcleo completo de coaching observable en Mirage | Todas las familias activas pasan su gate propio y se integran en un único informe |
| Expansión multimapa | Repetir geometría, zonas, corpus y evaluación por mapa | Cada mapa supera su gate antes de publicar recomendaciones |

Las pruebas técnicas y el piloto privado producen evidencia para construir el producto. No acreditan por sí solos cobertura integral ni publicación. El plan fija qué puede probarse en cada momento y sus dependencias reales.

### 5.1 Combate y mecánica observable

- Colocación de la mira y preparación del ángulo.
- Movimiento al disparar, parada y estabilidad medible.
- Primer disparo, ráfaga, spray, recarga y cambio de arma.
- Selección de objetivo y adaptación después del contacto.
- Separación entre una mala elección de duelo y una ejecución deficiente.

Las afirmaciones se adaptarán a la resolución real de la demo. No se publicarán milisegundos, teclas o movimientos de ratón que el contrato no pueda demostrar.

### 5.2 Peeks, duelos, cobertura y exposición

- Hacer peek, mantener, repetir, cambiar de ángulo o retirarse.
- Anchura del peek y exposición simultánea a varios ángulos.
- Uso de cobertura, posiciones previsibles y rutas de salida.
- Relación entre arma, distancia, vida, utilidad y riesgo del duelo.
- Reposicionamiento después de revelar información.

### 5.3 Juego en equipo, spacing, trade e impacto

- Entrar sin conexión real de trade.
- Romper el espaciado o llegar tarde al apoyo.
- Crossfires, dobles peeks y sincronización observable.
- Distinguir una entrada útil de una muerte sin consecuencias.
- Valorar kill, trade, espacio, objetivo y supervivencia después del contacto.
- Recomendar esperar, apoyar, reagruparse, avanzar o retroceder.

La existencia de un compañero vivo no equivale por sí sola a capacidad de trade. Deben considerarse distancia, tiempo, geometría, orientación y obstáculos.

### 5.4 Utilidad

- Elegir entre usar, retrasar, conservar o coordinar una utilidad.
- Flashes que ayudan, llegan tarde, ciegan al equipo o no tienen continuación.
- Smokes, molotovs y granadas según trayectoria, zona, timing y efecto observable.
- Morir con utilidad relevante sin usar.
- Facilitar una entrada, cruce, plantado, postplant o retake.

Se juzgarán hechos y consecuencias observables, no la intención real del lanzamiento.

### 5.5 Economía y conservación de recursos

- Comprar, hacer compra parcial, eco, force o save.
- Coherencia entre la compra individual y la del equipo.
- Drops, protección de armas y valor perdido.
- Consecuencias sobre rondas posteriores.
- Elección de arma y utilidad según rol, dinero y situación.

El objetivo será estimar valor esperado de ronda y partido, no aplicar una etiqueta rígida de «compra correcta».

### 5.6 Información disponible y respuesta

- Qué amenazas eran visibles o razonablemente inferibles en `T0`.
- Contactos anteriores, última posición conocida y antigüedad de la información.
- Reacción a información observable del objetivo y de los compañeros.
- Ignorar una amenaza disponible según el proxy o reaccionar a información todavía no disponible.

Voz, intención y experiencia auditiva subjetiva quedan fuera mientras no exista un contrato fiable. La redacción hablará de «información disponible según la demo», no de lo que el jugador pensaba o sabía.

### 5.7 Rotaciones y control del mapa

- Rotar demasiado pronto, demasiado tarde o por una ruta insegura.
- Abandonar, recuperar o duplicar innecesariamente una zona.
- Sobre-rotaciones y margen de llegada cualitativo; los escenarios numéricos de ETA son sólo apoyo interno.
- Relación entre información disponible, control aliado, bomba y distribución del equipo.
- Mantener, ceder, recuperar o intercambiar espacio.

Las zonas, conexiones y rutas son clasificaciones propias de StratAI construidas sobre geometría y navegación; no se asumirán como hechos directos de demoinfocs.

### 5.8 Bomba, objetivos y gestión del tiempo

- Transporte, caída y recuperación de la bomba.
- Momento y lugar de plantado.
- Protección del plantado y estructura de postplant.
- Retake, intento de defuse o save.
- Uso del margen temporal, kit, utilidad, distancias y rutas alcanzables sin atribuir conciencia exacta del reloj al jugador.
- Abandono correcto de un objetivo que ya no es recuperable.

### 5.9 Ventaja, riesgo y situaciones especiales

- Conservación o pérdida de una ventaja numérica.
- Riesgo innecesario o pasividad perjudicial.
- Decisiones de clutch y situaciones de inferioridad.
- Priorización entre supervivencia, daño, espacio, objetivo y economía.
- Acción positiva aunque la ronda se pierda y acción débil aunque la ronda se gane.

La victoria de ronda es una señal importante, pero nunca la única definición de una buena decisión.

### 5.10 Evolución del jugador

- Errores y fortalezas repetidos por mapa, lado, zona, arma y fase.
- Diferencias entre decisión y ejecución.
- Tendencias recientes y comparación con jugadores de contexto similar.
- Prioridades de entrenamiento y ejercicios concretos.
- Mejora o empeoramiento posterior a una recomendación.

Esta capacidad es transversal: usa únicamente partidas anteriores a la recomendación evaluada y se contrae hacia el baseline global cuando hay poco historial.

---

## 6. Separación entre decisión y ejecución

Por decisión IC101 del usuario21/10/2026, el desarrollo y la evaluación asistida actuales continúan con sus revisiones como referencia humana suficiente. No se exige custodio,dos revisores o revisor externo para esa vía. Se conservan los originales y la comprobación factual; no se atribuyen consenso,adjudicación o independencia a una revisión individual. Dos evaluaciones independientes y custodia corresponden al diseño de una evaluación independiente si se decide realizarla, no al avance inmediato.

### Valor de decisión

Se calcula antes de observar el resultado mecánico e incluye:

- información disponible;
- posición y timing;
- apoyo y tradeability;
- economía e inventario;
- alternativas viables;
- probabilidad de consecuencias favorables.

### Calidad de ejecución

Evalúa cómo se llevó a cabo la acción:

- movimiento;
- crosshair;
- reacción;
- precisión y spray;
- uso de utilidad;
- adaptación después del contacto.

Esto permite cuatro conclusiones:

| Decisión | Ejecución | Interpretación |
|---|---|---|
| Buena | Buena | Acción repetible que debe reforzarse |
| Buena | Mala | Idea correcta; hay que entrenar la ejecución |
| Mala | Buena | Resultado positivo no repetible; no reforzar el hábito |
| Mala | Mala | Prioridad alta de corrección |

---

## 7. Contrato mínimo de una recomendación

Cada recomendación existirá primero como un objeto verificable, antes de redactarse en lenguaje natural.

```text
recommendation_id
player_id_pseudonymous
match_id / round_id / t0
decision_type
task_eligibility
observable_state_ref
belief_state_ref
observed_action
candidate_actions[]
recommended_action
where
when
execution_conditions[]
value_taken
value_recommended
estimated_value_delta
comparison_basis
counterfactual_status
uncertainty
abstention_reason
support_count
support_band
effective_sample_size
similar_case_ids[]
evidence_ids[]
decision_score
execution_score
personal_pattern_ref
limitations[]
model_and_contract_versions
```

`comparison_basis` distinguirá como mínimo `verified_dominance_rule`, `observational_value_model`, `human_review_supported` y `ope_supported`. `counterfactual_status` dejará claro que una alternativa es estimada y no observada.

Cuando la comparación sea ordinal, los valores y deltas no estimados permanecerán explícitamente no disponibles, con su motivo; no se rellenarán con cero o números ficticios. La representación runtime correspondiente debe estar definida y validada antes de su uso: esta decisión de producto no modifica por sí sola los schemas o las elegibilidades existentes.

Una corrección solo es publicable si:

- la acción recomendada era viable en `T0`;
- no depende de información futura u oracle;
- tiene evidencia trazable;
- supera el criterio de superioridad respaldada frente a la acción observada, ordinal o numérico según el método evaluado de esa capacidad;
- está dentro del soporte aceptado;
- su confianza supera el umbral del tipo de decisión.

---

## 8. Personalización

### 8.1 Perfil desde la primera experiencia

El piloto privado ya incluirá un perfil sencillo y trazable. El jugador podrá indicar objetivos, tiempo disponible y preferencias; las demos aportarán fortalezas, dificultades y oportunidades observadas por mapa, lado, zona, arma, economía, fase y compañía. Los datos declarados y los observados conservarán fuentes distintas.

Con poco historial se muestran hipótesis provisionales y referencias generales prudentes. Un patrón exige repetición en partidas y oportunidades comparables, con incertidumbre visible; un número de partidas por sí solo no acredita una capacidad ni obliga a usar un modelo más complejo. El sistema compartirá modelos o reglas generales y ajustará el perfil con regularización, sin entrenar un modelo por usuario.

El prior usado para evaluar una partida sólo contiene su pasado. Una vez cerrada la revisión, esa partida puede actualizar el perfil que orienta el siguiente plan. El usuario podrá inspeccionar los casos que sostienen un patrón y borrar su historial conforme a la política de privacidad.

### 8.2 Una o dos prioridades y un plan realizable

El coach revisará todas las familias soportadas y elegirá una o dos prioridades activas según importancia, recurrencia por oportunidad, confianza, capacidad de mejora, requisitos previos y esfuerzo. Incluirá fortalezas que convenga mantener. Adaptará dificultad y carga a la persona, sin asumir que imitar una acción profesional sea su mejor opción actual.

La biblioteca de prácticas comenzará con ejercicios y variantes revisados por coaches. Cada práctica o misión tendrá objetivo, evidencia de origen, condiciones de aplicación y excepción, dificultad, dedicación orientativa y criterio de revisión. Podrá consistir en comprender una situación, practicar su ejecución o aplicar una conducta cuando aparezca una oportunidad en partida. El LLM explicará y adaptará la presentación de este contenido; no inventará su eficacia ni sus criterios de éxito.

La misión nunca prevalece sobre el objetivo de la ronda o una decisión mejor respaldada. No se exige acercarse siempre al compañero, sobrevivir a toda costa o gastar utilidad para completar una tarea. Si no aparece una oportunidad válida, se registra «sin oportunidad» y no un fracaso. El jugador puede ajustar la carga o aportar contexto sin que eso se convierta en una etiqueta táctica automática.

### 8.3 Verificar aprendizaje y ajustar

Se distinguirán práctica asignada, práctica declarada o verificada, rendimiento en el ejercicio y transferencia a nuevas partidas. El progreso se medirá en oportunidades comparables, considerando dificultad y contexto; se comprobará también después de retirar ayudas y tras un intervalo. Una caída de oportunidades porque el jugador evita participar no cuenta como mejora.

Una práctica completada, una kill, el K/D, el rango o la victoria no demuestran por sí solos que el plan funcione. El seguimiento mostrará conducta, oportunidades, incertidumbre y posibles efectos adversos sobre otras áreas. Si no hay señal suficiente, el coach mantendrá el plan, lo simplificará o pedirá más evidencia; no afirmará mejora ni empeoramiento por obligación.

Aprender qué acción era preferible y aprender qué práctica mejora a una persona requieren evidencias distintas. El historial pedagógico conservará qué plan se ofreció, qué se hizo y qué ocurrió después. La adaptación del plan mediante reglas revisadas no equivale a reentrenar modelos globales: cualquier aprendizaje de modelos seguirá siendo offline, versionado y evaluado antes de su promoción.

---

## 9. Coach conversacional

El usuario podrá conversar de forma natural sobre una ronda, una recomendación o su evolución.

Preguntas objetivo:

- «¿Por qué dices que esta entrada fue mala?»
- «Pero conseguí matar al primero, ¿no compensó?»
- «¿Qué tenía que hacer exactamente?»
- «¿Por qué mantener era mejor que rotar?»
- «¿Me ocurre habitualmente?»
- «Enséñame tres casos similares.»
- «¿Qué debería entrenar esta semana?»
- «¿Está mejorando este problema?»

### 9.1 Arquitectura del diálogo

El parser convierte las demos en hechos y experiencias estructuradas. Los especialistas y el coordinador consultarán herramientas con fuentes, perspectiva e incertidumbre, en lugar de interpretar bytes .dem como texto. Las interfaces siguientes son objetivos de diseño:

```text
get_match_summary
get_round_state
get_recommendation
get_evidence_window
find_similar_situations
compare_player_baseline
get_player_trend
explain_metric
```

El coordinador recibirá hechos, análisis de especialistas, alternativas y limitaciones. Puede razonar sobre ellos, contrastar interpretaciones y priorizar la respuesta con evidencia. Su función será:

- integrar especialistas, contrastar hipótesis y explicar su fundamento;
- responder preguntas de seguimiento;
- adaptar profundidad y tono;
- explicar prácticas y misiones revisadas y seleccionadas para el jugador;
- reconocer contradicciones;
- abstenerse cuando falte evidencia.

### 9.2 Dos clases de conversación

1. **Sobre las partidas del usuario:** siempre respaldada por herramientas y evidencia.
2. **Sobre conocimiento general de CS2:** identificada como orientación general, no como conclusión extraída de la demo.

La memoria conversacional y el perfil táctico serán stores separados. El usuario podrá borrar ambos.

### 9.3 Contexto aportado y corrección del coach

El jugador podrá aclarar una decisión o cuestionar el análisis. «Mi compañero me pidió esperar» se conservará como contexto declarado, con autoría y momento, no como un hecho extraído de la demo ni una entrada retrospectiva del snapshot T0. El coach podrá revisar su interpretación de forma condicional, explicar qué cambia y qué sigue sin poder comprobar.

Una respuesta del usuario no modifica la evidencia original, no convierte una preferencia en verdad táctica ni actualiza un modelo global. Los desacuerdos pueden enviarse al flujo de revisión autorizado y las correcciones conservan trazabilidad. Las preferencias de práctica sí pueden ajustar el siguiente plan sin fingir una nueva validación científica.

---

## 10. Arquitectura del ciclo de coaching

```mermaid
flowchart LR
    A[Demo validada] --> B[Hechos legales y oportunidades]
    B --> C[Alternativas viables y evaluación por capacidad]
    C --> D[Hallazgos y acciones positivas con evidencia]
    P[Perfil previo] --> C
    D --> E[Una o dos prioridades]
    P --> E
    E --> F[Práctica y misiones revisadas]
    F --> G[Aplicación en oportunidades posteriores]
    G --> H[Verificar transferencia y ajustar]
    H --> P
    D --> L[Conversación fundamentada]
    F --> L
```

Los hechos y filtros físicos, el juicio táctico, el perfil y la elección de prácticas son responsabilidades distintas. Cada una conserva evidencia, incertidumbre y límites. En una investigación asistida se registra qué diagnósticos o planes preparó una persona. En el piloto de eficacia se conserva la salida autónoma que recibió cada jugador.

Los especialistas comparten hechos y pueden combinar cálculos, recuperación de experiencias y modelos entrenables. El aprendizaje a partir de demos debe demostrar mejora por tarea y en el sistema conjunto; los cálculos exactos no necesitan sustituirse por redes. El coordinador integra interpretaciones y prioridades, conserva desacuerdos y respalda el juicio con evidencia y alternativas viables. El Evidence Pack permite comprobar ese proceso; la prosa por sí sola no acredita que una acción fuera mejor.

Los contratos de datos y la biblioteca de prácticas se conservan al automatizar más trabajo. Se podrá sustituir un método de evaluación o selección sin perder historial, evidencia ni criterios de aprendizaje. La [arquitectura de modelos](ai-coach/AI_COACH_MODEL_ARCHITECTURE.md) compara las opciones técnicas y el [plan](AI_COACH_IMPLEMENTATION_PLAN.md) fija su orden y gates; este esquema define el comportamiento objetivo, no componentes ya disponibles.

---

## 11. Taxonomía de acciones objetivo

El espacio de acciones será pequeño y jerárquico. No se intentará representar cada movimiento de ratón.

El contrato integral definirá desde el principio todas las familias. El piloto privado comenzará con acciones de una capacidad que puedan reconstruirse y revisarse con seguridad, usando los casos de economía, apoyo y mecánica observable como diseño de referencia; peek conserva una prueba técnica espacial separada. La beta podrá limitarse a capacidades aprobadas. El coach integral de Mirage no estará terminado hasta activar el núcleo completo con un gate independiente por familia.

### Posicionamiento

- `hold_position`
- `delay_action`
- `advance_to_zone`
- `fall_back_to_zone`
- `reposition_within_zone`
- `regroup_with_teammate`
- `support_teammate`

### Combate

- `take_duel`
- `avoid_duel`
- `hold_angle`
- `first_peek`
- `repeat_peek`
- `wide_peek`
- `jiggle_for_information`
- `change_angle`
- `stop_before_shooting`
- `continue_burst`
- `reset_spray`
- `reload_now`
- `delay_reload`
- `wait_for_trade_connection`

### Utilidad

- `use_utility_now`
- `delay_utility`
- `save_utility`
- `use_utility_for_zone`
- `use_utility_for_teammate`
- `use_utility_for_objective`

### Economía

- `full_buy`
- `partial_buy`
- `eco`
- `save_equipment`
- `drop_equipment`

### Información, rotación y control

- `hold_map_control`
- `take_map_control`
- `cede_map_control`
- `rotate_to_site`
- `delay_rotation`
- `cancel_rotation`
- `choose_safe_route`

### Objetivo y tiempo

- `attempt_objective`
- `abandon_objective`
- `plant_now`
- `delay_plant`
- `protect_planter`
- `hold_postplant`
- `start_retake`
- `attempt_defuse`
- `save_from_retake`

Al proponer una acción, explicar su propósito, dónde o cuándo tendría sentido y qué condiciones la hacían viable. El recorrido y las distancias sirven para comprobar la acción en la replay. En un retake CT puede valer la pena comparar accesos cuando esa elección afecta a una entrada coordinada o al tiempo para desactivar. Una acción presente en la taxonomía no queda automáticamente autorizada para recomendarse: debe ser físicamente posible, estar soportada por datos comparables y superar el gate de su familia y mapa.

---

## 12. Alcance de las primeras entregas

### 12.1 Piloto privado de Mirage

El piloto debe comprobar el ciclo de coaching autónomo con participantes informados de su alcance. Incluye estos elementos.

- situaciones verificables de una capacidad elegible, con sus requisitos propios; economía, apoyo al compañero y mecánica observable conservan sus casos de referencia;
- una alternativa viable y respaldada por cada corrección;
- ejemplos positivos que merezca conservar, sin confundir un resultado favorable con una buena decisión;
- evidencia navegable en replay;
- decisión y ejecución separadas;
- perfil inicial, una o dos prioridades, práctica y misiones con condiciones y excepciones;
- seguimiento de oportunidades posteriores, incluida la ausencia de oportunidad;
- incertidumbre, abstención y evidencia que el lenguaje no pueda alterar.

Los expertos evalúan diagnósticos y prácticas fuera del flujo que recibe el jugador. Con los participantes se comprueban comprensión, carga y aplicación en oportunidades posteriores. La muestra y los umbrales se fijan en el plan antes de evaluar.

Peek/hold/reposición continúa como prueba técnica para hechos espaciales y alternativas. No bloqueará capacidades independientes cuando sus requisitos estén satisfechos; tampoco se presentará como resuelto mientras falte evidencia. El piloto no promociona el corpus, modelos ni soporte público de forma implícita.

### 12.2 Beta de alcance limitado

Una beta podrá ofrecer una o varias capacidades aprobadas antes de completar la cobertura integral de Mirage. El jugador recibe automáticamente un informe con evidencia navegable y el ciclo de perfil, prioridad, práctica y seguimiento. El producto declara qué puede evaluar y cuándo se abstiene. Cada capacidad y la entrega pública deben satisfacer sus pruebas y decisiones propias.

### 12.3 Coach integral de Mirage

La versión integral debe integrar, con profundidad proporcional a la evidencia disponible:

- combate y mecánica observable;
- peeks, duelos, posicionamiento, cobertura y exposición;
- spacing, trades, apoyo e impacto de entry;
- utilidad;
- economía;
- información disponible;
- rotaciones y control del mapa;
- bomba, postplant, retake, save y tiempo;
- gestión de ventaja, riesgo y clutch;
- patrones longitudinales del jugador;
- prioridades, prácticas y misiones adaptadas, con verificación y ajuste en partidas posteriores.

Cada familia tendrá elegibilidad, dataset, modelo o regla, umbral de confianza, test humano y posibilidad de abstención propios. «Integral» significa que todas las áreas están representadas y que el sistema puede juzgarlas cuando hay evidencia; no significa que deba inventar un hallazgo en cada ronda.

La experiencia seguirá mostrando como máximo tres correcciones prioritarias y hasta dos acciones positivas por partida, convertidas en una o dos prioridades activas. El sistema reunirá las capacidades en un informe y un plan de mejora coherentes.

### 12.4 Expansión a otros mapas

Mirage será el primer mapa completo. El pipeline puede procesar otros mapas para validar robustez, pero no publicará recomendaciones específicas hasta que cada combinación mapa-familia supere sus gates de geometría, zonas, datos, modelo y revisión humana.

---

## 13. Fuera de la primera versión integral

- Offline reinforcement learning.
- World model general de CS2.
- Transformer o GNN sobre partidas completas.
- Entrenamiento de un modelo por usuario.
- Coaching en tiempo real.
- Razonamiento fiable sobre voz e intención del equipo.
- Afirmaciones exactas sobre teclas, ratón, atención mental o sonido subjetivamente percibido.
- Afirmaciones al jugador de segundos exactos de llegada o de conciencia exacta del reloj; esos valores sólo pueden ser anclas o señales internas con incertidumbre.
- Simulación exacta de futuros.
- Recomendaciones fuera del soporte observado.
- Servicio GPU permanente contratado como requisito inicial.
- Entrenamiento desde cero de un modelo fundacional gigante. La especialización de un modelo preentrenado o un componente temporal puede formar parte del aprendizaje, con su experimento, datos y evaluación propios.
- Arquitectura Kubernetes o MLOps gestionado.
- Afirmaciones de optimalidad absoluta.

Estas exclusiones describen el alcance inicial. La experimentación de un componente entrenable no exige usuarios previos como condición universal: debe justificar su tarea, datos, evaluación y coste antes de ampliar la arquitectura o promover una versión.

---

## 14. Reglas de comunicación

El coach deberá:

- hablar de acciones y evidencia, no de culpabilidad;
- distinguir hecho, derivación e inferencia;
- usar la información disponible en `T0` al valorar la decisión;
- poder usar el futuro únicamente para explicar consecuencias;
- indicar confianza;
- reconocer alternativas equivalentes;
- reconocer cuando no sabe;
- corregirse si una pregunta revela una evidencia omitida;
- evitar precisión falsa;
- convertir cada recomendación en una conducta entrenable.

No podrá afirmar:

- intención del jugador o del equipo sin evidencia;
- conocimiento de un enemigo cuya disponibilidad no esté justificada por visión, sonido u otra fuente admitida en ese instante;
- causalidad a partir de una correlación aislada;
- que una acción fue errónea solo porque la ronda se perdió;
- que una acción fue correcta solo porque produjo una kill.

---

## 15. Métricas de éxito del producto

Cada ampliación de la arquitectura debe justificar su utilidad y coste con evidencia del alcance evaluado. La viabilidad experimental, el piloto privado, la publicación de una beta y la cobertura integral son decisiones distintas. Los umbrales vigentes no se rebajan: se concretarán y versionarán los criterios de lanzamiento antes de abrir su test, sin presentar los mínimos de viabilidad como garantía suficiente de producto. Se medirán al menos:

- porcentaje de correcciones aceptadas como correctas por revisión humana;
- porcentaje considerado útil y accionable;
- fidelidad entre explicación y evidencia;
- porcentaje de errores que incluyen alternativa viable;
- cobertura de partidas con al menos un hallazgo de confianza alta;
- tasa de abstención correcta;
- tasa de alternativas fuera de distribución;
- recurrencias personales confirmadas;
- uso de preguntas de seguimiento;
- cambio del patrón por oportunidad comparable en partidas posteriores;
- comprensión del consejo y aplicación de las prácticas;
- transferencia a situaciones nuevas y mantenimiento sin ayudas;
- dificultad y carga adecuadas, ausencia de oportunidad y efectos sobre otras capacidades;
- coste y latencia por partida.

La prioridad será precisión sobre cobertura. Cero hallazgos es preferible a un consejo falso. La finalización de tareas y la satisfacción se medirán aparte de la mejora demostrada. K/D, rango y winrate son señales complementarias: no sustituyen la calidad de decisión ni acreditan por sí solos el efecto del entrenamiento.

---

## 16. Restricciones de equipo y presupuesto

Decisiones vigentes:

- Dos personas deben poder comprender y mantener todo el sistema.
- El presupuesto es ampliable por etapas según la evidencia de utilidad; el antiguo techo de 1.000 EUR deja de definir el alcance.
- El usuario declara un equipo con AMD Radeon RX 7900 XT de 20 GB, Ryzen 7 5800X3D y 32 GB de RAM. El MVP prioriza ejecución local sobre ese equipo, cuya compatibilidad, memoria y rendimiento efectivos deben medirse; no se consideran ya verificados por esta declaración.
- La revisión actual la aporta el usuario, según IC101. Sus cinco amigos profesionales no son una dependencia para continuar. Se contabilizan las horas efectivamente aportadas; una revisión individual conserva autoría/exposición y no se presenta como consenso o evaluación independiente.
- El presupuesto está pendiente de concretar en el plan, separando gasto externo, trabajo fundador y revisión aportada. Las estimaciones anteriores no son un presupuesto aprobado ni autorizan contratación, compras, descargas, entrenamiento o consumo de servicios.
- La inversión se prioriza en coaches, jugadores, datos válidos y evaluación longitudinal antes de automatizar más trabajo.
- CPU y GPU locales se utilizarán según la tarea y los resultados medidos, sin imponer ejecución sólo en CPU. La configuración inicial a validar usa especialistas lógicos, ejecución secuencial y un modelo residente cada vez. No presupone entrenamiento local viable ni varios modelos simultáneos.
- Cada servicio adicional necesita una razón medible y un límite de coste.
- Se parte de modelos y componentes existentes. El aprendizaje especializado puede ajustar componentes entrenables; no se fija por principio un proveedor, tamaño o alojamiento antes del experimento.

Los candidatos de 9B o 27B no constituyen una selección de modelo nuevo. Un 27B puede no caber con el contexto actual y la memoria necesaria para ejecutarlo; cuantización, contexto, memoria, latencia y calidad deben comprobarse conforme al plan. Disponer de la GPU no demuestra que el entrenamiento vaya a ser viable ni útil.

El plan registrará mediciones, escenarios y decisiones de inversión antes de comprometer gasto. Toda complejidad debe justificar una mejora medible; las horas de coaches, jugadores y fundadores se contabilizan aunque no todas impliquen un pago externo.

---

## 17. Decisiones no negociables de la primera versión integral

1. No hay error sin una alternativa mejor respaldada.
2. La recomendación usa información legal en `T0`.
3. Oracle y estado observable permanecen separados.
4. El coordinador puede integrar y razonar sobre el análisis; una corrección exige evidencia y alternativas viables mejor respaldadas, no sólo su juicio textual.
5. El ranking penaliza incertidumbre y acciones OOD.
6. Decisión y ejecución se evalúan por separado.
7. La personalización empieza con regularización, no con fine-tuning por jugador.
8. El catálogo conserva el alcance integral; cada experimento define su tarea, datos, límites y evaluación antes de entrenar o ampliar su dataset. No exige implementar todas las familias primero.
9. Cada familia tiene contrato, elegibilidad, método de análisis evaluado —regla o modelo—, métricas y gate propios.
10. Cada tarea compara una referencia y candidatos adecuados; no se impone que toda tarea temporal pase primero por un modelo tabular.
11. FACEIT se usa como factoría offline de datos, no como dependencia del runtime web.
12. Las demos del usuario y las de entrenamiento comparten extractor, pero no finalidad ni consentimiento.
13. Demos, datasets y modelos no se versionan en Git.
14. El producto puede abstenerse.
15. Cada claim debe ser trazable a evidencia y versión.
16. Los hechos geométricos y NAV se validan automáticamente; el humano juzga decisiones tácticas contextualizadas, no números aislados.
17. Toda etiqueta humana entra por un dataset versionado y evaluación offline; si se usa para entrenar, el entrenamiento también es offline. Nunca actualiza producción de forma inmediata.
18. Perfil, prioridades y prácticas forman parte del piloto desde el inicio, con alcance e incertidumbre explícitos.
19. Cada misión define oportunidades y excepciones; no incentiva perjudicar al equipo para mejorar una métrica.
20. Contexto declarado por el usuario, hechos de demo y evaluación humana mantienen su procedencia separada.
21. La eficacia de una práctica se verifica aparte de la corrección del consejo y de la finalización de la tarea.

---

## 18. Cuándo revisar esta definición

Solo se revisará el alcance si ocurre alguno de estos eventos:

- el coach integral no puede producir alternativas útiles con el espacio de acciones actual;
- el baseline tabular alcanza un techo demostrado;
- el corpus supera el volumen y diversidad definidos en el plan;
- el piloto valida demanda de una capacidad fuera de alcance;
- cambia de forma material el acceso a demos o el contrato de datos;
- se amplía el equipo o el presupuesto.

Una nueva técnica no constituye por sí sola una razón para ampliar la arquitectura.

---

## 19. Definiciones de terminado

### 19.1 Piloto privado

El piloto privado estará evaluado cuando sus capacidades priorizadas puedan:

1. reconstruir una decisión causal de Mirage;
2. comparar la acción observada con alternativas físicamente válidas;
3. separar decisión y ejecución;
4. abrir la evidencia correcta en el replay;
5. omitir automáticamente diagnósticos sin evidencia suficiente;
6. construir un perfil provisional y asignar una o dos prioridades con prácticas evaluadas para esa capacidad;
7. comprobar comprensión, aplicación, oportunidades y transferencia posterior con los criterios fijados en el plan;
8. distinguir resultados exploratorios de los benchmarks necesarios para automatizar o publicar.

El cierre del piloto documenta cómo funcionó el ciclo autónomo en la capacidad probada y si hubo mejora atribuible, evidencia de falta de efecto o un resultado inconcluso. Una investigación asistida previa conserva su propia autoría, registros y alcance.

### 19.2 Beta de alcance limitado

La beta estará lista para una decisión de publicación cuando su alcance esté declarado, cada capacidad ofrecida haya superado sus pruebas y se haya evaluado el ciclo de coaching autónomo correspondiente. La evidencia, las alternativas, la incertidumbre, el seguimiento y el trabajo de revisión externa al uso deben ser verificables. Publicar requiere una decisión explícita.

### 19.3 Coach integral de Mirage

La versión integral estará terminada cuando un usuario pueda:

1. procesar una partida compatible de Mirage;
2. recibir una valoración conjunta de todas las familias enumeradas en la sección 5;
3. recibir hasta tres correcciones priorizadas y hasta dos acciones positivas respaldadas;
4. ver la acción observada y la mejor alternativa estimada cuando exista;
5. comprobar el momento y los hechos en el replay;
6. distinguir decisión de ejecución;
7. entender confianza, soporte y limitaciones;
8. preguntar y repreguntar al coach sin que el LLM invente el juicio;
9. consultar patrones construidos solo con su pasado;
10. obtener una o dos prioridades y un plan de práctica/misiones adaptado a sus capacidades, objetivos y disponibilidad;
11. recibir un resumen que omita las jugadas sin diagnóstico suficiente y, si pregunta por una de ellas, entender el límite de la evidencia;
12. recibir recomendaciones solo de familias que hayan superado su gate propio;
13. comprobar la aplicación por oportunidad, incluida la ausencia de oportunidad, y consultar cómo se ajusta el plan;
14. distinguir práctica completada de aprendizaje observado en partidas posteriores.

Todas las familias deben estar representadas. Una familia puede abstenerse en un caso concreto, pero no puede omitirse del producto porque nunca se diseñó, midió o evaluó.

Ese resultado, y no la complejidad de los modelos, define el éxito de la primera versión integral.
