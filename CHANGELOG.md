## [3.10.3] - 2026-12-31

### Arranque y emblema

- Muestra el panel después de cargar su configuración visual sin bloquearlo por la carga del historial o de usuarios de Home Assistant. Ignora respuestas asíncronas que llegan después de cambiar o cerrar el panel.
- Evita el destello al iniciar el escudo: presenta el respaldo animado mientras se prepara WebGL y revela el canvas solo después de su primer fotograma válido.
- Conserva el rebote elástico de apertura y cierre del perfil con Motion y la velocidad del movimiento al invertir la transición.

### Sensores y sirenas

- Prioriza el nombre del dispositivo al elegir sensores y sirenas, agrupa sus entidades y oculta las entidades no disponibles que no estén ya configuradas.
- [Notas de versión](docs/RELEASE_NOTES_3.10.3.md) · [Notas de v3.10.2](docs/RELEASE_NOTES_3.10.2.md)

## [3.10.2] - 2026-12-31

### Alarma y disponibilidad

- Recupera intrusión, SOS y el modo asociado tras reiniciar. Restablece la salida de alarma que sigue siendo necesaria cuando el dispositivo está disponible y apagado. Reinicia los efectos de luces del incidente sin dejar tareas antiguas activas al recargar.
- Mantiene una intrusión disparada o SOS activo hasta una acción explícita. Los horarios siguen funcionando para los modos normales y para cancelar un armado que aún no ha terminado.
- Correlaciona incidentes por área durante 60 segundos, cuenta una señal por sensor y limita la retención por instancia.
- Verifica los PIN de armado, desarmado y detención de SOS fuera del bucle de Home Assistant. Serializa los intentos y descarta el resultado si cambia el estado o la configuración de credenciales.

### Panel y API

- Añade Motion en ventanas y menús y la lente Liquid Glass WebGL2 con alternativa CSS en los controles de desarmado y SOS. Mantiene los estados pendientes mientras se confirma la acción.
- Caducan las sesiones nuevas a la hora. Los tokens nuevos tienen alcance de lectura de estado por defecto y 30 días de validez. Enumerar tokens deja de emitir credenciales.
- Los eventos de auditoría nuevos incluyen sus metadatos en la comprobación de integridad.

### Laboratorio

- Añade reglas Rust opcionales mediante PyO3. El ZIP estándar de Home Assistant usa el motor Python.
- Añade Argus Guard con SQLite, autorización por passkeys, roles mTLS, adaptador de E/S y observador de Home Assistant. La validación física de Guard sigue pendiente.
- [Notas de versión](docs/RELEASE_NOTES_3.10.2.md) · [Configuración de laboratorio](docs/ARGUS_GUARD_LAB.md)

## [3.10.1] - 2026-12-31

- Actualiza Python de desarrollo y CI a 3.14.11, la versión estable más reciente de la rama 3.14. Corrige la omisión del inventario de dependencias de v3.10.0.
- Mantiene Python de Home Assistant como runtime del host; Argus no agrega requisitos Python a la integración.
- [Notas de versión](docs/RELEASE_NOTES_3.10.1.md) · [Auditoría de dependencias](docs/DEPENDENCIES_3.10.1_2026-12-31.md)

## [3.10.0] - 2026-12-30

- Corrige la supervisión de contactos al armar con configuraciones heredadas de sensores por modo y conserva la semántica de listas vacías explícitas.
- Restringe acciones API a paneles Argus cargados, valida solicitudes y corta conexiones WebSocket cuando se revoca o expira su token.
- Migra fondos heredados al almacenamiento privado de Home Assistant, evita crear nuevas copias públicas y elimina clientes JavaScript sin referencias.
- Corrige el registro y ciclo de vida del panel en Shadow DOM; añade movimiento por teclado al editor y mejora el foco, Escape y limpieza de ventanas.
- Mejora el contraste de botones primarios, secundarios, destructivos y distintivos de estado en la gestión de perfiles.
- Añade el asentamiento visual de widgets con Motion 15.0.4 y respeta la preferencia de movimiento reducido.
- Actualiza Vite, plugin de React, Three.js y pnpm. Mantiene TypeScript estable 7.1.2.
- [Notas de versión](docs/RELEASE_NOTES_3.10.0.md)

## [3.9.8] - 2026-12-22

- Mantiene el top bar flotante siempre fijo (`is-pinned`) con `env(safe-area-inset-top)` para eliminar el brinco detrás de la Dynamic Island al hacer scroll en iPhone.
- [Notas de versión](docs/RELEASE_NOTES_3.9.8.md)

## [3.9.7] - 2026-12-22

- Respeta `env(safe-area-inset-top)` en el top bar flotante (`is-pinned`) para que en iPhone nunca suba detrás de la Dynamic Island o la barra de estado al hacer scroll.
- [Notas de versión](docs/RELEASE_NOTES_3.9.7.md)

## [3.9.6] - 2026-12-22

- Agrega opción **Omitir sensor (Bypass)** por sensor dentro del editor de Zonas: permite marcar con un check cualquier sensor para que no dispare la alarma (permanente o por cierto tiempo en minutos u horas).
- Respeta `bypass_until` automáticamente en armado, bloqueo de sensores, voz TTS y disparo de alarma hasta que venza el tiempo configurado.
- Mejora el parpadeo en luces RGB al dispararse la alarma (`blocking=False` tolerante a timeouts) y asegura el apagado con restablecimiento neutro al desarmar.
- [Notas de versión](docs/RELEASE_NOTES_3.9.6.md)

## [3.9.5] - 2026-12-22

- Filtra sensores de batería, voltaje y diagnóstico en selectores de Modos y Zonas (especialmente en dispositivos Matter multientidad) y prioriza el nombre real de cada entidad en lugar de sobrescribirlo con el nombre del dispositivo.
- Limpia prefijos e IDs de entidad (`binary_sensor.*`, `sensor.*`) en los avisos TTS de voz y reglas de mensaje.
- Corrige el guardado y eliminación de sensores en Zonas cuando existen entidades o dispositivos previos ya retirados en Home Assistant, y actualiza el resumen de zonas al instante.
- Evita repetir el aviso `"Argus armado en modo X"` cuando todos los sensores abiertos terminaron de cerrarse durante el armado en espera y ya se anunció el cierre completo.
- [Notas de versión](docs/RELEASE_NOTES_3.9.5.md)

## [3.9.4] - 2026-12-18

- El chequeo público de salud devuelve solo disponibilidad, versión y runtime; ya no incluye identificadores ni estados del panel.
- El permiso `status:read` permite consultar el estado sin armar, desarmar, activar SOS ni administrar tokens. Los tokens existentes con `control` mantienen su respuesta y sus permisos.
- La emisión de tokens rechaza listas de permisos vacías o inválidas y solicitudes JSON malformadas. Omitir los permisos conserva el comportamiento anterior.
- [Notas de versión](docs/RELEASE_NOTES_3.9.4.md)

## [3.9.3] - 2026-12-18

- Publica con un número de versión nuevo la migración del editor y la actualización de dependencias ya incorporadas.
- Actualiza el README, manifest, frontend y notas para distinguir esta compilación.
- [Notas de versión](docs/RELEASE_NOTES_3.9.3.md) · [Auditoría y verificación](docs/DEPENDENCIES_2026-12-18.md)

## [3.9.2] - 2026-12-18

- Migra el editor a React Grid Layout 3.1.0 y react-resizable 5.0.0.
- Conserva arrastre con pulsación prolongada, redimensionado elástico desde la esquina y tamaños por widget.
- Calcula las vistas previas desde el diseño original del gesto y devuelve a su lugar a los widgets vecinos al pasar sobre ellos.
- Preserva los diseños guardados de escritorio, tableta y móvil y limita cada escritura al perfil activo.
- Actualiza TypeScript estable a 7.1.2, Node.js a 26.15.1, pnpm a 12.30.1, Vite a 8.4.4 y herramientas CI.
- [Notas de versión](docs/RELEASE_NOTES_3.9.2.md) · [Auditoría y verificación](docs/DEPENDENCIES_2026-12-18.md)

## [3.9.1] - 2026-12-14

- Actualiza Node.js LTS, pnpm, React Grid Layout, Vite, tipos de React y herramientas CI.
- Conserva TypeScript 7.1.1-rc y ES2026 por compatibilidad del compilador.
- Retira dependencias frontend directas sin uso y deduplica react-resizable.
- [Notas de versión](docs/RELEASE_NOTES_3.9.1.md) · [Auditoría](docs/DEPENDENCIES_2026-12-14.md)

## [3.9.0] - 2026-12-12

- **API REST v1, WebSocket en vivo y Access Tokens en Home Assistant**:
  - Generación automática y gestión de Access Tokens Bearer (`argus_tok_...`) desde **Configuraciones de Argus → Control de Acceso y Usuarios**.
  - Endpoints REST `/api/argus/v1/{health,status,alarm/arm,alarm/disarm,alarm/sos,logs,audit,settings/tokens*}` y stream WebSocket `/api/argus/v1/ws?token=...&channels=events,logs`.
  - Documentación y hoja de ruta en [docs/STANDALONE_API_ROADMAP.md](docs/STANDALONE_API_ROADMAP.md).
- **Correcciones TTS**:
  - Normaliza nombres de dispositivos/sensores en MAYÚSCULAS (`PORTÓN VEHICULAR` → `Portón Vehicular`) para que Google TTS no los deletree letra por letra.
  - Corrige `_voice_expected_states` al cerrar el último sensor en armado en espera para garantizar que siempre anuncie `Todos los sensores cerrados. Argus armado en modo {mode}.` (mientras que si todos ya estaban cerrados al inicio dice `Argus armado en modo {mode}.`).
- [Notas de versión](docs/RELEASE_NOTES_3.9.0.md)

## [3.8.9] - 2026-12-12

- Recupera el estado de armado y solicitudes pendientes tras reiniciar, vuelve a evaluar sensores y activa la alarma ante contactos que quedaron abiertos durante la desconexión.
- Conserva el desarmado manual frente al horario hasta un nuevo armado manual.
- Apaga las luces usadas como salida de alarma al desarmar y cancela sus pulsos.
- Oculta la barra superior en Argus Card embebida en Lovelace.
- Backend y compatibilidad CI actualizados a Home Assistant 2026.12.2.
- [Notas de versión](docs/RELEASE_NOTES_3.8.9.md)

## [3.8.8] - 2026-12-10

- **Armado en espera completo**: anuncia `{closed}. Falta {sensors}.` al cerrar sensores intermedios (incluyendo `cerrado`/`está abierto`) y anuncia `Todos los sensores cerrados. Argus armado en modo {mode}.` al cerrar el último sensor incluso sin retardo de salida (`arming_time = 0`).
- **Cuadro de mensajes TTS actualizado**: los ejemplos simulados, los placeholders y la edición de mensajes personalizados ahora muestran directamente las frases predeterminadas actuales sin zonas, y al desmarcar `Usar mensaje predeterminado` rellenan la frase actual para editarla.
- [Notas de versión](docs/RELEASE_NOTES_3.8.8.md)

## [3.8.7] - 2026-12-10

- **Solo sensores por defecto en todo `arming_voice.py`**: elimina por completo los prefijos `Zona de ...` y conteos de zonas en los mensajes predeterminados de armado, sensores pendientes, alarma disparada y cierre de sensor mientras no se active explícitamente un modo con zonas.
- **Sin mensaje de cancelación al desarmar**: al desarmar durante el armado (`arming`), anuncia directamente el desarmado (`Argus desarmado desde Apple Casa.` o `Argus desarmado por {perfil}.`) sin decir `Argus cancelado de armarse`.
- [Notas de versión](docs/RELEASE_NOTES_3.8.7.md)

## [3.8.6] - 2026-12-10

- **Desarmado desde Apple Casa y sin doble anuncio**:
  - Al desarmar desde HomeKit, anuncia únicamente `Argus desarmado desde Apple Casa.` (EN: `Argus disarmed from Apple Home.`).
  - Al desarmar desde Home Assistant / Argus, anuncia únicamente `Argus desarmado por {perfil}.` (sin añadir `Modo anterior`).
  - Al cancelar un armado en curso (`arming`), evita anunciar dos veces (`Argus cancelado de armarse` + `Argus desarmado`).
- [Notas de versión](docs/RELEASE_NOTES_3.8.6.md)

## [3.8.5] - 2026-12-10

- **Migración automática de TTS al actualizar**: limpia las plantillas de voz heredadas (`arming_voice_message_*`) y ajusta `voice_message_rules` a `sensors_only` una sola vez al actualizar, aplicando de inmediato las nuevas frases concisas sin zonas y conservando tus altavoces, motor TTS y cualquier ajuste manual posterior.
- **Consistencia de desarmado en API/UI**: alinea el mensaje predeterminado de desarmado en `websocket_api.py` (`Argus desarmado.`).
- [Notas de versión](docs/RELEASE_NOTES_3.8.5.md)

## [3.8.4] - 2026-12-10

- **Interfaz Liquid Glass y WebGL2**: añade dock líquido WebGL2 con desplazamiento elástico para modos y vistas, barra superior flotante que se oculta automáticamente al abrir modales o entrar en pantalla completa, menús desplegables translúcidos oscuros y mejoras responsive en móvil y selector de perfil.
- **Localización completa ES/EN**: limita el idioma de la interfaz a español e inglés con traducción completa (incluyendo exportación PDF del historial), manteniendo la configuración de voz TTS independiente.
- **Voz TTS natural y predeterminada en solo sensores**: establece `sensors_only` como modo predeterminado (y en actualización), simplifica las frases de armado/desarmado (`Argus desarmado por {perfil}.`), alertas iniciales y sensores adicionales (`Alerta: también se abrió {sensor}.`), y añade editor YAML para reglas de voz.
- **Luces de alarma y restauración**: parpadeo real en rojo (`flash_blink`) para luces de color y restauración neutra antes de apagar para que HA y HomeKit no conserven el color rojo al volver a encenderlas manualmente.
- **Mantenimiento**: actualiza herramientas frontend y CI, reduce escaneos periódicos de branding, retira código muerto y mantiene compatibilidad con Home Assistant Core 2026.11.3 / 2026.12.0.
- [Notas de versión](docs/RELEASE_NOTES_3.8.4.md)

## [3.8.3] - 2026-11-29

- Evita que aparezcan formularios sin estilo al abrir Argus y ofrece reintentar si falla la carga de la hoja de estilos.
- Restablece la distribución vertical del resumen de seguridad para que el estado, los contadores y «Verificar zonas» ocupen todo el ancho disponible.
- [Notas de versión y validación](docs/RELEASE_NOTES_3.8.3.md)

## [3.8.2] - 2026-11-29

- Prepara los recursos de la interfaz y, cuando corresponde, Three.js mientras se muestra el selector de perfiles.
- Restablece el acceso a los ajustes en móvil y elimina las reglas antiguas de posicionamiento del menú.
- Simplifica el arranque móvil y evita mostrar un núcleo provisional mientras carga el renderizador.
- [Notas de versión y validación](docs/RELEASE_NOTES_3.8.2.md)

## [3.8.1] - 2026-11-29

- Centra el núcleo de la Central de Seguridad en escritorio y móvil, en vertical, horizontal y pantalla completa.
- Conserva la lente original de Three.js con WebGL y mantiene el giro y la perspectiva con CSS cuando el renderizador falla.
- Mantiene la animación con el foco táctil y respeta la preferencia de movimiento reducido.
- [Notas de versión](docs/RELEASE_NOTES_3.8.1.md) · [Auditoría](docs/AUDIT_SECURITY_EMBLEM_PR66.md)

## [3.8.0] - 2026-11-27

- Añade confirmación por grupos de sensores, acciones de Companion App y PIN de override para armado en espera.
- Protege el estado armado restaurado y permite configurar tópicos MQTT por instancia.
- [Configuración y notas de versión](docs/RELEASE_NOTES_3.8.0.md)

## [3.7.12] - 2026-11-27

- Sincroniza los metadatos de integración, frontend y publicación sobre la base v3.7.11.
- [Notas de versión](docs/RELEASE_NOTES_3.7.12.md)

## [3.7.11] - 2026-11-26

- Actualiza Vite, Vitest, Rolldown y PostCSS. Reduce el tiempo mediano de compilación alrededor de un 12 % en CI.
- Regenera los lockfiles y valida npm y pnpm 12.24.0. Simplifica el árbol WASI al retirar EMNAPI.
- Verifica Home Assistant Core 2026.11.3, HACS, Hassfest y Linux ARM64. [Notas completas](docs/RELEASE_NOTES_3.7.11.md)

## [3.7.10] - 2026-11-17

- Actualiza Vite a 8.3.8 y el plugin React a 6.3.0, conservando TypeScript 7.0.2.
- Alinea compilación y CI con Node 26.13.1 LTS y Home Assistant 2026.11.2; actualiza uv y las acciones de GitHub.
- Regenera y verifica los lockfiles de dependencias.

## [3.7.9] - 2026-11-11

- Arrastrar widgets con el mismo gesto de pulsación larga y calcular cada vista previa desde el diseño inicial para que los vecinos vuelvan a su sitio al pasar de largo.
- Confirmar la distribución al soltar, restaurarla al cancelar y conservar los perfiles de móvil y escritorio.
- Redimensionar desde la esquina con resistencia elástica y retorno animado. Ofrecer tamaños por widget y respetar la preferencia de movimiento reducido.

## [3.7.8] - 2026-11-11

- En el panel directo de Argus, ocultar el encabezado redundante y quitar el marco y relleno exterior de la consola para aprovechar el ancho disponible, como Argus Card.
- Mantener intactos el host y la navegación de Home Assistant, Argus Card (modo compacto y completo) y las reglas de pantalla completa.
- Validar el layout en Chromium con anchos de móvil, tablet y escritorio; Safari/iPhone y una instalación real de Home Assistant quedan pendientes.

## [3.7.7] - 2026-11-10

- Evitar notificaciones repetidas cuando llegan órdenes de desarmado duplicadas o concurrentes.
- Invalidar notificaciones y TTS pendientes al cambiar de estado; descartar anuncios vencidos o que ya no correspondan al estado actual del panel.
- Ignorar comandos de armado/desarmado MQTT retenidos y no interpretar la recuperación de presencia `unknown/unavailable` como llegada o salida.
- Identificar el origen de horarios recuperados después de un reinicio. Conservar el aviso de coacción incluso si el estado cambia durante la entrega.
- Capturar el perfil Argus y el contexto de usuario al iniciar la operación; identificar HomeKit sin atribuir una persona cuando Apple no la informa.
- Validar transiciones y anuncios con Home Assistant Core 2026.11.1. No se han probado los altavoces físicos ni se pudo reconstruir retrospectivamente el origen de avisos anteriores.

## [3.7.6] - 2026-11-08

- Conservar el núcleo 3D original al cambiar orientación; el fallback SVG queda para modo esencial o fallo de WebGL.
- Respetar las áreas seguras laterales y verticales del iPhone en fullscreen horizontal.
- Mostrar Zonas, Listas y Pendientes como títulos sobre sus cantidades, sin cápsulas anidadas.
- Evitar el recorte de encabezados dentro de los paneles desplazables en horizontal.
- Añadir regresión automatizada para impedir que la orientación active el fallback.

## [3.7.5] - 2026-11-06

- Respetar los cuatro márgenes safe-area-inset en el detalle de zonas para que cierre y estado no invadan el notch ni el borde inferior.
- Incluir las correcciones de panel y fullscreen de v3.7.4. Sin cambios al diseño del núcleo.

## [3.7.4] - 2026-11-06

- Eliminar la regla heredada que ocultaba la verificación y los conteos en fullscreen.
- Unificar navegación contextual; conservar banner y conteos fuera del cuerpo desplazable, ocultando e inhabilitando los controles de fondo mientras se consulta información.
- Mantener la altura exterior del panel al abrir el detalle y recuperar el resumen/foco/scroll al cerrar.
- Ocultar filas de sensores no solicitadas en desarmado y separar conteos globales de los requisitos de armado por modo.
- Mostrar estados no verificables sin clasificarlos como cerrados; simplificar filas y selector de zona.
- Limitar la prueba física de Todas las zonas a sensores de zonas activas; conservar alcance heredado cuando no hay zonas.
- Preservar los archivos y recursos del núcleo de seguridad. Ver docs/audits/PANEL_CONTEXT_3.7.4.md.

## [3.7.3] - 2026-11-06

- Mantener el bloqueo de cada reproductor tras aceptar tts.speak para evitar pisar el audio anterior.
- Aplicar espera estimada por longitud y duración/posición de contenido nuevo, con límites y sin usar la duración de música previa.
- Ampliar el timeout de síntesis/entrega a 60 segundos y liberar recursos al cancelar.
- Añadir cuatro pruebas de cola con reloj virtual. Prueba audible física pendiente.

## [3.7.2] - 2026-11-06

- Limitar diagnóstico y listas de zonas a sus sensores; conteos Listas/Pendientes accionables, cristales con acceso directo al diagnóstico y cierre coherente.
- Corregir el área de contexto en fullscreen bajo y acotar listas de sensores.
- Giro SVG mediante JavaScript en el fallback y pantallas táctiles bajas, con color por zona y respeto a movimiento reducido.
- Editor TTS sencillo por aviso: frase, zonas y estados; conteos calculados con datos HA y conservación de textos anteriores.
- Añadir modo real y sensor/zona causante a avisos personalizados; desarmado con perfil Argus autenticado o fuente HomeKit sin inventar la persona.
- Documentación: docs/VOICE_EDITOR.md y docs/RELEASE_NOTES_3.7.2.md. Pruebas físicas de panel/audio pendientes.

## [3.7.1] - 2026-11-06

- Distribución acotada para fullscreen horizontal de poca altura: cabecera, controles/núcleo y sensores desplazables.
- Evitar que los detalles de zonas desplacen las áreas principales fuera del viewport.
- Validación visual en dispositivos físicos pendiente.

## [3.7.0] - 2026-11-06

- Verificación de zonas en fullscreen, selección global persistente y acceso a todas las zonas con atención.
- Contexto horizontal con scroll y orden vertical con áreas seguras.
- Incluye todos los cambios de v3.0.6. Ver docs/RELEASE_NOTES_3.7.0.md y sus limitaciones de validación visual.

## [3.0.6] - 2026-11-06

Ajustes responsive, configuración directa TTS y organización de selectores. Véase docs/RELEASE_NOTES_3.0.6.md.

## [3.0.5] - 2026-11-06

- Medir el espacio visible de la consola vertical para adaptar únicamente el núcleo, manteniendo los tamaños de modos, SOS y controles.
- Corregir la prioridad de estilos y usar la orientación del viewport para dimensionar el núcleo.
- Reorganizar hogar/estado/salida en móviles estrechos para evitar solapamientos y mantener nombres legibles.
- Mejorar las zonas SVG con etiquetas mayores, nombres accesibles y selección táctil/teclado.
- Quitar el fondo rectangular del panel contextual.
- TypeScript, build y 69 pruebas frontend pasan. Verificación visual pendiente en dispositivos físicos.

## [3.0.4] - 2026-11-06

- Mostrar sensores heredados de todos los modos directamente en el selector de zona; quitar sensores conserva el contexto del editor.
- Mantener giro del núcleo SVG sin WebGL, haya zonas configuradas o no.
- Separar hogar/estado/conexión, mejorar nombres de modos y adaptar el núcleo y esquinas a pantalla visible portrait/landscape.
- Ver docs/RELEASE_NOTES_3.0.4.md y examples/configuration.yaml.

## [3.0.3] - 2026-11-06

- Corregir zonas desactivadas que aparecían en el panel; arreglar `yaml` no definido en ajustes TTS.
- Aplicar alto contraste al historial dentro del widget y mejorar legibilidad y distribución vertical dinámica del núcleo.
- Añadir giro ligero CSS cuando WebGL no está disponible o está activo rendimiento esencial; respetar movimiento reducido.
- Ver docs/RELEASE_NOTES_3.0.3.md para alcance y límites de validación.

## [3.0.2] - 2026-11-06

- Sincronizar el cargador frontend con la versión publicada; corrige las pruebas de versión que impedían crear la release 3.0.1.

## [3.0.1] - 2026-11-06

- Mostrar sensores heredados de modos globales y permitir importarlos al borrador de una zona para revisar antes de guardar.
- Separar cabecera y núcleo en pantalla completa vertical y abrir verificación en una capa desplazable.
- Ocultar verificación sin zonas activas y destacar zonas pendientes.
- Retirar Escudo de cristal del perfil; preferencias antiguas vuelven a Núcleo.
- Abrir la configuración TTS desplegada y consultar la alarma seleccionada.
- Color por luz y respiración lenta/media/rápida con soporte de transición; historial con alto contraste.
- Validación física y diagnóstico de errores TTS concretos pendientes; ver docs/audits/V3_ZONES_PORTRAIT.md.

## [3.0.0] - 2026-11-06

Detalles completos: [notas v3.0.0](docs/RELEASE_NOTES_3.0.0.md), [migración](docs/MIGRATION_3.0.0.md) y [YAML opcional](examples/configuration.yaml).

- Integra el desarrollo local del dashboard, núcleo adaptativo, responsive, diagnóstico y seguridad de interacción.
- Conserva funcionamiento sin zonas y configuración heredada de v2.6.8.
- Preserva destinos TTS y etiquetas antiguas durante la migración.
- Centraliza la voz en Modos / SOS y conserva opciones anteriores.
- Prepara compatibilidad y pruebas con Home Assistant Core 2026.11.0.
- Añade guía de actualización y notas de publicación.

## 2.9.159 — Corrección contextual local

Selector contextual compartido, diagnóstico humanizado y actualización por cambios HA; compatibilidad previa para pruebas físicas. TypeScript, build y 81 pruebas frontend aprobados. Validación integral de navegador y laboratorio aún pendiente.

## [2.9.160] - 2026-11-05

### Fixed
- Mostrar en el diagnóstico contextual el estado de contacto, el tiempo que sigue abierto, la disponibilidad y el estado/porcentaje de batería cuando Home Assistant lo proporciona.
- Identificar claramente como no segura una entidad informativa como el próximo amanecer; no interpretarla como contacto abierto/cerrado.

### Verified
- Añadidos contratos backend para contacto abierto, disponibilidad, batería y entidades informativas.

## [2.9.158] - 2026-11-05

### Updated
- Alinear el laboratorio local con Home Assistant Core 2026.11.0 estable, su frontend 20261028.4, Python 3.14 y las dependencias actuales de React/Three.js/Vite.
- Recompilar el bundle y el ZIP local de Argus 2.9.158; añadir diagnósticos agregados de la integración sin exponer PIN ni IDs de entidades.
- Conservar el diseño aprobado y la versión Argus existente; sin publicación, tag ni despliegue.

### Verified
- 80 pruebas frontend, TypeScript, build y smoke tests de compatibilidad con Core 2026.11.
- Home Assistant inicia en `127.0.0.1:8123`; los recursos estáticos servidos coinciden byte por byte con los locales.
- La suite backend amplia conserva fallos de contratos/fixtures pendientes, documentados en `docs/LOCAL_HA_2026.11_MIGRATION.md`.

## [2.9.152] - 2026-11-05

### Fixed
- Evitar reasignaciones redundantes del buffer Three.js ante cambios de clase ajenos al perfil gráfico y ante notificaciones de tamaño sin cambio real.
- Reducir a una sola operación el ajuste de tamaño y densidad del buffer WebGL durante redimensionados.
- Distinguir el PIN de armado del PIN de perfil en el teclado compartido, manteniendo el flujo de autenticación existente.
- Conservar estados activos de sensores contextuales como `recording`, `active`, `abierto`, `activa`, `tamper` y `vibration`.

### Validated
- Recorridos de scroll, pantalla completa, barra lateral de Home Assistant y cambio de perfil ejecutados en Safari nativo sobre el bundle 2.9.151.
- Fluidez visual de esos recorridos sigue pendiente de verificación sostenida; las métricas de rAF estuvieron contaminadas por Inspector/automatización y no atribuyen causalidad.
- Documentada evidencia Safari, limitaciones y procedimiento manual en `docs/SAFARI_UX_2.9.151.md`.

## [2.9.151] - 2026-11-04
- Consolidación local del backend, frontend, pruebas y bundle de las Fases 1–8.
- Fase 8 completada con validación disponible. PIN, SOS y confirmaciones comprobados en laboratorio aislado.
- Pendientes específicos de Safari nativo, tacto y lectores de pantalla físicos conservados en documentación.

## [2.9.150] - 2026-11-04
- Cierre local de Fase 7: diagnóstico contextual y pruebas guiadas y libres por zona.
- Recuperar progreso y último informe confirmado tras reconexión WebSocket. Incorporar selección de zona por teclado y foco visible.
- Validar en Chrome y Home Assistant aislado con entidades virtuales. Las verificaci…8092 tokens truncated…, tablet y pantalla completa.
- Material de cristal sutil, tipografía de sistema, selección de modos accesible y transición breve del escudo al cambiar estado.
- Iconos animados según dominio y device_class de Home Assistant: puerta, cerrojo, garaje, ventana y movimiento/presencia. No se deducen del nombre. Sensores no disponibles muestran un aviso.
- Batería baja en porcentaje, filas de sensores de ancho uniforme y menos efectos continuos.
- Pantalla nocturna roja opcional: lux o horario, presencia, recuperación por interacción, exclusión durante alarmas y alto contraste.
- Brillo físico opcional mediante entidad number de HA y solicitud web de Wake Lock. Compatible con clientes web que carguen Argus; el control físico depende de las entidades y capacidades del dispositivo.
- Respeto de movimiento reducido y alto contraste; limpieza del modo nocturno al desconectar el panel.

## [2.5.8] - 2026-10-07

### Responsive Console, Accurate State and Dependency Security
- Refresh the security console when alarm attributes or Home Assistant connectivity change, so blocking sensors and connection status do not remain stale.
- Render every configured alarm instance in the full panel and honor explicit instance selection; remove fuzzy sensor matching that could show a similarly named sensor.
- Preserve hidden dashboard widget nodes so they can be restored, stabilize layout hydration, and scope dashboard translations to the owning panel.
- Avoid full dashboard reloads after arm/disarm actions and prevent overlapping Walk Test polls; cancel outstanding panel timers when disconnected.
- Improve fullscreen sizing with dynamic viewport height, safe-area spacing, vertical scrolling, compact wrapping and 44px touch targets. Route fullscreen actions to the selected alarm.
- Update nanoid, React Vite plugin, Vite, react-grid-layout and source-map-js. The source-map-js update resolves the reported high-severity advisory.

### Pantalla adaptable, estados precisos y seguridad de dependencias
- Actualizar la consola cuando cambian atributos de alarma o la conexión de Home Assistant para evitar sensores bloqueantes y conexión desactualizados.
- Mostrar todas las alarmas configuradas en el panel completo, respetar la instancia seleccionada y retirar la búsqueda aproximada de sensores.
- Conservar los nodos de widgets ocultos para restaurarlos, estabilizar la carga del diseño y aislar las traducciones por panel.
- Evitar recargar todo el panel al armar/desarmar, impedir consultas Walk Test simultáneas y limpiar temporizadores al desconectar.
- Adaptar pantalla completa al viewport dinámico, áreas seguras y pantallas pequeñas; permitir desplazamiento y botones táctiles de 44px.
- Actualizar dependencias de frontend y corregir la alerta alta de source-map-js.

## [2.5.7] - 2026-10-02

### Unobstructed Fullscreen & Symmetrical Sensor Grid
- Relocated the fullscreen toggle button (`⛶`) from the bottom-right corner to the top-right console HUD (`console-hud-right`) next to the status badge, eliminating any obstruction with sensor chips regardless of the number of active sensors.
- Aligned sensor chips cleanly on their left axis (`align-items: flex-start`) with centered container positioning in Column 3, removing the jagged right-staircase effect while preserving the snug name-to-status spacing without void gaps.
- Symmetrically balanced Column 1 (`liquid-stack`), Column 2 (`entry-icon`), and Column 3 (`console-sensors`) with centered grid tracks across desktop and container queries.

## [2.5.6] - 2026-10-02

### Centered Security Console & Resilient Sensor Resolution
- Perfect horizontal centering of the `CONECTADO` pill and central shield icon in the Security Console across desktop and wide containers via balanced `1fr auto 1fr` grid layouts.
- Resilient sensor resolution in both `SecurityConsole.tsx` and `argus-panel.ts` with prefix trimming (`sensor_`), preposition normalization (`_de_`, `_del_`, `_la_`), domain swaps (`binary_sensor.` <-> `sensor.`), `friendly_name` matching, and keyword token matching (resolving Omni Tuya Local entities like `binary_sensor.sensor_puerta_de_bodega`).
- Deep-sleep attribute recovery fallback for Tuya/Omni Tuya Local contact sensors reporting temporary sleep states.
- Include `disarmed` mode in the dashboard sensor collection fallback union.

## [2.5.5] - 2026-10-02

### Authentic macOS Boot Progress & Offline Connection Guard
- Replace infinite CSS looping animation on bootloader with state-driven progress bar that reflects real HA connection and loading stages.
- Halt progress bar and display "Sin conexión con Home Assistant" with reload action when Home Assistant is offline.
- Rapidly and smoothly complete progress bar to 100% and fade out curtain only when HA is connected and profiles/dashboard are fully ready.

## [2.5.4] - 2026-10-01

### Snug Sensor Chips & Void Gap Elimination
- Eliminate empty void gap between sensor name and status label using a tight `flex-start` layout (`gap: 8px`).
- Change sensor chip width to `fit-content` so each pill neatly wraps its content without stretching across the column.
- Align sensor pills to the right edge on desktop and center on mobile.

## [2.5.3] - 2026-10-01

### Compact UI & Tuya Local Sensor Fix
- Reduce sensor chip height from 48px to 34px with tighter padding and smaller lock icons for a compact, information-dense layout.
- Support Omni Tuya Local / Tuya Local sensor states (`true`, `false`, `1`, `0`, `detected`, `tamper`, `vibration`) in UI and backend so correctly connected sensors no longer show "No disponible".
- Add `_getEntityState()` helper with case-insensitive and linear-scan fallback for robust entity resolution.
- Accelerate profile selection transition from ~2.4s to ~550ms with instant tactile click feedback.
- Replace legacy shield loading icon with official Argus logo and Apple macOS-style boot progress bar on cold boot and page refresh.

## [2.5.2] - 2026-10-01

### Corrective and Visual Polish Release
- Rebalance sensor chip proportions with right-aligned status, delay, and battery badges, and bound max-width to eliminate wasted whitespace in fullscreen.
- Introduce custom 3D Liquid Glass SVG clock icons for instant (0s) and custom sensor delays in console chips and mode configuration.
- Upgrade PDF activity report logo to high-definition 1024x1024 artwork rendered at 384x384 ultra-sharp resolution, positioned on the left side of the header followed by metadata.
- Fix sensor availability display discrepancy so offline/unavailable sensors correctly reflect "No disponible" consistently across both the security console and modes views.
- Add resilient normalized and case-insensitive entity lookup for partition sensors.

## [2.5.1] - 2026-10-01

### Corrective and Evolutionary Release
- Refresh live security-console sensor chips and battery levels in real-time upon Home Assistant state changes.
- Remove unrequested floorplan and daily activity widgets from dashboard and filter legacy widget IDs in saved layouts.
- Completely remove "Vacation" arming mode across UI, backend, services, and integrations; migrate legacy configurations safely without reducing sensor coverage.
- Restore original Argus logo in activity history PDF and fix local calendar date formatting (Costa Rica UTC-6).
- Implement Sensor Walk Test (Alarmo feature) with countdown timer, sensor status tracking, audit logging, and Web Audio chime.
- Implement per-sensor delays (Alarmo feature) supporting instant triggers (0s), custom delays, and visual badges on sensor chips.
- Improve visual styling for unavailable sensors with dedicated dashed-border cards, aligned alert SVG icons, and synchronized status in Modos view.

## [2.5.0] - 2026-10-01

### Security and reliability
- Harden authentication, PIN handling, storage access, media endpoints, presence checks, and WebSocket request validation.
- Add regression coverage and automated dependency security checks; refresh stable frontend dependencies and lockfile.
- Fix dashboard layout, sensor labels, responsive rendering, and optional floorplan response handling.

### Arming and bridge interoperability
- Publish generic arming transition state and target attributes so compatible HAP adapters can expose pending arming outside HomeKit Bridge.
- Preserve HomeKit Bridge behavior and Argus's supported modes: disarmed, home, away, and night.

### Dashboard and activity history
- Add security readiness insights and an interactive live floorplan widget. These experimental widgets are removed in v2.5.1 following user feedback.
- Export activity history as a real downloadable PDF, localized to the selected Argus language.

## [2.4.22]
- Collapse the hidden React editor grid in compact Lovelace cards so persisted widget layouts cannot add thousands of pixels of blank height.

## [2.4.21]
- Prevent Home Assistant dashboard layout from stretching the Argus custom card beyond its content.

## [2.4.20]
- Stop copying the startup fullscreen height into Lovelace cards; compact dashboards now use intrinsic content height.

## [2.4.19]
- Fix Lovelace card row sizing so compact Argus panels do not reserve six empty rows.

## [2.4.18]
- Fix embedded Lovelace card height so compact panels do not reserve viewport space.
- Keep sensor labels and ABIERTO/CERRADO status readable in both dashboard and sidebar render paths.

## [2.4.17]

- Keep sensor names readable by removing generated type suffixes and preventing letter-by-letter wrapping.
- Add a deeper 3D lock transition with a soft rebound.
- Force embedded Lovelace cards to follow content height instead of reserving viewport space.

## [2.4.16]

- Complete local Argus brand assets with high-density icon and logo variants for Home Assistant 2026.9.4.

## [2.4.15]

- Make the Argus Lovelace card size to its content instead of reserving viewport height.
- Preserve fullscreen sizing separately.

## [2.4.14]

- Preserve original friendly sensor names such as Puerta Principal.
- Remove only the technical DPS 4 suffix.
- Smooth and slow the lock open/close zoom transition.
- Prevent character-by-character wrapping on mobile.

## [2.4.13]

- Unify mobile sensor layout to one readable column.
- Remove technical labels such as Puerta, Door and DPS 4 from sensor names.
- Ship the corrected React bundle used by the add-on bootstrap.

## [2.4.12]

- Keep sensor cards stable when state changes.
- Remove technical suffixes such as Puerta/DPS 4 from displayed labels.
- Hide battery warnings from the live console; keep them in activity history.
- Smooth lock-state transitions.

## [2.4.11]

- Improve sensor labels in normal and fullscreen views.
- Add animated liquid-glass lock states.
- Keep SOS disarm control visible and require call confirmation.

# Changelog

## [2.4.10]
- Align runtime version contracts and thread-safe sensor event dispatch.

## [2.4.5]
- **Aggressive Multi-Layer Brand Patch & Shadow DOM Piercing**: Completely overhauled `argus-brand-patch.js` with automated `Element.prototype.attachShadow` monkey-patching, recursive shadow tree traversal, continuous background polling, and capturing error listeners. Ensures the Argus brand shield displays immediately in HACS dynamic tables without being blocked by Web Component encapsulation.

- **Global Brand Asset Redirection for HACS (`argus-brand-patch.js`)**: Added client-side interceptor that redirects hardcoded external CDN requests (`https://brands.home-assistant.io/_/argus/...`) to locally served assets (`/api/argus_static/brand/dark_icon.png`). Injected globally across Home Assistant via `add_extra_js_url` and Lovelace resources, guaranteeing the official shield icon renders immediately in HACS without waiting for upstream HACS brands proxy support.
- **Total Elimination of Cold-Boot FOUC**: Removed blocking `@import` font loading in Shadow DOM and added direct inline protection to initial curtain and root layout wrappers, completely preventing black-and-white unstyled text flashes on browser boot.

## [2.4.3]
- **Auto-Healing Brand Assets & Cache Purging**: Automatically verifies and syncs brand assets (`icon.png`, `dark_icon.png`, `logo.png`, `dark_logo.png`) into `brand/` at startup. Ensures Home Assistant loader's in-memory `Integration` instance registers `has_branding = True`. Automatically purges stale 404 placeholder caches from `.cache/brands/integrations/argus`.

## [2.4.2]
- **Cold Boot FOUC & Squished Layout Total Elimination**: Solved the cold-boot unstyled DOM flash when opening Argus immediately after Home Assistant restarts. Enforced `.wrap { display: none !important; }` by default until session authorization (`.wrap-ready`), and added a native Shadow DOM dark glass curtain overlay (`#argus-initial-curtain`) with a glowing Argus shield and animated progress bar that renders instantly and fades out smoothly.
- **Brand Assets & Static Proxy Optimization**: Added full high-resolution brand assets to both `custom_components/argus/brand/` and `custom_components/argus/www/brand/`, allowing direct access via `/api/argus_static/brand/icon.png`.
- **HACS Distribution Packaging**: Normalized release archive `argus.zip` directory layout so HACS extracts `manifest.json`, `brand/`, and `www/` cleanly to the integration root.
- **Frontend Versioning**: Updated bootstrap loader to `v=2.4.2` for automatic cache invalidation across client browsers.

## [2.4.1]
- **Official Home Assistant 2026.3+ Brand Assets**: Shipped full high-resolution brand assets (`icon.png`, `logo.png`, `dark_icon.png`, `dark_logo.png`) directly into `custom_components/argus/brand/`, fully complying with the new local brand images specification and ensuring proper logo display in HACS and Home Assistant UI.
- **Liquid Bubble Mode Navigation (iOS/macOS Fluid Spring)**: Redesigned the "Modos / SOS" active pill transition with organic spring physics (`cubic-bezier(0.34, 1.56, 0.64, 1)`), multi-stop liquid glass specular gradients, dynamic glowing shadows, and persistent DOM preservation preventing tab destruction. Added full vibrant styling for `.bubble-sos`.
- **Card Spacing & Proportions**: Removed inline `style="flex:1"` from `.github-header` in `#w-github`, eliminating the excessive vertical void between header text and community buttons in the "Apoya a Argus" card.
- **Cold Boot FOUC & Squished Layout Elimination**: Guarded the initial mounting of `SecurityConsole` and hid unstyled container elements (`visibility: hidden`) during Home Assistant restart/boot until user profile selection or active session is confirmed, providing a clean, seamless transition to the profile selector.

## [2.4.0]
- **Frontend Architecture Overhaul**: Fully migrated to React 19.3.0 and React DOM 19.3.0, modernizing all internal hooks, refs, and component boundaries.
- **react-grid-layout 2.x & react-resizable 4.x**: Upgraded to `react-grid-layout` 2.2.4 and `react-resizable` 4.0.2 via modern legacy adapter, permanently resolving runtime incompatibilities with `ReactDOM.findDOMNode` without breaking existing dashboard persistence.
- **Vite 8.3 & Rolldown Bundling**: Adopted Vite 8.3.0 and `@vitejs/plugin-react` 6.1.1. Production build times dropped from ~731 ms to **123 ms** (more than 5x speedup).
- **Vitest 5 Test Runner**: Upgraded test suite runner to Vitest 5.0.0, completing all frontend suites in ~149 ms.
- **Radical Dependency Pruning (50% lighter)**: Removed 67 legacy Babel packages and outdated polyfills, cutting total `node_modules` package count from 118 down to 59.
- **Zero Vulnerabilities**: Verified completely clean production dependency audit (0 vulnerabilities).
- **Updated Zero-Install Documentation**: Comprehensive new installation guide detailing HACS and manual workflows, Lovelace card integration, and runtime requirements.

## [2.3.0]
- **Accessibility (WCAG 2.1 / 2.2 AA & AAA)**: Added interaction mode toggle between Swipe Slider (anti-touch protection) and Accessible Tap Button (WCAG 2.5.1). In accessible button mode, slider tracks and draggable knobs are removed, presenting a standard red SOS button with white letters that blink at medium speed when activated, and a standard green touch Disarm button that appears exclusively when the system is armed.
- **Visual Polish & Layout Hardening**:
  - **Activity Log Header**: Implemented responsive flex wrap with `white-space: nowrap` title and compact action buttons (`🔄 Actualizar`, `📄 Exportar`, `🗑️ Limpiar`), preventing title text from breaking into vertical syllables and eliminating edge-overflow clipping.
  - **Community & Support Card**: Unified GitHub Star, PayPal, and Suggestions into an elegant, balanced 3-column action grid with matching heights, glass gradients, and responsive mobile stacking.
  - **Profile Dropdown Setting Tiles**: Redesigned PIN management and Home Name with dedicated glass card tiles (`.profile-card-tile`), replaced cramped badge with luminous glowing LED status dots (`● Configurado` / `● Sin PIN`), removed button width overrides, and prevented home name label wrapping.
- **Responsive Profile Modal**: Expanded user profile modal width to `min(420px, calc(100vw - 24px))` with comfortable horizontal padding and clean spacing, eliminating cramped vertical stacking and home name truncation.
- **Contrast & Readability**: Elevated text contrast above 7:1 (AAA); added full tooltip and `aria-label` metadata on sensor states to prevent truncation (WCAG 1.4.4); calibrated accent blue to `#38bdf8` (11.1:1 ratio); enlarged checkboxes to 44x44px target sizes (WCAG 2.5.5); replaced all-caps with sentence case for dyslexia readability; prevented mid-word hyphenation on action buttons; added fat-finger isolation for destructive actions (WCAG 2.5.8).
- **Codebase Sanitation**: Purged all legacy animated weather WebGL shaders, meteorological gradient functions, atmospheric scenes, and obsolete background options.
- **Dependencies & Performance**: Modernized to Vite 8.2.2, Vitest 5.0.0, React 19.2.8, Nanoid 6.0.1, TypeScript 7.0.2 with 0 vulnerabilities and 110ms builds.

## [2.2.99]
- **Accessibility & Contrast**: Added High Contrast & OLED Dark Mode toggle in user profile, supporting `@media (prefers-contrast: more)` and OLED battery/display preservation.
- **Documentation**: Completely rewritten `README.md` and `info.md` from scratch to accurately reflect modern Argus capabilities, ultra-lightweight TypeScript 7 + Vite 8.2 + React 19.2 stack, slide-to-action lock, TTS voice, critical mobile notifications for iOS/Android, official HACS Default catalog approval, and prominent community support links.
- **Community & Support**: Added quick-access buttons for PayPal donations, GitHub Star, and suggestions email directly into the support panel and user profile dropdown.

## [2.2.98]
- **Thread Safety**: Fixes Home Assistant thread-safety failures when sensor-state callbacks schedule Argus automations. The `sensor_opened` automation evaluation now uses `hass.create_task()`, allowing it to be safely scheduled from executor threads and preventing the subsequent “coroutine was never awaited” warning.
- **Frontend**: Fixed `TypeError: this.updateHeroClock is not a function` during UI language refresh in `ArgusPanel`.


## [2.2.97]
- **Modal Localization**: Fixed missing translation keys in standard profile permissions modal.
- **Granular Permissions Control**: Added options for SOS trigger, Admin tabs access, and Admin profiles access.
- **Profile PIN Management**: Added `SIN PIN` indicator with `⚙️ Configurar` button and direct liquid-glass modals for setting, changing, and removing access and master PINs.


## [2.2.96]
- **Fullscreen (Web)**: Fixed desktop web fullscreen layout alignment and container clamping issues, ensuring the console expands and centers across the entire browser viewport on desktop screens without affecting the mobile view.
- **Argus Card**: Removed duplicate top-right fullscreen button in Argus Card so only the bottom-right button is displayed and works smoothly.


## [2.2.95]
- **Crash**: Fix a JavaScript evaluation crash caused by static module-level template interpolations preventing the entire dashboard from rendering.


## [2.2.94]
- **i18n**: Fix React Security Console not updating automatically when changing language in settings.
- **i18n**: Eradicate hardcoded Spanish HTML strings from legacy components.
- **UI**: Eliminate residual rectangular shadow/backdrop artifact behind sensor chips in compact views.


## [2.2.93] - 2026-08-26
### Changed
- Removed legacy UI languages (pt, ru, zh, fr, it) for leaner performance.
- Cleaned up weather translation logic thoroughly.
- Improved "Auto" language logic: HA's locale applies universally to all date/time Intl formatters, while static text falls back cleanly to English if not Spanish.

### Fixed
- **Sensor Backdrop Box Removal:** Completely eliminated the dark rectangular compositing box behind sensor chips by removing scroll layer isolation and forcing `overflow: visible` with pure transparent background.

## [2.2.91] - 2026-08-26

### Fixed & Enhanced
- **Argus Card React Parity:** Total elimination of legacy HTML fallback templates in favor of pure React SecurityConsole across all dashboards.
- **Sections Resizing:** Added `getGridOptions()` and `getLayoutOptions()` enabling flexible horizontal and vertical multi-column resizing in Lovelace Sections.
- **Sensor Shadow Polish:** Eliminated rectangular backdrop compositing artifact behind sensor chips.

## [2.2.90] - 2026-08-26

### Release
- **Argus Release v2.2.90:** Pristine restoration of original v2.2.88 3D liquid glass architecture, specular reflections, pure React layout and unconstrained mobile fullscreen.

## [2.2.88] - 2026-08-22

### Added & Enhanced
- **3D Liquid Glass & Specular Reflections:** Unified high-gloss 3D glass aesthetic across all console components:
  - **Sensors:** 3D pill chips with specular top highlights, frosted glass borders, and depth drop shadows.
  - **Modes & Sliders:** 3D tactile buttons and track/thumb reflections with multi-layered specular gradients.
  - **Main Console Panel:** Ultra-translucent frosted liquid crystal glass (`backdrop-filter: blur(40px) saturate(190%) brightness(1.12)`).
  - **Shield:** Enhanced 3D depth and layered GPU ambient drop-shadow.
- **Mobile Fullscreen Takeover Fix:** Unconstrained fixed viewport container ensuring full screen takeover without clipped ancestor blocks on iOS and Android.
- **Mobile Normal View Sensor Alignment:** Standardized rounded pill sensor chips matching the web design across all viewport widths.

## [2.2.86] - 2026-08-22

### Fixed & Enhanced
- **Mobile Fullscreen Takeover Fix:** Completely eliminated blank/black screen in mobile vertical and horizontal fullscreen by removing obsolete `#argus-fullscreen-stage` overlay and legacy viewport styles.
- **Strict Mode Sensor Battery Alerts:** Battery warnings strictly evaluate ONLY sensors currently configured in active modes (`home`, `away`, `night`). Unselected devices or locks (e.g. smart locks) are never checked for battery alerts.
- **3x3 Grid Alignment:** Perfect 3-column × 2-row layout with `🟢 CONECTADO` mathematically and visually centered directly above the central shield SVG on the top HUD line.
- **Dark Shadow Removal:** Removed unwanted dark background shadows and box borders behind the home name, conectado pill, system status badge, and live sensor chips.

## [2.2.84] - 2026-08-22

### Added & Improved
- **Full-Screen Security Console Takeover (Mobile & Desktop):** Fullscreen mode (⛶) exclusively expands the entire Security Console (shield, arm modes, live sensors, slide-to-disarm, slide-to-sos) across the entire viewport in both portrait vertical and landscape horizontal layouts with dedicated top HUD bar, touch scrolling, and ✕ exit button.
- **Wide-Gamut Rec.2020 / Display-P3 HDR & HLG Support:** High-dynamic-range color variables for shield SVG glow, status badges, and sensors.
- **Apple ProMotion (120Hz) & 60Hz GPU Composition:** Full GPU hardware acceleration using 3D transforms (`translate3d`, `scale3d`, `will-change`) without artificial framerate limits.

### Fixed & Cleaned
- **Pure React Security Console:** Eliminated legacy HTML templates; disarm slider (`Desliza para desarmar`) is strictly hidden when disarmed and only visible when armed.
- **Complete Legacy WebGL & Accordion Purge:** Completely removed obsolete WebGL weather animation loops and deleted the root `Más Ajustes / SOS (Avanzado)` drawer (SOS device settings reside inside MODOS).
- **Strict 5-Language Alignment:** Enforced localization exclusively to Spanish (`es`), English (`en`), Portuguese (`pt`), Russian (`ru`), and Chinese (`zh`).
- **Vacation Mode Purged:** Removed legacy vacation mode from the active console.

## [2.2.82] - 2026-08-21

### Added
- **Opaque Frosted Profile Popover:** Deep non-transparent frosted background (`#0f172a` with `backdrop-filter: blur(48px) saturate(200%)`) eliminating background text bleed-through.
- **Direct PIN Configuration Modals in Profile:** Clicking "Cambiar" on Pin perfil Argus or Pin de Armado in the profile popover now directly opens the full interactive configuration modals.
- **High-Contrast Pure White Badge Text:** All user status and account badges (`CUENTA HA`, `PIN PERFIL ARGUS`, `INDEFINIDO`, etc.) now feature bright, pure white text (`#ffffff`) for maximum clarity and contrast on vivid colored backgrounds.
- **Wide Stacked SOS Mode Layout:** Full-size local emergency phone card with wide, spacious SOS devices selector grid positioned directly underneath.

## [2.2.81] - 2026-08-21

### Added
- **Direct PDF Activity Log Export:** The export history button now directly generates and downloads a formatted, multi-page `.pdf` document (`argus_historial_YYYY-MM-DD.pdf`) with complete event metadata, institutional header, and detailed audit records.
- **Unified Informative Status Card:** Combined SOS signals, notification channels, and audit log indicators into a single compact informative diagnostic card in Settings.
- **Full-Size Emergency Number & Wide SOS Selector:** The emergency phone card now matches the generous dimensions of the mode card, with a wide, spacious SOS device selector grid positioned directly underneath.
- **PIN Nomenclature Modernization:** Renamed "PIN Maestro" to **"Pin de Armado"** (*Arming PIN*) and "PIN de Acceso" to **"Pin perfil Argus"** (*Argus Profile PIN*) across all labels, settings, onboarding/first-run flows, modals, and localization dictionaries in 7 languages.

## [2.2.80] - 2026-08-21

### Added
- **Profile Popover Frosted Blur & Jelly Spring Physics:** High-fidelity frosted glass background (`backdrop-filter: blur(32px) saturate(190%)` and `background: rgba(18, 26, 40, 0.95)`) eliminating background text bleed-through, plus smooth spring jelly opening and closing physics (`@keyframes jellySpringIn` / `@keyframes jellySpringOut`).
- **Real-Time Sensor Synchronization:** Instant live updates of console sensor cards whenever sensors are added or removed from mode configurations.
- **Dynamic Adaptive Sensor Grid & Contained Scrolling:** Bounded sensor container preventing dashboard vertical stretching, adapting dynamically to 1-column (1-2 sensors), compact 2-column (3-6 sensors), and micro-grid (7+ sensors).
- **Arming-Pending Priority & Warning Blinking:** In arming delay or pending state (`pending`, `arming`, `arming_waiting_for_sensors`), open or blocking sensors are automatically placed in top priority rows with high-visibility amber/gold pulsing animations.

## [2.2.79] - 2026-08-19
- Render bypassed sensors with a gray visual state indicating they are bypassed while still showing their open/closed state.


## [2.2.57] - 2026-08-19
- Completely destroy and replace the legacy HTML DOM for the HUD instead of just hiding it, avoiding duplicate hidden structures.


## [2.2.56] - 2026-08-19
- Fix React mount point for the Security Console to actually render the new HUD.


## [2.2.55] - 2026-08-19
- TypeScript compilation fixes to unblock CI release build.


## [2.2.54] - 2026-08-19
- Test suite fixes to unblock CI release build.


## [2.2.53] - 2026-08-19
- Fix: Disarming now immediately exits the waiting for sensors state.
- Fix: TTS announcements are now fully dynamic in all languages.


## [2.2.52] - 2026-08-19
- Restored original "liquid glass" visual styles and dynamic connection state to the React Security Console.


## [2.2.51] - 2026-08-19
- Fixed TTS announcements for alarm cancellations ignoring configured language.


## [2.2.50] - 2026-08-19
- Re-architected Security Console rendering from vanilla HTML string generation to React 19 components
- Purged 21 legacy DOM injection patches to eliminate CSS layout conflicts and radiografia


## [2.2.49] - 2026-08-19
- Fixed full-screen exit cleanup to guarantee immediate removal of fullscreen stage and full restoration of dashboard widgets
- Removed 16:9 fixed box constraints in desktop fullscreen view to allow 100vw/100vh viewport expansion
- Harmonized sensor chip pill styling across dashboard and fullscreen views to prevent name truncation

## [2.2.48] - 2026-08-19
- Fixed active fullscreen entry teleportation and live updates inside stage
- Harmonized audit and runtime visual styles to enforce vertical mobile portrait HUD
- Enforced clean full-viewport responsive layout across desktop web and mobile

## [2.2.47] - 2026-08-19
- Fixed fullscreen exit event delegation and guaranteed stage reset on close
- Fixed web desktop fullscreen layout by removing aspect-ratio constraints on root fullscreen stage
- Realigned portrait mobile HUD with vertical stacking (Home Name -> Conectado -> State)
- Dynamically rendered 3-column span Disarm button under mode selector when armed
- Fixed activity history button event listeners and added origin prefix to PDF export logo

## [2.2.46] - 2026-08-19
- Removed legacy duplicate floating .hud element overlapping the top-right status badge in web view
- Ensured single clean location pill on the top-left and unobstructed system status pill on the top-right

## [2.2.45] - 2026-08-19
- Teleported fullscreen view to root shadowRoot stage to eliminate parent transform traps and container headers
- Fixed 3-column mode buttons layout to eliminate empty grid gaps in portrait and mobile views
- Adjusted portrait mobile HUD layout to prevent connection pill overflow and text clipping
- Enhanced GPU 3D rendering for smooth 60/120 FPS and OLED Display P3 HDR radiance

## [2.2.44] - 2026-08-19
- Clean isolation in fullscreen mode (completely hides widget headers, outer frames, and toolbar)
- Responsive layout for iPhone/Android in both landscape and portrait orientations without HUD overlap
- Enhanced GPU 3D acceleration for 60 FPS / 120 FPS ProMotion and OLED Display P3 HDR visuals

## [2.2.43] - 2026-08-19
- Aligned connection pill directly above the central shield with notch safe-area support
- Fixed Activity History buttons (Refresh, Export, Clear) with resilient shadowRoot event delegation
- Included original Argus logo and Argus Home Hub branding in PDF/print history exports

## [2.2.42] - 2026-08-19
- Symmetrical mathematical centering for the HUD connection pill and balanced 3-item top bar alignment
- Eliminated fullscreen transition jerkiness and layout stretching with GPU 3D acceleration
- Enhanced HDR / HLG / Display P3 color spectrum radiance and 60fps/100Hz/120Hz rendering

## [2.2.41] - 2026-08-19
- Enhanced fullscreen kiosk security console with pristine 16:9 aspect ratio and uniform 36px continuous corner curvature
- Redesigned mode buttons with full legible text labels and vertical icon stacking preventing truncation
- Resolved exit fullscreen button overlap and restored fullscreen trigger button cleanly upon exiting
- Added smooth 60fps hardware-accelerated transitions and luminous HDR OLED glow effects on the status shield

## [2.2.40] - 2026-08-19
- Renamed SOS tab in Modos widget to CONFIGURACIÓN SOS
- Verified seamless trigger of all configured SOS devices, sirens, scripts and notifications upon sliding the SOS bar in the main panel

## [2.2.39] - 2026-08-19
- Added Activity History PDF and formatted Text report export modal with date range filters
- Required Master PIN verification for clearing activity history when configured
- Recorded actor name in audit log timeline upon clearing history
- Improved visual contrast with pure white `#ffffff` text on "Sin PIN activo" badge and notification target chips
- Balanced SOS actions mode tab layout into a structured 4-card grid eliminating empty void spaces

## [2.2.38] - 2026-08-19
- Removed obsolete personalization accordion from alarm instance panel
- Replaced legacy Vacaciones mode with dedicated SOS actions configuration in Modos widget
- Removed Vacaciones button from alarm instance panel card
- Added home/household name editing directly in user profile dropdown

## [2.2.37] - 2026-08-19
- Restrict low battery banner alerts strictly to configured security and intrusion sensors
- Prevent arbitrary device battery alerts (e.g., Apple Watch, iPhone, laptop) from triggering alarm warnings
- Refine sensor battery telemetry detection and live state tracking without stale caching

## [2.2.36] - 2026-08-18
- React 19 Frontend Engine with unified lifecycle initialization
- Resolve panel initialization sequence ensuring all widget nodes mount cleanly
- 100% 13-language real-time translation sync and backend schema validation

## [2.2.35] - 2026-08-18
- Stabilize React framework engine with React 18.3.1 ensuring full runtime compatibility with `react-grid-layout`
- Restore full widget mounting and grid rendering across all 13 supported languages

## [2.2.34] - 2026-08-18
- Upgrade React framework core to React 19 (`react` and `react-dom` 19.2.8)
- Enhance dashboard concurrent rendering performance and memory management

## [2.2.33] - 2026-08-18
- Fix Home Assistant backend websocket schema to accept `manual_lang` parameter
- Enforce full translation refresh during startup and load across all 13 languages
- Eliminate hardcoded Spanish strings in permissions dialog, state schedules, profile photo modal, and React widget menus
- Remove emergency call button and apply initial hidden style to prevent red banner flash on startup

## [2.2.32] - 2026-08-18
- Real-time dynamic localization for React toolbar button (edit dashboard)
- Localize backend audit log event names (e.g. ui_configuration_updated)

## [2.2.31] - 2026-08-18
- Exhaustive 389-key translation coverage across all 13 supported languages including Backup, Users, Support, and Dashboard controls
- Real-time language sync for React dashboard toolbar

## [2.2.30] - 2026-08-18
- Complete 100% dictionary coverage (389 keys) across all 13 languages (Chinese, Portuguese, French, Italian, Russian, Hindi, Arabic, Korean, Japanese, Ukrainian, etc.)
- Dynamic localization of personalization toggle and profile controls

## [2.2.29] - 2026-08-18
- Eliminate cross-language dictionary pollution (0% Russian/Spanish bleed in English and vice-versa) across all 13 supported languages

## [2.2.28] - 2026-08-18
- Complete 100% 13-language translations and full real-time UI synchronization across all dashboard components, sliders, and views

## [2.2.27] - 2026-08-18
- Restore template DOM element in panel custom element and enable 100% full 13-language translations

## [2.2.26] - 2026-08-18
- Fix more-info hook runtime safety preventing blank screen and enable 100% stable 13-language translations

## [2.2.25] - 2026-08-18
- Fix full i18n support across all 13 languages (ES, EN, FR, PT, IT, ZH, ZH-Hant, RU, HI, AR, KO, JA, UK) with complete real-time UI synchronization

## [2.2.24] - 2026-08-18
- Restore exact 1:1 v2.2.13 complete engine, styles, device selectors, modals, and templates in modern React/Vite/TS7 bundle

## [2.2.23] - 2026-08-18
- fix(perf): clock extracted as isolated memo — no full app re-render every second
- fix(ui): avatar inline SVG (no external URLs, HA CSP safe)
- fix(ux): slide-to-disarm + slide-to-SOS real drag interaction
- fix(scroll): dashboard scrolls inside main panel, body never scrolls
- fix(data): reads real Argus sensor IDs from alarm panel attributes

## [2.2.22] - 2026-08-18
- fix(ui): top bar rewrite — Argus logo left, clock + date center-right, avatar + name + Admin badge right, tvOS shrink targets top-right avatar

## [2.2.21] - 2026-08-18
- Visual parity with v2.2.13: hero layout, ActiveInstances full rewrite, Modes config tabs, HistoryWidget buttons, AccessControl user cards, SOS dark button.

## [2.2.20] - 2026-08-18
- FIX: Aligned all default grid layout widget IDs with active React widgets (`modes`, `active-instances`, `sos`, `history`, `automations`, `access`).
- Removed overlapping/duplicate headers and edit bars from widgets in normal view.
- Added interactive top bar edit toggle button (Pencil) to switch seamlessly between viewing and grid editing mode.
- Connected real Home Assistant alarm service calls (`arm_home`, `arm_away`, `arm_night`, `arm_vacation`, `alarm_disarm`) directly to the Modes widget.

## [2.2.19] - 2026-08-18
- FIX: Register all webcomponent aliases (`argus-panel-v2018`, `argus-panel`, `argus-card`) to resolve blank panel rendering in Home Assistant.
- Inject full liquid glass global stylesheet and grid layout styles directly into document head.
- Added deep liquid dark gradient background to main dashboard container.

## [2.2.18] - 2026-08-18
- Single unified React architecture for the entire Argus frontend.
- Apple tvOS style circular entrance animation with smooth spring bounce contraction to top profile.
- Liquid Glass redesigned modals for SOS Actions, Access Control, and Active Instances (with animated shield & emergency siren).
- Removed legacy duplicate DOM layers and unified full state rendering in React.

## [2.2.17] - 2026-08-18
- CRITICAL FIX: Fixed missing closing brace in CSS that caused Argus Panel and Dashboard to render completely unstyled.

## [2.2.15] - 2026-08-18
- Single unified "Guardar" button in personalization / SOS workspace next to edit button.
- Cleanly open jelly water-drop bounce modal directly on mode tab click; removed redundant "Configurar" button.
- Added XS size option to React Dashboard widget menu with clean 5-column sizing layout.
- Fixed unstyled SOS confirmation modal backdrop rendering at top of page.

## [2.2.14] - 2026-08-18
- Add XS widget size support, compact fit for GitHub and Backup widgets without empty gray space.
- Add Modes configuration jelly water-drop bounce modal.
- Remove automatic silent saving; provide clear multi-language "✓ Guardado exitosamente" confirmation on save buttons.

## [2.2.13] - 2026-08-18
- Optimize entity selector modal to O(1) cached lookup and eliminate UI freezing.

## [2.2.12] - 2026-08-17
- Fix mobile card height clipping and allow vertical auto-expansion.

## [2.2.11] - 2026-08-17
- Completely removed legacy injected disarm button from argus-v2042-stability module.

## [2.2.10] - 2026-08-17
- Fixed sensor display in dashboard card mode by initializing UI configuration prior to initial render.

## [2.2.9] - 2026-08-17
- Prioritize real-time Home Assistant state over stale snapshot for mode button active state.

## [2.2.8] - 2026-08-17
- Completely removed legacy buttons from HTML templates, crisp white slider text.

## [2.2.7] - 2026-08-17
- Fix UI scaling, slider persistence, and payload mapping.

## [2.2.4] - 2026-08-17

### Fixed
- Forced dashboard payload in compact mode and fixed height collapse in UI.

## [2.2.3] - 2026-08-17

### Fixed
- **Badge superior externo eliminado:** Removido definitivamente `#global-status` de la cabecera externa; ahora el indicador de estado reside exclusivamente dentro de la barra de cristal HUD de la consola activa.
- **Auto-registro en Lovelace Resources:** La integración ahora registra automáticamente `/api/argus_static/argus-bootstrap.js` en los recursos de Home Assistant para disponibilidad instantánea en todos los dashboards.
- **Argus Alarm Card unificada:** Tanto `argus-panel-card` como `argus-card` renderizan el panel completo con selector de modo, auto-detección y pantalla completa.

## [2.2.2] - 2026-08-17

### Added
- **Argus Panel Lovelace Card (`argus-panel-card`):** Tarjeta automática para dashboards de Home Assistant con selector visual en la interfaz de usuario (cero YAML requerido), auto-detección de la entidad de alarma Argus y switch entre vista de Panel Completo y Compacta.
- **Botón de Pantalla Completa (⛶ / ✕):** Botón flotante en la tarjeta Lovelace para expandir a pantalla completa real (`100vw` × `100dvh`), convirtiendo cualquier tablet o móvil en una consola de alarma dedicada.
- **Badge Dinámico de Estado:** Indicador tipo píldora (`SISTEMA DESARMADO`, `SISTEMA ARMADO · CASA`, `SISTEMA ARMADO · AUSENTE`, etc.) integrado en la barra superior HUD de las Instancias Activas con colores sincronizados.
- **Slide-to-Action iOS Glass Redesign:** Rediseño fiel al estilo "slide to power off" de Apple con track oscuro en vidrio líquido, tirador circular a la izquierda, máscara de gradiente de texto y animación de resorte elástico.

### Fixed
- **Anulación de CSS eliminada:** Refactorizado `argus-v2046-active-visuals.ts` para eliminar estilos `!important` inline que sobreescribían el diseño Liquid Glass de los botones.
- **Reglas duplicadas de `.btn-disarm`:** Limpiadas reglas CSS en conflicto en `argus-panel.ts`.
- **Integración de Cards:** `argus-card` y `argus-panel-card` empaquetadas directamente en el bundle principal para disponibilidad inmediata en Home Assistant.

## [2.2.1] - 2026-08-17

### Added
- **Slide-to-Action Child Lock (Protección de Niños):** Replaced the direct-tap disarm and SOS buttons with iOS-style slide-to-unlock controls. The slider only appears when the button is tapped, preventing accidental activations by children or pets. Slide-to-disarm with a master PIN configured shows a secure code input after the gesture. Slide-to-SOS requires a deliberate drag gesture to activate emergency mode.
- **13-language Slide Labels:** All slide-to-action labels are fully localized in Spanish, English, French, Portuguese, Italian, 中文, 繁體中文, Russian, हिन्दी, العربية, 한국어, 日本語, and Ukrainian.
- **Bounce-spring Animation:** Thumb snaps back with a spring ease `cubic-bezier(0.34, 1.56, 0.64, 1)` when gesture is not completed.
- **Pulsating SOS Thumb:** When SOS is active, the slider thumb pulses red rhythmically (`sosThumbPulse 0.8s infinite`).
- **Liquid Glass Slider Design:** Slider track and thumb use pure translucent Liquid Glass with `backdrop-filter: blur(24px) saturate(160%)`, colored borders, specular highlights, and deep shadows.
- **Dynamic Mode Button Colors:** Each mode button (En Casa/amber, Ausente/red, Noche/blue, Vacaciones/purple, Disarmed/emerald) now has a distinct hue in both idle and active states with vibrant glow when selected.
- **SOS Light Chip i18n:** All SOS light output card labels (steady safe, safe flash, on/off note, test button, flash options) are now fully translated across all 12 languages.
- **React Dashboard Widget i18n:** Widget headers now dynamically reflect the active language via `panel._t(...)` instead of static Spanish strings.

### Fixed
- Disarm active state now correctly illuminates green emerald only when system is disarmed; all other mode colors turn off immediately.
- SOS button uses the `flashing` class for pulsing animation when panic is active.
- React Dashboard feedback message (`Tamaño S`) no longer shows permanently; only displays during active editing.
- Removed hardcoded Spanish strings from `argus-light-capability-fixes.ts`.

## [2.2.0] - 2026-08-17


### Added
- **React UI Runtime & Modern Architecture:** Complete migration to React + TypeScript + Vite as the sole interface runtime layer, completely replacing and physically removing `src/legacy` and the legacy patch bridge.
- **Multi-Instance Isolation:** Enforced explicit `entry_id` propagation across all panel operations and WebSocket endpoints; added persistent per-user active instance routing and multi-instance data separation.
- **Visual Stability & Performance:** Consolidated visual design with a fixed default background, zero layout flicker, static Liquid Glass surfaces without per-widget `backdrop-filter` overhead, and full `prefers-reduced-motion` compliance.
- **Typed React Administration Workspace:** Migrated user profiles, roles, HA account bindings, PIN management, presence rules, modes, sensors, sirens, external panels, alarm lights, incident tracking, forensics, and advanced configuration to native React components.
- **Read-Only Home Assistant Automations:** Structured display of related Home Assistant automations scoped to the active instance with direct links to native Home Assistant editors.
- **SOS Configuration & Permission Decoupling:** Staged draft output selections with active instance scoping, domain validation, and proper backend/frontend permission enforcement using `manage_sos`.
- **Semantic Activity Logging & i18n Foundation:** Semantic keys and parameter storage for audit logs with client-side localization, locale-aware date/time formatting, and declarative catalog foundation across 12 supported locales (RTL support for Arabic).

## [2.1.7] - 2026-08-13

### Fixed
- **Exact Physical Color & Flash:** Prevented smart light preset scenes (like Govee/Wiz green effects or hardware flash defaults) from overriding user-selected RGB colors when testing or activating alarm and SOS lights.
- **Pure RGB Brightness Pulsing:** When an RGB color is chosen, brightness pulses cleanly between 100% and 20% retaining pure, saturated colors (e.g. vivid Red) without distortion.
- **Immediate Real-Time Mode Buttons Translation:** Language changes instantly update active instance mode buttons (`EN CASA`, `AUSENTE`, `NOCHE`, `VACACIONES`, `DESARMAR / OFF`, `SISTEMA DESARMADO`) across all instances without requiring page refresh.
- **Eliminated Startup Crash:** Removed top-level module template references preventing blank/black screen on startup.

## [2.1.6] - 2026-08-13

### Fixed
- **Instant Real-Time UI Localization:** Language switching updates all UI elements, mode buttons, and instance badges instantly without refresh.
- **Deterministic 12h Clock Format:** Unified 12h/24h time formatting across all languages and prevented ticker override resets.
- **Physical Light Colors:** Preserved exact Home Assistant RGB color values during light flashing and SOS pulses.
- **Mode Sirens Color Controls:** Exposed full color picker, flash options, and test button for siren lights in all modes.
- **Spacious SOS Layout:** Compacted emergency number field and enlarged SOS device cards to `minmax(280px, 1fr)` for legibility.
- **Full-Screen Edit Modals:** Fixed backdrop and positioning of user edit and permission dialogs to eliminate clipping.

## [2.1.5] - 2026-08-13

### Fixed
- **Profile Avatar Flight & Settle Animation:** Animated avatar lands precisely inside the top-bar profile container with empty socket reveal on landing across all desktop and mobile screen orientations.
- **Mobile Clock Centering:** Centered the hero clock and date in mobile portrait view.
- **12-Hour Clock Format:** Strict detection of Home Assistant AM/PM 12h locale format settings and user preferences.
- **Complete Real-Time i18n:** Fully localized active instance badges, sensor empty notices, SOS modals, and profile dropdown menus without reload.

## [2.1.4] - 2026-08-13

### Fixed
- Real-time history translations for roles, modes, and settings.
- Mathematical scaling of RGB values for light pulses (preventing color washout).
- Hiding dashboard wrap during session validation to eliminate UI load flicker.

## [2.1.3] - 2026-08-13

### Added
- Liquid Gooey components (AlarmFAB, ProfileSelector, GooeyNav, QuickActions)
- ShadowGooeyPortal for Shadow DOM SVG filter support

## [2.0.99] - 2026-08-13

### Fixed / Improved
- Final UI Polish: Enforced global white text CSS, removed instances clock/temperature, completed missing translations for settings and buttons, fixed React dashboard button translations, and fixed clock format switching.

## [2.0.98] - 2026-08-13

### Changed / Fixed
- Massive UI simplification: Re-enabled React layout permanently, forced text to white for legibility, removed complex aesthetic customization UI, fixed language dropdown selector in profile menu.

## [2.0.97] - 2026-08-13

### Fixed
- Disabled experimental React Dashboard layer to restore legacy stability and prevent UI wipes during profile load.
- Corrected CSS contrast bug causing black text on dark Argus panels when users run HA Light Theme.
- Fixed aesthetic customization persistence (background image, sound) by updating login bootstrap payload.
- Reverted animated weather SVGs to stable emoji presentation for improved compatibility.

## [2.0.96] - 2026-08-13

### Changed
- Bump de versión a 2.0.96.

## [2.0.95] - 2026-08-13

### Fixed
- Solucionado conflicto en el pipeline de CI/CD al remover la configuración redundante de python-version en setup-python.

## [2.0.91] - 2026-08-13

### Fixed
- Solucionado bloqueo del inicio de sesión donde la pantalla de bienvenida retornaba prematuramente debido a la eliminación del overlay de perfiles.

## [2.0.90] - 2026-08-13

### Fixed
- Reparada inicialización del clima animado (WebGL) en segundo plano usando ResizeObserver.
- Solucionado bloqueo completo de la interfaz de carga tras seleccionar perfil (se removió destrucción prematura del overlay de login).

## [2.0.89] - 2026-08-13

### Fixed
- Solucionado layout cortado de fullscreen en dispositivos con transformaciones (Lovelace) como iPads/tablets.
- Reparada la animacion de contracción del overlay de perfiles hacia el avatar de la barra superior.
- Removida la conversión manual de color RGB a favor de la nativa de HA Core para sincronizar luces correctamente.
- Recuperada compatibilidad del clima animado (WebGL) y agregado como opción para el fondo general del panel.

# Changelog

## [2.2.97]
- **Modal Localization**: Fixed missing translation keys in standard profile permissions modal.
- **Granular Permissions Control**: Added options for SOS trigger, Admin tabs access, and Admin profiles access.
- **Profile PIN Management**: Added `SIN PIN` indicator with `⚙️ Configurar` button and direct liquid-glass modals for setting, changing, and removing access and master PINs.


## [2.2.96]
- **Fullscreen (Web)**: Fixed desktop web fullscreen layout alignment and container clamping issues, ensuring the console expands and centers across the entire browser viewport on desktop screens without affecting the mobile view.
- **Argus Card**: Removed duplicate top-right fullscreen button in Argus Card so only the bottom-right button is displayed and works smoothly.


## [2.2.95]
- **Crash**: Fix a JavaScript evaluation crash caused by static module-level template interpolations preventing the entire dashboard from rendering.


## [2.2.94]
- **i18n**: Fix React Security Console not updating automatically when changing language in settings.
- **i18n**: Eradicate hardcoded Spanish HTML strings from legacy components.
- **UI**: Eliminate residual rectangular shadow/backdrop artifact behind sensor chips in compact views.


Todos los cambios relevantes de Argus se documentan aquí. El historial anterior continúa disponible en Git.

## [2.0.88] - 2026-08-12

### Fixed
- **Animación de bienvenida:** se eliminó el parpadeo blanco al finalizar la animación iniciando la carga de `_load()` en la fase de fade-out en vez de esperar a que terminara la animación completa.
- **Top Bar Profile:** La imagen de perfil en el top bar (hero) ahora hace _fallback_ automático al `entity_picture` de la entidad `person` asociada en HA, mostrando la foto real si está disponible en Home Assistant.
- **Botón Cambiar Imagen:** el dropdown de perfil ahora navega nativamente a `/config/person` de Home Assistant al seleccionar "Ir a Personas de HA ↗", reemplazando el antiguo modal obsoleto.
- **Selector de Idiomas:** solucionado el bug donde los menús desplegables (como el selector de idiomas) no se cerraban al hacer clic fuera de ellos en navegadores con encapsulamiento estricto (Shadow DOM y `composedPath`).
- **WebGL Weather:** corrección en `_initWeatherWebGL` para pantallas con inicialización diferida o en _layout_ asíncrono (tamaño inicial 0x0), forzando `fallback` al tamaño del contenedor y activando correctamente los efectos.

## [2.0.86] - 2026-08-12

### Fixed
- **Blur permanente: causa raiz final**: El elemento `#bootstrap-overlay` (clase `.argus-bootstrap-layer`) tiene `backdrop-filter:blur(20px)` y `position:fixed`, y NUNCA se elimina del DOM — solo se oculta con `display:none`. En WebKit, un elemento con `backdrop-filter` y `position:fixed` crea una capa en el compositor gráfico que **puede persistir incluso con `display:none`** en ciertas condiciones de render. Solución: eliminado `backdrop-filter` del CSS de `.argus-bootstrap-layer`, y `_nukeAllLoginOverlays()` ahora también limpia explícitamente el `backdropFilter` del elemento via JS.

## [2.0.85] - 2026-08-12

### Fixed
- **Blur permanente eliminado definitivamente**: Causa raiz identificada: `backdrop-filter:blur` en un elemento `position:fixed` dentro de un Shadow DOM crea una capa separada en el compositor WebKit. Cuando el elemento se destruye con `.remove()`, WebKit puede dejar la capa del compositor "huérfana" y visible de forma permanente. Solución: se eliminó `backdrop-filter` de `.argus-profile-overlay` y `.argus-welcome-screen`. El fondo oscuro (`rgba 0.85+`) logra el mismo efecto visual sin tocar el compositor.
- **Función `_nukeAllLoginOverlays()` añadida**: Destrucción forzada de todos los overlays de login/perfil/bienvenida en un solo método. Se invoca al inicio de la animación de bienvenida, al final de la misma, y al inicio de `_load()` para garantizar que ningún overlay residual bloquee el dashboard.

## [2.0.84] - 2026-08-12

### Fixed
- **UI congelada en Blur / Múltiples clicks en selector de perfiles**: Se solucionó un problema crítico (concurrencia de carga de Home Assistant) donde si la interfaz inicializaba repetidas veces en el primer segundo, se apilaban múltiples "pantallas de selección de perfil" una sobre otra. Esto causaba que el usuario tuviera que dar varios clicks, e incluso al lograr entrar, las capas extras fantasma se quedaban en la pantalla manteniendo todo el dashboard con el filtro borroso (`backdrop-filter`).

## [2.0.83] - 2026-08-12

### Fixed
- **WebKit Blur Bug**: Se solucionó un error persistente en iOS/Safari donde el `backdrop-filter` de la pantalla de bienvenida se quedaba "huérfano" y permanentemente estancado en pantalla como una capa borrosa debido al motor de renderizado de Safari. La animación de salida ahora desvanece la opacidad en lugar del filtro.

## [2.0.82] - 2026-08-12

### Fixed
- **Protección contra multi-tap**: Se añadió una bandera (`dataset.processing`) al selector de perfiles de tvOS y al prompt del PIN. Esto previene que se despachen múltiples eventos al tocar rápidamente, evitando pantallas desenfocadas estancadas.

## [2.0.81] - 2026-08-12

### Fixed
- **Shader WebGL2**: Se solucionó la baja resolución del canvas en pantallas Retina/OLED usando `devicePixelRatio`.
- **Dimensiones del panel de clima**: Se añadió un contenedor relativo al `<argus-weather-panel>` para evitar que el canvas colapse a 0px height.
- **Transición inicial WebGL2**: Se saltó el interpolador exponencial (damp) en el primer frame para evitar un fundido de 1.5s desde cielo despejado.
- **ResizeObserver**: Se añadió inicialización forzada por `requestAnimationFrame` para evitar que no se renderice en el primer mount si las dimensiones iniciales son 0x0.
- **GitHub Actions**: Tests y manifestos adaptados a Python 3.12 (por fallo de availability de 3.14 exacto).

## [2.0.80] - 2026-08-12

### Fixed
- **Fullscreen móvil/tablet**: Usa `position:fixed` + `inset:0` + `100dvh` + `env(safe-area-inset-*)` para cubrir pantalla completa sin clipping en iOS/Android.
- **Animación climática**: Nubes WebGL con falloff gaussiano suavizado (sin blobs blancos duros). Lluvia más visible (+20% intensidad). Brillo solar mejorado.
- **Canvas WebGL en móvil**: Inicialización mediante `ResizeObserver` para garantizar que el canvas tenga dimensiones antes de compilar el shader.
- **GitHub Actions**: Flexibilizado requerimiento de Python a ≥3.11 (era exacto 3.14.2 lo que causaba el fallo del workflow Release).

## [2.0.79] - 2026-08-12

### Fixed
- Triple tap en móvil: añadido touch-action: manipulation para eliminar el delay de 300ms de iOS.
- Layout móvil portrait: grid de perfiles responde con columna única en pantallas estrechas (<480px portrait).
- Nombre en bienvenida: usa display_name de Argus con fallback al nombre de HA.
- Foto de perfil unificada: selector de perfiles y top bar comparten la misma fuente (u.picture del bootstrap).
- Eliminado el overlay de bienvenida antiguo (_showProfileWelcome/_triggerWelcomeSpringAnimation).
- Animación de bienvenida: el avatar vuela al top bar derecho (no a la izquierda).

### Added
- Modal de cambio de imagen: al tocar "Cambiar imagen" en el dropdown del perfil, se abre un picker con fotos de personas de HA.
- Integración con personas de HA: lee entity_picture de los estados de las entidades person.* de Home Assistant.

## [2.0.78] - 2026-08-12

### Changed
- Replaced the profile selection overlay with a tvOS-inspired design.
- Added smooth scale and transform animations for profile selection.
- Redesigned the PIN prompt for a cleaner, modern interface matching tvOS aesthetics.
- Profile welcome animation now transitions smoothly with a scaling and flying effect.

## [2.0.77] - 2026-08-12

### Fixed
- Reloj: sincronizada la lectura del formato de hora 12h/24h directamente desde la configuración guardada del panel.
- Perfil: corregido el avatar en el badge del perfil para utilizar `prof.picture` si está cargada en vez de iniciales estáticas.
- Control de Acceso: rediseñadas las etiquetas de roles (administrador y estándar) para eliminar los colores de estilo neón y utilizar transparencias suaves de alta legibilidad.
- Clima Fallback: implementada una transición suave e inmediata con gradientes de fondo basados en Apple Weather antes de que inicialice WebGL.
- Personalización: solucionado el bug al guardar el fondo predeterminado donde se vaciaba la URL del archivo de fondo personalizado, y garantizada la legibilidad del texto con sombras de texto adecuadas.

## [2.0.76] - 2026-08-12

### Fixed
- WebGL Fondo Climático: resuelto el problema de blob blanco estático al inicializar con `premultipliedAlpha: false` y limpiar con `gl.clearColor(0,0,0,0)`.
- Loop de Animación: limpiado el buffer en cada frame con `gl.clear(gl.COLOR_BUFFER_BIT)`.
- Fallback de WebGL: si falla WebGL, el canvas se oculta (`opacity: 0`) revelando los fondos y animaciones CSS originales.
- Animación de Nublado: implementadas elipses blancas semitransparentes en movimiento lento horizontal para el clima nublado.
- Memory Leaks: asegurado que todas las llamadas a `requestAnimationFrame` se cancelen con `cancelAnimationFrame` en `disconnectedCallback()`.

## [2.0.75] - 2026-08-12

### Fixed
- Legibilidad e Inteligencia visual: el host ahora alterna correctamente la clase `.daytime-theme` según la claridad del fondo.
- Menú del perfil: muestra la foto de perfil en la cabecera y añade un enlace directo a `/profile` para cambiar la imagen.
- Animación de instancia activa: el escudo SVG y los botones se excluyen de la restricción de animación general para recuperar su movimiento original.
- Botones de acción SOS: restaurado el contraste de color para "Limpiar" y "Aceptar" en fondos oscuros y claros.
- Contraste general de insignias: sustituidas las insignias de cuenta de HA de tonos neón por colores suaves de alta legibilidad.
- Transición más rápida: se reduce la espera de vuelo de bienvenida a 650ms y el vuelo a 450ms.

## [2.0.74] - 2026-08-12

### Fixed
- Permisos granulares por usuario (cambio de PIN de acceso y PIN maestro) ahora visibles solo si el administrador los otorga explícitamente.
- Gestión de PINs y selector de idioma integrados en el menú desplegable del perfil de la barra superior.
- Animación de bienvenida estilo iOS: la foto de perfil y el nombre vuelan suavemente desde la tarjeta al distintivo de la barra superior.
- Selector de formato de hora (`12h`/`24h`/`auto`) guardado y cargado correctamente desde la personalización.
- Shader WebGL mejorado con aurora boreal, niebla volumétrica, lluvia con viento, distorsión de calor y twinkle de estrellas.

## [2.0.73] - 2026-08-12

### Added
- Nueva sección de Permisos detallados (`🛡️ Permisos`) para usuarios estándar, permitiendo a los administradores activar/desactivar el cambio de PIN de acceso y PIN maestro individualmente por usuario.
- Redirección física interactiva: al hacer clic en Cambiar o Quitar PIN de acceso o PIN maestro desde la barra superior, la página se desplaza suavemente al widget de "Control de Acceso y Usuarios", enfocando e iluminando los controles correctos.
- Invalidación de sesión al eliminar usuarios: cuando un administrador borra a un usuario, todas sus sesiones activas se invalidan de inmediato en el servidor Home Assistant y se borran sus credenciales para evitar accesos no autorizados.

### Fixed
- Visibilidad condicional de gestión de pines en el perfil activo: los usuarios estándar solo ven la sección "Gestión de Pines" si el administrador les ha otorgado explícitamente el permiso correspondiente.
- Optimización y simplificación de botones de acción en la tarjeta de usuario, usando distintivos gráficos más pequeños y ordenados.
## [2.0.72] - 2026-08-12

### Added
- Integrada la gestión de Idioma y de PINs directamente dentro del menú desplegable del perfil en la barra superior.
- Creados diálogos y confirmaciones nativas para Cambiar/Quitar tanto el PIN de Acceso de usuario como el PIN Maestro de alarma.

### Removed
- Eliminadas las píldoras antiguas de "Sistema Desarmado" y "Nublado" de la barra superior.
- Removido el botón de selección de idioma antiguo del header superior.

### Fixed
- Reubicado el distintivo de perfil a la derecha de la línea divisoria de la hora y la fecha, ajustando el espaciado para una presentación limpia y balanceada.
- Compactado el diseño de la sección "Personalización Estética (Avanzado)": se redujo la altura y el relleno de todos los controles de selección, campos de texto y botones a 32px para maximizar el espacio de lectura.
## [2.0.71] - 2026-08-12

### Added
- Implementado el nuevo flujo de bienvenida con animación de resorte estilo iOS: al iniciar sesión o cargar la página, se muestra primero una tarjeta de bienvenida que rebota suavemente. Luego, la foto de perfil y el nombre vuelan en una transición de resorte fluida directamente hacia su destino en la barra superior.
- Creado un widget/píldora de perfil activo en Liquid Glass en la barra superior (`hero`).
- Añadido un atajo intuitivo: al hacer clic en el distintivo de perfil de la barra superior, se abre instantáneamente la pantalla de selección de perfiles para cambiar de usuario de forma rápida y sencilla.

### Fixed
- Reubicada y optimizada la información de la barra superior (`hero`) para calzar perfectamente con el nuevo distintivo de perfil adaptativo en pantallas móviles y de escritorio.
## [2.0.70] - 2026-08-12

### Fixed
- Corregida la visualización gris opaca en los widgets del tablero modificando directamente el archivo `style.css` de la compilación React para que el fondo de `.argus-widget` utilice las variables de cristal de Liquid Glass de manera nativa.
- Mejorados visualmente los distintivos de usuario (`.user-badge`) en el Control de Acceso: ahora los roles de administrador, cuentas vinculadas de Home Assistant y estados de PIN/expiración tienen colores sumamente elegantes, serios, legibles y adaptativos según el contraste del fondo del cielo.
## [2.0.69] - 2026-08-12

### Fixed
- Restaurado el efecto "Liquid Glass" translúcido en todos los contenedores de widgets del tablero (.argus-widget), aplicando el desenfoque de fondo y opacidad de cristal de manera impecable y desactivando fondos grises opacos.
## [2.0.68] - 2026-08-12

### Fixed
- Corregida la legibilidad y contraste de textos adaptativamente: ahora los textos y etiquetas cambian a negro/gris oscuro bajo cielo diurno (claro) y se mantienen en blanco bajo cielo nocturno (oscuro).
- Resuelto el solapamiento visual y doble renderizado del selector de formato de hora eliminando la inyección de control duplicada desde el script de legado.
- Corregida la visibilidad de los elementos dentro de las opciones de selectores en navegadores WebKit/Blink forzando colores de fondo sólidos.
- Reparado el botón de selección de accesorios SOS (Acciones de Pánico) permitiendo la apertura del modal selector de Home Assistant de manera exitosa.
- Removido el indicador informativo del perfil de rendimiento ("Equilibrado / detectado automáticamente") a petición del usuario.
## [2.0.67] - 2026-08-12

### Refactor
- Migración a LitElement (\`argus-weather-panel\`) con fotorrealismo HDR y físicas atmosféricas.
- Renderizado WebGL2 con soporte HDR y color Display-P3 (aces film).
- Parallax interactivo (giroscopio/mouse) para cielo y nubes 3D.
- Screen-space refraction procedural para colisiones de lluvia pesada.
- Interpolación (Lerp) exponencial para transiciones suaves de clima.
- Optimizado para 60 FPS fijos sin VBOs, usando un *Framebuffer* fraccionado y un triángulo expandido.
## [2.0.66] - 2026-08-11

### Enhanced
- Shader WebGL2 atmosférico con soporte puro para GLSL ES 3.00, logrando unificar cielo, nubes volumétricas, sol/luna, lluvia, nieve y auroras en un único canvas.
- Nubes estáticas, soles, lunas y fondos antiguos basados en CSS fueron eliminados del renderizador, delegando el entorno completamente a la GPU.
- Optimizaciones intensas de WebGL (IntersectionObserver, ResizeObserver) limitando a 24-30 FPS y pausando el dibujado cuando no es visible en pantalla.
- Restructurado y resuelto por completo la retención de persistencia y UI al eliminar y añadir accesorios en el menú avanzado de SOS (Pánico).
- Efecto Liquid Glass centralizado y perfeccionado para usar las variables nativas del tema y `color-mix`, logrando la compatibilidad perfecta del esmerilado translúcido en modos claro/oscuro.
## [2.0.65] - 2026-08-11

### Fixed
- Corregido el guardado de ajustes de personalización que fallaba por inicialización nula de perfil (reloj, formato, fondo, etc).
- Corregido el diseño opaco del contenedor de instancias activas (`.liquid-glass`) forzando el fondo con gradiente.
- Corregido auto-guardado en el modal de selección de SOS para que los cambios se guarden de inmediato al presionar Listo.
- Reducida significativamente la opacidad de las nubes estáticas e incrementados los rayos volumétricos para hacer evidente el funcionamiento del shader WebGL.
- Ajustado formato de fecha (`_formatDateTime`) en el log de actividad a una versión numérica compacta más legible.
## [2.0.64] - 2026-08-11

### Fixed
- Revertidos los cambios al escudo SVG, restaurando el comportamiento visual original según solicitud explícita del usuario.
- Shader WebGL: Implementadas finalmente las verdaderas animaciones avanzadas de WebGL2 prometidas previamente (Aurora boreal, Niebla volumétrica, Nieve con rotación, Lluvia con capas, Rayos de sol y distorsión por calor).
- Ajustado el efecto de desenfoque de las nubes CSS para revelar correctamente los efectos atmosféricos de WebGL.
- Ajustada prueba unitaria fallida debido a la optimización previa del ciclo de reloj del panel.

## [2.0.63] - 2026-08-11

### Fixed
- Hero clock ahora respeta el formato 12h/24h configurado (`_formatTime()`).
- `clock_format` se persiste correctamente al guardar y se carga al iniciar.
- Selector de formato de hora añadido al panel de personalización.
- Liquid Glass: efecto visual restaurado con blur 28px, saturación 180% y brillo correcto.

### Enhanced
- Animaciones WebGL de clima mejoradas: lluvia con viento, relámpagos asimétricos, nieve con rotación, niebla volumétrica, estrellas con twinkle, aurora boreal, rayos de sol (god rays), shimmer de calor.
- Canvas de clima recibe `data-wind`, `data-temp`, `data-night` para efectos contextuales.

## [2.0.62] - 2026-08-11

### Fixed
- Resueltos errores de regresión en selectores de temperatura y clima, liquid glass y modal SOS.
- Corregido bug en animación del escudo SVG de instancias activas (IDs de SVG deterministicos por índice).
- Seguridad WebGL: guard de nulidad en ciclo de animación del shader premium.

## [2.0.57] - 2026-08-09

### Fixed
- Reconciliación de armado segura desde el watchdog de Home Assistant: cerrar el último sensor ya no deja Argus bloqueado en espera.

## [2.0.56]

### Fixed
- El armado en espera usa una definición única y segura de sensor cerrado: `off`, `closed` y `cerrado` liberan el modo solicitado; sensores ausentes, `unknown` o `unavailable` mantienen el armado en espera.
- Al cerrar parcialmente los sensores, el TTS informa tanto el sensor que cerró como el que queda pendiente. Un fallo puntual de TTS o almacenamiento ya no interrumpe la máquina de estados de armado.
- Guardar la configuración de una instancia ya no cancela una solicitud de armado pendiente en otra instancia.

### Removed
- Se retiraron scripts y salidas temporales de publicación que podían reintroducir reemplazos de versión no verificados.

## [2.0.55] - 2026-08-09

### Fixed
- Armado en espera autoritativo, recuperación de solicitudes `ARMING` y TTS por transición.

## [2.0.54]

### Fixed
- Fix watchdog freezing arming state indefinitely when custom sensor components translate closed states like 'cerrado' or 'off'.

## [2.0.53] - 2026-08-09

### Added
- **Blueprints Nativos para Notificaciones**: Integración lista de notificaciones móviles ricas (iOS) y bots de Telegram con video y botones interactivos.
- **Permisos de Usuarios Estándar Visibles**: Nuevo diseño que muestra insignias de permisos en vivo.

### Fixed
- **Internacionalización y TTS Dinámico Mejorado**: Reparada la lógica de TTS para cierres instantáneos y conteo de sensores bloqueantes.

## [2.0.52] - 2026-08-09

### Fixed
- **Control de Acceso — Doble contenedor eliminado:** El panel de usuarios y PIN maestro ya no muestra un cuadro gris anidado dentro del cuadro principal. Las secciones se muestran directamente con scroll nativo en el panel.
- **Toggle "Esperar armado de sensores" restituido (todos los modos):** Se añadió el segundo checkbox "Esperar armado en espera" en la configuración de sensores de cada modo (Casa, Ausente, Noche, Vacaciones). Activa `open_sensors_policy: pending` — Argus espera a que todos los sensores seleccionados para ese modo se cierren antes de completar el armado, con TTS anunciando el conteo en tiempo real.
- **Color RGB exacto en luces de alarma:** Las luces RGB ahora reciben el color seleccionado exacto. Se corrigió la lógica que convertía innecesariamente `rgb_color → hs_color` cuando la luz también acepta `rgb`, introduciendo error de tono.
- **Rendimiento — Auto-detección silenciosa:** Eliminado el selector manual de perfil y el botón "Ejecutar diagnóstico". Argus detecta automáticamente el hardware del dispositivo de visualización (Pi Zero, Pi 3, Pi 4, Pi 5, PC, tablet) usando `navigator.hardwareConcurrency` + disponibilidad de WebGL, aplica el perfil óptimo en silencio y muestra solo un pequeño badge informativo (en el idioma activo) con el perfil detectado. La seguridad nunca se ve afectada.

## [2.0.51] - 2026-08-09

### Added
- **Internacionalización (i18n) Completa para TTS:** Argus ahora soporta y procesa 7 idiomas de forma nativa para todas las notificaciones por voz (eventos de seguridad, disparos, armados, etc.). El backend detecta automáticamente el idioma de la interfaz del usuario.
- **Sincronización de Idioma UI-Servidor:** Al cambiar el idioma en la interfaz, se actualiza automáticamente el estado global en el servidor para que Home Assistant responda en el idioma correcto.
- **TypeScript Entrypoint:** Un único punto de entrada real en `src/app/index.ts` para todo el frontend.
- **WebSocket fuertemente tipado:** `src/core/websocket.ts` validado contra `websocket_api.py`.
- **Clientes TS:** Implementación tipada para `security/client.ts` y `media/client.ts`.

### Fixed
- **Fallo WebGL iOS/Safari (Blur Fix):** Eliminada la propiedad `mix-blend-mode: screen` del canvas WebGL y aumentada la precisión de los shaders a `highp` para garantizar tormentas eléctricas y lluvia estables sin colapsar en pantallas móviles (que antes se quedaban en un fondo difuminado "blur").
- **Protección de Cancelación (Master PIN):** Cancelar una alarma desde el estado "Arming Wait" ahora respeta correctamente y exige el PIN Maestro en la UI, sincronizado con el backend.
- **Frontend Build:** Se resolvió el fallo de Vite al compilar con el target `ES2025` cambiando el target de esbuild a `esnext`, manteniendo TypeScript en `ES2025`.
- **CI Duplicado:** Se eliminó la duplicación de flujos de trabajo de GitHub Actions al ejecutar validaciones tanto en `push` como en `pull_request`.
- **Compatibilidad Residual:** Se eliminó el manifiesto de compatibilidad inactivo que engañaba a las pruebas de integración en `argus-bootstrap.js`.

## [2.0.50] - 2026-08-09

### Fixed
- **Armado atascado en espera de sensores (Aqara/HomeKit):** unificada la detección de sensores abiertos entre el armado y el watchdog. Al cerrar todos los bloqueadores, Argus completa el armado en lugar de quedarse en `arming`.
- **Force-complete:** si rearmas el mismo modo mientras esperas y los sensores ya están cerrados, Argus completa el armado en lugar de cancelar a `disarmed`.
- **HomeKit/UI:** la lista de sensores bloqueantes se actualiza en cada recheck para no mantener "Arming" fantasma.
- **Layouts:** acceso/usuarios con scroll táctil real; Respaldo y Restauración centrados y en rejilla; Apoya a Argus centrado y alineado.
- **Capa visual única de alarma** (`argus-v2050-alarm-visuals`) para estados arming/waiting y botones activos sin pelear con overlays anteriores.
- **Cache-bust 2.0.50** en bootstrap y contratos de versión.

### Added
- `is_sensor_active` / `open_blocking_sensors` canónicos en `sensor_state_runtime.py` (binary_sensor, lock, cover y estados Aqara-friendly).
- Módulos frontend `argus-v2050-alarm-visuals.js` y `argus-v2050-widget-layouts.js`.
- Tests de regresión `tests/test_v2050_arming_complete.py`.

## [2.0.49] - 2026-08-08

### Added
- Sistema modular de movimiento para selector de perfiles, PIN, dashboard, vistas, widgets, tarjetas y sensores.
- Entrada escalonada limitada para contenido nuevo renderizado dinámicamente.
- Capa ligera de transición para cambios de fondo sin aplicar filtros al canvas WebGL ni al video.
- API encapsulada por instancia para animar vistas, dashboard, contenido escalonado y cambios de fondo.

### Fixed
- Eliminado el fotograma vacío entre la selección del perfil y la carga del dashboard.
- El selector permanece visible mientras el dashboard se prepara y se oculta al finalizar la transición, con timeout de recuperación.
- Bloqueadas las selecciones duplicadas durante la validación visual de perfil o PIN sin alterar la lógica de seguridad.
- Transiciones de PIN, bienvenida, modos, historial, usuarios, selectores y widgets suavizadas sin clonar ni reemplazar nodos.

### Accessibility
- Compatibilidad con `prefers-reduced-motion`.
- El perfil Esencial elimina animaciones decorativas y conserva transiciones funcionales inmediatas.
- El feedback táctil no interfiere con click, teclado, focus ni controles de seguridad.

### Performance
- Observer limitado exclusivamente al Shadow DOM de cada panel y configurado solo para nodos añadidos.
- Mutaciones agrupadas mediante `requestAnimationFrame`, sin observar clases, estilos ni toda la página de Home Assistant.
- Perfil Ligero limita el stagger y omite la transición de fondos.
- Limpieza de observers, timers, RAF y listeners al desconectar el panel.

## [2.0.32] - 2026-08-04

### Fixed
- Eliminado el destello de respaldo basado en apagados y encendidos repetidos para evitar reinicios de bombillos Matter, bombillos convencionales inteligentes y plugs.
- Luces regulables sin flash nativo ahora pulsan únicamente el brillo entre 25% y 100%, sin cortar la alimentación lógica.
- Luces exclusivamente `onoff` y entidades similares a plugs se mantienen encendidas de forma fija y no ofrecen destello inseguro.
- Argus captura y restaura estado, brillo, color RGB/HS/XY, temperatura de blanco y efecto después de SOS, alarmas y pruebas.
- Si Home Assistant no conserva el color anterior, se restaura blanco neutro para impedir que el siguiente encendido manual permanezca en rojo.
- Valores RGB falsos se eliminan antes de guardar configuraciones para luces sin capacidad de color.

## [2.0.31] - 2026-08-04

### Fixed
- Detección estricta de capacidades de luces desde `supported_color_modes` de Home Assistant, sin inferencias por nombre o tipo aparente.
- Los dimmers y luces `brightness`, `color_temp` u `onoff` ya no muestran ni guardan controles RGB.
- Prueba física de destello desde SOS y Modos mediante servicios reales `light.turn_on` y `light.turn_off`, con flash nativo, efecto nativo o respaldo temporizado Argus.
- Sensores compactos con diseño de píldora en vista normal, conservando el diseño de pantalla completa.
- Contenedores de acceso, automatizaciones e historial ajustados con altura limitada y scroll interno.
- Personalización estética avanzada cerrada por defecto y controlada por un único botón accesible, sin texto invertido ni doble evento.

## [2.0.30] - 2026-08-04

### Fixed
- Sensores de instancias activas más compactos y proporcionados en escritorio, móvil y pantalla completa.
- Persistencia autoritativa de fondos por perfil, incluyendo restauración real del fondo Argus predeterminado.
- Edición de salidas SOS con eliminación, color y destello suave o rápido.
- Aplicación fiable de color y destello en SOS y modos, con efecto nativo o respaldo temporizado.
- El selector de color solo aparece para luces realmente compatibles con `hs`, `xy`, `rgb`, `rgbw` o `rgbww`; luces blancas, `color_temp` y `onoff` conservan únicamente destello.
- Sensores `unknown` o `unavailable` se identifican como desconectados en lugar de cerrados.

## [2.0.29] - 2026-08-04

### Fixed
- **Personalización por Perfil (Themes):** Se introdujo una reestructuración de la persistencia que empaqueta las preferencias estéticas (`background_mode` y `background_file`) dentro de la propiedad `theme` por usuario. Ahora cada perfil de Argus mantiene de forma confiable su propio fondo animado o estático independiente sin importar si refrescan la pestaña o entran desde otros dispositivos.

## [2.0.28] - 2026-08-04

### Added
- **Binary Sensor de Bloqueo de Sensores:** Nueva integración `binary_sensor.py` que expone un estado de Home Assistant cuando Argus está "Esperando que se cierren los sensores bloqueantes" al intentar armar. Facilita crear automatizaciones nativas.
- **Configuración Avanzada de Luces Sirena:** Renovación del selector de color para sirenas con soporte hexadecimal por color y modo de parpadeo suave (`gentle_flash`), ampliando la compatibilidad de colores RGB y efectos.
- **Sincronización de Paneles Externos**: Nueva sección en la configuración de modos para seleccionar otros paneles de alarma que sincronizarán automáticamente su estado con Argus de forma bidireccional, manteniendo "Sirenas" solo para activación de alarma en pánico.

### Fixed
- **UI en Móviles y Safari:**
  - Ajuste de dimensiones del `.console-sensor` para prevenir desbordes mediante modelo flexbox.
  - Implementación de límite de altura y scroll nativo en las listas de sensores (entry/bypass).
  - Refinamiento de renderizado de fondo (background) que presentaba corte de esquinas (`corner clipping`) en navegadores con WebKit/Safari.
- **Personalización de Fondos de Pantalla:** Corrección del mecanismo de guardado de personalizaciones (wallpapers), que ahora persiste a nivel de instancia si el usuario no tiene perfil cargado, evitando el reinicio a 'Default'.
- **Websocket API y Battery UI:** Solución de la detección de dispositivos mediante el `device_id` para mostrar correctamente baterías, arreglos de dominios faltantes en selectores y refinamiento modal.
- **Batería en Instancias Activas**: Añadido el medidor visual de batería dentro del panel principal al lado del estatus, empleando estilo liquid glass transparente que se torna rojo y avisa desconexión debajo del 10% de carga.

## [2.0.18] - 2026-08-03

### Fixed
- **Interactividad de widgets corregida:** Eliminado el clonado de nodos DOM durante el binding de widgets que destruía los listeners de botones internos. Todos los botones de widgets (refresco de historial, exportación, gestión de usuarios, etc.) funcionan perfectamente.
- **Personalización Estética desplegada por defecto:** La sección de personalización estética avanzada ahora inicia desplegada por defecto mostrando todas las opciones (fondos, fuentes de clima, temperaturas, números de emergencia y SOS). Se corrigió la sustitución de traducciones que destruía el botón/flecha de colapsado.
- **Botón "Config. Widgets":** Vinculación directa y confiable en la barra superior.

## [2.0.9] - 2026-08-03

### Fixed
- **Widget "Config. Widgets" ID faltante:** Se añadió el `id="widget-grid"` faltante al contenedor del grid.
- **Layout fullscreen horizontal:** Modos (izquierda) · Escudo (centro) · Sensores (derecha) en pantallas grandes.
- **HUD superpuesto a sensores:** La barra `.console-hud` integrada reemplaza el HUD absoluto sobrepuesto.
- **Indicador CONECTADO:** Visible permanentemente en cada instancia activa.

## [2.0.8] - 2026-08-03

### Added
- **Dashboard de widgets interactivos estilo iOS:** Botón "Config. Widgets" en la barra superior que activa el modo edición con animación jiggle, arrastrar y soltar (mouse y táctil), redimensionado S/M/L/XL y visibilidad por widget — todo persistido en `localStorage`.
- **Personalización Estética Avanzada colapsable:** La sección de personalización ahora se muestra oculta por defecto y se despliega con animación elástica de rebote al hacer clic.
- **Layout en instancia activa mejorado:** Escudo centrado, modos a la izquierda y sensores a la derecha en pantalla grande. Reordenamiento fluido a columna en móvil.

### Fixed
- **Bug crítico en el historial de actividad:** Todos los eventos del panel de alarma (`armed`, `disarmed`, `triggered`, `schedule_reconciled`, `state_restored`, `automation_executed`, `arm_rejected`, `confirmation_pending`, `panic_stopped`) se escribían sin `entry_id`, guardándose en la llave de storage global `argus.ui` en lugar de la correcta `argus.ui.{entry_id}`. El frontend los leía de la llave correcta, por lo que el historial aparecía siempre vacío. Solucionado añadiendo `entry_id=self._config_entry.entry_id` a cada llamada `async_append_audit_log` en `alarm_control_panel.py`.
- **WebSocket mal tipificado:** El botón "Borrar historial" del frontend enviaba el comando `argus/clear_activity_log` que no existe en el backend, causando un error silencioso. Corregido al nombre correcto `argus/clear_audit_log`.
- **Resolución automática de `entry_id` en WebSocket:** Todos los handlers WebSocket que no reciben un `entry_id` explícito ahora auto-resuelven el ID de la única instancia de Argus presente, garantizando que lecturas y escrituras siempre usen el mismo archivo de storage.

## [1.8.9] - 2026-07-29

### Fixed
- Corregido un error en la importación de `persistent_notification` que impedía que el proceso de desarmado completara su ejecución, dejando la alarma estancada en estado "Triggered" y fallando en guardar el evento en el historial de actividad.

## [1.8.3] - 2026-07-29

### Fixed
- Forzado el refresco de caché del navegador web mediante query strings (`?v=1.8.3`) en las importaciones de `argus-bootstrap.js` para asegurar que las correcciones visuales de la versión 1.8.1 (texto de estación "summer", shader WebGL y badge de batería) se apliquen automáticamente sin requerir borrar la caché manualmente.
- Corregida la relación de aspecto del sol y la luna en el shader WebGL para que mantengan una forma circular perfecta independientemente de la resolución de la pantalla.

## [1.8.2] - 2026-07-29

### Fixed
- Corregida la importación de `PinAttemptLimiter` en `alarm_control_panel.py` que causaba el error `NameError: name 'PinAttemptLimiter' is not defined` al desarmar desde Home Assistant y HomeKit (`alarm_control_panel/alarm_disarm`).
- Conectado el limitador de intentos por instancia (`entry_id`) durante el desarmado.

## [1.8.1] - 2026-07-29

### Fixed
- Ruido WebGL suavizado en el fondo cinemático eliminando la cuadrícula de bloques rectangulares grises.
- Removida la etiqueta de texto flotante de estación ("summer", "winter", etc.) en la esquina de la tarjeta.
- Formateada la alerta de batería baja en un badge flotante glassmorphism con desenfoque de fondo y borde sutil.
- Idempotencia del workflow de publicación en GitHub Actions para releases con tags existentes.

## [1.8.0] - 2026-07-28

### Added
- Motor atmosférico WebGL procedimental para lluvia, tormenta con lluvia, tormenta eléctrica sin lluvia, nieve, niebla, nubes, sol, estrellas, luna, estaciones y eclipses respaldados por sensores.
- Sistema de animaciones premium para apertura, cierre, guardado, botones, sensores, tarjetas y modales.
- Tarjeta Lovelace reconstruida con modo vacaciones, siete idiomas, contenido escapado y estados desconocidos honestos.
- Motor local determinista de automatizaciones con allowlist de dominios.

### Changed
- Estaciones calculadas por fecha, latitud y hemisferio configurados en Home Assistant.
- Versión unificada a 1.8.0 en manifest, constantes, tarjeta y contratos.
- README y notas de actualización alineados con las capacidades reales.

### Removed
- Acciones TTS del runtime y descubrimiento WebSocket de TTS.
- Análisis de cámara mediante Google Generative AI Conversation.
- Sugerencias Argus AI y su temporizador periódico.
- Referencias visibles a Argus Copilot.
- Afirmaciones y etiquetas Matter propias.
- Temperatura inventada de 24 °C y país predeterminado Costa Rica en la tarjeta.

### Security
- Las acciones retiradas almacenadas por versiones anteriores se ignoran y no se ejecutan.
- El nuevo ejecutor limita servicios a dominios locales explícitamente permitidos.

## [1.7.0] - 2026-07-27

### Added
- Almacenamiento privado de medios bajo `.storage/argus_media`.
- URL firmadas mediante HMAC-SHA256 y nombres UUID.
- Clientes frontend modulares para seguridad, auditoría y medios.
- Documentación de arquitectura y migración.

### Fixed
- Límite Base64 antes de decodificar cargas.
- Fallback PBKDF2-HMAC cuando `hashlib.scrypt` no está disponible.

## [1.6.0] - 2026-07-26

### Added
- Aplicación real de PIN, usuarios, expiración y código invitado.
- Rate limiting administrativo, redacción de hashes y restauración atómica.
- Auditoría estructurada, recuperación estable y compatibilidad multi-instancia.
- Endurecimiento de CI y del artefacto de release.

## [1.5.3] - 2026-07-17

### Changed
- Traducción dinámica de la fuente meteorológica.

### Removed
- Centro de Salud y Energía anterior.
- Argus Copilot anterior.

---

Consulta `docs/RELEASE_NOTES_*.md` y el historial Git para versiones anteriores.
## [2.9.101] - 2026-10-14
- Retirar tamaños S/M/L/XL y flechas de posición; permitir colocar y redimensionar cada widget con gestos directos en una cuadrícula de pasos finos.
- Migrar los cinco layouts guardados a `react_layout_v5`, conservando proporciones y visibilidad.
- Evitar renders React en cada movimiento y agregar un asa diagonal amplia inspirada en el redimensionado táctil de iOS.
- Iniciar la edición manteniendo presionada una tarjeta; guardar automáticamente al soltar y terminar al tocar fuera. Eliminar los botones «Editar tablero» y «Listo» y conservar la corrección del parpadeo de Historial móvil.
