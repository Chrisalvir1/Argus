# Auditoría de persistencia de Argus v3.8.9

## Alcance

Revisión de recuperación tras reinicio, programación local, evaluación de sensores en el arranque, salidas de luces de alarma y tarjeta Lovelace. No es una garantía de seguridad absoluta ni una auditoría formal de todo el producto.

## Hallazgos y cambios

- El estado persistido aceptaba estados estables solamente y descartaba `ARMING`. Ahora se guarda también el objetivo, el plazo UTC, la espera por sensores y los bypasses de ciclo.
- Al reanudar un armado, los sensores se leen de nuevo. Un sensor aún desconocido durante espera sigue bloqueando la confirmación. Un sensor abierto en una instancia ya armada se trata como una activación nueva al iniciar, para no asumir que permaneció cerrado durante el apagón.
- Se guarda una retención de desarmado manual, que evita que el horario vuelva a armar hasta un nuevo armado manual.
- El desarmado detiene las tareas de parpadeo antes de apagar en paralelo las luces controladas por Argus.
- Las lecturas y decisiones se basan en el estado disponible tras reinicio. Un sensor que abrió y cerró completamente mientras HA estaba apagado no puede reconstruirse sin un registro durable del propio sensor. Para tolerar esa limitación se recomienda alimentación protegida para HA, red y hub de sensores.

## Verificación

Backend: Home Assistant 2026.12.2 con `scripts/test_backend.py`. Frontend: 79 pruebas, compilación TypeScript/Vite. Análisis Ruff sin errores. La verificación no simula una interrupción eléctrica real.
