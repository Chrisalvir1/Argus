# Argus Home Hub v3.9.6

## Novedades

- **Omitir sensor (Bypass) en Zonas:**
  - Cada sensor asignado a una zona ahora incluye el check **Omitir este sensor (no dispara la alarma)**.
  - Permite elegir entre omitido **Permanente** o **Por cierto tiempo** (en minutos u horas).
  - Cuando un sensor está omitido (o dentro de su ventana temporal `bypass_until`), abrirlo no bloquea el armado ni dispara la alarma; al vencer el tiempo vuelve a proteger automáticamente.
