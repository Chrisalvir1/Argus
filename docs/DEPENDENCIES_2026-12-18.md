# Auditoría de dependencias del 18 de diciembre de 2026

Base Argus v3.9.1, commit anterior a los cambios de esta actualización, commit `5a0c6325`.

| Componente | v3.9.1 | v3.9.2 |
|---|---|---|
| Node.js LTS | 26.15.0 | [26.15.1](https://nodejs.org/en/blog/release/v26.15.1) |
| pnpm | 12.29.0 | [12.30.1](https://github.com/pnpm/pnpm/releases/tag/v12.30.1) |
| TypeScript | 7.1.1-rc | [7.1.2 estable](https://github.com/microsoft/TypeScript/releases/tag/v7.1.2) |
| React Grid Layout | 2.4.0 | [3.1.0](https://www.npmjs.com/package/react-grid-layout/v/3.1.0) |
| react-resizable | 3.2.0 | [5.0.0](https://www.npmjs.com/package/react-resizable/v/5.0.0) |
| Vite | 8.4.3 | [8.4.4](https://github.com/vitejs/vite/releases/tag/v8.4.4) |
| Ruff | 0.17.7 | [0.17.8](https://github.com/astral-sh/ruff/releases/tag/0.17.8) |
| uv en CI | 0.13.15 | [0.14.0](https://github.com/astral-sh/uv/releases/tag/0.14.0) |

El lockfile actualiza Rolldown de 1.4.0 a 1.5.1, `@oxc-project/types` de 0.161.0 a 0.163.0 y Magic String de 1.4.5 a 1.5.1. TypeScript pasa el chequeo con target y bibliotecas ES2026. La política de publicación de 24 horas tiene excepciones para la versión exacta de TypeScript 7.1.2 y sus binarios oficiales por plataforma, publicados el 17 de diciembre por la noche en UTC. CI instala uv en su propio entorno para respetar la versión de uv requerida por Home Assistant.

El editor usa `GridLayout` y `useContainerWidth` de la API pública. El viewport selecciona el perfil guardado y el ancho del contenedor determina las dimensiones de sus celdas. Argus controla el arrastre, el redimensionado y las colisiones desde el diseño al iniciar el gesto. Los perfiles existentes conservan su formato de almacenamiento y las escrituras modifican solo el perfil activo. [Cambios de React Grid Layout](https://github.com/react-grid-layout/react-grid-layout/blob/master/CHANGELOG.md)

React, React DOM, Three.js, Vitest, los tipos y el plugin de React para Vite ya estaban en sus últimas versiones estables. Las versiones de Home Assistant, pytest, pytest-asyncio y las Actions de GitHub revisadas se mantienen en las versiones compatibles definidas para v3.9.2.

### Validación del editor

En Chrome, el adaptador de Argus se montó dentro de raíces Shadow DOM anidadas. Se comprobó el arrastre de escritorio, la recuperación de vecinos, el redimensionado desde la esquina con respuesta elástica, la pulsación prolongada y el arrastre táctil en móvil, el redimensionado táctil, los tamaños del menú y la persistencia independiente de ambos perfiles. También se verificó que un botón dentro de otro Shadow DOM conserve su interacción y que reducir el ancho del contenedor en escritorio conserve el perfil. Queda pendiente una prueba en una instancia real de Home Assistant con Safari en iOS o iPadOS.

Pasaron TypeScript, las 79 pruebas de frontend, las 327 pruebas de backend, las 4 pruebas de integración con Home Assistant Core 2026.12.2 en macOS y la compilación HACS. pnpm no notificó vulnerabilidades conocidas.
