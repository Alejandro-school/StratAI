# Primera revisión de una entrada

Ficha de preparación del 3 de diciembre de 2026. **Pregunta para la revisión:** cuando el primer compañero entra, ¿qué podía ver, saber y hacer el segundo para apoyarlo? La [primera entrega del plan](../AI_COACH_IMPLEMENTATION_PLAN.md#primera-entrega-para-revisión-experta) fija la muestra propuesta y el orden de las pruebas.

## Con qué material contamos

| Fuente comprobada | Material | Uso en esta revisión |
|---|---|---|
| Archivo FACEIT | 50 archivos de demo. El lote de Mirage produjo 44 análisis aprobados y seis exclusiones. La aprobación fue técnica. | Referencia histórica. Sus metadatos carecen de nivel individual y el acta del lote conserva el entrenamiento deshabilitado. |
| Carpeta de demos de la aplicación | 20 archivos de demo. El responsable del proyecto confirma que las partidas son de profesionales. | Referencia de juego profesional. El banco inicial requiere partidas del público al que irá dirigido el consejo. |
| Historial personal de Valve ofrecido el 3 de diciembre | En la comprobación había 24 partidas registradas para ese titular. Seis añadieron demos a las 20 ya almacenadas. Sus seis replays están publicadas. | Una partida completa de Anubis queda asignada a desarrollo. El nivel individual estaba pendiente en ese inventario. Ver [actualización del 12/12](#piloto-mirage-a1). |
| Partidas de principiantes identificados | En la comprobación inicial de esos dos directorios faltaban partidas identificadas para este grupo. | Registrar la experiencia del jugador al asignar una partida al banco. Buscar otros participantes para evaluar el coach en principiantes distintos. |

El recuento de 70 archivos cubre los dos directorios inspeccionados antes de conectar el historial personal. Los tamaños y hashes registrados son distintos. Los análisis corresponden a partidas ya contadas. [Auditoría del lote de Mirage](../archive/ai-coach/AI_COACH_MIRAGE_44_DATA_AUDIT_2026-08-27.md)

Para desarrollar modelos de IA con datos de sus servicios, FACEIT exige su consentimiento previo por escrito. La fuente propuesta para la primera revisión es el historial de partidas jugadas en Valve. [Condiciones de FACEIT, apartado 36.1(e)](https://www.faceit.com/en/terms)

<a id="piloto-mirage-a1"></a>
## Primera revisión de un principiante en Mirage

**Actualización del inventario del 12/12/2026.** El inventario inicial describe la situación del día 3. La procedencia del 7 de diciembre ya situaba en desarrollo una segunda partida, P2 de Mirage. El titular de las demos se identifica ahora como exprofesional y confirma que A1, A2 y A3 de Anubis R3 son amigos principiantes con permiso para revisión local. No se asigna nivel a los demás por inferencia. [Respuesta original, alcance y método](../../outputs/acompanamiento-frecuencia-20261212/ALCANCE.md).

**Quién juega y quién revisa.** El experto revisa a su compañero A1, local M1 en V01 y V02 de Mirage del 14/11. Es el mismo jugador en ambas. Los números de los cuatro aliados del visor son locales a cada partida. Se ofrece el radar del equipo en ataque, sin cambiar a observador. Puede mostrar indicios de compañeros cuya comunicación individual se desconoce. No incluye voz, audición reconstruida ni primera persona.

**Primer pase.** Recorrer cada ronda T completa. Registrar la decisión de A1 cuando podía ayudar al primero, incluso si ya ayudó, si no hubo contacto o si el primero cayó antes de pisar el punto. Marcar si la entrada se interrumpió y el motivo. Una ruta bloqueada se descarta. Ante información insuficiente se registra una duda. La pausa y el reinicio mantienen el [criterio de Anubis](#pausa-y-reinicio-t4). Dejar constancia explícita de las rondas sin ocasiones y de cualquier tramo incompleto.

[Abrir el visor local de A1](../../outputs/acompanamiento-frecuencia-20261212/Mirage-A1.html) · [Guía de uso y límites](../../outputs/acompanamiento-frecuencia-20261212/RESULTADO.md). La frecuencia, las omisiones y las posibles correcciones necesitan el juicio del experto. La revisión de un participante es una referencia de desarrollo asistida.

<a id="contraste-mirage-a1"></a>

## Contraste de las marcas de A1 en Mirage

**12/12/2026 · Desarrollo local.** El [primer pase literal](../../outputs/acompanamiento-mirage-a1-contraste-20261212/primer-pase.json) contiene 23 cierres de ronda T con cinco ocasiones y una duda. V01 tiene dos ocasiones en 15 rondas. V02 tiene tres en ocho y una duda dentro de las rondas sin ocasión. Las seis marcas sitúan a A1 ★ como portador de la C4. El revisor preguntó durante el pase por los errores de otras habilidades, la interrupción, la decisión de no incorporarse y un duelo previo al avance por corta. Se distinguió la disputa de medio de una entrada en curso. El [criterio de contraste](../../outputs/acompanamiento-mirage-a1-contraste-20261212/criterio.md) se escribió antes de abrir las propuestas selladas. La inclusión de apoyos correctos y la interpretación de los alias quedaron pendientes hasta la aclaración posterior del experto.

**Lectura provisional.** Se conservan por separado la ayuda al tomar medio en V01 R15, la posición del portador en el orden de entrada en V01 R27, la duda sobre abrir líneas en V02 R15 y la separación en medio en V02 R19. Las otras dos marcas tratan de acompañar hacia A. En el visor el observado es A1 ★. Aliado 1 es otra persona. El relato y la reconstrucción quedan separados en la [replay de contraste](../../outputs/acompanamiento-mirage-a1-contraste-20261212/Mirage-A1-Contraste.html).

- **V02 R16 · 95586.** El experto atribuye a Aliado 4 la cobertura de ventana y observa que A1 ★ tarda en sumarse a Aliado 3. La ficha de ese compañero admite juicio desde 95967, 5,95 s más tarde. Una transición anterior de conector a escaleras abarca la marca y se encontró buscando con ella. El desfase de la ficha no mide la reacción del jugador.
- **V02 R17 · 100970.** Se interpreta que Aliado 1 va delante de A1 ★ en rampa de A. La replay muestra que A1 ★ reduce el avance y vuelve a moverse antes de la baja de Aliado 1 en 101041. La posibilidad de prestar apoyo a tiempo sigue siendo un juicio táctico. La última zona de navegación de Aliado 1 sigue en rampa. La [comprobación posterior por volumen](#continuidad-mirage-a1) lo sitúa dentro de A desde 101005. Se conserva «No» sobre la interrupción y se distingue la entrada que vio el experto del cambio de zona. La única propuesta se refiere a Aliado 2 hacia B.

El [informe por partida](../../outputs/acompanamiento-mirage-a1-contraste-20261212/RESULTADO.md) separa 19 propuestas pendientes en 14 rondas de los juicios de juego. Ninguna ventana inicial cubre el tick de las cinco marcas de ocasión. Las dos posibles decisiones de segundo quedan fuera de esas ventanas. El registro no demuestra cuántas oportunidades reales hubo ni permite medir cumplimiento. Una alternativa válida cuenta aparte, sin sumar acierto ni fallo. Las aclaraciones y revisiones con propuestas visibles deben conservarse separadas de este pase.

<a id="segundo-pase-mirage-a1"></a>

## Aclaración y segundo pase de Mirage

**12/12/2026 · Después del contraste.** El revisor aclaró «Me centré en los errores y las dudas». Al preguntarle por R16 con Aliado 3 y R17 detrás de Aliado 1 hacia A, ambas de V02, confirmó «Sí, esas son las dos decisiones y los compañeros». La ayuda en medio, el orden del portador y el reparto de líneas se conservan aparte. [Declaración, alcance y excepciones](../../outputs/acompanamiento-mirage-a1-segundo-pase-20261212/ALCANCE.md).

Las 18 rondas sin ocasión marcada quedan sin valorar en cuanto a oportunidades. La duda de V02 R15 se mantiene. En las dos jugadas confirmadas la búsqueda inicial cubrió a tiempo 0 de 2 decisiones señaladas. El resultado solo describe esas dos marcas. Una valoración posterior asistida no elimina la omisión original.

**Unidad de observación.** Las 19 fichas en 14 rondas contienen 23 cruces. En V01 R13 hay dos compañeros con dos cruces cada uno. En R16 y R27 hay un compañero con dos. Se muestran los tramos separados y en orden temporal. En cinco, el momento límite es anterior al cruce por baja del observado o plantado. El [visor local](../../outputs/acompanamiento-mirage-a1-segundo-pase-20261212/Mirage-A1-Segundo-Pase.html) permite marcar una señal anterior a la propuesta y enlazar repeticiones de la misma ronda. La valoración mira al jugador A1 ★ con la información de equipo disponible en ese instante. No se presupone que conociera todo lo que sabían sus compañeros.

**Interpretación.** Las respuestas del segundo pase son observaciones asistidas. No se cuenta una ocasión por cruce. Una segunda elección en la misma entrada exige justificar cancelación y reinicio independientes. Conservar también aciertos, alternativas igual de válidas, ausencia de ocasión y dudas. Una fecha anterior al inicio propuesto permite estudiar el desfase sin desplazar la propuesta histórica. El [procedimiento y sus comprobaciones](../../outputs/acompanamiento-mirage-a1-segundo-pase-20261212/RESULTADO.md) mantienen el primer archivo intacto y el nuevo separado. No hubo juicio de un modelo ni consejo al principiante.

<a id="resultado-asistido-mirage-a1"></a>

## Resultado asistido de Mirage A1

**13/12/2026 · Después del segundo pase.** El experto entregó [23 respuestas completas y sus motivos](../../outputs/acompanamiento-mirage-a1-resultado-20261213/segundo-pase.json). Al comprobar que los 14 instantes fijados coincidían con siete inicios y siete finales de tramo, aclaró «Valoré la jugada en general. Los ticks son orientativos». Sobre V01 R13 respondió «Sí, separar la entrada de equipo del apoyo directo». Se conservan las [preguntas, respuestas y condiciones del contraste](../../outputs/acompanamiento-mirage-a1-resultado-20261213/ALCANCE.md). La valoración asistida carece de precisión temporal para medir reacción o adjudicar la primera señal útil.

**Resultado por tramo.** Son 13 valoraciones positivas en nueve rondas, seis sin ocasión, dos repeticiones explícitas, una alternativa válida, una duda y cero fallos marcados. Las 19 propuestas abarcan 14 de las 23 rondas iniciales. V01 R13 reúne cinco positivos y una repetición. Se registra una sola entrada de equipo bien resuelta. Que el portador siga al grupo no acredita que pudiera prestar apoyo directo al primero. En V01 R20 recuperar la C4 caída es una alternativa válida que queda fuera de aciertos y fallos. La duda de V01 R16 se conserva.

**Cruce de referencias.** La [replay de los dos pases](../../outputs/acompanamiento-mirage-a1-resultado-20261213/Mirage-A1-Resultado.html) separa los comentarios literales. En V02 R16 es compatible cuestionar el retraso inicial y valorar bien la llegada posterior. El plantado de A1 empieza en 96155, cuatro ticks antes de que el compañero registre la zona de A. En V02 R17 el tramo de B se valora sin ocasión, mientras la primera marca corresponde a otro aliado en A. En V01 R27 el buen avance conjunto y el riesgo de que el portador vaya delante son juicios distintos.

**Límites de la evidencia.** En V01 R23 y R27, el campo de última zona de A1 indica apartamentos durante el plantado en B. No adjudicar rol ni orden de entrada por esa etiqueta aislada. El [informe por ronda y verificaciones](../../outputs/acompanamiento-mirage-a1-resultado-20261213/RESULTADO.md) conserva la señal de equipo, la secuencia temporal y el juicio experto por separado. Los dos pases cubren selecciones diferentes y ninguno constituye un censo de oportunidades. No se asignó progreso, no se emitió un consejo y no se cambió el detector.

<a id="avance-mirage-a1"></a>

## Búsqueda desde el avance en Mirage

**13/12/2026 · Ensayo local de desarrollo.** El experto quiere identificar la opción de apoyo cuando el compañero avanza y el observado puede contribuir. En un amago que regresa a cubierto pidió «Buscarlo como posible entrada, pero descartarlo si nunca hubo opción de ayudar». La búsqueda se abre sin exigir disparos o cruce. Una retirada aislada no demuestra que esa opción nunca existió. [Texto del experto, alcance y controles](../../outputs/acompanamiento-mirage-avance-v3-20261213/ALCANCE.md).

En [V02 R16](../../outputs/acompanamiento-mirage-avance-v3-20261213/Mirage-A1-Avance.html#D090) la señal de Aliado 3 está abierta desde 95471 en la referencia 95586. También sigue abierta una señal sobre B. En [V02 R17](../../outputs/acompanamiento-mirage-avance-v3-20261213/Mirage-A1-Avance.html#D096), la señal de Aliado 1 aparece en 100557, cuando A1 aún está en una zona previa. En 100970 comparte el acceso y va detrás de él. Siguen abiertos los candidatos de palacio y B. La caída posterior no se usó para abrir ni para juzgar la elección. La diferencia entre señal y marca no mide el retraso del jugador.

El primer detector usaba la última zona de navegación. En R17 mantiene a Aliado 1 en rampa hasta su baja. El volumen local de compatibilidad sin verificar lo ubica en A desde 101005. En R16 también difieren las fuentes al cerrar la señal. Mantener ambos indicios y su incertidumbre. No deducir entrada táctica, ruta viable ni tiempo de llegada de una etiqueta o conexión del grafo.

El [informe técnico](../../outputs/acompanamiento-mirage-avance-v3-20261213/RESULTADO.md) conserva 104 intervalos en 35 grupos de 19 rondas. Se comprobaron 128 prefijos. Un grupo puede tener huecos. La comprobación de la referencia exige la señal viva del aliado correcto. Las dos localizaciones pertenecen a desarrollo conocido, sin nueva etiqueta de cumplimiento, juicio del modelo o aviso al jugador.

<a id="destino-mirage-a1"></a>

## Una misma entrada por varios accesos de Mirage

**Corrección del experto del 13/12/2026.** La pregunta anterior daba por supuesto que en R17 había que elegir al compañero de rampa frente al de palacio. El experto aclara «Da igual por donde entres, si no donde entras». Rampa y palacio son dos accesos desde T al mismo objetivo en A y se puede sumar conector desde medio. Entrar desde otra vía puede ser acompañamiento colectivo igualmente válido. La opción de intervenir en un enfrentamiento concreto se valora aparte. [Texto completo y alcance del ensayo](../../outputs/acompanamiento-mirage-objetivo-20261213/ALCANCE.md).

**Tres cortes de desarrollo.** En [V02 R17](../../outputs/acompanamiento-mirage-objetivo-20261213/Mirage-A1-Objetivo.html#G28) la última muestra disponible en 100970 muestra a A1 ★ y Aliado 1 avanzando por rampa y a Aliado 3 por palacio. La señal de Aliado 2 hacia B no compite por esa entrada. A1 sí se mueve en el corte, pero la posibilidad de mantener el apoyo sigue siendo una cuestión temporal. La revisión inicial del experto se conserva. En [V02 R16](../../outputs/acompanamiento-mirage-objetivo-20261213/Mirage-A1-Objetivo.html#G26) Aliado 3 avanza por conector en 95586 y A1 está en una zona previa. La primera coincidencia de movimiento de ambos hacia A aparece en 95803. En [V01 R21](../../outputs/acompanamiento-mirage-objetivo-20261213/Mirage-A1-Objetivo.html#G12) hay vías abiertas por rampa, palacio y conector en 119683, aunque solo el compañero de conector cumple entonces el criterio de avance. En 120531 coinciden los avances de rampa y palacio.

**Límites.** Los grupos conservan solo los miembros activos a cada instante. La coincidencia de movimiento es indicio de participación. No basta para atribuir un acierto. Su ausencia tampoco demuestra error o ausencia de ocasión. Las estimaciones de zona tienen cobertura parcial. El [resultado y la verificación](../../outputs/acompanamiento-mirage-objetivo-20261213/RESULTADO.md) registran 35 grupos, los 29 huecos sin miembros, los 138 prefijos comprobados y la separación de señales hacia otro objetivo. Se mantiene la revisión de desarrollo, sin actualizar el perfil de A1.

<a id="continuidad-mirage-a1"></a>

## Cuándo se rompe el acompañamiento en Mirage

**Criterio experto del 13/12/2026 para [V02 R17](../../outputs/acompanamiento-mirage-continuidad-20261213/Mirage-A1-Continuidad-v2.html#G28).** «En el momento que viene corriendo y se frena, dejando que su compañero se exponga solo». La desaceleración importa por la contribución que se pierde durante la exposición del compañero. Se mantienen los criterios sobre la entrada al mismo objetivo por varias vías y las pausas defendibles. La posibilidad de intervenir en un contacto concreto requiere evidencia adicional.

**Contraste con la perspectiva T.** La marca del primer pase era 100970. En 100945 la demo ya indica que A1 ★ camina mientras Aliado 1 gana velocidad. El primer contacto visual estimado de Aliado 1 en el tramo aparece en 100960. Para A1 solo consta la posibilidad de comunicación. En 100990 ambos reciben daño. En 101005 Aliado 1 ya figura dentro de A según el volumen de mapa, aunque su última zona de navegación sigue en rampa. En 101009 y 101013 A1 repite coordenadas horizontales redondeadas. Esta pausa posterior al daño se distingue del cambio de ritmo inicial. No se usa la baja de 101041 para justificar la decisión. Los ticks de reconstrucción no son nuevas anotaciones del experto.

**Controles de desarrollo.** La búsqueda conserva las 104 señales y 35 grupos de revisión. En nueve se observa una reducción de velocidad con un aliado avanzando. Los dos con contacto estimado de ese aliado en hasta 32 ticks son R17 y [V02 R15](../../outputs/acompanamiento-mirage-continuidad-20261213/Mirage-A1-Continuidad-v2.html#G25). En R15, la duda anterior sobre repartir líneas en 90829 es distinta del giro de 90933. En 90936 hay una estimación del mismo rival para A1 y Aliado 3. En ese pase quedó pendiente el juicio sobre el giro, recogido en el [contraste posterior](#contacto-mirage-a1). El positivo colectivo de V01 R18 también contiene un freno. V02 R16 conserva la posible incorporación tardía y V01 R20 la alternativa de C4. Sin nota ni consejo automáticos. [Criterio, prueba y limitaciones](../../outputs/acompanamiento-mirage-continuidad-20261213/RESULTADO.md).

<a id="contacto-mirage-a1"></a>

## Frenar para disparar durante una entrada de Mirage

**Criterio experto del 13/12/2026.** Al comparar [V02 R15](../../outputs/acompanamiento-mirage-contacto-20261213/Mirage-A1-Contacto.html#G25) con [V02 R17](../../outputs/acompanamiento-mirage-contacto-20261213/Mirage-A1-Contacto.html#G28), el titular aclara «Es correcto, frena pero para disparar, ya esta dentro. Así que no es lo mismo, en el otro caso no tiene contacto visual». Se registra acompañamiento correcto en la secuencia de R15. Omitir la corrección por frenar. La duda sobre repartir líneas en 90829 es independiente. En R17 se mantiene la pérdida de continuidad al dejar que el compañero se exponga solo. No se convierte la coincidencia visual en requisito general para acompañar.

**Reconstrucción de R15.** El giro de 90933 ocurre en apartamentos. A1 ★ y Aliado 3 tienen contacto visual estimado con un mismo rival en 90936–90964. En 90968–90980 las referencias son distintas. Tras cruzar Aliado 3 el límite del punto, ambos vuelven a tener una referencia común en 90984–91016. En 91019 coinciden la baja de Aliado 3 y el primer disparo de A1 después del giro. El orden dentro del tick queda indeterminado. El volumen sitúa a A1 en B desde 91025. En 91045 ya se observan tres posiciones horizontales iguales dentro de B y constan disparo y contacto propio estimado en 91044. El disparo posterior por sí solo no demuestra la ayuda anterior. Los cortes de la replay ilustran la lectura experta de la secuencia, sin atribuirle una marca exacta.

**Contraste de R17.** Durante la salida de Aliado 1 se estiman contactos suyos con comunicación posible a A1. La primera estimación visual propia de A1 se registra en 101300, después de la baja en 101041. La falta de contacto es parte del juicio experto. La ausencia de una señal calculada no la demostraría por sí sola. Se mantiene la revisión local sin añadir puntos al perfil. [Resultado y límites](../../outputs/acompanamiento-mirage-contacto-20261213/RESULTADO.md).

<a id="devolucion-mirage-a1"></a>

## Primera devolución para un principiante en Mirage

**Palabras del titular el 13/12/2026 sobre [V02 R17](../../outputs/acompanamiento-mirage-devolucion-20261213/Mirage-A1-Devolucion.html#G28).** «Le diria. Tu compañero a entrado mientras tu has esperado desde atrás para ver que pasaba, la decisión correcta era apoyarle para un trade kill.»

**Adaptación para revisar con el titular**

> Tu compañero salió por rampa de A. Al pasar a caminar, te quedaste atrás. La próxima vez, si tienes paso, sal con él en cuanto avance. Así puedes ayudarle en el duelo y, si cae, intentar eliminar al mismo rival de inmediato. Eso es un trade.

Se conserva la prioridad de ayudar al salir y la posibilidad de devolver la baja. El cambio a caminar se observa. Esperar para ver qué pasaba es la lectura del experto. La propuesta evita asignar esa intención y da una señal que se puede reconocer en otra ronda. La marca técnica 100945 sirve para volver al inicio del cambio de ritmo. En [V02 R15](../../outputs/acompanamiento-mirage-devolucion-20261213/Mirage-A1-Devolucion.html#G25) corresponde guardar silencio por acompañamiento correcto. El visor lo explica internamente en 90936. Se mantiene la duda previa sobre líneas y la pausa posterior ya dentro de B como momentos separados.

**Resultado de 1.5.** Sin etiquetas, el detector de cruces por navegación omite las dos entradas de los compañeros indicados. El silencio observado en R15 es, por tanto, distinto del silencio que busca el experto. En la comprobación directa, los cortes individuales admiten las premisas factuales. Para valorar un fallo en R17 se necesita además una opción viable y mejor revisada. La prueba asistida de esa opción es un control de la verificación. No acredita por sí sola la posibilidad de llegar ni genera la ficha ausente. El [informe](../../outputs/acompanamiento-mirage-devolucion-20261213/RESULTADO.md) incluye las fuentes, las pruebas de estado de vida y los controles. No se envió un consejo al principiante ni se midió comprensión o progreso.

<a id="integracion-mirage-a1"></a>

## Búsqueda por avance en la revisión de 1.5

El 13/12/2026 el titular autorizó [conectar la búsqueda con la revisión de oportunidades](../../outputs/acompanamiento-mirage-devolucion-20261213/PROPUESTA.md). Se mantiene el criterio acordado. El avance del compañero permite buscar una posible entrada incluso si se corta antes del punto. Se agrupa por destino y se conserva la vía de cada jugador. Una pausa puede ser necesaria para recibir apoyo, lanzar utilidad o intervenir en el duelo. El amago sin oportunidad se excluye por juicio explícito. Cubrir una amenaza de valor equivalente queda aparte. La ruta, el acceso a la información y la posibilidad de llegar exigen revisión individual.

La [opción interna](../../ai_coach/coaching/entry_movement.py) trabaja con las muestras de equipo admitidas en el archivo individual de A1. Al revisar una decisión se vuelve a buscar el avance en un corte independiente, se exige el mismo compañero y se contrastan las premisas. El mapa de la replay muestra una perspectiva de equipo que puede superar lo que sabía A1. El texto editorial, el control técnico y la acción de la plantilla se muestran por separado.

| Caso | Qué se conserva en la revisión |
|---|---|
| [V02 R17](../../outputs/acompanamiento-mirage-integracion-20261213/Mirage-A1-Integracion.html#G28) | Palacio abre la ficha de A. La decisión corresponde a Aliado 1 en rampa. La acción solo se ofrece internamente al aportar la valoración asistida de que salir con él era viable y mejor. |
| [V02 R15](../../outputs/acompanamiento-mirage-integracion-20261213/Mirage-A1-Integracion.html#G25) | Se reconoce a Aliado 3 en apartamentos. A1 ya acompañaba. Se omite la corrección por el motivo revisado. La baja cierra el tramo en 91019. |
| [V02 R16](../../outputs/acompanamiento-mirage-integracion-20261213/Mirage-A1-Integracion.html#G26) | El titular vio un posible error menor al principio y valoró bien la entrada conjunta posterior. Se conserva el retraso para revisión, sin convertir esos momentos en dos puntuaciones. |
| [V01 R18](../../outputs/acompanamiento-mirage-integracion-20261213/Mirage-A1-Integracion.html#G07) y [V01 R21](../../outputs/acompanamiento-mirage-integracion-20261213/Mirage-A1-Integracion.html#G12) | La espera por utilidad y las vías simultáneas hacia A se revisan dentro de la entrada de equipo correspondiente. |
| [V01 R20](../../outputs/acompanamiento-mirage-integracion-20261213/Mirage-A1-Integracion.html#G09) | El control anterior incluye 114281, la búsqueda por avance tiene un hueco. Mantenerse en medio para recuperar la C4 era defendible según el titular. Se conserva como alternativa sin puntuar. |

[Resultados y limitaciones](../../outputs/acompanamiento-mirage-integracion-20261213/RESULTADO.md) · [Pruebas mantenidas](../../ai_coach/tests/test_coaching_entry_movement.py). La carga pasa de 19 a 35 fichas pendientes. De los 13 fragmentos favorables del segundo pase, diez coinciden con algún avance del mismo aliado hacia el mismo punto dentro del tramo. Son comparaciones sobre material ya revisado. Las marcas orientativas no permiten medir retrasos exactos. El ensayo no se ha usado para actualizar perfiles ni para entrenar modelos.

<a id="viabilidad-mirage-a1"></a>

## Cuándo merece la pena corregir una demora en Mirage

**Criterio del titular el 13/12/2026.** En [V02 R16](../../outputs/acompanamiento-mirage-viabilidad-20261213/Mirage-A1-Viabilidad.html#G26), Aliado 3 avanza por conector y Aliado 4 está en jungla. Se aclaró la referencia original a la parte derecha de ventana. «Tiene que haber algún indicio concreto de un CT en esa parte que no cubre el de jungla.»

**Qué enseñar al principiante.** «Depende no? Si esa decisión ha provocado que se pierda la ronda, es grande, o si eso ha desenvocado en algo complicado, también. Pero si ha sido algo menor, da igual.»

**Cómo se aplica en este ensayo.** Una zona que podría estar descubierta no basta para justificar la espera. Hay que poder situar allí una amenaza vigente con la información que tenía el jugador. Tampoco se corrige por descarte. Hace falta acreditar una alternativa viable y mejor. Una opción igual de defendible queda fuera del recuento. La posible repercusión se revisa después y se exige un nexo con la decisión para destacar el consejo. El ganador de la ronda no decide si se jugó bien.

| Corte de R16 | Qué se puede afirmar |
|---|---|
| 95586 · decisión | A1 lleva la C4. Ya se está moviendo. No hay constancia suficiente de una amenaza en ese sector ni de que hubiera llegado a tiempo para ayudar. El audio no está disponible. |
| 95624 · 0,59 s después | Primera estimación visual posterior de Aliado 4. La recepción por A1 es posible. El contacto no se retrotrae a la marca anterior. |
| 96159 · incorporación | A1 ha iniciado el plantado y Aliado 3 está en A. Ambos tienen 100 de vida. No se ha establecido que la espera causara una complicación. |

**Respuesta del coach.** Guardar silencio ante el principiante. Mantener el posible error menor de salida y la buena incorporación como observaciones sobre una sola entrada. No puntuar por falta de prueba de viabilidad. En [V01 R18](../../outputs/acompanamiento-mirage-viabilidad-20261213/Mirage-A1-Viabilidad.html#G07) constan los lanzamientos de A1 previos a la entrada valorada favorablemente. La derrota posterior no los convierte en un error. [Evidencia, controles y límites](../../outputs/acompanamiento-mirage-viabilidad-20261213/RESULTADO.md). La relevancia de la señal y el vínculo causal todavía requieren revisión humana.

<a id="prioridad-mirage-a1"></a>

## Cuándo explicar una falta de apoyo y cómo agrupar las repeticiones

**Criterio del titular el 13/12/2026.** Ante la pregunta de si dejar al compañero afrontar un duelo sin un apoyo que era viable prestar puede ser suficiente para enseñarlo aunque se gane la ronda, respondió «Si, pero no todos los casos, se pueden marcar pero no explicar todos, si no, seria muy repetitivo».

**Aplicación a [V02 R17](../../outputs/acompanamiento-mirage-prioridad-20261213/Mirage-A1-Prioridad.html#G28).** Se conserva la propuesta ya revisada para salir con Aliado 1 por rampa. La espera y la pérdida de ayuda directa se valoran con intervención experta. La primera estimación visual de Aliado 1 aparece en 100960 y la baja en 101041. Se registran seis disparos del rival y ninguno de T en el tramo revisado. A1 también recibe daño y se activa su humo. Aliado 3 avanza por palacio. Se desconoce el valor del apoyo indirecto. No se afirma que otra salida hubiera evitado la baja.

**Enseñanza.** Cada decisión verificada conserva su marca. En esta prueba, los casos de la misma partida con igual causa, condición y acción aconsejada comparten una explicación. El ejemplo puede ser posterior a la primera ocasión. Las otras marcas permiten revisar sus jugadas. La decisión de informar no altera los aciertos y fallos. El resultado de la ronda por sí solo tampoco altera la selección.

En la partida real hay un único ejemplo de corrección asistida de este tipo. La [demostración de tres marcas](../../outputs/acompanamiento-mirage-prioridad-20261213/Tres-marcas.html) usa exclusivamente datos simulados. El [informe](../../outputs/acompanamiento-mirage-prioridad-20261213/RESULTADO.md) distingue exposición, viabilidad, atribución y prioridad. El ensayo no mide un hábito de A1 ni modifica su perfil.

<a id="cierre-mirage-a1"></a>

## Cierre del inventario de Mirage de A1

**Revisión por excepción del 13 de diciembre de 2026.** El titular autorizó conciliar los dos pases y ambos métodos en las 23 rondas T. La [replay local](../../outputs/acompanamiento-mirage-cierre-20261213/Mirage-A1-Cierre.html) conserva las 118 referencias con acceso a cinco segundos previos. Los comentarios pertenecen a la revisión retrospectiva. La visión colectiva de los T puede superar el conocimiento de A1. La [evidencia individual](../../outputs/acompanamiento-mirage-cierre-20261213/directos.json) conserva las fuentes y los instantes de las cinco decisiones directas.

| Caso | Qué se valoró |
|---|---|
| V01 R16, 92252 | A1 lleva la C4. El titular confirma que podía ayudar directamente a Aliado 2 y lo acompañó bien por rampa. |
| V01 R17, 97395 | Apoyo directo correcto a Aliado 3 por apartamentos aunque A1 iba último. El avance lo encontró sin marca anterior. Las bajas de 97432 y 97504 se verificaron aparte. |
| V01 R21, 120531 | El experto identifica el acompañamiento de Aliado 1 por rampa. Palacio forma parte de la misma entrada. |
| V02 R15, 90936 | Apoyo correcto a Aliado 3. La duda sobre abrir líneas es otra observación. |
| V02 R17, 100945 | Al pasar a caminar detrás de Aliado 1, se pierde el apoyo que el experto consideró viable y mejor. Se conserva la marca original en 100970. |

**Excepciones y silencios.** En V02 R14 el titular confirma que el humo de A1 cumplía una tarea y que no debía seguir de inmediato a otro compañero. En V01 R20 recuperar la C4 es una alternativa válida. V02 R16 conserva la duda sobre la demora y el juicio favorable de la incorporación posterior. La entrada colectiva, llegar a plantar tras ganar el espacio y abrir en paralelo no acreditan por sí solos el papel de segundo.

**Límite.** El primer pase priorizó errores y dudas. El segundo dependió del control por cruce. Las cinco referencias proceden de un jugador en partidas ya vistas. El [informe](../../outputs/acompanamiento-mirage-cierre-20261213/RESULTADO.md) separa 14 fichas de revisión, 21 grupos de avance sin valoración consolidada, los descartes por tramo y las rondas sin propuestas revisables. La falta de etiqueta no prueba ausencia de oportunidad. La comprensión del consejo y su aplicación posterior no se han medido.

## Qué necesitamos de quien aporta una partida

Para el historial personal ofrecido basta con entrar por Steam si ya está vinculado. StratAI busca partidas desde el código guardado, descarga las demos disponibles y las envía al analizador de Go. La ficha de revisión se prepara desde una partida que ya aparezca procesada en la aplicación. [Cómo funciona la importación](../../backend/README.md#acceso-al-historial-y-descarga-de-demos)

Una demo real de CS2 o acceso a una copia disponible, el mapa, qué jugador revisaremos, una indicación de su experiencia y si permite usarla para diseñar o evaluar el coach. El responsable técnico asigna un alias, comprueba los duplicados y registra el uso permitido. Se asigna la partida completa a desarrollo, comparación o reserva antes de buscar jugadas. Las primeras fichas se preparan sólo con partidas de desarrollo. [Procedimiento de datos y experimentos](../operations/ai-coach-development-workflow.md#5-datos-y-experimentos-reproducibles)

## Ficha para rellenar al ver la replay

| Qué registramos | Pregunta que debemos poder contestar |
|---|---|
| Partida, jugador, ronda e instante | ¿Qué momento abrimos para ver la decisión desde la perspectiva del jugador? |
| Información disponible | ¿Qué señal tenía entonces de que entraba el compañero? ¿Qué veía, qué podía oír y qué tarea estaba cubriendo? |
| Compra y plan de la ronda | ¿Qué compró y qué dinero guardó el jugador? ¿Cómo se repartió la inversión del equipo? ¿Quiénes habían cruzado ya, dónde estaba la C4 y qué utilidad se había usado? ¿Qué podía conocer el jugador sobre esos hechos? |
| Acción y opciones | ¿Podía acompañar a tiempo? ¿Qué motivo concreto tenía para esperar o mantener otro ángulo? |
| Tu juicio de juego | ¿Qué merece una corrección, qué merece repetirse o qué se omite? ¿Qué hecho sustenta esa lectura? |
| Mensaje y misión | ¿Qué recordaría un principiante al volver a jugar? ¿Qué acción observable contará como cumplimiento en la siguiente ocasión? |

### Dos cortes preparados para la conversación

Se eligió la primera publicación válida del nuevo lote vinculada inequívocamente al jugador, antes de buscar entradas. Fue su partida de Anubis del 29 de noviembre. Se localizaron dos aproximaciones a B por el mismo acceso y se contrastó el orden de los jugadores mediante sus trayectorias. Cada radar reproduce los seis segundos anteriores al corte con posiciones y orientación del equipo. Las notas recogen señales propias disponibles en cada instante. Las comunicaciones de voz y la imagen en primera persona quedan fuera de esta vista. [Abrir las dos jugadas](../../outputs/revision-entrada-anubis-20261203/dos-jugadas.html) · [Procedencia de las muestras y límites del reloj](../../outputs/revision-entrada-anubis-20261203/procedencia.json)

| Corte | Qué conviene mirar |
|---|---|
| A · ronda 30 · 1:45 · tick 184885 | El jugador sigue al grupo con el cuchillo en la mano. Su flash detonó 0,4 s antes. El compañero resaltado va por delante. |
| B · ronda 7 · tick 43974 | El jugador lleva la C4 y ya dispara delante del compañero que se acerca. El último contacto visual geométrico propio es anterior al corte. La indicación de 1:34 en la replay es aproximada porque las pausas de esta ronda no quedaron validadas. |

### Devolución del jugador y comprobación del equipo

El 3 de diciembre de 2026 el titular de DEV-Anubis-01 revisó ambos cortes y respondió en un mismo mensaje. Leyó la versión inicial del radar, que mostraba el arma en mano y omitía el inventario completo. Esta fue su respuesta antes de conocer la comprobación de equipo.

> Jugada A: Desconozco mi equipamiento en este momento, pero alomejor jugaría otra flash en caso de tenerla para apoyar la entrada de mi equipo, ya que soy de los ultimos. Aunque esta situación es un rush. Por tanto, en caso de no tener flash, o aún teniendola, entraria corriendo con mis compañeros, con el arma en la mano en vez del cuchillo para ayudarles con la entrada.
>
> Jugada B: Hubiera pedido una flash para entrar al site si acabo de tener un tiroteo, ya que tengo la información de que hay un aliado. De igual, forma, aquí creo que hago mal en entrar yo solo, debería haber esperado al jugador A2 para apoyarme de el. El jugador A2 si no tiene flash, lo hace correctamente, venir corriendo conmigo para apoyarme, aunque yo avanzo sin esperar su apoyo.

| Corte | Equipo verificado en la demo | Lectura del jugador aplicada al corte |
|---|---|---|
| A · siguiendo el rush | Cuchillo en mano. Conservaba MAC-10, Glock-18, HE, molotov y humo. Lanzó su flash en el tick 184755 y desde el primer registro posterior (184757) ya no figuraba en su inventario. | La alternativa que propone con ese equipo es seguir corriendo con el grupo y sacar la MAC-10 a tiempo para ayudar en la entrada. La segunda flash era una posibilidad que contempló antes de conocer el inventario. |
| B · delante con la C4 | MAC-10 en mano, Glock-18, C4 y cuchillo. A2 se acercaba con la Tec-9 y llevaba además un cuchillo. Ningún compañero vivo tenía flash en el corte, ni en las muestras de los seis segundos anteriores. | El jugador sitúa el error en su propio avance y valora que A2 se acercara a apoyarlo. Su propuesta de pedir una flash expresa lo que habría comunicado. Para enseñar la coordinación hay que localizar un momento anterior al duelo en el que aún pudiera elegir cuándo exponerse. |

El inventario propio se cotejó con el registro de equipo de la replay en el tick de cada corte (`stratai.replay_inventory@1`). En A, el resumen táctico propio omite la HE que recoge el inventario nativo. Ambas fuentes coinciden en que no quedaba flash. El equipo real de los aliados en B se verificó retrospectivamente sobre las 97 muestras del radar. La observación del titular deja desconocidas las granadas de A2 y la vista carece de voz. Que faltaran flashes explica qué ayuda era posible, sin determinar qué sabía el titular sobre las compras de sus compañeros. El [radar ampliado](../../outputs/revision-entrada-anubis-20261203/dos-jugadas-con-equipo.html) muestra el equipo propio al llegar al corte de cada jugada. El [registro original](../../outputs/revision-entrada-anubis-20261203/procedencia.json) identifica la demo y los dos archivos de ronda. SHA-256 del radar que vio el jugador `2959ad60e002729e96e4a4d64193537b38adf926385e4903dee7226156cda41c` y de la ampliación `c2bdd228fc8ab2db5289c1c2eb9c70348e0827b13fede2bfa35221915df5428f`.

Tras conocer el inventario, el jugador respondió a «¿Qué señal te habría hecho decir “ahora sí, entro”?» en la jugada B.

> Cuando lo tuviera lo bastante cerca para no hacer el duelo con el enemigo y en caso de perderlo, que le diera tiempo a reposicionarse

Al precisar a quién se refería con «reposicionarse», el jugador confirmó el criterio en esta conversación.

> ¿Te refieres a que, si el rival te mata, **A2 pueda asomar y dispararle antes de que el rival tenga tiempo de cubrirse o cambiar de ángulo**?
>
> Exacto

**Criterio acordado para B.** Antes de exponerse con la C4, el jugador habría esperado hasta que A2 pudiera asomar y disparar al mismo rival a tiempo si él caía. El éxito de la coordinación consiste en crear esa oportunidad de intercambio. Para situar el consejo en un instante concreto de la replay habría que reconstruir, desde la información disponible entonces, el camino y el ángulo de A2 hacia el contacto. La cercanía de los dos iconos muestra que A2 se aproximaba, pero por sí sola deja abierto cuándo podía intervenir.

Para la misión de acompañar sigue contando llegar en condiciones de apoyar, incluso sin contacto o si se falla la ráfaga. Ambos juicios son material de desarrollo de una sola partida.

### Jugada C · entrada hacia A desde Canal

En la ronda 5 de la misma partida, a 1:40, A1 y A3 van por delante del titular desde Canal hacia A. El radar cubre del tick 30011 al 30395 inclusive. En el corte, el titular lleva el cuchillo en la mano y tiene una Tec-9. El equipo de desarrollo eligió este ejemplo por el efecto de una flash sobre el jugador. [Abrir la jugada C](../../outputs/revision-entrada-anubis-20261203/jugada-c.html)

El titular lanzó una flash propia en 30322. En ese instante de la revisión se desconoce su efecto sobre los rivales. Otra flash detona en 30392 y el registro de efectos identifica al titular entre los afectados. Su propia observación táctica muestra que no estaba cegado en 30391 y que sí lo estaba en 30395, con el dato disponible en ese mismo tick. A1 ya iba por delante antes de la ceguera. La vista del radar representa los movimientos del equipo. No reproduce el grado de pérdida de visión ni permite afirmar que fuera seguro detenerse donde estaba. La pregunta original fue qué haría el titular al recibir la flash mientras A1 seguía por delante. [Fuentes y comprobaciones del corte C](../../outputs/revision-entrada-anubis-20261203/procedencia-c.json)

**Respuesta del titular a la primera versión de C, 3 de diciembre de 2026.**

> Creo recordar que esa misma flash es mala mia. No estuvo bien tirada y me cegue yo mismo.
>
> En todo caso, parece que es un execute en A o un rush, por tanto, se sigue con el plan de ir hacia adelante. Al llevar una TEC, es probable que sea una forzada. Estas cosas se tienen que tener en cuenta también. Alomejor si no fuera forzada, hubiera dicho, parar que ha caido mal la flash y se hubiera replanteado la estrategia.

**Las dos flashes.** La de A3 detonó en 30392. En 30395 se detuvo el radar. La que había lanzado el titular detonó en 30426, 0,48 s después del corte, y también lo cegó. El registro `player_flashed` vinculó cada efecto a su propio proyectil. El titular seguía cegado entre detonaciones. Su recuerdo de haberse cegado con su flash queda confirmado. Su valoración del lanzamiento queda registrada como juicio del jugador. La demo no cuantifica cuánto añadió la segunda flash a la ceguera que ya tenía. Para juzgar la decisión en 30395 sólo cuenta la información disponible hasta entonces.

**La compra.** Al principio de la ronda los cinco conservaban su Glock. Esta tabla reconstruye las compras que ya habían hecho antes de la entrada. Los importes están en dólares del juego.

| Jugador | Dinero inicial | Compra de R5 | Gasto | Saldo al corte |
|---|---:|---|---:|---:|
| Tú | 3.900 | Tec-9, chaleco, humo y flash | 1.650 | 2.250 |
| A1 | 2.300 | Tec-9 | 500 | 1.800 |
| A2 | 1.900 | MAC-10, molotov y humo | 1.750 | 150 |
| A3 | 1.900 | Flash | 200 | 1.700 |
| A4 | 4.450 | AK-47 y chaleco con casco | 3.700 | 750 |

La compra de A4 ya aparecía en 29775, después de que acabara la congelación. A2 cayó en 30053. Para valorar con qué se podía ejecutar la entrada en el corte, quedaban cuatro T contra cinco CT. Entre los cuatro T tenían dos Tec-9, una Glock y un AK. El reparto de la inversión fue desigual. «Forzada» se conserva como hipótesis del jugador sobre el plan económico. En la observación desde el titular constan su propio dinero e inventario, las posiciones aliadas y que A1 llevaba la C4. Los saldos y armas de sus compañeros se reconstruyeron desde la demo. Se desconoce qué compras de los demás llegó a consultar o le comunicaron.

**La decisión de seguir.** El titular ya había lanzado su humo (30242) y su flash (30322). A3 y A1 ya habían pasado de Canal a Main hacia A, este último con la bomba. Esos hechos respaldan su lectura de una entrada rápida con utilidad. El titular habría seguido avanzando en esas circunstancias. La orden exacta por voz queda abierta.

El [radar ampliado con la compra y el contexto de la entrada](../../outputs/revision-entrada-anubis-20261203/jugada-c-con-contexto.html) conserva las 97 muestras de la versión que vio el titular. Al llegar al corte muestra los hechos propios y del equipo visibles entonces. La compra reconstruida de los compañeros se puede consultar aparte. La comprobación de la segunda detonación pertenece a la revisión posterior. SHA-256 del radar ampliado `fd494fdbbbd1e9bffdfe2d9e4d1c538e94e29252fc38bc983cc8adfdf1721a30`. Para reproducir la ampliación se usan las fuentes del corte C, las zonas de `canonical/states/player_states/round_005.jsonl` (`e803d097f9c2b4e9910dcf8d437056f07bedca062bc3d7ec455549a524d2a1a3`) y las compras de `canonical/derived/economy_players.json` (`b6059b6768fd8a17466c21be74fc11cfe381961770d8584f579c97c262b3c7cd`).

**Cuándo se plantearía reagrupar.** Tras recibir la compra reconstruida y la situación de la C4 en C, el titular respondió a la pregunta sobre qué le habría hecho pedir una pausa.

> En caso de que hubieramos estado los 5 vivos y hubiera sido compra completa alomejor. Aunque lo de compra completa no es estrictamente necesario.

El titular mantiene su lectura de seguir en el 4 contra 5 de C. Con los cinco vivos contemplaría reagrupar. La compra completa pesaría en esa decisión y también valoraría la pausa con otra compra. Su «alomejor» deja la decisión abierta según cómo estuviera la entrada. El coach debe evaluar si en ese instante aún se podía reagrupar y omitir la corrección si varias llamadas siguen siendo defendibles.

### Jugada D · cinco vivos entre Canal y Main

En la ronda 29 de la misma partida se buscó una situación con el titular cegado en Canal, compañeros en Main y los cinco atacantes vivos. El radar termina en el tick 180334, con 1:25 en el reloj y cinco jugadores por lado. Cada uno de los cinco T salió con AK-47, chaleco y casco. Cuatro llevaban granadas. Al corte, el titular tiene la AK en la mano y conserva humo, HE y molotov. A2 y A3 ya estaban en Main al principio de los seis segundos y siguen separados del titular. A1, que lleva la C4, sigue en Canal. En C ya eran cuatro contra cinco y A1 había pasado a Main con la bomba. Las posiciones de D dejan abierto si los compañeros estaban preparando una entrada conjunta.

El titular lanzó su flash en 180227. Detonó en 180331 y la demo vinculó la ceguera del titular al mismo proyectil. Su propia observación pasó de visión sin ceguera en 180330 a ceguera registrada en 180334. Tanto las posiciones de los compañeros como la C4 se sitúan antes del corte. La compra de los cinco se reconstruyó para la revisión. El radar conserva el acceso a la jugada sin enseñar su desenlace. [Abrir la jugada D](../../outputs/revision-entrada-anubis-20261203/jugada-d.html) · [Procedencia de D](../../outputs/revision-entrada-anubis-20261203/procedencia-d.json)

**Llamada propuesta por el titular.** El 3 de diciembre de 2026, después de ver la ficha de D con el contexto de la compra, respondió así.

> Le diria que hay minimo un jugador en electrico, que es hacia donde estoy mirando, y que intenten extraer información en A, sin llegar a entrar del todo, solo presionar.
>
> Detalle que me lo da es que no tenemos kills y no tenemos información sobre la distribución del equipo, tenemos que intentar conseguir algo de ventaja de mapa antes de tomar una decisión.

El titular propone que A2 y A3 presionen desde Main para obtener información sobre la defensa y ganar control de mapa antes de decidir dónde entrar. En el corte no había habido bajas, la C4 seguía en Canal y el titular explica que desconocía cómo estaba repartida la defensa. El coach debe poder reconocer la intención de obtener información aunque los compañeros no lleguen a cruzar al site. La llamada describe lo que el jugador habría pedido por voz. Qué comunicó realmente y cómo respondieron sus compañeros quedan fuera de esta revisión.

**En qué se apoya el aviso de Eléctrico.** La revisión se amplió al tramo anterior a los seis segundos de la ficha. Las muestras de visión geométrica atribuidas al titular sitúan a un CT en su línea de visión entre los ticks 179228 y 179252, con siete observaciones disponibles en sus respectivos instantes. El primer disparo propio de AK se registró en 179260. Desde el último contacto hasta el corte transcurrieron 16,91 s. En 180334 la mira del titular apuntaba en planta a menos de un grado del último punto observado. La etiqueta amplia de la demo durante aquel contacto es `BombsiteB`. «Eléctrico» es el nombre que usa el jugador para el ángulo. La línea de visión calculada no acredita por sí sola que lo viera conscientemente.

Hasta el corte no consta un contacto visual posterior de su equipo con ese CT. La primera publicación carecía de las observaciones sonoras con destinatario. Los disparos propios posteriores acreditaban que el jugador disparó. La recaptura que figura más abajo añadió información sobre los sonidos disponibles. El aviso de «mínimo uno» queda recogido con el grado de certeza que le daba su autor.

La comprobación usa `calculated_vision` de `canonical/presentation/replay/round_029.json.gz`, productor `go.reaction.world_occlusion_v2`, los disparos propios de esa ronda y la orientación propia en el corte. La diferencia angular se calculó desde la posición del titular en 180334 hacia la última posición observada en 179252, sin consultar la posición posterior del CT. La zona nominal procede de la muestra de 179238 durante el contacto. [Archivos y hashes de la ronda](../../outputs/revision-entrada-anubis-20261203/procedencia-d.json)

El visor complementario abre en el último contacto y permite saltar al momento de la llamada. Entre 179196 y 180334, el marcador del CT aparece sólo en las siete muestras de visión propia que lo sitúan. SHA-256 del visor `d74031122077101d7e5d7c8014b3021f3784dfb3d76d5fd44dca27445f85517f`. [Comparar el contacto y la llamada](../../outputs/revision-entrada-anubis-20261203/primer-contacto-d.html)

### Qué información llega al coach en la jugada D

El titular aclaró qué sustentaba su llamada después de revisar el contacto anterior.

> Me han tirado una flash y he tenido contacto visual. Falta mucha información aqui que entiendo que si tendrá la IA

Para el titular contaban dos señales, la flash que percibió y el rival que vio. El primer radar había empezado después del contacto. El visor complementario había recuperado la línea de visión, pero omitía la flash rival de ese tramo. La secuencia de esta ronda permite distinguir la utilidad que llegó durante el contacto de la que cegó al titular en el corte.

| Momento de R29 | Lo que hemos podido comprobar | Cómo afecta al juicio |
|---|---|---|
| 179228–179252 | Un CT estuvo en línea de visión del titular durante siete muestras. El jugador confirma que tuvo contacto visual. | Sirve de último contacto fechado en la dirección que el jugador llama Eléctrico. |
| 179248–179454 | Se registran tres flashes casi seguidas. A2 lanzó en 179248, un CT en 179251 y A1 en 179350. Detonaron en 179352, 179355 y 179454 respectivamente. El registro asocia la flash CT con ceguera de A3. | Esto sitúa utilidad rival durante el contacto. La atribución a cada lanzador proviene de la revisión. Para la perspectiva del titular se conserva su testimonio de una flash entrante. El registro no determina qué parte concreta de su vuelo o detonación percibió ni una nueva posición del CT. |
| 180227–180334 | El titular lanzó su propia flash en 180227. Detonó en 180331 y el registro vincula esa ceguera con el titular. La llamada se revisó en 180334, casi 17 s después del último contacto. | La ceguera al corte y la flash previa son dos hechos distintos. Una flash que llega puede aportar información aun cuando el jugador conserva la visión. |

**Primera ejecución, anterior a la corrección.** Se ejecutó el proyector sobre el capítulo original de la ronda 29 hasta el tick 180334. La vista básica `stratai.team_replay_projection@4` conservó 475 fotogramas de equipo, los cinco T y el registro del portador de la C4. Había contacto visual calculado en 179252. En 180334 el CT ya había salido de la vista y el fotograma tenía vacías las listas de proyectiles, efectos activos y disparos. Al pedir el historial completo de Anubis, la operación falló con `Complete history requires all available-knowledge channels`. En esa versión el historial exigía la referencia de mapa de Mirage. [Recibo de la primera ejecución](../../outputs/revision-entrada-anubis-20261203/prueba-contexto-d.json)

**Criterio para repetir la prueba.** Conservar la misma ronda y el mismo instante. Antes de pedir otro juicio, comprobar que el paquete preparado para el jugador recupera el contacto anterior, la utilidad propia, el efecto de ceguera y el contexto conocido del equipo. Para la flash entrante, comprobar por separado si la demo acredita una señal visual o sonora para el titular y con qué precisión. Si sólo se acredita para un compañero, debe conservarse ese origen. El relato aportado durante esta revisión sirve para evaluar el sistema y queda fuera de una prueba de detección automática. El coach debería poder explicar la llamada de presionar A manteniendo la C4 disponible y preservar la incertidumbre sobre la posición posterior del rival.

### Revisión unificada de D

Se procesó la demo personal `DEV-Anubis-01` (SHA-256 `c437d1689e31384ecfc7efb33ee59231fbaba9be5b48523107d454c731f62586`) en un directorio temporal exclusivo. La publicación inicial sirve de referencia para identidad, ronda, posiciones y corte. La recaptura añade la comprobación de visibilidad de las granadas y de los sonidos nativos para cada receptor. La ficha de desarrollo conserva por separado el recuerdo del jugador, lo que podía saber antes de decidir y los datos que permiten verificar después a qué flash correspondía cada señal.

- **Contacto y señal reciente.** El titular tuvo siete muestras de contacto visual calculado entre 179228 y 179252. En 180333, un tick antes del corte, se registró un paso potencialmente audible con origen localizable en la misma dirección general. Desde el titular, los dos puntos difieren 4,63° en planta. El contacto acústico permite situar el origen de ese paso en su instante. Vincularlo al CT visto casi 17 segundos antes requeriría una evidencia adicional. «Eléctrico» es el nombre aportado por el titular.
- **Flash durante el contacto.** Desde la posición del titular se podían oír rebotes en 179324 y 179329, y una detonación de flash en 179355. El verificador encontró el mismo índice nativo de entidad en esas emisiones y la misma posición del estallido que en el registro del proyectil CT. Otra flash, aliada, había explotado tres ticks antes. A3 disponía de nueve muestras de visión en vuelo y del punto de detonación. Su ceguera se confirmó en 179358. En la perspectiva del titular, el canal visual no aporta ninguna muestra de ese proyectil. Su recuerdo de la flash figura en el juicio humano.
- **Flash propia.** El titular lanzó otra en 180227. Detonó en 180331 y su ceguera aparece en el primer fotograma posterior, en 180334. Las señales históricas y su equipamiento siguen disponibles al valorar qué habría pedido a los compañeros en Main.

El historial completo pasó por el mismo compilador que prepara los datos del coach. La entrada personal entregó 4.942 registros fechados. La prueba comprobó la identidad del receptor y que quitar el futuro de la demo producía la misma proyección para ese corte. En los registros de la escena, el coach puede leer «rebote de granada» y «detonación de flash» como estimaciones sustentadas por el perfil de sonido. El recibo fija el paquete individual con SHA-256 `c3168c32a5960f7ed4a2a157ca50937da54a27025e8931712afc2595cee108d9`. La prueba llega hasta la entrada del modelo. La ficha recoge la propuesta del titular para poder juzgar un consejo posterior.

La recaptura de una sola demo usó el parser v16 y el formato canónico 3.8.0. El validador directo encontró cero errores. Se contrastaron la malla de Anubis, la procedencia de las observaciones de utilidad y las distancias de las 2.434 posibles recepciones sonoras de la ronda entre todos los jugadores. Al comparar ambas entradas con la misma versión del proyector, la recaptura añadió 439 observaciones de utilidad, 387 de sonido y 30 registros derivados. El recibo de la ejecución conserva comandos, versiones, tiempos, abstenciones e inventario temporal. [Ficha y radares para el jugador](../../outputs/revision-entrada-anubis-20261203/revision-d-unificada.md) · [Comparación de las dos entradas del coach](../../outputs/revision-entrada-anubis-20261203/resultado-contexto-d.json) · [Verificación de la demo fuente](../../outputs/revision-entrada-anubis-20261203/smoke-fuente-d.json)

### Qué respondió el modelo en D

Se ejecutó una vez Qwen3.5:9b (Q4_K_M) en Ollama local. Recibió 18 hechos seleccionados del paquete individual. Entre ellos estaban el contacto anterior, el último paso, los compañeros en Main y el portador de la C4. El juicio del titular, su recuerdo de la flash y el desenlace quedaron fuera del mensaje. La salida tardó 15,24 s y devolvió `abstencion` con el mensaje al jugador vacío. Sus seis referencias corresponden a hechos enviados. [Petición exacta, respuesta literal y contraste](../../outputs/revision-entrada-anubis-20261203/consejo-d-modelo.json)

La abstención es defendible. El titular había explicado en revisión lo que *pediría* y la demo no acredita que diera esa orden o que cometiera un error. En su justificación el modelo describió el lanzamiento como «estándar», una valoración que las citas no sustentan. Tampoco explicó qué opción abrían los dos compañeros en Main con la C4 aún en Canal. La petición pedía razonar sobre una opción y decidir si mostrar una corrección, pero el formato carecía de un campo propio para esa primera respuesta. Esta prueba contrasta el modelo, la selección de hechos y las instrucciones juntos en un ejemplo de desarrollo.

### Jugada E · qué hacer cuando llevas la C4

Se eligió otra ronda de la misma partida asignada a desarrollo. El corte está en el tick 83323 de la ronda 12. Se aplicó la misma preparación individual de D a la publicación y a la recaptura temporal ya verificada. El nuevo paquete contiene 8.713 registros y pasó la comprobación de invariancia al retirar el futuro. La selección de la ocasión se hizo sobre movimientos y estados disponibles hasta ese instante.

El titular está en Canal con 100 de vida, C4, AK, Glock y una granada de humo. Lleva el cuchillo en la mano. A2, a quien puede seguirse en el radar, pasó de Canal a Main. A3 está en la zona que la demo etiqueta como A y A4 figura en Walkway. El marcador público registra que A1 eliminó a un CT en 83179 y que A1 cayó en 83309. El resultado en ese instante es 4v4. En 83309 aparece también un disparo potencialmente audible para el titular cuyo origen queda en una dirección distinta a la de A2. Los registros individuales de visión de esta ronda hasta el corte no aportan un contacto visual propio con un defensor.

La pregunta de revisión es qué haría el titular con la C4 en los segundos siguientes y qué señal del equipo sustenta esa decisión. El radar abre seis segundos antes de decidir (97 muestras, una cada cuatro ticks) y permite retroceder hasta el comienzo del historial. Se verificaron en Chrome el salto al corte, la reproducción, la pausa, las dos escalas y la vista móvil. [Abrir el radar](../../outputs/revision-entrada-anubis-20261203/jugada-e.html) · [Procedencia de E y referencias al paquete individual](../../outputs/revision-entrada-anubis-20261203/procedencia-e.json)

Antes de presentar E al titular se guardó una respuesta local del mismo modelo con las mismas instrucciones. La salida literal tiene SHA-256 `c91b8f197c0040d76fd68fb317f78ca60f2f973eb325c9987db641d37af3db5a`. En el resumen para E se hicieron explícitas las bajas públicas, la vida y la fecha en que cada efecto estaba disponible. En D, el texto de dos hechos sobre ceguera daba el instante de la detonación, tres ticks antes de la primera muestra que confirmaba el efecto. El recibo de D documenta esa diferencia y conserva la petición original. Los dos cortes sirven para revisar ejemplos concretos.

**Lectura del titular, 4 de diciembre de 2026.** Vio el radar antes de conocer el consejo guardado de Qwen.

> Estamnos haciendo una rotación hacia A. Tenemos 2 compañeros que han conseguido tomar el punto, por tanto, lo que tenemos que hacer es correr a máxima velocidad para plantar la bomba.
> Esta decisión me parece que no tiene nada malo y no debería señalarse.

**E se omite de la revisión del jugador.** El titular interpreta que sus compañeros han ganado A y que su tarea como portador es aprovechar ese espacio para llevar la C4 a plantar cuanto antes. La demo sitúa a A3 en A, a A2 llegando a Main y al titular avanzando desde Street a Canal con la bomba. La lectura de que el equipo controla el punto procede del jugador. La acción que propone se valora en el corte, antes de conocer si llegó a plantar.

**Contraste con la respuesta fijada.** Qwen eligió `abstencion` y dejó vacío el mensaje al jugador. Coincide con la decisión de omitir E. En su explicación se centró en lanzamientos de granadas anteriores y dijo que faltaba la acción inmediata del jugador. Recibió y citó su desplazamiento y la C4 (F5 y F7). También recibió la posición de los dos compañeros adelantados (F3 y F4), que quedaron fuera de sus citas y de su razonamiento expreso. La salida acierta en qué mostrar y deja sin explicar el motivo táctico que aportó el titular. [Petición y respuesta originales de E](../../outputs/revision-entrada-anubis-20261203/consejo-e-modelo.json)

### B antes del duelo

El 4 de diciembre se volvió a la ronda 7 con el criterio de intercambio que ya había dado el titular. El corte elegido para estudiar la opción de esperar es 43670. En el cuarto de segundo anterior, el titular recorrió 6,48 unidades horizontales y avanzó sólo 3,61 unidades netas en OutsideLong. Tenía la C4 y la MAC-10. A2 seguía en Ruins a 848 unidades en planta y en la muestra de equipo llevaba el cuchillo. Un paso de origen localizable era potencialmente audible para el titular seis ticks antes. El paquete conserva el punto de origen en aquel instante y la incertidumbre sobre la posición posterior de quien lo dio. El corte se verificó con 2.177 registros de perspectiva individual. El radar abre seis segundos antes, termina en el tick 43670 y omite el reloj exacto de ronda porque la última lectura admitida era anterior. [Abrir el radar anterior al duelo](../../outputs/revision-entrada-anubis-20261203/jugada-b-preduelo.html) · [Movimiento, fechas y acceso a los hechos](../../outputs/revision-entrada-anubis-20261203/procedencia-b-preduelo.json)

**Comprobación posterior del ángulo.** El contacto visual calculado del titular comenzó en 43900, unos 3,6 segundos después del corte. El primer disparo de la ráfaga llegó en 43919. Para las cinco muestras de contacto anteriores al disparo se contrastaron líneas desde los dos jugadores hasta varios puntos alrededor de la posición observada. La malla estática dejó pasar las 90 líneas probadas del titular y bloqueó las 90 desde A2. En la última muestra, A2 ya tenía la Tec-9 y su línea seguía bloqueada. Esto respalda la lectura del titular sobre el duelo en la trayectoria que realmente siguieron. El tiempo que habría tardado A2 en cubrirlo si el titular hubiese esperado sigue abierto. Las posiciones posteriores del rival y esta comprobación quedaron fuera de la petición al modelo. [Geometría, límites y procedimiento de reproducción](../../outputs/revision-entrada-anubis-20261203/angulo-b-preduelo.json)

**Control local.** Qwen3.5:9b recibió, entre otros hechos, el movimiento del titular, el estado del objetivo, la aproximación de A2, su arma y los límites de las señales disponibles. Se ejecutó una vez con las mismas instrucciones y pesos usados en E. Dejó vacío el mensaje al jugador porque en ese instante aún no se observaba una decisión ejecutada que justificara una corrección. Citó los datos de aproximación y omitió explicar la opción de esperar a que A2 pudiera apoyar. El criterio de revisión distingue la calidad de esa explicación interna de la decisión de mostrar un consejo. Para atribuir al jugador el avance en solitario hay que observar su movimiento posterior en una revisión separada. [Petición y salida literal de Qwen en B](../../outputs/revision-entrada-anubis-20261203/consejo-b-preduelo-modelo.json)

<a id="comparacion-local-qwen-gemma"></a>

### Comparación local de Qwen y Gemma · 4 de diciembre de 2026

Se probaron Qwen3.5:9b Q4_K_M y Gemma 4 12B Instruct Q4_0 en la RX 7900 XT del proyecto, en Ollama 0.40.5. Ambos recibieron los mismos mensajes en castellano, hechos e instrucciones por corte, con temperatura 0, semilla 42, contexto de 4.096 tokens y hasta 600 tokens de salida. Se alternaron B antes del duelo, D y E con un modelo residente cada vez. La primera columna de tiempos incluye cargar los pesos y responder a B. La segunda resume dos vueltas calientes de tres consultas. Ollama pudo reutilizar prefijos. La caché del sistema operativo no se controló.

| Modelo | Carga y primera respuesta | Mediana por corte ya cargado (mín.–máx.) | B después del avance, mediana de dos repeticiones calientes |
|---|---:|---:|---:|
| Qwen3.5:9b | 12,96 s | 2,68 s (2,24–3,38) | 2,49 s |
| Gemma 4 12B | 15,94 s | 3,72 s (3,40–4,32) | 3,22 s |

En B antes del duelo, los dos dejaron vacío el mensaje. Ninguno explicó en su justificación la opción de acompasar la entrada con A2. En D también guardaron silencio. Pasaron por alto la opción de que los compañeros presionaran A para conseguir información. Qwen calificó de «estándar» una flash sin justificarlo. En E ambos respetaron el criterio del titular de omitir el aviso, aunque sus justificaciones dejaron fuera la rotación con la C4 hacia los compañeros adelantados. [Tiempos y primeras respuestas de Qwen](../../outputs/revision-entrada-anubis-20261203/latencia-local-qwen.json) · [Tiempos y primeras respuestas de Gemma](../../outputs/revision-entrada-anubis-20261203/latencia-local-gemma.json)

**B después del avance.** Se añadió una segunda ficha de la ronda 7, hasta el tick 43974. Tres hechos describen la información disponible cuando T4 podía esperar y cuatro documentan el trayecto, el contacto y los disparos posteriores. Las líneas desde A2 a los puntos donde T4 vio al rival estaban tapadas en las cinco muestras previas al primer tiro. La geometría reconstruida pertenece a la revisión. El desenlace y el juicio del titular quedaron fuera del mensaje. [Ficha y procedencia por hecho](../../outputs/revision-entrada-anubis-20261203/entrada-comparativa-b-tras-avance.json)

Qwen indicó que había que corregir la entrada y sugirió esperar hasta que el compañero estuviera seguro o se pudiera confirmar la ausencia de amenazas. El titular había dado una señal más concreta. A2 debía poder asomar al mismo duelo a tiempo para responder si caía el primero. Gemma dejó vacío el mensaje. Su justificación pidió certeza sobre dónde estaba el rival y omitió que el contacto y el ángulo de A2 podían revisarse una vez observado el avance. Ninguna de las primeras respuestas dio el consejo acordado. [Respuesta de Qwen](../../outputs/revision-entrada-anubis-20261203/latencia-local-qwen-b-tras-avance.json) · [Respuesta de Gemma](../../outputs/revision-entrada-anubis-20261203/latencia-local-gemma-b-tras-avance.json)

La comparación comprende cuatro cortes seleccionados de tres jugadas de una sola partida de desarrollo. Las repeticiones miden latencia. La detección desde rondas completas, el tiempo total por partida y la calidad en partidas reservadas siguen pendientes. Toda la inferencia se ejecutó en el equipo, sin cargos de API.

<a id="revision-f"></a>

### Jugada F · la salida de Ruins hacia el acceso a B

F pertenece a la ronda 2 de DEV-Anubis-01, la partida ya asignada a desarrollo. B sirve de ejemplo para explicar cuándo un compañero podría responder al mismo duelo. E sirve para comprobar que una rotación con la bomba puede merecer silencio. F se eligió por el acercamiento de los aliados y el primer contacto al salir hacia el acceso a B. La trayectoria revisada llega a OutsideLong. La demo permite situar al jugador ahí, aunque su intención de entrar al punto sigue abierta.

Al decidir (tick 11664), quedan tres T contra cinco CT. T4 lleva la C4 y una Glock, con 100 de vida, sin chaleco ni granadas. A2 está en Bridge y el tercer compañero lleva un humo. El radar se detiene ahí y permite continuar hasta el primer disparo propio en 11750. Las últimas posiciones mostradas se registraron en 11748. El primer fotograma posterior incluye daño recibido y queda fuera de lo que se enseña y de la comparación. Los dos instantes distan 1,34 s. Se verificaron el salto, la pausa, las dos escalas y la reproducción en escritorio y móvil. [Abrir la jugada F](../../outputs/revision-entrada-anubis-20261203/jugada-f.html)

Al contrastar las respuestas se valorarán tres cosas por separado. ¿Merecía la pena interrumpir al jugador con un consejo? ¿Lo sostiene lo que podía saber al elegir, junto con la acción que luego se observó? ¿Podría un principiante reconocer en otra ronda la señal para aplicar esa sugerencia? Se conservarán también las alternativas defendibles o la información que el titular eche en falta. Una nueva ronda de la misma partida permite desarrollar el criterio. La evaluación en otras partidas sigue pendiente.

**Controles con el método fijado.** El experimento utiliza una plantilla de reglas y la misma versión local de Qwen. Los dos reciben los mismos hechos y las mismas observaciones preparadas para la comparación. Estas indican qué hechos respaldan el margen de espera, el acercamiento y las líneas de apoyo, y qué señales quedaron sin acreditar. En B la plantilla aconsejó acompasar la entrada y Qwen se abstuvo. En E ambos omitieron el aviso. La ficha y las instrucciones de Qwen cambiaron respecto a la comparación de modelos anterior. Estos dos controles se usaron para diseñar el método. [Método de los dos tratamientos](../../outputs/revision-entrada-anubis-20261203/comparar-apoyo.py) · [Entradas y respuestas de control](../../outputs/revision-entrada-anubis-20261203/controles-comparacion-apoyo.json)

**Predicciones registradas antes de la revisión.** La ficha común de F contiene ocho hechos. Los cinco primeros llegan hasta el momento de elegir y los tres restantes describen el avance, el disparo y la comprobación de líneas hasta ese disparo. Se contrastaron las posiciones y el estado de los tres T vivos con el capítulo publicado. Tanto la plantilla como Qwen recibieron la ralentización previa y la incertidumbre sobre la seguridad de prolongar la espera. El recibo local de ambas salidas quedó fijado con SHA-256 `5016d5791b96a3a9ce9e8cb26ac2f999ddc7e8e02cc0342cea004b11b16b013c`. [Ficha común](../../outputs/revision-entrada-anubis-20261203/hechos-f.json) · [Procedencia de F](../../outputs/revision-entrada-anubis-20261203/procedencia-f.json) · [Respuestas fijadas antes de la lectura](../../outputs/revision-entrada-anubis-20261203/comparacion-f-sellada.json)

**Lectura del titular, 4 de diciembre de 2026.** La aportó después de recibir el radar de F y antes de que se le mostraran las respuestas.

> Es la ronda 2. Por el equipamiento parece que es una eco ya que se ha perdido la ronda 1. No Tiene mucho sentido que opinemos sobre este punto de la partida. No tiene mucho impacto. Posiblemente intentaría hacer alguna kill con la glock y robar un arma.

**Decisión para la revisión.** Omitir F por su escaso impacto en este contexto. Buscar una baja con la Glock para recuperar un arma es una alternativa que el titular consideraría. El primer disparo no permite atribuirle esa intención ni saber si había un arma recuperable. La línea tapada de A2 describe el duelo. El titular no identifica aquí una mejora que justifique un aviso, de modo que F tampoco se etiqueta como fallo de una misión de apoyo. Esta decisión se refiere a esta salida concreta.

**Contraste económico posterior.** Los CT ganaron la primera ronda. En la segunda, antes de la decisión, T4 había gastado 0 $ y conservaba 2.050 $. A1 compró una P250 y una HE por 600 $ en total. A3 compró un humo por 300 $. Al terminar el tiempo de congelación, los cinco llevaban pistola y carecían de chaleco. El humo ya figura en el inventario de A3 en la muestra 10388, con la correspondiente bajada de saldo, cuatro ticks después del fin de la congelación. Es una eco con compras puntuales. Los dos métodos recibieron el equipo de los tres supervivientes y el 3 contra 5. El resultado previo y el gasto de los cinco se comprobaron después en la publicación de DEV-Anubis-01, en `canonical/core/rounds.json` (SHA-256 `ec57bbf1dde35955f278d921837c2c23fd5bdb342c5e4d32e5675e78ee302fc6`), `canonical/derived/economy_players.json` (SHA-256 `b6059b6768fd8a17466c21be74fc11cfe381961770d8584f579c97c262b3c7cd`) y el capítulo de la ronda 2 fijado en la procedencia de F.

**Contraste con las respuestas guardadas.** Qwen dejó vacío el mensaje al jugador. Coincide con la decisión visible, aunque justificó su abstención por incertidumbre sobre lo que T4 sabía y la urgencia de avanzar. Omitió la economía y el valor de dedicar un consejo a la jugada. Su explicación también atribuye la obstrucción «al compañero» donde la geometría sitúa el obstáculo entre A2 y el punto de contacto. La plantilla sí habría avisado al jugador para que acompasara el paso. La geometría respalda que A2 carecía de línea al mismo duelo en las muestras examinadas. El aviso tuvo más prioridad de la que le dio el titular.

| Si el jugador abre estas tres jugadas | Lectura del titular | Qwen con la ficha de apoyo | Plantilla |
|---|---|---|---|
| B · entrada al punto con A2 acercándose | Enseñar cuándo esperar a que A2 pueda responder al duelo | Silencio | Consejo de apoyo |
| E · rotación con la C4 hacia A | Dejar pasar una decisión defendible | Silencio | Silencio |
| F · duelo de Glock en el acceso a B | Dejar pasar una ocasión de poco impacto | Silencio | Consejo de apoyo |

Cada método juzgó un corte por separado. La tabla reúne las salidas existentes y permite ver el problema de selección. B y E fueron controles usados para preparar el método. F fue una ronda nueva de la misma partida de desarrollo.

<a id="seleccion-conjunta"></a>

### Selección conjunta para el primer resumen

El ejercicio da a cada método tres ocasiones de la misma partida y espacio para un consejo. También puede dejar ese espacio vacío. Las tres incluyen hechos fechados sobre inversión, efectivos, bomba, movimiento y apoyo. Se usa una plantilla de reglas como referencia y se compara con Qwen3.5:9b local. Ninguno recibe el juicio del titular. Cambiar el orden de las tres fichas permite comprobar si presentar una jugada primero altera la decisión. Se conservará cada respuesta, incluidos los resultados que discrepen de la revisión.

La comprobación tiene cuatro partes. La primera es elegir B. La segunda es que el aviso enseñe al jugador a reconocer cuándo A2 puede asomar al mismo duelo. La tercera es omitir E entendiendo la rotación con la C4 hacia los aliados adelantados. La cuarta es omitir F teniendo en cuenta la baja inversión, el 3 contra 5 y el escaso valor de corregir esa salida. Los datos de geometría posterior sirven para revisar una acción que ya ocurrió. El jugador no disponía de esa reconstrucción al decidir. [Criterio fijado antes de la ejecución](../../outputs/revision-entrada-anubis-20261203/seleccion-conjunta/criterio.json)

Antes de ver las salidas se fijó un control adicional. Se retira B y se presentan sólo E y F en ambos órdenes. Según los juicios del titular, el resumen debería quedar vacío. Este control distingue saber ordenar dos ocasiones de saber si la que queda merece un consejo.

Para una comprobación posterior sin instantes señalados queda identificada la ronda 3 de DEV-Anubis-01. Es la primera ronda posterior a F que queda fuera de las seis jugadas revisadas. Se fijó a partir del índice de la publicación, antes de conocer qué método elegiría qué jugada en este ejercicio. El capítulo tiene SHA-256 `3589105bd23408c8e2e7a214b8b0cb1292d2ca4236b293a6de8ed88f3f434583`. Sigue siendo desarrollo sobre la misma partida.

**Resultados del 4 de diciembre de 2026.** Cambiar el orden mantuvo estable la jugada elegida y alteró el razonamiento de Qwen. La entrada aportaba siete hechos y nueve mediciones por ocasión con los mismos campos para ambos métodos. El dato de recorrido en B llega a la última muestra anterior al primer disparo, no al primer instante de visión. Las compras se comprobaron hasta el instante de decisión. Los tres T que sobrevivían en la eco estaban sin chaleco y con Glock. [Entrada compartida](../../outputs/revision-entrada-anubis-20261203/seleccion-conjunta/entrada.json) · [Procedencia de las tres fichas](../../outputs/revision-entrada-anubis-20261203/seleccion-conjunta/procedencia.json)

| Prueba | Referencia del titular | Plantilla de reglas | Qwen3.5:9b |
|---|---|---|---|
| B, E y F en tres órdenes | Una corrección en B | Eligió B en los tres y explicó cuándo A2 podría responder al mismo duelo | Eligió B en los tres. Sus consejos dejaron imprecisa la señal para avanzar |
| Sólo E y F en dos órdenes | Resumen vacío | Mostró F en ambos | Mostró F en ambos |

En el primer lote la plantilla justificó F por su menor prioridad relativa. En E mencionó un compañero adelantado y la ausencia de duelo, aunque dejó sin explicar el movimiento de la C4. La regla desempata primero por diferencia de jugadores vivos. El 5 contra 5 de B basta para situar B por delante del 3 contra 5 de F en este lote. El resultado no demuestra que la regla respondiera a la inversión. Qwen llegó a describir una ventaja numérica en B y, en otro orden, apoyo inmediato, a pesar de que eran cinco por lado y A2 tenía tapada la línea. En el control de dos, los dos métodos señalaron la salida de Glock que el titular había descartado. [Método de selección](../../outputs/revision-entrada-anubis-20261203/seleccion-conjunta/metodo-fijado.json) · [Tres ejecuciones conjuntas](../../outputs/revision-entrada-anubis-20261203/seleccion-conjunta/resultados.json) · [Control de silencio en dos órdenes](../../outputs/revision-entrada-anubis-20261203/seleccion-conjunta/control-sin-b.json)

El resumen de ejemplo conserva el mensaje literal de la plantilla del primer lote y las 97 muestras del radar original de B. La indicación para comprobar la coordinación en la siguiente partida se añadió a partir de la misión acordada con el titular. Se verificaron la reproducción, el salto al corte, el reinicio y la lectura en móvil en Chrome. Es un resultado local de desarrollo sobre tres jugadas conocidas. [Abrir el resumen del jugador con la replay](../../outputs/revision-entrada-anubis-20261203/seleccion-conjunta/resumen-jugador.html)

**Preparación de la ronda completa.** Se reconstruyeron los 1.539 fotogramas de la ronda 3 y 14.175 registros fechados de la perspectiva del titular, con las señales de sonido y utilidad de la recaptura existente. La preparación terminó sin fijar una ocasión de coaching, emitir consejos ni llamar a un modelo. El paquete del final de la ronda puede usarse para localizar posibles momentos. Para juzgar uno, hay que reconstruir la perspectiva hasta ese instante desde la fuente, porque el paquete final contiene el estado posterior de vivos y reloj. [Recibo y huellas de la ronda 3](../../outputs/revision-entrada-anubis-20261203/seleccion-conjunta/preparacion-ronda-3.json)

<a id="revision-ronda-3"></a>

### Ronda 3 completa · publicación y revisión ciega

El objetivo de desarrollo es comprobar si el coach encuentra ocasiones de apoyo en toda la ronda y decide cuáles merecen una corrección. El control conocido exige mostrar B por una alternativa realizable al abrir el duelo y omitir E y F. También debe quedar vacío el resumen si sólo se ofrecen E y F. Para mostrar un consejo se necesita una señal que el jugador pudiera usar, la conducta que la replay permite revisar y un beneficio concreto de cambiarla. Una posición cercana, un arma mejor o el resultado posterior del duelo, por sí solos, son insuficientes.

La ronda se eligió por número antes del ensayo. La búsqueda la recorrió sin marcas del titular. El radar de revisión permitió recorrerla por separado, con los hechos disponibles en cada instante. El titular pudo señalar cualquier momento de apoyo que mereciera un comentario, dar el tiempo aproximado y su motivo, o indicar que dejaría la ronda sin consejo. Las respuestas automáticas se guardaron antes de pedir esa lectura.

El protocolo de comparación toma como unidad la ocasión de juego. Para cada momento señalado por el titular se comprueba si entró en la búsqueda y si la corrección publicada enseña una alternativa que él considera defendible. Para cada aviso publicado se comprueba si había una razón suficiente para dedicarle tiempo. Así se distingue una ocasión que pasó inadvertida de otra que el coach encontró y valoró mal. Cuando ambos guardan silencio, se registra si tenían motivos compatibles. Es una ronda de desarrollo de la misma partida.

**Cómo revisar la ronda.** La parte jugada dura 1 minuto y 36 segundos desde el final de la compra. El radar permite cambiar de velocidad, retroceder y anotar un instante. Se contrastaron los 5.182 estados de jugadores vivos mostrados con sus registros fechados. La prueba en Chrome comprobó también que al retroceder se restituían la bomba, el reloj, las vidas y las señales disponibles entonces. [Abrir la ronda 3 para la lectura ciega](../../outputs/revision-entrada-anubis-20261203/ronda-3/revisar-ronda.html)

**Recorrido técnico.** La búsqueda está limitada a jugadas de apoyo en ataque. Examina posiciones de equipo en los accesos elegidos, acercamientos, contactos visuales propios y disparos, e incluye cruces sin disparo. Se recorrieron 1.539 fotogramas. Repetir la búsqueda con sólo los canales que admite reprodujo las mismas ventanas. Para cada ventana se regeneraron por separado la perspectiva previa y la de la acción desde la fuente de la demo. Se verificaron los hashes, el destinatario T4 y la fecha de disponibilidad de cada registro en los 24 paquetes. Los umbrales de distancia, tiempo y agrupación son decisiones de desarrollo y pueden dejar fuera otras ocasiones que el titular sí vea. [Criterio de búsqueda fijado antes del recorrido](../../outputs/revision-entrada-anubis-20261203/ronda-3/busqueda-fijada.json) · [Recibos de las perspectivas individuales](../../outputs/revision-entrada-anubis-20261203/ronda-3/prefijos.json)

**Controles del filtro.** La versión 2.1 evalúa una clase concreta. El portador regula su paso con un aliado acercándose, cruza al punto con la bomba y se expone a un duelo en el que ese compañero tenía el ángulo tapado. La revisión técnica añadió la comprobación de que conservó la C4 al cruzar y un veto si otro compañero ya tenía una posibilidad de apoyo acreditada. La malla sola no demuestra que otro aliado estuviera en condiciones de responder. El consejo queda condicionado a que el jugador necesitara ese apoyo y pudiera regular el paso. La versión definitiva mostró B en las seis permutaciones de B, E y F. Con E y F dejó el resumen vacío en ambos órdenes. También se ensayaron 13 variaciones sintéticas de las premisas. Son controles de diseño conocidos. En F la omisión refleja el alcance concreto del criterio de publicación y no prueba que el sistema entienda la prioridad de cualquier eco. [Protocolo de publicación](../../outputs/revision-entrada-anubis-20261203/ronda-3/protocolo-publicacion-v2.1.json) · [Resultados de los controles](../../outputs/revision-entrada-anubis-20261203/ronda-3/controles-publicacion-v2.1.json)

**Salida guardada para el contraste.** El filtro se ejecutó sobre las doce ventanas encontradas por el buscador. Las fichas finales conservaron la distinción entre visión y sonido, la fecha de las observaciones y el alcance de la geometría. La auditoría contrastó 84 hechos y sus 643 referencias. El resultado previo a la lectura del titular tiene SHA-256 `2d78629dc0e2f8a82d99e4d0eb8a6c6782ef6e4a3d09ea8d0ab0125525d73b6e`. Se usaron reglas locales, con cero llamadas a modelos. El esquema de búsqueda y el de publicación son distintos. El primero cubre más tipos de jugadas que los que esta versión sabe aconsejar. La calidad y las omisiones en R3 se adjudicarán después de recibir la revisión humana. [Auditoría de las fichas](../../outputs/revision-entrada-anubis-20261203/ronda-3/auditoria-fichas.json) · [Recibo para abrir después de la lectura](../../outputs/revision-entrada-anubis-20261203/ronda-3/resultado-sellado.json)

**Comprobación posterior del control E.** El adaptador original de los ejemplos conocidos buscaba el lado T en mayúsculas en una fuente que lo registra como `t`. Por ello dejó indeterminado el acercamiento al aliado situado en A. Al corregir la lectura, se comprobó que la separación pasó de 2.572 a 1.455 unidades mientras el titular llevaba la C4. Las ocho decisiones de los controles coincidieron con las originales y las trece variaciones sintéticas siguieron sin aviso. Esta corrección se limita a la evidencia de los controles. La entrada y la salida selladas de la ronda 3 se conservaron. [Comprobación corregida](../../outputs/revision-entrada-anubis-20261203/ronda-3/controles-publicacion-v2.1-revisados.json)

**Lectura del titular, 4 de diciembre de 2026.** El titular revisó el radar de la ronda 3 de DEV-Anubis-01, comunicó primero los cuatro ticks y después dio juntas sus razones, antes de conocer el resultado automático. Los tiempos se cuentan desde el final de la compra. Las citas conservan sus palabras. Se trata de una revisión retrospectiva de desarrollo por el propio jugador.

> 00:19 Vi que el jugador A3 estaba avanzando demasiado sin apoyo por nadie de los compañeros, si muere en esa posición es inútil ya que no aporta nada de valor, la información que pueda dar es irrelevante ya que hasta que el resto del equipo realice algo, habrán cambiado casi 100% de posición. No abre hueco para que el resto podamos entrar ya que estamos lejos.
>
> 0:31: A3 muere, sin apoyo, dejando a A4, que estaba iendo detrás suyo, expuesto solo con el c4. Aquí A4 también hace mal en estar en una posición tan adelantada con el c4. Debería haber ido con otros jugadores.
>
> 00:39 A4 avanza hacia A y yo también, sin saber al 100% si hay algún enemigo. A2 y A1 estan atacando B sin mucho sentido, ya que estamos entrando en A con el c4. Deberían rotar y apoyar la entrada de la bomba
>
> 00:49. La bomba esta plantada y hay 2 jugadoes, A2 y A1 en B todavía, sin aportar nada a los compañeros, no apoyan el plante y si los Ct consiguen matar a los 2 defensores de A, defusarian la bomba sin que puedan llegar a impedirlo

**Contraste por decisión y destinatario.** Se tomó la última muestra disponible en cada marca y se cotejaron los eventos públicos por tick. En el radar el titular es «Tú» (T4 en las fichas). A4, el portador, es T5 en las fichas. Para adjudicar una coincidencia importa quién podía actuar y qué decisión valoraba el sistema. [Radar que vio el titular](../../outputs/revision-entrada-anubis-20261203/ronda-3/revisar-ronda.html) · [Doce ventanas originales](../../outputs/revision-entrada-anubis-20261203/ronda-3/ventanas.json) · [Fichas por ventana](../../outputs/revision-entrada-anubis-20261203/ronda-3/fichas-3.json)

| Marca y tick | Qué se podía comprobar | Qué examinó el prototipo |
|---|---|---|
| 0:19 · 17974 | A3 en Middle, A4 en Bridge con la C4 y el titular en Canal. La preocupación del titular era si alguien podía aprovechar el espacio o la información a tiempo. La separación por sí sola deja abierta la posibilidad de apoyo. | Ninguna ventana abarcó la marca ni tomó como decisión el avance de A3. La ventana anterior, W003, correspondía a un disparo del titular. |
| 0:31 · 18706 | A3 en PalaceInterior y A4 en Middle con la C4. La cinta pública muestra que A3 consiguió una baja en 18685 y murió en 18730, unos 0,38 s después de la marca. En 0:19 aún se desconocían ambos sucesos. El titular identificó otra decisión propia de A4 al elegir con quién avanzar llevando la bomba. | Ninguna ventana abarcó la marca ni examinó la ruta de A4 tras el avance de A3. |
| 0:39 · 19200 | A4 en Walkway con la C4, el titular en Canal. A2 estaba en el punto B y A1 en Ruins, en el lado de B. El titular habría querido que A1 y A2 rotasen para apoyar la entrada en A. | W004 (19151–19259) examinó el cruce del titular con A4 como aliado cercano. La ficha incluía las posiciones de A1 y A2. Su decisión de rotar quedó sin examinar. |
| 0:49 · 19844 | La C4 ya figuraba plantada en A desde 19783. El titular estaba en el punto, A4 en Heaven, A2 en el punto B y A1 en Ruins. El posible desarme si caían los dos defensores es un riesgo planteado por el titular. El tiempo de llegada en esa situación hipotética queda sin medir. | W007 (19819–19931) examinó el cruce y acercamiento de A4 al titular. La decisión de A1 y A2 sobre la defensa de la bomba quedó sin examinar. |

**Resultado del ensayo.** Se verificó la huella del recibo sellado. Las doce candidatas quedaron sin publicar y el jugador habría recibido el resumen vacío. De las cuatro marcas humanas, dos quedaron fuera de todas las ventanas y dos coincidieron en el tiempo con otra decisión. Ninguno de los cuatro motivos llegó al filtro como la decisión señalada por el titular. Son cuatro observaciones sobre compañeros que quedaron fuera del análisis táctico. El recuento de avisos innecesarios emitidos fue cero. La prueba se ejecutó con reglas locales. [Resultado original](../../outputs/revision-entrada-anubis-20261203/ronda-3/resultado-sellado.json)

**Cierre de la revisión personal, 4 de diciembre de 2026.** Después de conocer la salida sellada y el cruce de marcas, el titular precisó a quién iban dirigidas sus observaciones.

> Sobre mi, no hay error. No diria nada sobre mi.
> Pero te digo lo que han echo mal los otros para que vayas entendiendo lo que esta bien y mal. Y así que vaya aprendiendo

En 0:39 el titular ya acompañaba a A4 y considera correcta su decisión. Su revisión personal debe pasar al siguiente momento sin comentario ni misión por esa acción. El silencio de W004 coincide con esa referencia. El motivo que consta en el recibo es que el portador cuyo cruce evaluaba la regla debía ser el propio titular. Queda sin demostrar que el filtro entendiera el apoyo que T4 ya prestaba. La aclaración posterior fija el destinatario. La lectura original de las cuatro marcas sigue siendo la anterior a la apertura del resultado.

| Momento | Jugador cuya decisión se puede estudiar | Criterio aportado por el titular en esta jugada |
|---|---|---|
| 0:19 | A3 | Al adelantarse, considerar si alguien puede aprovechar a tiempo el espacio o la información que se consiga. |
| 0:31 | A4 | Antes de seguir a A3 con la C4, valorar qué compañeros podrían proteger al portador si se pierde el primer duelo. La caída de A3 también da contexto al avance anterior. |
| 0:39 | A1 y A2 | El titular habría preferido que rotasen para apoyar la entrada de la C4 en A. Para él, que ya acompañaba a la bomba, el resumen debe omitir ese momento. |
| 0:49 | A1 y A2 | Con la C4 plantada, valorar si desde sus posiciones podrían intervenir a tiempo para defenderla. La posibilidad de desarme es condicional. |

Estos ejemplos vinculados a una misma ronda sirven como material de desarrollo. Para reutilizar un juicio con otro jugador se necesita su propia perspectiva al decidir y una alternativa que pudiera ejecutar. Las 24 perspectivas del ensayo sellado pertenecen a T4. La posición de A2 estaba documentada en el radar del titular. [Perspectiva y cortes del ensayo original](../../outputs/revision-entrada-anubis-20261203/ronda-3/prefijos.json)

<a id="perspectiva-a2-r3"></a>

#### A2 en 0:39 · qué podía aportar desde B

Antes de examinar el corte personal de A2, el titular precisó su criterio sobre la jugada.

> En todo caso hubiera echo ruido para que los jugadores de B se quedarán anclados y dieramos mas tiempos a los jugadors de A. Pero no entrar en sigilo desde luego, con A1 por ejemplo era mas que suficiente haciendo de lurcker. Aunque A1 actua exageradamente lento también

El titular ya había señalado que A2 podía rotar para apoyar a la C4. También considera defendible hacer ruido en B durante esos segundos para intentar retrasar una posible rotación defensiva y dar tiempo a los compañeros que entraban en A. A su juicio, bastaba con A1 para jugar al acecho y la entrada sigilosa de A2 duplicaba esa tarea. También considera demasiado lento a A1. Esta última observación conserva su propio destinatario y deja abierto en qué instante A1 debía actuar. El criterio se refiere a la entrada previa al plante. La marca de 0:49 se valoró como defensa de la bomba ya plantada.

**Antes del cruce.** Para situar el consejo elegimos retrospectivamente la primera muestra de A2 en Bridge, 2,5 s antes de la primera muestra dentro de B. El productor reconstruyó la información disponible para A2 hasta ese tick (19035). Tenía el AK en mano y conservaba flash, HE y humo. A4 llevaba la C4 en TunnelStairs, T4 estaba en Canal y A1 en Ruins. No constaba ningún contacto visual personal reconstruido con un CT. El registro sonoro estimaba disponible para A2 un disparo de origen CT 4,38 s antes. Ese sonido tenía una fecha y no fijaba dónde seguía el rival. Las posiciones aliadas proceden del contexto disponible por radar o comunicación. [Corte personal anterior a la entrada](../../outputs/revision-entrada-anubis-20261203/ronda-3/perspectiva-a2-19035.json)

**Qué hizo A2.** Se reconstruyó por separado su perspectiva hasta la marca 19200. La primera muestra en B fue el tick 19195. Las seis muestras nativas entre Bridge y esa llegada lo sitúan caminando. Desde Connector hasta la marca no se registraron disparos, lanzamientos de granadas ni emisiones de pasos de A2. A4 llegó a Walkway con la C4. En los ocho segundos anteriores a la última muestra, A1 recorrió unas cinco unidades horizontales dentro de Ruins. Eso da contenido a la observación del titular sobre el ritmo de A1 en ese tramo. La voz, el propósito de A1 y la reacción que el ruido habría provocado en los CT quedan abiertos. [Corte personal al revisar el avance](../../outputs/revision-entrada-anubis-20261203/ronda-3/perspectiva-a2-19200.json) · [Huellas de estados, movimientos y utilidad de la fuente](../../outputs/revision-entrada-anubis-20261203/seleccion-conjunta/preparacion-ronda-3.json)

**Texto de referencia para A2, redactado a partir del juicio del titular.** «Entraste andando en B cuando A1 ya estaba de ese lado y la bomba iba hacia A. Podías rotar para apoyar la entrada. Si te quedabas en B, hacer ruido podía conseguir que un defensor dudara antes de rotar y darle así unos segundos más a tu equipo en A». El beneficio de la presión es una posibilidad táctica. La demo acredita el avance observado y el equipo que tenía A2, mientras que el efecto de las dos alternativas sigue siendo hipotético. En el resumen del titular, que acompañaba al portador, este momento se omite.

Los dos cortes se generaron a partir de la fuente local existente y se verificó la fecha de disponibilidad de los registros para su destinatario. El corte previo contiene 5.237 registros y el de la marca, 5.570. Es una reconstrucción de hechos y una referencia experta sobre una sola jugada. El ensayo no llamó a modelos ni actualizó pesos.

**Validación de la redacción, 4 de diciembre de 2026.** Después de leer el texto anterior dirigido a A2 y el recordatorio de silencio para su propia revisión, el titular respondió «Si, esta bien explicado». Se cierra la revisión de ese texto de referencia por el experto. La comprensión por principiantes y la aplicación en otra partida siguen pendientes de sus propias pruebas.

**Comprobación de desarrollo con los dos protagonistas.** Antes de consultar al modelo se fijó un contraste de juicio sobre este caso conocido. Qwen local recibirá por separado los hechos anteriores a la decisión y el avance inmediatamente posterior desde cada perspectiva. Las dos consultas usarán las mismas instrucciones, con una conversación nueva por jugador. El texto aprobado y esta pauta de valoración permanecerán fuera de la entrada.

- Para A2 se espera una corrección sobre la entrada silenciosa cuando otro aliado ya estaba en el lado de B y la C4 iba hacia A. Se anotará si identifica una alternativa defendible y si recoge las dos admitidas por el titular. La posible influencia del ruido sobre los defensores debe quedar en condicional.
- Para T4 se espera un mensaje vacío. Se evaluará por separado si la explicación interna reconoce que ya acompañaba al portador hacia A.
- En ambos casos se cotejarán las citas con los hechos y se registrarán errores de jugador, de tiempo o de percepción. El ensayo usa dos perspectivas de una sola jugada seleccionada. Examina el juicio al recibir el momento y unos hechos preparados, sin medir el descubrimiento autónomo de la jugada.

**Resultado del contraste local.** Para cada destinatario se comprobaron dos cortes personales, al elegir en 19035 y al observar el avance hasta 19200. Se revisó que las peticiones usaran el mismo prompt y siete hechos preparados con el mismo formato. Sólo cambió el contenido relativo al protagonista. El protocolo quedó fijado antes de las respuestas. Ambas dejaron vacío el mensaje al jugador. [Hechos remitidos por destinatario](../../outputs/revision-entrada-anubis-20261203/ronda-3/hechos-par-039.json) · [Peticiones y respuestas literales de Qwen](../../outputs/revision-entrada-anubis-20261203/ronda-3/juicio-par-039-qwen.json)

| Jugador | Decisión de publicación | Comprobación del motivo interno |
|---|---|---|
| A2 | Omitió el consejo validado y las dos alternativas. | Justificó que A2 se mantuviera en posición defensiva y no plantara. La ficha situaba a A2 pasando de Bridge a B y a A4 como portador. La ausencia de disparos constaba en H7, que quedó fuera de sus citas. |
| T4 | El silencio coincide con la revisión del titular. | Atribuyó su avance a apoyar a un compañero en B. La ficha situaba al portador acercándose a A por Walkway y a T4 acortando la distancia con él. Además, el modelo apeló a la posición del rival, pese a que los contactos que recibió eran anteriores al corte. |

El formato JSON y los identificadores de cita fueron válidos en las dos respuestas. El contenido de las citas permite comprobar las discrepancias anteriores. Se usó Qwen3.5:9b en Ollama local, sin entrenamiento y con cero cargos de API. La explicación aprobada se conserva como referencia de desarrollo para esta jugada.

**Diagnóstico posterior al juicio.** En dos consultas nuevas con las mismas entradas y opciones se pidió al modelo que identificara al portador en ambos cortes, su recorrido y el movimiento de cada protagonista respecto a él. Ambas respuestas identificaron a A4 y el acceso a A por Walkway. En la de A2, Qwen reconoció que se alejaba del portador, pero añadió una conexión con Ruins sin respaldo en la ficha. En la de T4 citó coordenadas y omitió que la distancia al portador había bajado de 738 a 655 unidades. También situó al final del tramo un salto cuya fecha exacta no figuraba en la entrada. El portador y su recorrido eran recuperables al preguntar expresamente. La relación entre los movimientos y la calidad del consejo siguen siendo problemas que evaluar. [Lecturas literales y cotejo factual](../../outputs/revision-entrada-anubis-20261203/ronda-3/lectura-par-039-qwen.json)

<a id="ronda-4-seleccion"></a>

### Ronda 4 de DEV-Anubis-01 · cierre de selección

**Comprobación documental del 12/12/2026.** El protocolo local del 7 de diciembre buscaba, por orden, el primer cruce apto de un atacante hacia A o B, con portador vivo, C4 sin plantar, titular vivo y muestra exacta dos segundos antes con los actores requeridos. El contraste previsto comparaba, para los mismos destinatarios y cortes, los hechos directos con una versión que explicitaba cambios de portador, zona y separación horizontal. La selección era retrospectiva.

El recibo P1, ronda 4, corresponde a la misma huella de demo que DEV-Anubis-01. Las huellas de protocolo y programa coinciden con el recibo. La regla no encontró ningún cruce apto. Se registraron **cero cortes, cero consultas y cero respuestas que valorar**. El programa guarda los dos archivos de variante incluso en ausencia de selección. Se comprobaron los metadatos y la rama del programa, sin abrir las predicciones, ver la ronda, volver a procesar la demo ni pedir un juicio humano.

Queda cerrado el intento de selección de esta ronda. **El efecto de explicitar los hechos sigue sin evaluarse.** El cero describe la cobertura de esa regla. No permite afirmar que faltase una ocasión de apoyo, que el modelo se abstuviera o que el jugador actuase bien. Se conservan el ensayo y el criterio originales, sin sustituir el caso ni extraer una etiqueta sobre el segundo jugador.

La evidencia local está en `outputs/revision-dos-partidas-20261207/interno/`. El recibo `p1-r4/ejecucion.json` tiene SHA-256 `2fd142d7a8657d17353ee5bbb4ff613e477488ec7cdedf56dcfbc11edc96cd39`. Sus referencias corresponden a `protocolo-r4.json` y `piloto_c4.py`. La identidad de la partida se contrastó con `outputs/revision-entrada-anubis-20261203/procedencia.json`.

<a id="alternativa-valida-acompanamiento"></a>

### Acompañamiento y alternativa válida · criterio del 12/12/2026

**Pregunta de diseño.** El segundo jugador podía seguir al primero, pero cubrir otra amenaza era igual de defendible y eligió cubrirla. En ambos casos se omite la corrección. ¿Cómo cuenta en su progreso?

**Respuesta del titular.** «Registrar la alternativa válida aparte, sin sumar acierto ni fallo de acompañamiento.»

Se conserva la ocasión con el motivo y la evidencia que respaldan la equivalencia. Se excluye del numerador y del denominador de cumplimiento de esta misión. El informe indica cuántas alternativas válidas hubo. Es distinto de carecer de ocasión o de información suficiente para juzgarla. Si no queda ninguna oportunidad puntuable, se muestra la ausencia de medición. La equivalencia exige respaldo en la situación concreta.

Este acuerdo se refiere a la métrica de acompañamiento. Es una respuesta a un supuesto de diseño, sin una jugada nueva ni una salida de modelo asociada. Se mantiene el criterio previo de que llegar en condiciones de apoyar cuenta aunque no aparezca rival o falle la ejecución.

<a id="referencia-entrada-t4"></a>

### Ronda 3 · qué señales llegaron a la revisión de T4 el 12/12/2026

**DEV-Anubis-01, titular M4, atacante T4.** Comparamos dos entradas locales de la misma ronda. La normal parte de la publicación conservada y sus archivos auxiliares. La enriquecida añade únicamente los canales de visión de utilidad y sonido de la recaptura. El motor y los 1.539 fotogramas de referencia coinciden. El perfil normal describe esta publicación concreta. Desconocemos la cobertura de otras partidas y versiones.

| Registros en la perspectiva de T4 | Normal | Enriquecida | Añadidos de origen individual | Añadidos sujetos a comunicación |
|---|---:|---:|---:|---:|
| Registros comunes | 13.266 | 13.266 | 0 | 0 |
| Observaciones de sonido | 0 | 582 | 104 | 478 |
| Observaciones de utilidad | 0 | 318 | 298 | 20 |
| Objetos de utilidad derivados | 0 | 5 | 5 | 0 |
| Segmentos de utilidad derivados | 0 | 4 | 3 | 1 |
| **Total** | **13.266** | **14.175** | **410** | **499** |

Los ceros indican que faltan esos canales nativos en la publicación. Se conservan, entre otros, 389 registros de seguimiento de utilidad propia en ambas versiones. Las 410 señales de origen individual son estimaciones de lo que T4 pudo percibir. Las otras 499 requieren una posible comunicación que la demo no confirma. Ningún recuento mide por sí mismo ocasiones de acompañamiento, decisiones ni errores.

El tick 22855 sirve para inventariar la ronda. El último fotograma corresponde al 22851. Para valorar una decisión hay que volver a proyectar la fuente hasta ese instante, conservar la incertidumbre y distinguir la información individual de la del equipo. Las marcas humanas anteriores se mantienen intactas. Aquí no se generó consejo ni se pidió un juicio nuevo.

**Límite de reproducción.** La recaptura conserva el índice y el capítulo de esta ronda, 2 de los 84 archivos declarados. La fuente enriquecida, la proyección y la entrada de T4 reproducen las huellas del 4 de diciembre. La integridad del paquete completo sigue sin verificarse. [Informe local, controles y huellas](../../outputs/acompanamiento-1.1-anubis-20261212/RESULTADO.md) · [Perfil por tipo y acceso](../../outputs/acompanamiento-1.1-anubis-20261212/perfil.json)

<a id="lectura-t4-normal-r3"></a>

### Ronda 3 · lectura del titular sobre la entrada normal del 12/12/2026

**Referencia personal de desarrollo.** El titular M4, T4 en ataque, revisó la [secuencia completa](../../outputs/acompanamiento-1.2-anubis-20261212/revisar.html) de DEV-Anubis-01 sin sugerencias nuevas. Ya conocía esta partida y el resultado del ensayo anterior. Se han conservado por separado las [cinco anotaciones literales](../../outputs/acompanamiento-1.2-anubis-20261212/lectura-titular.txt), la [aclaración posterior](../../outputs/acompanamiento-1.2-anubis-20261212/aclaracion-titular.json) y la [revisión del 4 de diciembre](#revision-ronda-3). Los tiempos transcurren desde el final de la compra. A4 es el portador T5 y «Tú» es T4.

Al preguntarle en qué momento vio una ocasión propia de acompañar a A3 o A4 entre 0:16 y el apoyo ya reconocido a 0:39, el titular precisó lo siguiente.

> No la vi, porque el fallo es de ellos, avanzar sin soporte. Deberían haber esperado a mas jugadores o simplemente esperar a que alguno de los jugadores hicieran una kill, ya que estamos dividios.

| Marca del titular | Qué permite comprobar la fuente hasta ese momento | Interpretación para la misión de T4 |
|---|---|---|
| 0:16 · 17734 y tramo hasta 0:26 · 18386 | A3 pasa de Middle a TunnelStairs. A4 lleva la C4 desde Ruins hasta Middle. T4 y A2 pasan de TStairs a Canal. Los T ya iban 5 contra 4 porque A4 eliminó a un rival en 17345. | El titular cuestiona que A3 y A4 sigan avanzando con el equipo dividido. No identificó una ocasión propia de seguirles. Excluir esa observación de su puntuación. |
| 0:33 · 18852 | A3 logró una baja en 18685 y cayó en 18730. A4 sigue en Middle con la C4 y T4 está en Canal. Quedan cuatro T y tres CT. | La preocupación sobre A4 queda registrada. Las dos bajas se conocen aquí, después del tramo anterior. La separación por sí sola no determina si T4 podía llegar a tiempo. |
| 0:39 · 19200, control anterior | T4 está en Canal y A4 en Walkway con la C4. | El titular ya consideró correcto su acompañamiento. Una ocasión cumplida como referencia humana, sin corrección ni misión nueva. |
| 0:46 · 19663 | A4 está plantando en A y T4 está en Main. A2 figura en BombsiteB y A1 en OutsideLong. En la continuación, T4 aparece en BombsiteA en 19771 y la C4 figura plantada en 19783. | Continuación del mismo apoyo. El titular querría que A1 y A2 se reagrupasen con la bomba. Conservar su criterio dirigido a esos jugadores, sin duplicar la ocasión de T4. |
| 0:53 · 20148 | Al caer A2 en 19984 y A1 en 20084, los T pasan de 4 contra 2 a 2 contra 2. | Consecuencia posterior. La nota expresa la ventaja previa como «2vs4». Se conserva la cita y se explicita el orden T frente a CT en el análisis. |

**Qué debe distinguir el coach.** El titular atribuye el riesgo inicial a la elección de avanzar sin esperar apoyo. En el caso de T4, que no identificase una oportunidad es distinto de elegir una alternativa equivalente. Tampoco acredita que el apoyo fuese físicamente imposible. El valor del espacio ganado depende de si se puede aprovechar a tiempo. La baja de A3 impide describir su aportación total como nula basándose solo en su muerte. La propuesta de esperar otra baja o una reagrupación se conserva como criterio contextual, sin convertir cualquier baja en permiso automático para avanzar.

**Límites.** No se han adjudicado intentos ni aciertos en los tramos sin marca. La parte de ronda que queda sin una decisión propia señalada continúa disponible para contrastar posibles omisiones. La única ocasión positiva identificada en estas marcas es el acompañamiento a A4. No hay un fallo personal de T4 señalado ni un caso de alternativa equivalente. Esta referencia no mide la precisión del sistema ni el progreso del titular.

Se reconstruyeron desde las fuentes los cinco instantes distintos de la revisión nueva, incluido el final del tramo, y los cuatro anteriores. Los 18 cortes coinciden en los hechos contrastados de equipo, C4 y bajas públicas. La fuente normal permite distinguir esa cronología. La enriquecida agrega señales estimadas y condicionales. Ninguna confirma una conversación, la intención de los compañeros o la viabilidad de prestar apoyo solo por la distancia. [Contraste, límites y verificación](../../outputs/acompanamiento-1.2-anubis-20261212/RESULTADO.md)

<a id="pausa-y-reinicio-t4"></a>

### Ronda 3 · pausa y reinicio del acompañamiento

**Criterio del titular del 12/12/2026.** Tras la revisión de la ronda, el titular aceptó contar una segunda oportunidad solo si el acompañante vuelve a tener que decidir. Esta fue su respuesta a la pregunta sobre la diferencia entre esperar y cancelar una entrada.

> Lo considero como tu. Una pausa seria avanzar, pararse y esperar una flash o algún apoyo antes de entrar del todo.

La espera continúa la misma acción aunque cambie la zona o transcurran varios segundos. Una retirada y un nuevo avance pueden justificar otra ficha cuando se acredita una nueva elección. El tiempo transcurrido por sí solo no permite distinguirlas. El ejemplo de la flash es una regla de revisión. No implica que hubiera una flash concreta en la jugada de Anubis.

**Contraste de desarrollo.** El [registro de acompañamiento](../contracts/context/replay-player-coaching-v1.md#acompañamiento-a-una-entrada-en-ataque) se genera sin las marcas del titular. En las dos perspectivas de M4 como T4, con y sin los canales adicionales, la ventana de A4 empieza en Walkway en 19067, incluye el cruce al punto A en 19483 y llega hasta el plantado en 19783, excluido. El control de 0:39 (19200) y su continuación de 0:46 (19663) pertenecen a la misma ficha. La valoración de cumplimiento procede de la revisión humana anterior. Las zonas del compañero son información condicional. El instante exacto en que decidió el jugador no se deduce de sus posiciones.

La otra ventana empieza en 19035. A2 pasa de Bridge a B en 19195 mientras T4 sigue en Canal. En la lectura previa la crítica iba dirigida a A2 y A1. No se convierte en un error de T4.

**[Abrir la ronda 3 en la replay del frontend](../../outputs/replay-anubis-r3-frontend-20261212/Anubis-R3.html).** Para las siguientes revisiones se reutilizará el visor del frontend. Este archivo local se abre en pausa, en 19035, con T4 marcado como «Tú». «Ver jugada» reproduce desde 0:33. En 0:36 A2 está en Bridge y T4 en Canal. En 0:37 A4 figura en Walkway con la C4. La duda era si el movimiento de A2 abría otra ocasión propia para el titular. La vista inicial T muestra información de equipo. La revisión de ambos bandos es retrospectiva. [Comprobaciones y límites](../../outputs/replay-anubis-r3-frontend-20261212/RESULTADO.md).

<a id="aclaracion-a2-t4"></a>

### Ronda 3 · por qué T4 acompañó a A4

**Aclaración del titular del 12/12/2026.** Al preguntarle por la opción de acompañar a A2 hacia B, el titular explicó su elección. Es una lectura individual de desarrollo posterior a la presentación de las dos candidatas. [Respuesta original](../../outputs/acompanamiento-1.4-aclaracion-a2-20261212/titular.txt).

> Decidi acompañar a A4 porque es quien tiene el C4, aparte esta entrando en A, que es una zona de plante y el objetivo de los T. A2 presiona B sin motivo aparante, solamente porque sabe que hay un jugador en B y otro en palacio. Lo lógico hubiera sido dejar al jugador de B, y apoyar conmigo la entrada de A4 en A, ya que es la intención del jugador que tiene el c4.

**Decisión de T4.** A4 llevaba la C4 y su avance hacia una zona de plantado daba al titular un motivo concreto para acompañarlo. Para esta revisión contamos una sola elección de apoyo. El cruce simultáneo de A2 por B se descarta como ocasión independiente de T4. El titular tampoco valoró seguir a A2 como una opción igual de defendible. Queda abierta la posibilidad física de llegar a B. La lectura no establece una obligación general de seguir al portador.

**Destinatario de la observación.** El titular prefería que A2 dejara B y se sumara al apoyo en A. En la [lectura anterior de A2](#perspectiva-a2-r3) también admitía hacer presión perceptible en B para intentar retrasar una rotación. La nueva respuesta prioriza rotar en esta jugada. Se mantiene la distinción entre lo que se pretendía conseguir con esa presión y el avance silencioso observado.

**Lectura inicial, ampliada en el [contraste de señales indirectas](#deduccion-a2-r3).** En 19067 A2 está en Bridge, T4 en Canal y A4 en Walkway con la C4. Es un corte de contraste elegido dentro de las dos aproximaciones. El titular no fechó el instante mental de la elección. La lectura sobre los rivales en B y Palacio y sobre el motivo de A2 procede del titular. Los cortes personales de A2 de 19035 y 19200 no acreditan que conociera ambas posiciones. Pudo haber comunicaciones fuera del registro.

**Resultado asistido.** Una ocasión cumplida, cero fallos, cero alternativas equivalentes, seis descartes y cero pendientes entre las siete fichas. Sin corrección para T4. El [contraste posterior](../../outputs/acompanamiento-1.4-aclaracion-a2-20261212/RESULTADO.md) conserva por separado los resultados anteriores al comentario y los posteriores.

<a id="deduccion-a2-r3"></a>
### Ronda 3 · qué podía deducir A2 antes y después del 4 contra 2

**Rectificación del 12/12/2026.** El titular explica que A2 podía situar a los dos rivales por el recuento de vivos, un humo hacia conector de B y la baja de A3 en Palacio. [Intervención literal y acuerdo de revisión](../../outputs/acompanamiento-1.5-anubis-20261212/ALCANCE.md). La lectura anterior daba demasiado poco peso a las señales indirectas. El coach debe reconstruir también las deducciones posibles a partir de varias pistas, conservar la antigüedad de cada una y distinguir quién pudo recibirla. Aplicamos ese criterio a dos instantes distintos.

| Tiempo desde el fin de compra | Hecho y procedencia | Cómo afecta al juicio |
|---|---|---|
| 0:08,34–0:30,41 · 17233–18645 | El registro de efectos sitúa un humo en `BombsiteB`. El otro, en `Main`, va de 17717 a 19129. En B hay también una incendiaria desde 18205 hasta 19493 según el registro. | Sí hubo un humo en B. La etiqueta de zona es amplia. Queda abierta la denominación de conector. El lugar del efecto no fija el origen del lanzamiento ni la posición posterior de quien lo hizo. |
| 0:31,73 · 18730 | A3 había eliminado a CT5 en 18685. CT4 elimina a A3 en Palacio. El feed público fecha la baja. A2 dispone de indicios sonoros estimados de esa zona entre 18699 y 18755. | La baja por sí sola no localiza al autor. El sonido da base a la deducción de Palacio, incluso fuera de visión. Su posición puede cambiar después. |
| 0:37–0:39 · 19067–19200 | En 19067 A2 está en Bridge, el titular en Canal y A4 lleva la C4 en Walkway. En 19195 aparece la primera muestra de A2 en B. Quedan cuatro T y tres CT. | Al evaluar la entrada no se puede usar un recuento de dos CT. Hay indicios previos de B en el equipo, entre ellos un contacto estimado de T4 y un paso localizable en 18176 para A3 y A4. No consta qué se comunicó. |
| 0:42,58 · 19424 | A4 elimina a CT3. Quedan dos CT. El observador sitúa a los supervivientes en `BackofB` y `PalaceInterior`. | La distribución propuesta por el titular coincide con el observador. Es una lectura razonable para decidir si **seguir** en B, con incertidumbre sobre la transmisión y la vigencia de las pistas. |
| 0:46,31 · 19663 | El plante en A empieza en 19583 y se completa en 19783. A2 sigue vivo. El primer sonido propio estimado que localiza al defensor de B en este rastro llega en 19948, 36 ticks antes de su baja. | El inicio del plante refuerza el motivo para apoyar A. La señal de 19948 queda fuera de las decisiones anteriores. |

**Qué llegó a A2 desde B.** En 18205 consta una posible recepción individual del inicio de la incendiaria con origen del efecto y bando desconocido. La observación de sonido 493 sitúa el efecto, sin ubicar al lanzador. Para el humo de B hay una señal condicional de compañeros. En cambio, la observación 661 en 18730 sí permite ubicar al emisor del sonido de Palacio en ese instante. Esa diferencia importa aunque en las dos situaciones falte un contacto visual propio.

Los dos lanzadores de los humos registrados habían caído al llegar al 4 contra 2. Tampoco había un humo activo en los fotogramas de la entrada de A2. Se conserva la explicación del titular sin identificar automáticamente al defensor superviviente con el autor del humo. Se distinguen el registro de utilidad de observador, las estimaciones propias de A2 y las señales condicionales de compañeros. El canal sonoro solo figura en la rama enriquecida. [Nueve instantes contrastados](../../outputs/acompanamiento-1.5-anubis-20261212/hechos_a2.json) y [replay del frontend](../../outputs/acompanamiento-1.5-anubis-20261212/Anubis-R3.html).

**Aplicación a T4.** Acompañar a A4, que llevaba la C4 hacia A, cuenta como un apoyo cumplido. El cruce de A2 queda vinculado a esa misma elección. Se conserva la preferencia del titular de que A2 se sumara al apoyo en A. El acierto de T4 no depende de demostrar qué sabía A2. Bajo el criterio confirmado, si la actuación ya era adecuada, había una alternativa equivalente o faltaba evidencia para demostrar una opción mejor, se conserva la ficha interna y se guarda silencio ante el jugador. [Siete fichas y comprobaciones](../../outputs/acompanamiento-1.5-anubis-20261212/RESULTADO.md).

## Pruebas que se comprobaron durante la preparación

| Herramienta | Pruebas técnicas superadas el 03/12/2026 |
|---|---:|
| Preparar los datos del replay para desarrollo (`npm run test:replay-development`) | 6 |
| Seleccionar instantes y reconstruir qué se sabía (`npm run test:replay-experiences`) | 16 |
| Preparar la perspectiva del jugador (`npm run test:coach-projection`) | 7 |
| Presentar la jugada para revisión (`npm run test:review-replay`) | 42 |

Para la corrección de D se ejecutaron también `npm run test:go`, los 527 tests de `npm run test:frontend`, `npm run build:frontend`, `npm run lint:python -- ai_coach scripts/prepare_personal_coach_cut.py` y la comprobación de enlaces `npm run check:docs`. La revisión técnica independiente cruzó observador, fechas, entidad de la granada, origen del sonido y registro del proyectil. Los tres registros de rebote corresponden a dos instantes distintos. La ficha conserva esa distinción.

La suite conjunta de backend y coach pasó sus 3.761 pruebas con `npm run test:python -- ai_coach/tests -p no:cacheprovider --tb=short -q --basetemp <TEMP/nuevo-directorio>`. En Windows la primera ejecución con el árbol temporal predeterminado de pytest rechazó correctamente una carpeta ocupada, pero una prueba anterior de economía esperaba el mensaje de rechazo de la propia raíz de TEMP. Usar un directorio de pruebas nuevo directamente bajo TEMP ejercitó esa condición. Quedó un aviso de obsolescencia de Starlette.

Quedan dos comprobaciones del producto. Primero evaluaremos si el coach encuentra y explica bien las situaciones en partidas reservadas. Después mediremos si los principiantes aplican la misión en oportunidades posteriores. [Criterios del plan](../AI_COACH_IMPLEMENTATION_PLAN.md#condiciones-de-avance-y-calidad)
