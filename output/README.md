# Capturas locales

Ubicación heredada de las capturas de navegador en `playwright/`. Esa subcarpeta está excluida de Git. Los entregables y las revisiones conservadas se explican en [outputs/](../outputs/README.md).

Para nuevo trabajo auxiliar regenerable utiliza `.cache/`. Conserva las rutas citadas en evidencias anteriores y las salidas sujetas a retención. No trates una carpeta como prescindible sólo porque contenga resultados generados.

El 3 de diciembre de 2026 se retiraron la compilación local de la previsualización y trece variantes intermedias de Mirage. Para volver a generar la previsualización desde la raíz, ejecuta `npm --prefix frontend run build -- --config landing-world.vite.config.js`. Los datos originales del mapa, los modelos que usan las comprobaciones y los resultados de las pruebas siguen disponibles. [Guía de la landing](../frontend/src/features/landing-world/README.md)
