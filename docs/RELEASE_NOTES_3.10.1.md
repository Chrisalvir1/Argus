# Argus Home Hub v3.10.1

## Runtime de desarrollo y CI

- Actualiza `.python-version`, el runtime declarado y la matriz de validación a Python 3.14.11, parche estable más reciente de Python 3.14.
- Corrige el inventario publicado con v3.10.0, que había marcado 3.14.10 como el parche más reciente.
- La integración de Home Assistant mantiene `requirements: []` y sigue usando el Python que administra Home Assistant.

## Dependencias verificadas

- Las dependencias directas de npm coinciden con las versiones estables actuales. TypeScript permanece fijado exactamente en 7.1.2.
- pnpm 12.31.0 informa cero vulnerabilidades conocidas en el lockfile.
- [Inventario y fuentes de versiones](DEPENDENCIES_3.10.1_2026-12-31.md).
