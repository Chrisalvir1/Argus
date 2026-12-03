# Argus Developer & Maintenance Scripts

Este directorio contiene las herramientas de automatización, publicación e inspección para los desarrolladores de Argus.

## Herramientas

### `scripts/publish.py`
Comprobación local de consistencia de versión y estado de Git. No crea commits, tags, ni releases; la publicación corresponde al workflow de GitHub Actions tras revisión.

### `scripts/check_syntax.py`
Script rápido para validar la sintaxis de todos los archivos Python en `custom_components/argus/` mediante `ast.parse`.

## Exclusión de Release
Ningún archivo en este directorio forma parte de la distribución del paquete `custom_components/argus` para Home Assistant ni se incluye en la descarga de HACS.
