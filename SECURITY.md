# Política de seguridad

Argus controla funciones de seguridad doméstica. Los reportes responsables tienen prioridad.

## Versiones con soporte

Los informes se evalúan primero contra la última versión estable. Indica la versión exacta de Argus y de Home Assistant Core para comprobar si el problema afecta a instalaciones anteriores.

## Reportar una vulnerabilidad

No publiques detalles explotables en una incidencia pública. Envía el reporte a `chrisalvir01@gmail.com` con:

- versión de Argus y Home Assistant;
- impacto y pasos mínimos de reproducción;
- registros redactados;
- mitigación propuesta, si existe.

No incluyas PIN, tokens, direcciones privadas, imágenes del hogar ni respaldos completos.

## Modelo de seguridad

- La configuración administrativa requiere los permisos de Home Assistant y Argus que correspondan a la operación.
- Usa tokens externos con el permiso mínimo y fecha de vencimiento. Reserva `control` para clientes que deben operar la alarma.
- Los PIN se almacenan mediante `scrypt` con salt aleatorio.
- Argus no sustituye un sistema de alarma certificado ni garantiza comunicación con servicios de emergencia.
- Los archivos servidos desde `/local` no son privados. No almacenes allí contenido sensible.

## Acceso al host

Home Assistant y su sistema operativo controlan SSH. Argus se ejecuta dentro de Core. Una cuenta del host con escritura sobre la configuración o el código cargado puede modificar la integración o sus datos. Usa una cuenta de administración separada, acceso remoto privado o por VPN, llaves SSH cuando el servicio sea necesario y autenticación multifactor para los usuarios de Home Assistant. Revisa los permisos del complemento de terminal y limita quién puede abrirlo. Conserva respaldos fuera del host y prueba su restauración.

[Guía de seguridad de Home Assistant](https://www.home-assistant.io/docs/configuration/securing/) · [Documentación de Terminal & SSH](https://github.com/home-assistant/apps/blob/master/ssh/DOCS.md)
