# Documentación de StratAI

Este es el punto de entrada a la documentación. Para instalar y arrancar, usa el [README principal](../README.md); para incorporarte al trabajo, la [guía de incorporación](getting-started.md).

## Qué leer y en qué orden

| Pregunta | Documento |
|---|---|
| ¿Qué producto queremos construir y qué debe cumplir? | [Definición del producto](AI_COACH_PRODUCT_DEFINITION.md) |
| ¿Qué existe, qué falta y cuál es el siguiente trabajo? | [Plan de implementación](AI_COACH_IMPLEMENTATION_PLAN.md) |
| ¿Cómo preparar, implementar, comprobar y cerrar ese trabajo? | [Procedimiento de desarrollo y validación](operations/ai-coach-development-workflow.md) |
| ¿Qué datos y límites debe respetar? | [Contrato de capacidades y datos](AI_COACH_CAPABILITY_AND_DATA_CONTRACT.md) |
| ¿Cómo se reparten hechos, especialistas y coordinador? | [Arquitectura del coach](ai-coach/AI_COACH_MODEL_ARCHITECTURE.md) |
| ¿Dónde está cada parte del código? | [Mapa del repositorio](repository-structure.md) |

El plan es la única fuente de estado, prioridades y siguiente acción. La arquitectura describe el diseño; una capacidad descrita no se considera implementada. El procedimiento explica cómo trabajar y conserva la [revisión experta por fase](AI_COACH_IMPLEMENTATION_PLAN.md#forma-de-trabajo-por-fase).

## Flujo para retomar el proyecto

| Qué necesitas | Dónde encontrarlo |
|---|---|
| Entender qué debería recibir un jugador al abrir su replay | [Definición validada del producto](AI_COACH_PRODUCT_DEFINITION.md#1-decisión-de-producto) |
| Saber qué preparar y qué decisión tomaremos con ese material | [Primera entrega para revisión experta](AI_COACH_IMPLEMENTATION_PLAN.md#primera-entrega-para-revisión-experta) |
| Preparar la revisión de una jugada nueva con el responsable de producto | [Ficha de alcance y criterios](operations/ai-coach-development-workflow.md#2-ficha-mínima-antes-de-implementar-o-experimentar) |
| Consultar una prueba anterior de Mirage o una respuesta de Luna | [Archivo del coach](archive/ai-coach/README.md) y [entregables originales](../outputs/README.md) |

Para trabajar en el repositorio, consulta también [AGENTS.md](../AGENTS.md). Al preparar el banco de la primera entrega, registra la procedencia de las nuevas demos y separa las partidas de desarrollo de las que servirán para evaluar el coach. Las jugadas ya comentadas tienen exposición previa y se conservan con sus revisiones originales.

## Profundizar por responsabilidad

| Área | Entrada |
|---|---|
| Diseño, criterios aceptados y dependencias del coach | [Índice del AI Coach](ai-coach/README.md) |
| Interfaces y datos por dominio | [Índice de contratos](contracts/README.md) |
| Desarrollo, validación y configuración de servicios | [Operación](operations/README.md) |
| Formatos y localización de rutas antiguas | [Referencias técnicas](references/README.md) |
| Decisiones, propuestas e informes anteriores | [Archivo documental](archive/README.md) |
| Recibos de ejecuciones | [Evidencias máquina](evidence/) |
| Revisiones originales y entregables históricos | [Guía de outputs](../outputs/README.md) |

El [catálogo máquina](../ai_coach/contracts/capability_catalog.json) mantiene IDs y referencias para software. El [contrato canónico 3.8](canonical-export-schema-v3.8.md) describe los bundles publicados. Ambos se consultan desde el índice de contratos y conservan sus rutas.

## Mantener el orden

- Una fuente para cada responsabilidad: producto, estado en el plan, contratos y procedimiento. Los índices enlazan; no copian el backlog.
- Diseño y criterios reutilizables en `ai-coach/`; contratos en `contracts/`; procedimientos en `operations/`.
- Propuestas sustituidas, instrumentos ya utilizados e informes fechados en `archive/`, con su alcance histórico explícito.
- Recibos y entregables conservados en `evidence/` y `outputs/`; archivar una guía no borra sus datos ni cierra su fase.
- Antes de mover una ruta, revisar consumidores y actualizar enlaces y el [mapa de traslados](references/document-locations.json). Las rutas consumidas por software se conservan.
- Ejecutar `npm run check:docs` y revisar anclas y contenido afectados. El chequeo no cubre URLs externas ni copias históricas de outputs.
