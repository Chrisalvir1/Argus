# Argus Developer & Maintenance Scripts

Este directorio contiene las herramientas de automatización, publicación e inspección para los desarrolladores de Argus.

## Herramientas

### `scripts/publish.py`
Comprobación local de consistencia de versión y estado de Git. No crea commits, tags, ni releases; la publicación corresponde al workflow de GitHub Actions tras revisión.

### `scripts/check_syntax.py`
Script rápido para validar la sintaxis de todos los archivos Python en `custom_components/argus/` mediante `ast.parse`.

## Exclusión de Release
Ningún archivo en este directorio forma parte de la distribución del paquete `custom_components/argus` para Home Assistant ni se incluye en la descarga de HACS.


## Traducciones

El panel principal (`src/panel/argus-panel.ts`), Argus Card (`src/panel/argus-card.ts`) y el backend (`custom_components/argus/i18n.py`) mantienen soporte exclusivo para español (`es`) e inglés (`en`).

Se retiraron los generadores heredados de 13 idiomas (`full_13_languages_master.py`, `generate_full_13lang_i18n.py`, `inject_full_i18n.py` y `build_clean_translations.py`) para alinear el repositorio con los dos idiomas soportados. Sus versiones históricas permanecen en Git.
