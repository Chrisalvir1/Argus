# Argus Home Hub v3.8.4

## Mantenimiento y rendimiento
- Reduce los escaneos periódicos globales del branding de 120 a 12 por minuto en pestañas visibles y los omite en pestañas ocultas; conserva observadores de cambios y eventos de navegación.
- Propaga el identificador de revisión al módulo frontend, y corrige la referencia de la tarjeta de Lovelace al bootstrap.
- Retira scripts obsoletos, un workflow de publicación antiguo, módulos residuales sin referencias y declaraciones no utilizadas de TypeScript y Python.
- Activa controles estrictos de símbolos no utilizados en TypeScript y auditoría estática de Python en CI.
- Mantiene las configuraciones, perfiles, almacenamiento, lógica de seguridad, compatibilidad HomeKit y efectos 3D.

## Dependencias y desarrollo
- Node.js 26.14.0 LTS; pnpm 12.26.0; Vite 8.4.1; @vitejs/plugin-react 6.3.1; source-map-js 1.3.0.
- PostCSS 8.5.34 y @rolldown/pluginutils 1.1.1 para el plugin de React.
- Python 3.14.10, TypeScript 7.0.2, React 19.3.1 y Three.js 0.187.0 se conservan.
- CI para Home Assistant Core 2026.11.3 y 2026.12.0; mínimo HACS sin cambios.

## Validación
Los cambios anteriores fueron sometidos a regresiones automatizadas en sus respectivos PR. La publicación requiere validación conjunta y compilación del ZIP HACS. La mejora de CPU y batería en navegadores reales aún debe medirse; el 90 % describe solo la frecuencia de escaneos periódicos, no el consumo total. No se han probado dispositivos de producción.

PR: [69](https://github.com/Chrisalvir1/Argus/pull/69), [70](https://github.com/Chrisalvir1/Argus/pull/70), [71](https://github.com/Chrisalvir1/Argus/pull/71), [72](https://github.com/Chrisalvir1/Argus/pull/72), [73](https://github.com/Chrisalvir1/Argus/pull/73), [74](https://github.com/Chrisalvir1/Argus/pull/74), [75](https://github.com/Chrisalvir1/Argus/pull/75).
