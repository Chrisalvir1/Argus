# Argus v3.10.2 en desarrollo

Base v3.10.1, commit 0fe1576. Esta candidata se destina al laboratorio.

## Cambios para integradores

Las credenciales guardadas conservan sus permisos y fechas. Los nuevos tokens sin ámbitos reciben solo status:read. El panel permite elegir los permisos y emite tokens de 30 días. REST y WebSocket admiten plazos explícitos de 1 a 3650 días. Sustituir el valor 0 por un plazo válido y planificar la rotación. Listar tokens ya no crea uno. Evitar conceder tokens:manage a paneles de solo lectura.

Los eventos de intrusión se agrupan por área desde la primera señal hasta el segundo 60 inclusive. Las repeticiones no suman confianza. Los eventos críticos se mantienen separados. El adaptador actual sigue asignando main_house. Pendiente definir retención de incidentes en memoria.

## Laboratorio nativo

El ZIP solo requiere el entorno habitual de HA. Para comparar en un entorno de desarrollo aislado con Rust y Maturin, ejecutar desde la raíz:

```sh
cargo test --locked --workspace --manifest-path native/Cargo.toml
cargo build --locked -p argusd --manifest-path native/Cargo.toml
python native/check_guard.py
maturin build --locked --release -m native/py/Cargo.toml
python -m pip install --no-index native/target/wheels/argus_shadow-*.whl
ARGUS_SHADOW_COMPARE=1 python scripts/test_backend.py
```

La extensión compara únicamente la decisión de añadir, duplicar o separar señales ordinarias en una ventana activa. Los contadores shadow_checks y shadow_errors están en IncidentEngine. Sin extensión o sin la variable se conserva Python. Para volver al modo habitual, retirar la variable y reiniciar el laboratorio.

argusd acepta un único mensaje de 18 bytes por conexión TLS 1.3. GUARD_BIND define la dirección local, GUARD_CLIENT_CA una CA dedicada a clientes y GUARD_CERT y GUARD_KEY los archivos PEM del servidor. Usar exclusivamente en loopback. El mensaje de salud contiene 18 ceros. La comparación usa tipo 1, edad y ventana en microsegundos como dos enteros i64 big endian y un byte 0 o 1 para indicar repetición. El servidor procesa conexiones de forma secuencial y no tiene acceso a actuadores. No constituye una frontera de autorización independiente. Quedan pendientes autenticación de usuarios, autorización por acción, almacenamiento, recuperación y pruebas en otro equipo.

## Interfaz y reversión

El slider reutiliza el shader del dock y Motion sobre una capa decorativa. Mantiene CSS para movimiento reducido, contraste alto y equipos sin WebGL2. El panel sigue encargándose de los PIN. La promesa de apertura del teclado y la confirmación de la orden son etapas distintas. Queda pendiente reconciliar cortes de conexión y completar las pruebas físicas.

Para ensayar la actualización, respaldar la configuración del laboratorio, sustituir solo custom_components/argus con HA detenido y reiniciar. Para revertir, restaurar la carpeta de v3.10.1 y reiniciar. Revisar los tokens creados durante la prueba. La reversión del código no revoca credenciales. Falta validar HACS en HA OS, Container y Raspberry Pi, los binarios Linux y la aplicación Companion antes de publicar.

## Resultados locales

macOS ARM64 y Python 3.14.10 con Core 2026.12.4. Pasaron 333 pruebas de backend, 4 de Core con seis advertencias, 81 de Vitest, TypeScript y 2 de Rust. pnpm audit no reportó avisos conocidos. La compilación inicial mide 391 837 bytes. El ZIP de laboratorio se extrajo y verificó sin binarios nativos ni cachés de Python. No se auditó el registro de avisos de Rust. El proveedor ring de rustls emite un aviso de obsolescencia.

Con el wheel instalado, ejecutar `python native/check_shadow.py`. De 10 000 señales sintéticas, 9 999 fueron comparables y coincidieron. La mediana de siete series de 100 000 llamadas para clasificar una señal fue de 40,9 ns en Python y 57,1 ns al cruzar PyO3. La medición incluye la llamada desde Python y excluye almacenamiento y eventos HA. Antes de ampliar la migración conviene medir lotes.

El laboratorio de Guard rechazó un cliente sin certificado y permitió la consulta de salud y tres clasificaciones con certificado. Los certificados efímeros se eliminan al terminar.

Para los gestos, iniciar Vite en 127.0.0.1 puerto 49231. Con Playwright, Chrome y WebKit disponibles, ejecutar `node tests_browser/slides.cjs`. Se probó el componente en Shadow DOM con un comando simulado. Los gestos al 50, 90 y 99 por ciento y la pérdida de foco no emitieron órdenes. El extremo emitió una y la espera superior a 1,3 s bloqueó el segundo intento. Se retiró el canvas al activar movimiento reducido. No hay mediciones de FPS en dispositivos físicos.
