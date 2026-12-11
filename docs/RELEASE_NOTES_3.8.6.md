# Argus Home Hub v3.8.6

## Cambios clave

- **Desarmado desde Apple Casa**: al desarmar desde HomeKit, anuncia directamente `Argus desarmado desde Apple Casa.` (`Argus disarmed from Apple Home.` en inglés), sin mencionar `HomeKit` ni textos adicionales.
- **Desarmado desde Home Assistant / Argus**: anuncia directamente `Argus desarmado por {perfil}.` sin frases extra.
- **Sin doble anuncio al cancelar armado**: al desarmar mientras Argus está en cuenta regresiva de armado (`arming`), solo anuncia la cancelación del armado sin repetir después `Argus desarmado`.
