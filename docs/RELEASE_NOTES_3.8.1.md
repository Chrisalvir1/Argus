# Argus Home Hub v3.8.1

La Central de Seguridad mantiene el núcleo centrado al alternar entre **Modo Lite** y **Efectos 3D** en escritorio, móvil vertical y horizontal, tanto en el panel como a pantalla completa.

- Los navegadores con WebGL conservan el núcleo original de Three.js.
- Si el renderizador no puede iniciar o pierde el contexto, **Efectos 3D** mantiene el giro y la perspectiva mediante CSS. Los estados y controles de zona siguen disponibles.
- El respaldo mantiene el giro con el foco táctil y lo pausa al navegar con el teclado. Modo Lite y la preferencia de movimiento reducido conservan el SVG estático.

Se comprobó el renderizador original en Chrome y WebKit, incluida una vista de iPhone. También se verificó el respaldo al desactivar WebGL, perder el contexto y bloquear la carga del módulo. [Informe y reversión](https://github.com/Chrisalvir1/Argus/blob/v3.8.1/docs/AUDIT_SECURITY_EMBLEM_PR66.md) · [Changelog](https://github.com/Chrisalvir1/Argus/blob/v3.8.1/CHANGELOG.md)
