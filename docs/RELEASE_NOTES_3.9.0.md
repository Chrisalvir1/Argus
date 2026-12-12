# Argus Home Hub v3.9.0

## Cambios clave

- **Access Tokens automáticos, API REST v1 y WebSocket en Home Assistant**:
  - Nueva sección **Access Tokens (API REST v1 & WebSocket)** en **Configuraciones de Argus → Control de Acceso y Usuarios** para generar, copiar y revocar tokens Bearer (`argus_tok_...`).
  - Endpoints `/api/argus/v1/status`, `/api/argus/v1/alarm/{arm,disarm,sos}`, `/api/argus/v1/logs`, `/api/argus/v1/audit`, `/api/argus/v1/settings/tokens*` y `/api/argus/v1/ws?token=...&channels=events,logs`.
  - Hoja de ruta documentada en `docs/STANDALONE_API_ROADMAP.md`.
- **Correcciones TTS**:
  - Normalización automática de palabras en MAYÚSCULAS (`PORTÓN VEHICULAR` → `Portón Vehicular`) para evitar que Google TTS las deletree letra por letra.
  - Garantiza que al cerrarse el último sensor en armado en espera anuncie `Todos los sensores cerrados. Argus armado en modo {mode}.` sin ser descartado por el cambio de estado, y que si ya estaban cerrados al armar diga `Argus armado en modo {mode}.`.
