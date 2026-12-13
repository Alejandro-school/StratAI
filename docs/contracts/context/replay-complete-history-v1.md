# Historia causal completa para revisión de rondas

`stratai.team_replay_projection@14` añade el modo opt-in `completeHistory:true`
al proyector de equipo. Requiere habilitar información visual, utilidad, sonido
y conocimiento disponible. Declara `history_policy:all_admitted_observations`.
Sin esa opción se conserva la salida habitual, incluida@13, y el visor no
solicita automáticamente el modo nuevo.

## Información temporal

@13mantiene estados actuales/últimos informes por observador, canal, contacto
o región. Sus frames propios completos no acreditan una historia completa de
señales: observaciones antes admitidas pueden desaparecer del estado final.
@14conserva todos los registros admitidos hasta el corte, también los
supersedidos, en observations y las referencias por receptor de visión, sonido
y utilidad. No modifica los filtros de admisión, la atribución de fuentes,
la disponibilidad, la recepción posible o la incertidumbre.

Contacts/objects/segments y el frame actual conservan el significado del modo
habitual: una observación antigua no se promueve a posición actual. Las listas
históricas no son un censo de enemigos vivos ni prueba de comunicación real.

Los frames históricos de@14contienen el snapshot causal de jugadores, C4,
reloj y utilidad propia/disparos al tick nativo. Incluyen contactos enemigos
visibles admitidos sin sus recursos privados y tracking propio fuera de visión.
Se calculan con el mismo proyector causal habitual, con caché por frame. No se
copian todos los jugadores omniscientes del export ni se redondea el reloj
nativo. Los marcadores derivados se conservan por sus ledgers, sin repetirlos
como nuevas observaciones. Cada prefijo se contrasta frente a la fuente sin
registros futuros; el frame actual permanece idéntico al modo habitual.

La [presentación factual@1](replay-coach-evidence-v1.md) admite13y14; sólo14con
la política expresa acredita esta historia de observaciones. Su reversión
mantiene los valores del productor correspondiente, no añade información que
ese productor no había publicado.

## Representación del ensayo de rondas

El consumidor experimental puede usar `stratai.lossless_coach_packet@1`:
diferencias de frames, parches de arrays y columnas de observaciones con
constantes y ausencia distinta de null. Debe reconstruir exactamente cada valor,
fecha, orden e identidad del contexto preparado, sin selección o muestreo.

Los nombres E#/R# son locales a cada petición; el código conserva IDs estables,
referencias originales y sus hashes en bindings locales, revierte por ruta y
resuelve cada cita. No permiten unir casos por el mismo número ni convertir
contactos sonoros, regiones u objetos en personas. Las causas/contextos de un
corte no se completan con información de otro posterior.

El descubrimiento puede ser retrospectivo sobre la ronda completa. Sus motivos
no pasan a los juicios aislados, que reciben exclusivamente su prefijo causal.
El ranking posterior es retrospectivo y no acredita recomendación anticipada.
Las capacidades y su estado se consultan en el plan, no por existir estos
contratos. Validación de datos/citas no demuestra calidad de recomendaciones.
