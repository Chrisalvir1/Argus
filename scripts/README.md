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

El panel principal mantiene sus diccionarios en `src/panel/argus-panel.ts`, con español e inglés. Argus Card mantiene 13 idiomas en `src/panel/argus-card.ts`. Esta distribución coincide con v3.8.3.

Se retiraron `full_13_languages_master.py` y `generate_full_13lang_i18n.py` porque requieren los archivos ausentes `keys_es.json`, `keys_en.json` y `keys_reference.json`. No tienen consumidores encontrados en los imports Python, workflows ni código activo. Sus versiones históricas permanecen en Git.

`inject_full_i18n.py` depende de `build_clean_translations.py` y del archivo histórico `v2.2.13:src/legacy/argus-panel.ts`. Reconstruye y sobrescribe el panel completo desde esa versión antigua. Ambos scripts se conservan juntos para revisión histórica. Para modificar traducciones actuales, editar los diccionarios del código vigente y comprobar las claves, interpolaciones y fallback.
