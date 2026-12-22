# Argus Home Hub v3.9.8

## Correcciones

- **Top bar sin brincos en iPhone (Dynamic Island):**
  - `_syncFloatingTopbar` mantiene el top bar fijado de forma continua con el espaciador `#argus-topbar-sentinel` y `env(safe-area-inset-top)`, evitando que el scroll nativo de iOS lo desplace momentáneamente detrás de la Dynamic Island antes de reubicarlo.
