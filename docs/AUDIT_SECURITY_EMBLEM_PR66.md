# Auditoría de la Central de Seguridad

**Base** · Argus v3.8.0, commit `21fdfe5`
**Rama** · `codex/fix-lite-console-centering`
**Versión** · v3.8.1

**Entrega** · [PR #66](https://github.com/Chrisalvir1/Argus/pull/66)

## Cambios

| Archivo | Resultado |
| --- | --- |
| `ConsoleBalance.css` | El SVG ocupa su viewport completo. Antes heredaba un máximo de 220 px y quedaba anclado en la esquina. Los dos renderizadores comparten el centro de la cuadrícula en escritorio y móvil. |
| `SecurityShield.tsx` | Si «Efectos 3D» está activo, el componente carga Three.js. Usa el núcleo con perspectiva CSS cuando falla WebGL al iniciar, se pierde el contexto o falla la carga del módulo. El SVG conserva los colores y controles de zona. |
| `SecurityConsole.css` | El respaldo combina inclinación en perspectiva con un anillo giratorio. La pausa por foco se limita al foco visible de teclado, para evitar que un toque que deje el foco en una zona detenga la animación. |
| `custom_components/argus/www/react-dist/` | Paquete frontend regenerado con Vite para distribuir el cambio en Home Assistant. |

La implementación del núcleo Three.js coincide con v3.8.0. Con WebGL disponible y «Efectos 3D» seleccionado, se usa ese núcleo, incluida la lente original en iOS vertical. Modo Lite y la preferencia de movimiento reducido conservan el SVG sin el giro de respaldo. La selección se guarda localmente en cada navegador.

## Validación y hallazgos

- El límite heredado de 220 px producía un desfase de hasta 110 px dentro del viewport en la reproducción de escritorio. El anclaje compartido presentó una diferencia inferior a 1 px en las pruebas de Chrome y WebKit. Se cubrieron escritorio, móvil vertical y móvil horizontal, en vista normal y pantalla completa.
- WebKit a 390 × 844 montó el canvas de Three.js al seleccionar «Efectos 3D». Se verificó también que el archivo fuente del renderizador coincide con el de v3.8.0.
- En Chromium se comprobó el cambio de la matriz de transformación en el tiempo con WebGL desactivado, tras una pérdida de contexto y al bloquear el módulo 3D. Se verificaron también Modo Lite manual y movimiento reducido.
- La primera compilación del respaldo detectó un error de tipos al devolver un nodo React desde la carga diferida. Se corrigió devolviendo un elemento React. TypeScript, las 79 pruebas de Vitest y el build de Vite pasaron. El presupuesto de JavaScript inicial quedó en 399.290 bytes.
- La validación anterior al ajuste de foco completó los cuatro workflows y produjo un [ZIP de prueba](https://github.com/Chrisalvir1/Argus/actions/runs/46295350847). Los resultados del commit que incluye el ajuste de foco aparecen en el [PR #66](https://github.com/Chrisalvir1/Argus/pull/66/checks).

## Prueba física y reversión

Queda pendiente probar el giro y la selección táctil en dispositivos físicos con WebView, y revisar la tarjeta en un iPhone físico. La alternativa CSS reproduce el giro, la inclinación y la profundidad del núcleo con una representación más ligera.

La rama de [respaldo](https://github.com/Chrisalvir1/Argus/tree/codex/backup-lite-layout-3.8.0) apunta a la base publicada. Para revertir una instalación de prueba, reinstala [v3.8.0](https://github.com/Chrisalvir1/Argus/releases/tag/v3.8.0), reinicia Home Assistant y recarga el cliente.
