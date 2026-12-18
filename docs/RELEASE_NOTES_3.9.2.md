# Argus Home Hub v3.9.2

## Editor del tablero

- Actualiza el editor de React Grid Layout 2 a la API actual de React Grid Layout 3.
- Mantiene los perfiles de escritorio, tableta y móvil almacenados y persistidos por separado.
- Mantén presionado un widget y arrástralo en el mismo gesto para colocarlo.
- Redimensiona desde la esquina con respuesta elástica y elige entre tamaños disponibles para cada widget.
- Las vistas previas se calculan desde el diseño al iniciar el gesto. Los widgets vecinos regresan al pasar sobre ellos y volver al punto inicial no guarda un cambio.
- El ancho del panel recalcula la cuadrícula sin cambiar el perfil seleccionado por el dispositivo.

## Dependencias

- Actualiza TypeScript estable a 7.1.2 con comprobación ES2026.
- Actualiza Node.js 26.15.1 LTS, pnpm 12.30.1, Vite 8.4.4, Ruff 0.17.8 y uv 0.14.0.
- Consulta [la auditoría y la verificación del editor](DEPENDENCIES_2026-12-18.md).

La compatibilidad de gestos se verificó en Chrome con Shadow DOM anidado. La verificación en Home Assistant real con Safari en iOS/iPadOS sigue pendiente.
