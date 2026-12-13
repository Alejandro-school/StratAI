# Entregables y evidencia de trabajo

Esta carpeta conserva resultados fechados: revisiones expertas, workbooks, informes, inventarios, datos preparados y herramientas usadas en ejecuciones concretas. El código mantenido del producto se localiza desde el [mapa del repositorio](../docs/repository-structure.md).

Los artefactos locales quedan excluidos de Git y de las búsquedas e indexación
habituales; esta guía permanece visible. Para investigar evidencia usa su ruta
explícita con `rg --no-ignore`. Las exclusiones no eliminan archivos ni sustituyen
una copia de seguridad. La [limpieza del 16/11](workspace-cleanup-20261116/RESULTADO.md)
registra los traslados de revisiones sueltas y capturas, con hashes verificables.

## Cómo consultar estos resultados

Empieza por el [plan canónico](../docs/AI_COACH_IMPLEMENTATION_PLAN.md), que enlaza la evidencia pertinente. El nombre o la fecha de una carpeta no determina qué versión sigue vigente. Los registros de `docs/evidence/` describen el alcance de cada ejecución y sus condiciones de retención.

Los scripts `close.py`, `verify_*.py` y similares dentro de una entrega son herramientas de esa ejecución. Pueden contener rutas, supuestos o efectos específicos; no son una interfaz de desarrollo general ni deben ejecutarse como paso de incorporación.

El cuaderno entregado en `stratai-coach-route-20261126/StratAI_Plan_del_coach_v90.xlsx` se conserva byte a byte en el [archivo de revisión v90](../docs/archive/ai-coach/StratAI_Plan_del_coach_v90.xlsx). El [inventario](roadmap-cleanup-20261126/workbook-inventory.json) identifica la procedencia y el SHA-256.

El 3 de diciembre de 2026 se retiraron de tres experimentos los pesos y proyectores locales, incluida una descarga parcial. Para reproducirlos se requieren los binarios exactos identificados en los recibos de [Qwen 27B](stratai-e2-b5-d11-model-comparison-20261026/acquisition-result.json), [35B Q3](stratai-e2-b5-d11-local-repair-20261027/acquisition-result.json) y [35B Q4](stratai-e2-b5-d11-moe35-q4-20261027/recovered-package/acquisition-result.json). Los informes, las configuraciones y los resultados siguen en cada entrega.

Para repetir la [verificación de seguridad del 15 de octubre](security-fixes-2026-10-15/run_checks.py), hay que extraer la distribución de Node del ZIP conservado y reconstruir el entorno auxiliar de Python. La limpieza retiró esas dos instalaciones locales.

## Conservación y ubicación

- Conserva las versiones previas de workbooks, lecturas expertas, predicciones, inventarios y salidas retenidas.
- Guarda un nuevo entregable en su carpeta identificable; evita mezclarlo con el código de los servicios.
- Coloca herramientas reutilizables en el módulo propietario, con sus pruebas e instrucciones.
- Usa `.cache/` para trabajo auxiliar regenerable. Las salidas de smoke siguen las reglas de TEMP aislado y retención de [AGENTS.md](../AGENTS.md).

No se han fusionado `output/` y `outputs/`: sus rutas existentes forman parte de referencias previas. [output/](../output/README.md) identifica la ubicación heredada de capturas.

La reorganización documental del 05/10/2026 conserva estos archivos sin reescribir sus hashes ni sus rutas históricas. Para localizar un documento trasladado desde `docs/`, consulta el [mapa de ubicaciones](../docs/references/document-locations.json). Los comandos y copias de documentos de una entrega siguen describiendo su ejecución original; no equivalen a la documentación vigente.
