# Auditoría de dependencias para v3.10.0

Comprobación de las dependencias declaradas contra npm, PyPI y las releases oficiales el 30 de diciembre de 2026. El lockfile de pnpm fija las versiones de ejecución y compilación del frontend.

**Corrección publicada el 31 de diciembre:** Python 3.14.11 ya estaba disponible cuando se hizo este informe. La fila de Python de v3.10.0 quedó desactualizada por error; v3.10.1 corrige el pin y la validación de CI. Consulta la [auditoría corregida](DEPENDENCIES_3.10.1_2026-12-31.md).

## Dependencias directas de npm

| Paquete | Versión fijada | Versión estable publicada al revisar |
|---|---:|---:|
| `motion` | [15.0.4](https://www.npmjs.com/package/motion/v/15.0.4) | 15.0.4 |
| `react`, `react-dom` | [19.3.1](https://www.npmjs.com/package/react/v/19.3.1) | 19.3.1 |
| `react-grid-layout` | [3.1.0](https://www.npmjs.com/package/react-grid-layout/v/3.1.0) | 3.1.0 |
| `react-resizable` | [5.0.0](https://www.npmjs.com/package/react-resizable/v/5.0.0) | 5.0.0 |
| `three`, `@types/three` | [0.188.0](https://www.npmjs.com/package/three/v/0.188.0) | 0.188.0 |
| `@types/react` | [19.3.4](https://www.npmjs.com/package/@types/react/v/19.3.4) | 19.3.4 |
| `@types/react-dom` | [19.3.0](https://www.npmjs.com/package/@types/react-dom/v/19.3.0) | 19.3.0 |
| `@vitejs/plugin-react` | [6.4.0](https://www.npmjs.com/package/@vitejs/plugin-react/v/6.4.0) | 6.4.0 |
| `typescript` | [7.1.2](https://www.npmjs.com/package/typescript/v/7.1.2) | 7.1.2 |
| `vite` | [8.4.6](https://www.npmjs.com/package/vite/v/8.4.6) | 8.4.6 |
| `vitest` | [5.1.2](https://www.npmjs.com/package/vitest/v/5.1.2) | 5.1.2 |
| `pnpm` | [12.31.0](https://github.com/pnpm/pnpm/releases/tag/v12.31.0) | 12.31.0 |

## Runtime, plataforma y CI

| Componente | Versión | Fuente revisada |
|---|---:|---|
| Node.js LTS | [26.15.1](https://nodejs.org/en/blog/release/v26.15.1) | Índice oficial de Node.js |
| Python fijado en v3.10.0 | [3.14.10](https://www.python.org/downloads/release/python-31410/) | 3.14.11 estable disponible |
| Home Assistant Core | [2026.12.4](https://pypi.org/project/homeassistant/2026.12.4/) | Versión estable disponible en PyPI |
| `actions/checkout` | [v7.0.1](https://github.com/actions/checkout/releases/tag/v7.0.1) | Release oficial |
| `actions/setup-python` | [v7.1.0](https://github.com/actions/setup-python/releases/tag/v7.1.0) | Release oficial |
| `actions/setup-node` | [v7.2.0](https://github.com/actions/setup-node/releases/tag/v7.2.0) | Release oficial |
| `actions/upload-artifact` | [v7.0.2](https://github.com/actions/upload-artifact/releases/tag/v7.0.2) | Release oficial |

`custom_components/argus/manifest.json` declara `requirements: []`: Argus no instala paquetes Python adicionales en Home Assistant. Ruff es la única herramienta Python fijada en CI, en [v0.17.8](https://pypi.org/project/ruff/0.17.8/).

La instalación desde el lockfile y la auditoría completa de npm se verifican antes de publicar. Motion 15.0.4 era la única dependencia directa pendiente al revisar el registro. Debido a que se publicó menos de 24 horas antes de esta auditoría, la instrucción de actualizar todas las dependencias aplica una excepción solo a Motion 15.0.4 y sus módulos `framer-motion`, `motion-dom` y `motion-utils` de la misma versión. El mínimo de 24 horas permanece activo para los demás paquetes.
