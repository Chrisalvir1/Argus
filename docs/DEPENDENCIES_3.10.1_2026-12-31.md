# Auditoría de dependencias para v3.10.1

Comprobación contra npm, PyPI, Python.org y releases oficiales de GitHub el 31 de diciembre de 2026.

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

`pnpm outdated --recursive` returns no outdated packages. `pnpm audit --audit-level=low` reports no known vulnerabilities. The 24-hour release-age policy remains enabled; exact exceptions apply only to the specifically pinned stable TypeScript and Motion versions in `pnpm-workspace.yaml`.

## Runtime, herramientas y CI

| Componente | Versión fijada | Versión estable publicada al revisar |
|---|---:|---:|
| Node.js LTS | [26.15.1](https://nodejs.org/en/blog/release/v26.15.1) | 26.15.1 |
| Python 3.14 | [3.14.11](https://www.python.org/downloads/release/python-31411/) | 3.14.11 |
| Home Assistant Core | [2026.12.4](https://pypi.org/project/homeassistant/2026.12.4/) | 2026.12.4 |
| Ruff | [0.17.8](https://pypi.org/project/ruff/0.17.8/) | 0.17.8 |
| uv | [0.14.0](https://pypi.org/project/uv/0.14.0/) | 0.14.0 |
| pytest | [9.2.0](https://pypi.org/project/pytest/9.2.0/) | 9.2.0 |
| pytest-asyncio | [1.5.0](https://pypi.org/project/pytest-asyncio/1.5.0/) | 1.5.0 |
| `actions/checkout` | [v7.0.1](https://github.com/actions/checkout/releases/tag/v7.0.1) | v7.0.1 |
| `actions/setup-python` | [v7.1.0](https://github.com/actions/setup-python/releases/tag/v7.1.0) | v7.1.0 |
| `actions/setup-node` | [v7.2.0](https://github.com/actions/setup-node/releases/tag/v7.2.0) | v7.2.0 |
| `actions/upload-artifact` | [v7.0.2](https://github.com/actions/upload-artifact/releases/tag/v7.0.2) | v7.0.2 |

HACS y hassfest se mantienen fijados a SHA completos en el workflow. `custom_components/argus/manifest.json` declara `requirements: []`, así que Argus no instala dependencias Python dentro de Home Assistant; el pin Python 3.14.11 corresponde al entorno de desarrollo y CI.
