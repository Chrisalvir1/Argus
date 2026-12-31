# Argus Home Hub v3.10.3

Esta entrega mejora la entrada al panel, la presentación inicial del escudo y la selección de dispositivos. El movimiento elástico del perfil se conserva y ahora sigue el motor Motion.

## Cambios

- El panel deja de esperar la carga del historial de auditoría y de los usuarios de Home Assistant antes de mostrarse. Las respuestas que llegan después de cerrar o sustituir la vista se descartan.
- Se presenta una vista inmediata del escudo mientras se determina la capacidad del navegador y se carga WebGL. La animación 3D sustituye esa vista al completar su primer fotograma dibujable; si falla WebGL se mantiene el respaldo.
- El diálogo de perfil conserva el rebote al abrir y cerrar. La animación usa un resorte de Motion y mantiene la velocidad actual si la transición cambia de dirección.
- El selector de sensores y sirenas muestra los nombres de dispositivo, agrupa las entidades del mismo dispositivo y filtra elementos no disponibles sin quitar selecciones existentes.

## Comprobaciones

La validación de publicación ejecuta las comprobaciones del repositorio para Python y Home Assistant, TypeScript 7.1.2, pruebas frontend, compilación Vite y empaquetado del ZIP. La fluidez percibida depende del dispositivo y debe revisarse también en Home Assistant Companion.

## Actualización

Instala v3.10.3 desde HACS o descarga el ZIP de esta release, sustituye la carpeta `custom_components/argus` y reinicia Home Assistant. No hace falta crear de nuevo la integración.
