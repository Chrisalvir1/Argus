## Resumen

## Problema resuelto

## Cambios

- 

## Riesgo y reversión

## Verificación

- [ ] `python -m compileall -q custom_components/argus`
- [ ] `python scripts/test_backend.py`
- [ ] `node --check custom_components/argus/www/argus-bootstrap.js`
- [ ] `node --check custom_components/argus/www/argus-brand-patch.js`
- [ ] `pnpm install --frozen-lockfile --strict-peer-dependencies`
- [ ] `pnpm exec tsc --noEmit`, `pnpm test`, `pnpm build`
- [ ] Probado en Home Assistant
- [ ] Sin credenciales ni datos privados
