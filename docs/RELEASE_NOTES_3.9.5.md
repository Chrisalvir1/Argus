# Argus Home Hub v3.9.5

## Novedades y correcciones

- **Sensores Matter y selectores limpios:**
  - `isSecurityModeEntity` filtra entidades de batería, voltaje, diagnóstico y configuración en los selectores de Modos y Zonas, mostrando solo los sensores de seguridad reales.
  - `_display_title` prioriza el nombre específico de cada entidad en lugar de sobrescribir todas las entidades de un dispositivo Matter con el mismo nombre padre.
- **TTS sin IDs de entidad ni repetición al armar:**
  - `_sensor_identity`, `_normalize_spoken_name` y `voice_message_rules` limpian cualquier `entity_id` o prefijo de dominio (`binary_sensor.*`, `sensor.*`) antes de hablar.
  - Cuando todos los sensores pendientes se cierran durante el armado en espera (`msg_complete`), ya no repite `"Argus armado en modo X"` al completar la transición.
- **Guardado y eliminación de sensores en Zonas:**
  - `ws_argus_save_zones` ya no bloquea el guardado o borrado si una zona previa contenía un `entity_id` o `device_id` eliminado en Home Assistant, y refresca el resumen de zonas tras guardar o eliminar.
