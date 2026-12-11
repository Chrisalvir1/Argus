# Argus Home Hub v3.8.7

## Cambios clave

- **Solo sensores por defecto**: `arming_voice.py` ya no antepone `Zona de ...` ni `Zona sin área` a los nombres de los sensores al armar, esperar cierre de sensores, disparar alarma o cerrar sensores durante una alarma, a menos que actives manualmente un modo con zonas en las reglas de voz.
- **Desarmado directo sin mensaje de cancelación**: al desarmar (incluso durante la cuenta regresiva de armado), solo anuncia `Argus desarmado desde Apple Casa.` (HomeKit) o `Argus desarmado por {perfil}.` (Home Assistant / Argus), sin decir `Argus cancelado de armarse`.
