# Argus Home Hub v3.8.8

## Cambios clave

- **Armado en espera completo**:
  - Al iniciar con sensores abiertos: `Argus no se pudo armar: {sensor} está abierto.`
  - Al cerrar un sensor pendiente: `{sensor} cerrado. Falta {sensor}.`
  - Al cerrar el último sensor: `Todos los sensores cerrados. Argus armado en modo {mode}.` (ahora también funciona cuando `arming_time` es `0`, sin saltar el aviso).
- **Cuadro de mensajes TTS actualizado**:
  - Los ejemplos predeterminados simulados ya muestran el formato actual de solo sensores (sin zonas).
  - Al desmarcar `Usar mensaje predeterminado` o pulsar `✨ Usar frase sugerida`, se carga la frase predeterminada actual lista para editar.
