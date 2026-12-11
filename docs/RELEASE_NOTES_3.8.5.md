# Argus Home Hub v3.8.5

## Resumen

Esta versión asegura que al actualizar desde versiones anteriores (incluida `v3.8.3` o `v3.8.4`) se apliquen automáticamente las nuevas frases TTS concisas en modo **solo sensores** (`sensors_only`), sin quedar bloqueadas por plantillas o reglas heredadas con zonas.

## Cambios clave

- **Migración automática única de TTS (`tts_v385_sensors_only_migrated`)**:
  - Limpia plantillas heredadas (`arming_voice_message_*`) para usar las frases predeterminadas actuales (`Argus no se pudo armar, ...`, `Todos los sensores cerrados, Argus armado en modo ...`, `Alerta: {sensors} fue abierto.`, `Alerta: también se abrió {sensor}.`, `Argus desarmado por {actor_name}.`).
  - Ajusta las reglas de voz guardadas a `detail_mode: "sensors_only"` y `zone_ids: null`.
  - Conserva intactos el motor TTS, los reproductores multimedia y cualquier personalización manual que realices después de actualizar.
- **Mensaje predeterminado de desarmado alineado**: `Argus desarmado.` / `Argus disarmed.` en `websocket_api.py`.
