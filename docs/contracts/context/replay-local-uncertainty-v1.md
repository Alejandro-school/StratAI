# Incertidumbre local con límites respaldados por la fuente

Instrumento optativo `stratai.replay_local_uncertainty@1`, adaptador `1.10.0-local.1`. Amplía la [lectura con comprobación de fundamento](replay-grounded-reading-v1.md). Estado y siguiente acción pertenecen al plan canónico. El modelo inicial y los presupuestos permanecen; los adaptadores anteriores conservan sus contratos.

## Alcance

Los campos `limits` y `missing_information` seleccionan una frase exacta de un conjunto construido desde los hechos actuales. Se sustituye la afirmación libre de ausencia por una selección de incertidumbre localizada. No es un catálogo de tácticas: `hypothesis`, alternativas compatibles, preferencia ordinal, contraevidencia y condición de cambio conservan su interpretación abierta y revisión asistida.

Si el objetivo actual está portado o caído, no se ofrece «estado del C4 desconocido». Si su posición actual no está acreditada, sí puede declararse ese límite sin borrar estado, portador o plantado pasado conocidos. El recuento rival completo desconocido no borra las muertes públicas registradas. La información de rivales ocultos desconocida no elimina contactos o señales estimadas suministrados.

## Límites disponibles y procedencia

El conjunto v1 cubre estado/posición actual del objetivo, fase desconocida, zona local no resuelta, inventario actual no acreditado por una observación indisponible o histórica, y las facetas explícitas de incertidumbre: posiciones rivales ocultas, inventario rival completo, recuento completo de vivos, visión entre muestras y patrones de rondas anteriores. Las políticas de sonido/utilidad estimados permiten declarar su límite de percepción humana. Cada frase de fuente conserva ID, ruta al campo, valor, fecha y condición de soporte.

Una frase adicional expresa el alcance del contrato: «La intención final se mantiene como inferencia, no como hecho observado». Su procedencia es el contrato, no un supuesto acontecimiento de la demo. Permite mantener una limitación interpretativa sin inventar carencias de datos. No demuestra que el jugador carezca de plan o que no se comunique.

Se ofrece una frase por campo en este incremento; el apartado factual de incertidumbre mantiene todos sus hechos obligatorios. El conjunto no pretende enumerar toda carencia posible. Los límites no se generan desde muestras históricas ni se inventan a partir de consultas rechazadas. El historial sigue siendo consultable causalmente con sus límites originales.

## Control y garantías

El esquema valida la selección antes de iniciar la comprobación semántica. Así, una frase ajena al conjunto no puede aprobarse en esos dos campos aunque el modelo pretendiera marcarla como respaldada. La comprobación posterior recibe el límite elegido y su procedencia. El recibo final incluye las selecciones; alterarlas rompe su reconstrucción y reproducción causal.

Esta protección abarca **sólo `limits` y `missing_information`**. La prosa de hipótesis y condiciones de cambio puede todavía contener errores factuales; el mismo Qwen los revisa y puede equivocarse. Se conserva `contextual_factual_integrity=not_mechanically_established` y toda interpretación como `unverified_model_inference`. Un límite correctamente seleccionado no acredita la pertinencia táctica de la hipótesis ni su probabilidad.

La aceptación experta de W01 conserva preparación de entrada B, presión y espera de coordinación como compatibles, con el C4 detrás. No se introduce esa respuesta como etiqueta obligatoria ni como referencia de evaluación independiente. Una distribución espacial no determina automáticamente una intención. Comparación de acciones, probabilidades calibradas y entrenamiento continúan fuera del incremento.
