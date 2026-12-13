# Cómo valorar una jugada desde la replay

**Unidad de revisión.** Un jugador, un instante anterior a la decisión y una pregunta de juego. Guardar ronda y tick, lado, lo que el jugador podía conocer, la respuesta que se le mostró y la valoración humana con razón, alternativas y dudas. Distinguir la perspectiva del revisor, si conocía el desenlace y cuándo se aclaró un comentario. Una corrección conserva el original. IC101 admite la revisión individual en desarrollo.

## Interpretar y valorar

- **Conocimiento y secuencia (IC27, IC31, IC39, IC54, IC100).** Usar todo lo disponible hasta el corte. Distinguir observación propia, información que un compañero podía transmitir, deducción y dato de analista. Conservar fuente, antigüedad, incertidumbre y último lugar conocido. El arma de una baja y la posición fechada pueden cambiar la lectura. Una posición posterior necesita una nueva señal. Excluir una ronda de cuchillos cuando esté acreditada y registrar la exclusión.
- **Utilidad, sonido y espacio (IC56, IC62, IC64, IC67–72).** La utilidad propia puede conocerse fuera de vista. Tres lanzamientos acreditados del mismo tipo en hasta cinco segundos sustentan la deducción acordada para HE, humo y molotov/incendiaria. Flashes quedan fuera. Aplicar alcance sonoro en 3D, perfil y atribución al actor u objeto. Para un CT localizable por una señal admitida se puede entregar su posición fechada. La utilidad inicial habitual, por sí sola, sustenta poco una lectura de reacción. En B Apps cuenta el tramo del paso junto al punto 2 hasta la salida junto al 3. Dos o tres adelantados pueden respaldar ataque con otras opciones abiertas.
- **Plan colectivo (C026–028, IC79, IC97, IC102–105).** Para reagruparse, entrar, pausar o abortar, explicar cómo han cambiado el tiempo, la distribución, el apoyo y la información del equipo. El ejemplo «dos en A y tres en B» exige acreditar que el equipo podía saberlo. Un C4 en el suelo puede haberse dejado para ocultarlo. Hacen falta más hechos para explicar el motivo. Una interpretación completa puede bastar. Expresar alternativas defendibles en términos de juego y dejar los identificadores técnicos en el detalle de fuentes.
- **Valor personal (IC98, IC109–118).** Elegir una conducta útil para ese jugador. Una frecuencia profesional o un desenlace favorable necesitan contexto comparable, soporte y calibración antes de estimar probabilidades. La opinión experta puede admitir varias acciones. En el ejemplo A04 el usuario descartó una corrección en inferioridad con pistola y sin C4 por falta de una alternativa útil. En C004 fijó M7 durante toda la partida, aceptó rondas sin corrección y un máximo de tres prioridades. Eligió «Gastar demasiado tiempo sin generar presión» como primera decisión silenciosa. La pregunta del jugador es qué pudo hacer mejor en ese momento. Conservar también aciertos, equivalencias y abstenciones.

Las excepciones y casos completos están en la [rúbrica de apoyo](AI_COACH_ENTRY_SUPPORT_REVIEW_RUBRIC.md), el [alcance de granadas](AI_COACH_GRENADE_INFORMATION_SCOPE_v0.2.md), el [de sonido](AI_COACH_SOUND_INFORMATION_SCOPE_v0.2.md), el [de B Apps](AI_COACH_ATTACK_DEPTH_SCOPE_v0.1.md) y el [criterio de suficiencia contextual](../AI_COACH_CONTEXTUAL_REPRESENTATION_CRITERION.md).

## Matices de las anotaciones individuales

| Caso | Criterio experto conservado |
|---|---|
| C001, elegir un duelo | Valorar qué aporta al plan. Buscar un duelo en larga con el equipo en medio puede dejarlo en inferioridad sin generar un beneficio. |
| C004–005, recarga y cambio de arma | Baja prioridad habitual. Puede importar quedarse sin balas en pleno duelo e intentar recargar pudiendo usar la secundaria. El cambio de arma merece atención personal si se repite. Acreditar inventario, munición y tiempo antes de aconsejarlo. |
| C006 y C008, mira y varias amenazas | La altura de la cabeza es referencia al avanzar. En inferioridad frente a dos rivales, interesa revisar la cobertura y el impacto posible antes de puntuar la transferencia de mira. |
| C013, asomar | Una granada de apoyo de un compañero puede cambiar cuándo conviene asomar. Comprobar si el jugador podía contar con ese apoyo. |
| C053, continuar o cancelar plantado | Prioridad baja. Un amago en un 1v1 sin información admite varias lecturas. Perder al compañero que cubre cambia la decisión. |

**Procedencia.** El cuaderno final recoge 75 casuísticas valoradas (71 «De acuerdo» y cuatro «Matizar»), 118 entradas de contexto, fichas y respuestas Q1. Hay propuestas e hipótesis pendientes además de acuerdos. Los 42 parámetros y los catálogos describen qué examinar. Un asentimiento al diseño no etiqueta jugadas ni acredita un detector. Las tres notas humanas de R3 (IC106–108), su aclaración sobre T3 y la valoración posterior sin corrección de M7 (IC114) se conservan con su exposición original. [Anotaciones originales v90](../archive/ai-coach/StratAI_Plan_del_coach_v90.xlsx) · [Respuestas Q1](../evidence/AI_COACH_Q1_EXPERT_RESPONSES_2026-09-17.json) · [Revisión de R3](../../outputs/stratai-human-round-review-received-20261105/RESULTADO.md).

## C004, ronda 3 · decisión de T3 a 0:41

**Lectura del usuario, 26/11/2026.** Tras ver las dos pausas, el usuario sitúa tres CT alrededor de A (conector, jungla y A), el C4 caído en T spawn, T4 controlando medio y T2 disponible para entrar en B. Su alternativa para T3 es recuperar el C4 y apoyar a T2 en B mientras T4 retrasa las rotaciones. «Siempre hay que basarse en las % de ganar la ronda». En este caso estima que B ofrece mejores opciones que insistir en A. En el segundo corte T3 ya está muerto.

**Qué se puede evaluar.** En el tick 21.644, contrastar la decisión que T3 tomó realmente con esa alternativa, el tiempo y recorrido disponibles y la información que le era atribuible. La auditoría conserva señales de tres emisores recientes en el entorno de A y posibles receptores. La menor resistencia en B es una inferencia táctica. El caso admite comparar opciones según su contribución a ganar la ronda sin asignar un porcentaje numérico. La baja en 21.939 delimita la ventana de decisión. [Evidencia por señal y corte](../../outputs/stratai-human-round-review-received-20261105/RESULTADO.md).

**Referencia para comprobar la detección.** En el ensayo individual del 10/11, Luna recibió la ronda desde la perspectiva de T3 y devolvió cero momentos y cero recomendaciones. En la prueba de detección, el coach recibe la partida y el jugador. El instante experto y la alternativa quedan del lado de la revisión. Se contrasta qué oportunidades encontró, cuáles pasó por alto, qué marcó como error sin fundamento y qué abstenciones estaban justificadas. Este caso de desarrollo conserva tanto la alternativa propuesta como la valoración previa del usuario que admitía dejar la ronda sin corrección. [Respuesta original del modelo](../../outputs/stratai-player-transport-20261110/run-v1/discovery/response-content.txt).

**Contraste ciego del 27/11/2026.** En la celda que contiene 21.644, Luna eligió 21.580. T3 seguía en Palacio tras un contacto y un disparo propios. Luna mencionó el C4 caído y marcó las cinco celdas de R3. Entre sus motivos no apareció la alternativa experta completa de recuperar el C4 y apoyar a T2 en B. R3 quedó fuera de la selección global de los dos juicios finales. Esta comparación conserva la distinción entre localizar el momento y saber aconsejar al jugador. [Cinco lecturas de R3](../../outputs/stratai-luna-tempo-20261126/run/S-R03-R04/validated.json) · [Contraste con la replay](../../outputs/stratai-luna-tempo-20261126/RESULTADO.md).

## C004 · qué jugadas llevar al jugador

**Revisión del 28/11/2026.** El usuario vio en el radar los diez segundos previos a los tres cortes de M7 en el bando T, junto con la lectura de Luna. Entre estas tres jugadas eligió únicamente R3 para el coaching personal. La revisión usa ejemplos de desarrollo ya conocidos. [Replay revisada](../../outputs/stratai-luna-tempo-20261126/visual/visor.html) · [Selección y juicios del ensayo](../../outputs/stratai-luna-tempo-20261126/RESULTADO.md).

| Corte | Lectura experta y prioridad |
|---|---|
| R3 · 21.644 | **Mostrar.** M7 podía cambiar el plan desde Palacio. El usuario reafirma la rotación para recoger el C4 y apoyar a T2 en B, con T4 en medio. Explicar qué señales hacían preferible ese apoyo y qué información dependía de los compañeros. Es la oportunidad que el usuario quiere discutir. Para etiquetar la acción real como error sigue haciendo falta contrastarla con la alternativa en ese corte. |
| R8 · 54.084 | **Omitir del resumen.** AWP, 35 s, solo contra tres y C4 lejos. La conducta de M7 en T spawn es compatible con guardar el arma. El usuario la considera normal y descarta la corrección de Luna de salir a por el C4. Las posiciones acreditan movimiento dentro de la zona. La intención de guardar es una lectura experta. |
| R11 · 74.297 | **Omitir del resumen.** Con el AWP, el C4 caído y un 1 contra 4, el usuario recomendaría guardar. Ninguna observación revisada justifica darle una de las prioridades de la partida. El juicio de Luna sobre cubrir o rotar también falló el control de citas. |

Conservar las guardadas como ejemplos de esperas justificadas. Para destacar una jugada, identificar qué podía hacer el jugador con lo que sabía y qué ganaría al revisarla, incluida una buena decisión que merezca repetir. Una bomba caída o la inferioridad por sí solas no determinan la prioridad. Las dos guardadas se valoraron en sus circunstancias concretas.

### Qué contar sobre el recorrido

**Revisión del usuario, 29/11/2026.** Las distancias y la búsqueda de una «ruta perfecta» ocupaban demasiado espacio en las revisiones. Usar el movimiento para comprobar qué hizo el jugador. Dejar las cifras en el detalle de evidencia. La explicación al jugador debe aclarar la decisión con valor para la ronda.

En R3 interesa para qué rotar: recuperar el C4 y apoyar a T2 en B mientras T4 puede frenar rotaciones. En R8 y R11 interesa si tenía sentido conservar el AWP. Una guardada rutinaria puede quedar fuera del resumen. Un rodeo, por sí solo, tampoco acredita un error.

El usuario señaló el retake CT como posible excepción. Si elegir por dónde entrar cambia el apoyo disponible, la exposición o el tiempo para desactivar, explicar esa diferencia con lo que el CT podía saber. Pueden existir varias entradas defendibles. Este criterio no añade un juicio experto sobre el retake concreto de R17. [Jugadas revisadas](../../outputs/stratai-luna-prioridades-20261128/jugadas.html)
