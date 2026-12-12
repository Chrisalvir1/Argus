# Argus Home Hub v3.8.9

## Recuperación del sistema de alarma

Argus conserva el modo armado y reconstruye las solicitudes de armado en espera después de reiniciar Home Assistant. Guarda el objetivo, la política de sensores y el plazo absoluto UTC. Al volver, reevalúa contactos. Sensores abiertos observados durante la interrupción activan la alarma una vez que Argus recupera el modo armado. Un sensor de intrusión crítico queda tratado según la política de seguridad existente, incluso cuando HA informa `unknown`.

Un desarmado manual permanece vigente frente a los armados del horario. Se libera esa retención cuando se ejecuta un nuevo armado manual. Los cambios de horario con vencimiento durante el reinicio se reconcilian usando su hora y la última transición persistida.

## Salidas de alarma y tarjeta

Al desarmar, Argus cancela las tareas de parpadeo y apaga las luces que activó como salidas de alarma. La barra superior y su espacio reservado quedan ocultos en Argus Card dentro de Lovelace. Home Hub mantiene su barra.

## Validación

Validado con Home Assistant 2026.12.2, `scripts/test_backend.py`, pruebas de reinicio, pruebas de luces, 79 pruebas del frontend, compilación y Ruff. El entorno físico del usuario no se probó.
