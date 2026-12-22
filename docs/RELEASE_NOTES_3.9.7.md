# Argus Home Hub v3.9.7

## Correcciones

- **Top bar debajo de Dynamic Island en iPhone:**
  - `.hero.argus-floating-topbar.is-pinned` ahora usa `max(var(--argus-topbar-top, 66px), calc(env(safe-area-inset-top, 0px) + 10px))` y `_syncFloatingTopbar` respeta el inset superior para que al hacer scroll nunca quede detrás de la Dynamic Island ni de la barra de estado de iOS.
