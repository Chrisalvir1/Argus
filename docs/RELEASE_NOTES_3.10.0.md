# Argus Home Hub v3.10.0

## Correcciones del motor y la API

- Recupera la lista legacy de sensores por modo si la configuración no contiene una lista explícita. Las listas vacías explícitas se conservan. Los sensores omitidos siguen excluidos de las comprobaciones de armado.
- Reduce la lectura de estados en el diagnóstico del motor y avisa correctamente cuando una batería reporta 0 %.
- Limita las órdenes REST a los paneles Argus cargados, valida los datos recibidos y evita exponer excepciones internas. La revocación y expiración de un token cierran su canal WebSocket activo.
- Migra imágenes antiguas de configuraciones a almacenamiento privado de Home Assistant de forma repetible, sin crear nuevas copias públicas.

## Interfaz y movimiento

- Corrige la inicialización del custom element antes de que Home Assistant capture los callbacks del ciclo de vida en el Shadow DOM. Monta y desmonta el panel y el dashboard React limpiamente.
- Mantiene la edición de widgets y los diseños de móvil y escritorio, añade apertura accesible del editor y movimiento de widgets con el teclado. El gesto de arrastre mantiene la vista previa basada en el diseño inicial y restaura a los vecinos al pasar por encima.
- Usa Motion 15.0.4 para el asentamiento visual del widget al soltarlo, independiente del transformado de la cuadrícula, y respeta la opción de movimiento reducido.
- Limpia Escape y el desbordamiento al cerrar pantalla completa; devuelve el foco desde los diálogos y etiqueta el selector de notificaciones.
- Mejora el contraste de botones primarios, secundarios y destructivos, y de los distintivos de expiración de perfiles.

## Dependencias y validación

- Actualiza Motion, Vite, el plugin de React, Three.js y pnpm a sus versiones estables verificadas. TypeScript estable queda fijado en 7.1.2.
- Se validó con instalación congelada del lockfile, typecheck, pruebas frontend y backend, análisis de dependencias y paquete HACS. Se probaron vistas de escritorio, móvil, ventanas, editor y registro dentro de Shadow DOM anidado en Chromium.
- FFmpeg se usó para decodificar capturas locales de prueba; no se agrega al runtime de Home Assistant.

Los controles del host, SSH y los periféricos de alarma dependen de la instalación concreta de Home Assistant y no se modifican desde esta integración.
