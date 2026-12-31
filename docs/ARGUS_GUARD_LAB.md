# Argus Guard · Laboratorio local

Guard, su portal y el adaptador de sensores deben vivir en la máquina que se administre de forma independiente de HA. Para el laboratorio de este repositorio se usa loopback con certificados temporales y se simula la E/S con archivos. Ejecutar todo con una cuenta dedicada y un directorio privado.

## Credenciales y servicios

| Proceso | Variables | Permiso |
| --- | --- | --- |
| `argusd` | `GUARD_DB`, `GUARD_BIND`, `GUARD_CERT`, `GUARD_KEY`, `GUARD_CLIENT_CA`, `GUARD_OPERATOR_CERT`, `GUARD_SENSOR_CERT`, `GUARD_OBSERVER_CERT` | Almacena el estado y comprueba el certificado cliente asociado a cada rol. |
| Portal | `GUARD_USERS`, `GUARD_ORIGIN`, `GUARD_PORTAL_PORT`, `GUARD_PORTAL_CERT`, `GUARD_PORTAL_KEY`, `GUARD_SERVER_CA`, `GUARD_HOST`, `GUARD_PORT`, `GUARD_OPERATOR_CERT`, `GUARD_OPERATOR_KEY` | Consulta y presenta acciones autorizadas por passkey. Las claves privadas quedan en el equipo Guard. |
| E/S | `GUARD_IO_DIRECTORY`, `GUARD_SERVER_CA`, `GUARD_HOST`, `GUARD_PORT`, `GUARD_SENSOR_CERT`, `GUARD_SENSOR_KEY` | Envía muestras recientes y recibe el estado deseado de la salida. |
| Home Assistant | `.argus_guard/<entry_id>/observer.json`, `ca.pem`, `observer.pem`, `observer.key` bajo el mismo directorio | Lee el estado del controlador. `observer.json` contiene `host` y `port`. |

Compilar `cargo build --release --locked -p argusd --manifest-path native/Cargo.toml`. Crear la base vacía una vez con `argusd init` y arrancar `argusd` con la configuración anterior. Cada rol requiere un certificado distinto emitido por la CA cliente. La CA de servidor valida la identidad a la que se conectan portal, observador y E/S. La comunicación usa TLS 1.3. Aplicar el acceso de red solo a los equipos del laboratorio.

Instalar `python -m pip install -r native/guard-requirements.txt` en un entorno aislado. El portal escucha en loopback con TLS. Para un cliente remoto, enrutarlo por un proxy dedicado bajo el origen HTTPS configurado en `GUARD_ORIGIN`. El navegador debe confiar en el certificado del origen. Registrarse desde ese origen con una invitación creada al lanzar `GUARD_ENROLL=1 python native/guard_portal.py` desde el terminal del equipo Guard. La invitación se consume al completar el registro. Para retirar una credencial, detener el portal y ejecutar `python native/guard_portal.py --revoke-user NOMBRE` con su entorno habitual. Reiniciar el proceso para volver a admitir operaciones.

## E/S

Ejecutar `python native/guard_io.py`. El controlador físico o el simulador aporta un archivo `contact` con `open` o `closed`, renovado al menos cada 10 segundos. El adaptador intercambia una muestra cada 2 segundos y actualiza `outputs.json` de forma atómica. El archivo contiene revisión, conexión, intrusión, SOS y estado deseado de sirena. Ante un corte se conserva la última salida registrada. El controlador físico debe reconciliar la revisión y aplicar su política local si el fichero deja de actualizarse. El estado de conexión del sensor expira a los 15 segundos y Guard rechaza nuevos armados durante el corte.

El observador de HA se añade al recargar la integración con sus archivos presentes. Solo lee Guard y expone actividad o pérdida de contacto en una entidad de seguridad. Las automatizaciones de HA controlan su panel tradicional. Para que Guard tenga control físico exclusivo, conectar el sensor y la salida de seguridad a su controlador independiente. La configuración, revocación, respaldo y recuperación de las claves de Guard se gestionan fuera de HA.

## Comprobación reproducible

```sh
cargo build --locked -p argusd --manifest-path native/Cargo.toml
python native/check_guard.py
python native/check_guard.py --portal
```

La última comprobación usa Chromium y Playwright desde Node. El test crea un autenticador virtual, registra una credencial, consulta el estado, arma, opera SOS, desarma y verifica que cada autorización consumida reciba un rechazo. El laboratorio verifica los roles, los contadores de muestras, el estado tras reiniciar y la salida de sirena simulada. Falta comprobar el acceso y aislamiento en la red del usuario, y la ejecución con su sensor, su actuador y un autenticador físico.
