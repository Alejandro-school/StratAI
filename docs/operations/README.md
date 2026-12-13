# Desarrollo, operación y validación

La instalación y el arranque se mantienen en el [README principal](../../README.md). Para desarrollar el coach, empezar por el procedimiento; las demás guías se consultan cuando el cambio las necesita.

## Procedimientos de uso habitual

| Trabajo | Guía |
|---|---|
| Preparar, desarrollar, evaluar y cerrar una entrega | [Procedimiento del AI Coach](ai-coach-development-workflow.md) |
| Verificar un productor con una demo aprobada aislada | [Validación real del AI Coach](ai-coach-validation.md) |
| Configurar acceso, servicios y despliegue | [Configuración de seguridad](security-configuration.md) |
| Validar fixtures e invariantes del parser/export | [Corpus golden de contratos](golden-corpus.md) |
| Localizar comandos mantenidos y parámetros | [Scripts del servicio Go](../../backend/go-service/scripts/README.md) |

## Protocolos para operaciones concretas

| Operación | Referencia y alcance |
|---|---|
| Publicación, recuperación o rollback de exports | [Publicación canónica](canonical-publication-rollback.md); comprobar la versión y el lote autorizado. |

La consulta de una guía no autoriza reprocesar el corpus, adquirir demos, entrenar o publicar. La validación aislada y la publicación tienen destinos distintos; aplicar el [plan](../AI_COACH_IMPLEMENTATION_PLAN.md) y [AGENTS.md](../../AGENTS.md).

Los [informes de seguridad](../archive/security/README.md) conservan resultados y pendientes de sus fechas. La guía de configuración no los presenta como verificaciones actuales ni cierra los que quedaron pendientes.
