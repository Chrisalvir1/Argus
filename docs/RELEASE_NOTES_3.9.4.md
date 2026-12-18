# Argus Home Hub v3.9.4

Actualización de privacidad y permisos de la API de Argus.

- El chequeo público de salud devuelve solo disponibilidad, versión y runtime; ya no incluye identificadores ni estados del panel.
- El permiso `status:read` permite consultar el estado sin armar, desarmar, activar SOS ni administrar tokens. Los tokens existentes con `control` mantienen su respuesta y sus permisos.
- La emisión de tokens rechaza listas de permisos vacías o inválidas y solicitudes JSON malformadas. Omitir los permisos conserva el comportamiento anterior.

Si consultabas estados desde la ruta de salud, usa la consulta de estado con una credencial de solo lectura. No hace falta regenerar los tokens de control ni cambiar la configuración de tus paneles.

[Guía de la API y los permisos](https://github.com/Chrisalvir1/Argus/blob/v3.9.4/docs/STANDALONE_API_ROADMAP.md) · [PR #107](https://github.com/Chrisalvir1/Argus/pull/107)
