# Fragmento de hipótesis con referencias acotadas, v2

Estado: consumidor experimental del intérprete. Implementación mantenida:
`ai_coach/interpretation/replay_hypothesis_contract.py`.
ID: `stratai.replay_hypothesis_fragment@2`.

Este contrato corrige la discrepancia entre el límite de doce referencias distintas
y su esquema de generación. No cambia los hechos Go, capacidades elegibles o la
rúbrica táctica; tampoco acredita aprendizaje o verdad semántica.

Cada H1 selecciona `references`: entre uno y doce `atom_id` únicos del catálogo
completo entregado, no sólo de los hechos actuales. `support` y los items de
`counterevidence` conservan grupos de referencias y su `relevance` literal; sus
`reference_indices` identifican posiciones de ese pool desde cero.
`explained_reference_indices` identifica los hechos de apoyo que interpreta la
lectura. El mismo átomo puede participar en varios enlaces o en ambos roles.

La unión de las referencias usadas nunca puede exceder doce porque todas salen
del mismo pool acotado. El esquema valida sus miembros y cardinalidad; el binder
valida además índices existentes, enteros estrictos y hechos explicados incluidos
en el soporte. Un rechazo no recorta o sustituye fuentes ni reescribe la prosa.
Las reglas anteriores de abstención, estado de contraevidencia y alcance se
conservan. Un pool vacío sólo es válido en la rama de abstención sin H1.

La expansión al consumidor anterior devuelve `fact_ids` y `explained_fact_ids`.
Se conservan por separado los hashes del fragmento crudo, el normalizado y el
resultado compuesto. Las rutas de los campos de prosa no cambian. El consumidor
anterior sigue comprobando el límite como defensa adicional.

Las edades nativas `age_ticks`/`age_seconds` de una observación histórica se
presentan en `seconds_in_window` de su registro. No se les asigna el corte final
ni se recalculan usando una tasa supuesta. Fuente, valor, estado y fechas nativas
permanecen intactos; el formateo de una advertencia no actualiza una posición.

El runtime comprueba el hash del módulo mantenido al compilar inicialmente, en el
control fresco anterior a generar y al recomponer después. Las lecturas se cargan
a la cuota de entradas. Los paquetes históricos permanecen inmutables: las
pruebas comparativas usan un paquete nuevo vinculado a este módulo.

Pruebas: `ai_coach/tests/test_replay_hypothesis_contract.py`, más reproducciones e
integración en `outputs/stratai-interpreter-repair-comparison-20261101/`.
