# Argus Home Hub v3.10.2

Actualización de la integración de Home Assistant con recuperación de salidas, protección de las alarmas activas frente al horario y mejoras de interfaz. Guard y los wheels nativos se incluyen en el repositorio como trabajo experimental.

## Home Assistant

- La espera de armado trata como bloqueantes los contactos sin estado confirmado. Las señales de intrusión se agrupan por área durante una ventana de 60 segundos desde el primer evento. Un mismo sensor cuenta una vez. Se conservan hasta 1 024 incidentes recientes por instancia.
- La integración recupera el estado disparado y el modo asociado. SOS se guarda por separado y detenerlo conserva la intrusión. Al recuperar un incidente, Argus reactiva las salidas configuradas que siguen siendo necesarias y están apagadas. Las salidas que vuelven a estar disponibles se comprueban en el siguiente ciclo. Al recargar se detienen los efectos de luz anteriores y se restauran los que exige la alarma activa. Un horario de desarmado ya no cancela una intrusión disparada ni SOS activo.
- La verificación del PIN de armado, desarmado y detención de SOS pasa por un executor con intentos serializados por instancia. El resultado se descarta si cambian el estado o las credenciales durante la comprobación.
- Los perfiles vencidos pierden autorización y las sesiones nuevas caducan a la hora. Los tokens nuevos tienen permisos explícitos. Por defecto solo se concede `status:read` durante 30 días. Las credenciales existentes conservan sus permisos y fecha.
- Los eventos de auditoría nuevos incluyen metadatos en el cálculo de integridad. La verificación del tramo retenido permite detectar cambios locales y los registros anteriores se siguen leyendo.

## Rust

Con el wheel correspondiente instalado en el entorno de HA, `ARGUS_NATIVE_CORE=1` activa Rust para clasificar contactos, resolver la espera de armado, filtrar transiciones de zona y bypass, correlacionar señales, validar cambios de modo, aplicar permisos de automatización y comprobar PIN scrypt/PBKDF2 ya guardados. Los adaptadores, los servicios, el ciclo de la entidad y las transiciones con efectos de HA siguen en Python. La extensión es opcional y la instalación estándar desde ZIP usa Python.

En un entorno aislado, la comprobación `python native/check_shadow.py` compara 10 000 señales sintéticas. Coincidieron las 9 999 decisiones comparables. El microbenchmark local midió 42,5 ns por llamada Python y 61,0 ns al cruzar PyO3. La prueba mide solo la clasificación de un dato e incluye el coste de la llamada.

## Interfaz

Motion anima la entrada de ventanas, perfiles, cambios de conexión y menús. El tablero conserva sus gestos de edición y sus distribuciones por tamaño. El slider combina Liquid Glass con WebGL2 y conserva sus estilos CSS de respaldo. La animación es decorativa. La orden se envía una sola vez al extremo físico del slider y se mantiene pendiente mientras se valida el PIN o responde HA. Las pruebas de teclado, contraste y movimiento reducido cubren las superficies del laboratorio.

## Argus Guard

Guard puede conservar un estado de alarma independiente. El portal autoriza cada acción con passkey y una revisión concreta del estado. Los certificados mTLS separan al operador, al sensor y a Home Assistant. El certificado asignado a HA solo permite leer. Una lectura actualizada del sensor es requisito para armar y el contador de muestras persiste tras reiniciar. La base SQLite guarda juntos la transición y su registro.

El adaptador de E/S se probó con un contacto y una salida simulados. Una instalación real depende de un equipo administrado por separado y un controlador de relé o sirena adecuado al sitio. [Configuración del laboratorio y límites](ARGUS_GUARD_LAB.md).

## Validación

- Home Assistant Core 2026.12.4 arrancó con el ZIP extraído y una configuración vacía. El flujo creó una instancia, armó con un contacto simulado, conservó intrusión y SOS durante la recarga, detuvo SOS y desarmó. También se simuló la pérdida de energía de una salida SOS y se comprobó que Argus volvió a encenderla tras recargar. Un horario posterior dejó la intrusión en estado disparado. Revocar un token cerró su WebSocket. El wheel macOS pasó el mismo recorrido de instalación limpia. La reversión a v3.10.1 arrancó con la misma instancia desarmada en una copia del laboratorio.
- Chromium y WebKit probaron el slider en Shadow DOM, los modos de movimiento y 100 ciclos de ventanas y menús. El panel compilado también pasó los recorridos de escritorio y móvil para arrastre reversible, redimensionado, teclado, cierre de diálogos y accesibilidad.
- Pasaron 340 pruebas de backend por modo, cuatro pruebas de Core, 82 pruebas de frontend y cuatro de Rust. pnpm, RustSec y la auditoría del lock de Guard no reportaron vulnerabilidades conocidas al revisar. RustSec leyó su base de avisos y avisó que no pudo abrir el índice local del registro.
- La carga inicial mide 392 872 bytes antes de comprimir. La validación física de fluidez en Companion y de los periféricos queda pendiente.
- Se produjeron wheels macOS ARM64 y manylinux ARM64/x86-64. La integración local ejecutó el wheel macOS. La matriz Linux queda preparada para probar instalación y compatibilidad antes de distribuirlos.
- El host de laboratorio ejecutó Core con Python 3.14.10. El frontend compilado con Node 26.15.1 coincide byte a byte con el build de laboratorio. CI declara Python 3.14.11.

## Actualización y reversión

En una instalación de pruebas, respaldar la configuración y detener HA antes de sustituir `custom_components/argus`. Si se activó Rust, una reversión a la ruta normal requiere retirar `ARGUS_NATIVE_CORE` y reiniciar. Antes de volver a v3.10.1, guardar una copia de los datos y comprobar que tanto la intrusión como SOS estén terminados. La versión anterior no recupera esos estados con el formato nuevo. Revisar y revocar los tokens de prueba de acuerdo con sus permisos.
