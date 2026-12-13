# Integración temporal de acontecimientos @1

Instrumento optativo `stratai.replay_temporal_context@1`, adaptador local `1.11.0-local.1`.
Extiende incertidumbre local @1; versiones anteriores, Qwen, presupuestos y protocolos
de consulta se conservan. No activa recomendaciones ni probabilidades calibradas.

El contexto completo se entrega mediante el mismo formato reversible @3. El resumen
duplicado reemplaza el índice de acontecimientos y el feed separado por una tabla
cronológica de muertes, kills y acontecimientos C4 ya entregados. Cada fila conserva
ID, fecha, estatus, acción, sujeto y campos concretos: bando de la muerte; víctima,
autor, bandos y arma del feed público; estado/fase del acontecimiento C4. Los originales
íntegros siguen disponibles. Una muerte simulada y su kill público son fuentes
distintas; sus filas no cuentan personas adicionales.

Las relaciones muerte/plantado comparan exclusivamente fechas de acontecimientos
entregados. Se distinguen antes, después y misma fecha, sin orden entre filas
simultáneas. Sólo un `bomb_plant` completado sirve de referencia; un intento no lo
sustituye. No se deriva recepción humana, cobertura, ruta, eficacia, intención ni
causa de victoria. `resolved` y `ended` no borran un plantado ni una muerte anteriores.
Los filtros causales de entrada rechazan acontecimientos futuros antes del resumen.

La evolución factual incluye obligatoriamente los acontecimientos de esas familias,
con las descripciones canónicas y los valores originales. El modelo puede seleccionar
otros antecedentes. La verificación reconstruye el texto protegido y rechaza cambios;
el recibo conserva la cronología y las relaciones calculadas. Se comprueban contra
eventos reales y ticks nativos en una demo aislada.

El prompt de redacción y el de auditoría se conservan sin cambios. La interpretación
sigue abierta: varias hipótesis compatibles y límites locales. El auditor usa el
mismo modelo y puede equivocarse; `unverified_model_inference` y
`contextual_factual_integrity=not_mechanically_established` siguen vigentes. La tabla
y la evolución protegida aseguran procedencia y orden, no comprensión táctica.
