# Argus Home Hub v3.9.1

## Mantenimiento

- Actualiza Node.js LTS y dependencias del panel a versiones compatibles.
- Actualiza React Grid Layout, Vite, tipos de React y herramientas CI.
- Mantiene TypeScript 7.1.1-rc porque la publicación estable disponible durante la auditoría no soporta la biblioteca ES2026 usada por Argus.
- Elimina dependencias directas sin uso y deduplica react-resizable sin cambiar sus estilos usados por el panel.
- No modifica configuraciones, dispositivos, automatizaciones ni datos existentes.

Consulta `docs/DEPENDENCIES_2026-12-14.md` para resultados de auditoría y validación.
