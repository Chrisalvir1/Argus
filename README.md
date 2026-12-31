<div align="center">
  <img src="https://raw.githubusercontent.com/Chrisalvir1/Argus/main/logo.png" alt="Argus Home Hub" width="180">

# Argus Home Hub 🛡️

Home Assistant puede generar un paquete de diagnóstico de Argus con conteos de entidades y estado básico de TTS. Los datos se agregan sin incluir IDs de entidades, PIN, entidad TTS ni nombres de reproductores.

**Sistema Integral de Seguridad Residencial Inteligente, Local y Profesional para Home Assistant**

[![Versión estable de Argus](https://img.shields.io/github/v/release/Chrisalvir1/Argus?label=Argus%20estable)](https://github.com/Chrisalvir1/Argus/releases/latest)

[Ver la última versión estable y descargar Argus](https://github.com/Chrisalvir1/Argus/releases/latest)

Dashboard contextual, zonas opcionales, armado en espera, bypass temporal con reincorporación manual, diagnóstico y pruebas de sensores, voz general y accesibilidad.

**Actualización desde v2.6.8:** conserva la integración existente y sus entidades. Lee la [guía de migración](docs/MIGRATION_3.0.0.md) y las [notas de versión](docs/RELEASE_NOTES_3.0.0.md) antes de actualizar. Las novedades se configuran voluntariamente; no es obligatorio activar Zonas.

Objetivo de compatibilidad: Home Assistant Core 2026.12.4, verificado en laboratorio local. El frontend compilado está incluido; Node.js no es necesario para instalar Argus.

<br>

> 🌟 **¡Apoya el desarrollo de Argus!**
> 
> • **⭐ Dale una estrella en GitHub:** [https://github.com/Chrisalvir1/Argus](https://github.com/Chrisalvir1/Argus)  
> • **☕ Apoya en PayPal:** [https://paypal.me/CEstradaAlvir](https://paypal.me/CEstradaAlvir)  
> • **✉️ Correo para sugerencias y soporte:** [chrisalvir01@gmail.com](mailto:chrisalvir01@gmail.com)

</div>

---

## v3.10.2 en desarrollo

[Notas de la candidata y pruebas de laboratorio](docs/RELEASE_NOTES_3.10.2.md). La candidata incorpora reglas Rust opcionales para Home Assistant, un controlador Guard independiente en laboratorio y Motion para los controles del tablero.

## Cambios en v3.10.1

- Actualiza el runtime fijado de desarrollo y CI a Python 3.14.11, último parche estable de la rama 3.14. La instalación de la integración sigue usando Python de Home Assistant.

[Notas de v3.10.1](docs/RELEASE_NOTES_3.10.1.md) · [Auditoría de dependencias](docs/DEPENDENCIES_3.10.1_2026-12-31.md) · [Historial completo](CHANGELOG.md).

## Cambios en v3.10.0

- Corrige el armado cuando una configuración antigua de modos deja sus sensores en las claves legacy. Argus vuelve a supervisar esos contactos; una lista vacía explícita sigue significando que el modo no tiene sensores.
- Refuerza la API y los tokens: valida paneles Argus activos, limita y valida las entradas, y cierra la sesión WebSocket al revocar o expirar el token.
- Migra fondos heredados a almacenamiento privado de Home Assistant. Retira clientes JavaScript que ya no se usan y elimina registros duplicados.
- Corrige el alta y desmontaje del panel dentro del Shadow DOM, añade controles de teclado al editor y mejora el foco y Escape en ventanas. Motion anima el asentamiento del widget respetando movimiento reducido.
- Mejora el contraste de los controles primarios, secundarios, destructivos y estados de acceso en la gestión de perfiles.
- Actualiza el entorno de frontend. TypeScript queda fijado a la estable 7.1.2; React y las disposiciones existentes de móvil y escritorio se conservan.

[Notas de v3.10.0](docs/RELEASE_NOTES_3.10.0.md) · [Historial completo](CHANGELOG.md).

## Cambios en v3.9.8

- Mantiene el top bar flotante fijo desde el inicio con `env(safe-area-inset-top)` para eliminar el salto/brinco detrás de la Dynamic Island en iPhone al hacer scroll.

[Notas de v3.9.8](docs/RELEASE_NOTES_3.9.8.md) · [Historial completo](CHANGELOG.md).

## Cambios en v3.9.7

- Respeta `env(safe-area-inset-top)` en el top bar flotante para que en iPhone permanezca siempre debajo de la Dynamic Island al hacer scroll.

[Notas de v3.9.7](docs/RELEASE_NOTES_3.9.7.md) · [Historial completo](CHANGELOG.md).

## Cambios en v3.9.6

- Agrega **Omitir sensor (Bypass)** directamente en cada sensor dentro de **Zonas**, con check para omitirlo de forma **permanente** o **por cierto tiempo** (minutos u horas).
- Al abrir un sensor omitido, no bloquea el armado ni dispara la alarma mientras esté activo el omitido o antes de que venza su temporizador.
- Mejora el parpadeo en luces de color al dispararse la alarma y garantiza que se apaguen correctamente al desarmar.

[Notas de v3.9.6](docs/RELEASE_NOTES_3.9.6.md) · [Historial completo](CHANGELOG.md).

## Cambios en v3.9.5

- Filtra sensores de batería, voltaje y diagnóstico en selectores de Modos y Zonas (especialmente en dispositivos Matter multientidad) y prioriza el nombre propio de cada entidad.
- Limpia prefijos e IDs de entidad (`binary_sensor.*`, `sensor.*`) en los avisos TTS y evita repetir `"Argus armado en modo X"` cuando todos los sensores pendientes terminaron de cerrarse.
- Corrige el guardado y eliminación de sensores en Zonas aunque existan entidades o dispositivos retirados previamente en Home Assistant, y actualiza el resumen de zonas al instante.

[Notas de v3.9.5](docs/RELEASE_NOTES_3.9.5.md) · [Historial completo](CHANGELOG.md).

## Cambios en v3.9.4

- El chequeo público de salud ya no muestra nombres ni estados de paneles.
- El permiso `status:read` permite consultar el estado sin controlar la alarma. Los tokens `control` existentes conservan su acceso.
- La emisión de tokens rechaza listas de permisos explícitas vacías o inválidas.

[Notas de v3.9.4](docs/RELEASE_NOTES_3.9.4.md) · [Historial completo](CHANGELOG.md).

## Cambios en v3.9.3 y v3.9.2

Actualización del editor del tablero y sus dependencias. Conserva las disposiciones guardadas por perfil y mejora el arrastre y el redimensionado de widgets. [Notas de v3.9.3](docs/RELEASE_NOTES_3.9.3.md) · [Notas de v3.9.2](docs/RELEASE_NOTES_3.9.2.md).

## Cambios en v3.9.0

API REST v1, WebSocket en vivo (`/api/argus/v1/ws`), generación automática de Access Tokens en Configuraciones de Argus, normalización de nombres en MAYÚSCULAS para TTS (`Portón Vehicular`) y corrección del anuncio `Todos los sensores cerrados. Argus armado en modo {mode}.`. [Notas de versión](docs/RELEASE_NOTES_3.9.0.md) · [Roadmap API](docs/STANDALONE_API_ROADMAP.md).

## Cambios en v3.8.9

Recuperación segura del estado armado y del armado en espera tras reiniciar, respeto al desarmado manual frente al horario, sensores abiertos detectados al recuperar Argus, apagado de luces de alarma al desarmar y barra superior oculta en Argus Card dentro de Lovelace. [Notas de versión](docs/RELEASE_NOTES_3.8.9.md).

## Cambios en v3.8.8

Armado en espera con cierre completo (`{closed}. Falta {sensors}.` → `Todos los sensores cerrados. Argus armado en modo {mode}.`), estado abierto/cerrado en sensores y cuadro de mensajes TTS actualizado con los textos predeterminados actuales sin zonas. [Notas de versión](docs/RELEASE_NOTES_3.8.8.md).

## Cambios en v3.8.7

Solo sensores por defecto en todo `arming_voice.py` (sin `Zona de ...` al armar, disparar o cerrar sensores) y desarmado directo sin anunciar `Argus cancelado de armarse`. [Notas de versión](docs/RELEASE_NOTES_3.8.7.md).

## Cambios en v3.8.6

Desarmado directo desde Apple Casa (`Argus desarmado desde Apple Casa.`), desarmado directo por perfil en Home Assistant (`Argus desarmado por {perfil}.`) y corrección del doble anuncio al cancelar un armado en curso. [Notas de versión](docs/RELEASE_NOTES_3.8.6.md).

## Cambios en v3.8.5

Migración automática única al actualizar para aplicar las nuevas frases TTS concisas en modo solo sensores (`sensors_only`) sin plantillas heredadas de zonas, conservando motor TTS, altavoces y cambios manuales posteriores. [Notas de versión](docs/RELEASE_NOTES_3.8.5.md).

## Cambios en v3.8.4

Dock líquido WebGL2, barra superior flotante con ocultamiento en modales y pantalla completa, localización completa ES/EN (incluido PDF), TTS simplificado predeterminado en solo sensores con editor YAML, parpadeo rojo y restauración neutra de luces para HA/HomeKit, y limpieza de código muerto. [Notas de versión y validación](docs/RELEASE_NOTES_3.8.4.md).

## Cambios en v3.8.3

El panel espera a que carguen sus estilos antes de mostrar los formularios. En la Central de Seguridad, el estado, los contadores y la verificación de zonas usan todo el ancho de su columna. [Notas de versión y validación](docs/RELEASE_NOTES_3.8.3.md).

## Cambios en v3.8.2

Argus prepara la interfaz en segundo plano mientras eliges el perfil. El menú de ajustes vuelve a estar disponible en móvil, tanto en el panel completo como en la tarjeta compacta. La Central de Seguridad muestra el núcleo cuando su renderizador está listo. [Notas de versión](docs/RELEASE_NOTES_3.8.2.md).

## Cambios en v3.8.1

La Central de Seguridad comparte el mismo centrado en Modo Lite y Efectos 3D, en escritorio, móvil y pantalla completa. Efectos 3D usa Three.js con WebGL disponible y conserva el giro y la perspectiva mediante CSS si falla el renderizador. [Notas de versión](docs/RELEASE_NOTES_3.8.1.md) · [Informe de auditoría](docs/AUDIT_SECURITY_EMBLEM_PR66.md).

## Cambios en v3.8.0

Grupos de sensores N de M, acciones Companion App, PIN de override, protección al restaurar un armado y MQTT configurable. [Configuración y notas](docs/RELEASE_NOTES_3.8.0.md).

## Cambios en v3.7.12

Modo Lite con SVG y CSS, carga diferida de Three.js y protección de PIN persistente. [Notas de versión](docs/RELEASE_NOTES_3.7.12.md) · [Validación y tamaños](docs/VALIDACION_3.7.12.md).

## Actualización de dependencias en v3.7.11

La compilación del frontend tarda alrededor de un 12 % menos en Linux x86-64 y ARM64, con menor consumo de memoria. El candidato usa Vite 8.4.0, Rolldown 1.3.4, Vitest 5.1.2 y Home Assistant Core 2026.11.3 en CI. Consulta las [notas de la versión](docs/RELEASE_NOTES_3.7.11.md), la [lista de versiones](docs/RELEASE_LIST.md) y las [etiquetas de dependencias](docs/DEPENDENCY_TAGS.md).

## Novedades de v3.7.9

Mantén presionado un widget y arrástralo con el mismo gesto. Los vecinos se reacomodan durante la vista previa y vuelven a su lugar si pasas de largo. Estira o encoge desde la esquina con resistencia elástica y un retorno animado al soltar. El menú ofrece tamaños Compacto, Mediano y Amplio según el espacio disponible. [Notas de v3.7.9](docs/RELEASE_NOTES_3.7.9.md).

## Novedades de v3.7.8

El panel directo de Argus ya no muestra el título ni el marco redundante de su contenedor interno; la consola usa el ancho disponible, con el mismo layout que Argus Card. Se conserva la navegación de Home Assistant y se mantienen aislados Argus Card y pantalla completa. [Notas de v3.7.8](docs/RELEASE_NOTES_3.7.8.md).

La comprobación automatizada cubre Chromium en móvil, tablet y escritorio. La validación en Safari/iPhone y en Home Assistant real queda pendiente.

## Novedades de v3.7.7

Evita avisos repetidos por órdenes duplicadas de desarmado y descarta notificaciones o mensajes TTS que quedaron pendientes de un estado anterior. Ignora comandos MQTT retenidos y cambios de presencia no confiables al recuperar dispositivos. Conserva el origen disponible en las notificaciones y señala los armados recuperados tras reiniciar. [Notas de v3.7.7](docs/RELEASE_NOTES_3.7.7.md).

La validación automatizada pasó con Home Assistant Core 2026.11.1; la recepción física en móviles y altavoces requiere comprobarse en cada instalación.

## Novedades de v3.7.6

Corrige la sustitución del núcleo 3D por el emblema SVG al girar el móvil a horizontal. Respeta las áreas seguras del iPhone en fullscreen y presenta Zonas, Listas y Pendientes como títulos claros. [Notas de v3.7.6](docs/RELEASE_NOTES_3.7.6.md).

## Novedades de v3.7.5

Incluye las correcciones del panel de v3.7.4 y añade márgenes de área segura al detalle para respetar el notch y el borde inferior en pantalla completa. El núcleo mantiene su diseño, colores y animaciones. [Notas de v3.7.5](docs/RELEASE_NOTES_3.7.5.md).

## Novedades de v3.7.4

- El detalle de zonas sustituye la vista principal dentro del mismo panel, conservando el estado confirmado y los conteos globales. No es necesario salir de fullscreen.
- Sensores ocultos inicialmente en desarmado; Zonas cuenta las activas, Listas las verificables cerradas/inactivas y Pendientes las que tienen actividad. Estados sin verificar se indican aparte.
- Conteos completos y selector compacto operables; lista de sensores con desplazamiento interior y cierre que restaura el resumen.
- Corrección compartida por Argus Card y Home Hub. El diseño, los colores y la animación del núcleo se conservan.

[Notas de v3.7.4](docs/RELEASE_NOTES_3.7.4.md). Verificación en Chromium local con datos simulados; Pendiente verificar en dispositivos físicos.

## Novedades de v3.7.3

- Mantener separación por reproductor después de que HA acepte el TTS para reducir interrupciones entre avisos consecutivos.
- Usar duración y posición del contenido nuevo cuando están disponibles y una espera estimada cuando el reproductor no informa la finalización.
- Ampliar el timeout de síntesis/entrega de 15 a 60 segundos.

[Notas de v3.7.3](docs/RELEASE_NOTES_3.7.3.md). La reproducción física en AirPlay y otros altavoces sigue pendiente de confirmación.

## Novedades de v3.7.2

- Verificación limitada a sensores de las zonas; conteos accionables y acceso directo desde cristales.
- Ajuste del contexto en pantalla completa y giro SVG sin WebGL en pantallas táctiles bajas; respeta movimiento reducido.
- Voz por aviso con frase normal, zonas y estados seleccionables. Argus calcula las cantidades según Home Assistant. [Guía del editor](docs/VOICE_EDITOR.md).
- Anuncios con modo real, causa de alarma y perfil autenticado al desarmar desde Argus. HomeKit identifica el origen, pero no proporciona el nombre de la persona.

[Notas de v3.7.2](docs/RELEASE_NOTES_3.7.2.md). La validación visual y la reproducción física en la instalación del usuario siguen pendientes.

## Novedades de v3.0.5

- En pantalla completa vertical, el núcleo usa el espacio visible que queda después de medir cabecera, modos y panel de control; los controles mantienen sus tamaños y el núcleo se reduce si el contenido crece.
- Corregir la cascada CSS que impedía aplicar el tamaño medido y detectar orientación desde el viewport.
- Evitar que el nombre de la casa, el estado en línea y el botón de salida se encimen en móviles estrechos; en esos anchos la cabecera usa dos filas.
- Mejorar el fallback SVG para zonas: etiquetas mayores, nombre completo accesible y selección por toque o teclado.
- Mantener el fondo del contexto transparente para quitar el rectángulo azul ajeno al panel.

La verificación automatizada cubre TypeScript, build y 69 pruebas frontend. La revisión visual en dispositivos físicos aún debe confirmarse al actualizar.

## Novedades de v3.0.4

- Asignar sensores heredados de todos los modos directamente a zonas y conservar búsqueda, foco y posición al editar la selección.
- Mantener el giro del emblema SVG en equipos sin WebGL, también cuando hay zonas.
- Ajustar HUD y controles en horizontal/vertical y alinear las esquinas del emblema con la parte visible del panel.
- Incluye correcciones de zonas desactivadas, voz, alto contraste y legibilidad introducidas en v3.0.3.

## Novedades de v3.0.3

- Ocultar indicadores de zonas desactivadas, corregir error de carga TTS (`yaml`), aplicar contraste alto al historial y ajustar el núcleo vertical según el contenido.
- Mejorar legibilidad a distancia y añadir giro CSS ligero del núcleo para equipos en modo de rendimiento esencial o sin WebGL. Respeta movimiento reducido.
- Incluye las correcciones descritas en las notas 3.0.1 y 3.0.2.

## Novedades de v3.0.1

- Zonas opcionales: los sensores heredados siguen visibles y pueden importarse al borrador de una zona antes de guardar. Revisa las condiciones si un sensor tenía reglas diferentes por modo.
- Cabecera y núcleo separados en pantalla completa vertical; verificación en una vista desplazable y oculta cuando zonas están desactivadas.
- Núcleo de seguridad y Emblema Argus disponibles en el perfil; las preferencias antiguas de Escudo de cristal vuelven al Núcleo.
- Configuración de voz desplegada y vinculada a la alarma seleccionada. Los mensajes son generales y usan el contexto de modos, zonas y sensores.
- Color y efecto por luz compatible, con respiración lenta, media o rápida cuando Home Assistant declara soporte de transiciones.
- Historial adaptado a alto contraste, incluida la fecha y el usuario.

Lee las [notas de v3.0.1](docs/RELEASE_NOTES_3.0.1.md). La validación visual en iPhone, las luces físicas y el error TTS concreto siguen pendientes.

## Dependencias y entorno de desarrollo

Config YAML opcional y detallado: [examples/configuration.yaml](examples/configuration.yaml). La voz se configura preferentemente en Argus → Modos / SOS → Voz de Argus. El YAML solo requiere `arming_voice` y permite definir motor, reproductores y textos predeterminados.

Entorno validado para Argus Home Hub 3.10.1. Versiones fijadas por `pnpm-lock.yaml`: React/React DOM 19.3.1, Vite 8.4.6, TypeScript 7.1.2 (target y lib ES2026), Three.js 0.188.0, react-grid-layout 3.1.0 y Motion 15.0.4. El entorno declarado usa Node.js 26.15.1, pnpm 12.31.0 y Python 3.14.11. FFmpeg se usó para revisar capturas de prueba y no se instala ni ejecuta en Home Assistant. La integración no instala paquetes Python adicionales y usa el Python proporcionado por Home Assistant. Consulta la [auditoría de dependencias](docs/DEPENDENCIES_3.10.1_2026-12-31.md).

## 📖 ¿Qué es Argus Home Hub?

**Argus Home Hub** es un centro de seguridad residencial avanzado, local e independiente para Home Assistant, diseñado para proteger tu hogar con total privacidad, sin suscripciones mensuales y sin depender de servicios externos en la nube. 

Construido sobre una arquitectura ultra-ligera de última generación con **TypeScript 7.1 + Vite 8.4 + React 19.3 + react-grid-layout 3.1**, Argus combina una estética cinematográfica de **Liquid Glass (Cristal Líquido)** con un motor de seguridad de grado profesional, compatibilidad nativa con HomeKit, asistente de voz interactivo (TTS), notificaciones móviles inteligentes y un **Nuevo Modo de Alto Contraste / Modo Oscuro OLED** enfocado en máxima accesibilidad visual.

### Arquitectura

React, TypeScript y Vite para la interfaz; núcleo original Three.js con calidad adaptativa. Integración Python local con Home Assistant y actualizaciones por WebSocket. Las versiones exactas de desarrollo están en `pnpm-lock.yaml`, `.node-version`, `.python-version` y `pyproject.toml`.

> [!IMPORTANT]
> **Aviso de Responsabilidad:** Argus es un sistema de automatización y seguridad residencial local de código abierto para Home Assistant. No sustituye una central receptora de alarmas certificada ni garantiza conexión directa con servicios de policía o bomberos. Asegúrate de probar periódicamente sensores, sirenas, avisos sonoros y respaldos.

---

## ✨ Características Principales

### 🛡️ Motor de Seguridad y Alarma Multimodo
- **4 Estados de Protección:** *Desarmado*, *En Casa (Arm Home)*, *Fuera de Casa (Arm Away)* y *Noche (Arm Night)*.
- **Tiempos de Gracia Configurables:** Retardos independientes de salida y entrada por cada modo para evitar falsas alarmas al entrar o salir.
- **Disparo Instantáneo:** Modo de intrusión con activación configurable de sirenas internas, externas, luces parpadeantes y scripts de emergencia.
- **Detección Activa de Sensores Abiertos:** Al intentar armar, Argus comprueba inmediatamente todas las puertas, ventanas y sensores vinculados. Si alguno está abierto, lo notifica en pantalla y por voz (TTS) y te permite cerrarlo o aplicar **Bypass (Omitir)** de forma individual con un solo toque.

### 🖤 Nuevo: Modo Alto Contraste & Modo Oscuro OLED (Accesibilidad)
- **Activación Directa en el Perfil:** Alterna fácilmente entre el aspecto estándar *Liquid Glass* y el tema *Alto Contraste*.
- **Diseñado para la Legibilidad y Pantallas OLED:** Fondos profundos con negros puros, textos de máximo contraste (blanco nítido y gris claro), bordes definidos y eliminación de transparencias reflectantes para una lectura cómoda bajo luz solar o en habitaciones oscuras.
- **Soporte de Sistema Operativo:** Respeta automáticamente la preferencia de accesibilidad `@media (prefers-contrast: more)`.

### 📱 Deslizador de Seguridad iOS (Slide-to-Action)
- **Seguro contra Toques Accidentales:** Sustituye botones convencionales por controles deslizantes táctiles fluidos tipo *"Deslizar para desarmar"* o *"Deslizar para activar SOS"*, inspirados en el diseño de iOS.
- **Protección para Niños y Mascotas:** Impide desarmes o alertas de pánico involuntarias causadas por roces en tablets de pared o pantallas táctiles.

### 🧩 Dashboard Modular Interactivo (React 19)
- **Widgets arrastrables y redimensionables.** Mantén presionado para mover tus widgets de historial, automatizaciones o control de acceso. Ajusta el tamaño desde la esquina o elige un tamaño en el menú.
- **Persistencia por Dispositivo:** El diseño y la distribución de widgets se memorizan localmente según el tamaño de la pantalla (teléfono, tablet de pared, monitor de escritorio o pantalla en formato Kiosk).

### 🗣️ Asistente de Voz Inteligente (TTS Dinámico)
- **Anuncios por Altavoces en Vivo:** Notificaciones habladas automáticas a través de cualquier reproductor multimedia (`media_player`) de Home Assistant.
- **Información Precisa:** Si una puerta impide el armado, Argus te dirá exactamente: *"No se puede armar. La puerta principal está abierta"*. También anuncia cuentas regresivas de salida y alarmas activadas.

### 🔑 Control de Acceso Criptográfico y Gestión de Pines
- **Separación Rigurosa de Credenciales:**
  - **Pin de Armado (Master PIN):** Controla exclusivamente el armado, desarmado y cancelación del pánico de las instancias de alarma.
  - **Pin de Perfil (Access PIN):** Protege la apertura del panel Argus y el cambio de usuarios.
- **Cifrado Seguro:** Hashing de contraseñas mediante algoritmos criptográficos locales (`scrypt` / PBKDF2), protegiendo tus claves de cualquier fuga en el frontend.
- **Gestión Multi-Usuario con Permisos Granulares:** Asigna roles (Administrador o Usuario Estándar) y permisos específicos (Ver estado, Armar, Desarmar, Ver historial, Gestionar pines) con insignia visual de estado.

### 🚨 Botón de Pánico y Acciones de Emergencia SOS
- **Activación Rápida y Segura:** Activación manual protegida por confirmación o deslizador táctil.
- **Dispositivos de Auxilio Automáticos:** Dispara automáticamente sirenas, luces de advertencia y rutinas preconfiguradas, incluso con el sistema desarmado.
- **Teléfono de Emergencias Local:** Botón de llamada rápida configurable según tu país o región (911, 112, etc.).
- **Detención Reversible:** Permite cancelar el pánico restaurando el sistema exactamente al estado de seguridad anterior.

### 📲 Notificaciones Móviles Inteligentes y Alertas Críticas (iOS y Android)
Argus se integra de forma directa y nativa con la aplicación Home Assistant Companion para alertarte de cualquier evento de seguridad en tu móvil:
- **Alertas Críticas de Máxima Prioridad:** Notificaciones push de emergencia con sonido de sirena estridente que ignoran automáticamente el modo silencioso o No Molestar del dispositivo.
- **Destinos configurables:** Selecciona los servicios móviles disponibles en Home Assistant. La entrega depende de la aplicación Companion y de la configuración del dispositivo.

### 📦 Copias de Seguridad Cifradas (.argus)
- **Exportación e Importación Completa:** Descarga y restaura perfiles, sensores, configuraciones de modos y ajustes de seguridad en archivos protegidos con cifrado AES-GCM.
- **Recuperación en el Asistente Inicial:** En instalaciones nuevas o migraciones, puedes subir tu archivo de respaldo directamente en la pantalla de bienvenida.

### 🏠 Lovelace Card y Modo Kiosk
- Usa Argus en cualquier panel de Home Assistant mediante las tarjetas personalizadas `custom:argus-card` o `custom:argus-panel-card`.
- Soporte para pantalla completa sin marcos (ideal para tablets táctiles de pared).

---

## 🚀 Instalación

### Método 1: Directamente desde HACS (Oficial y Recomendado)
Argus Home Hub forma parte del **catálogo oficial por defecto de HACS**, por lo que su instalación es directa y sin configuraciones manuales de repositorios:
1. Abre **HACS** en el menú lateral de tu Home Assistant.
2. Ve a la sección **Integraciones**.
3. En el buscador superior escribe **Argus** (o **Argus Home Hub**).
4. Selecciona la integración y haz clic en **Descargar**.
5. Reinicia Home Assistant.
6. Ve a **Ajustes → Dispositivos y servicios → Añadir integración** y selecciona **Argus Home Hub**.

### Método 2: Repositorio Personalizado en HACS (Alternativa)
Si por temas de caché tu catálogo local de HACS no muestra la integración en la búsqueda:
1. En **HACS → Integraciones**, toca el menú de tres puntos (⋮) en la esquina superior derecha y selecciona **Repositorios personalizados**.
2. Añade `https://github.com/Chrisalvir1/Argus` con la categoría **Integración**.
3. Haz clic en **Añadir** y luego en **Descargar**.
4. Reinicia Home Assistant y añade la integración desde **Ajustes**.

### Método 3: Instalación Manual
1. Descarga el archivo `argus.zip` de la última versión en [Releases](https://github.com/Chrisalvir1/Argus/releases).
2. Descomprime el contenido dentro de la carpeta `custom_components/argus/` de tu instalación:
   ```
   /config/custom_components/argus/
   ```
3. Reinicia Home Assistant.
4. Añade la integración desde **Ajustes → Dispositivos y servicios**.

---

## 🔊 Configuración del Asistente de Voz

Abre **Argus → Modos / SOS → Voz de Argus**. Elige un motor TTS y los reproductores descubiertos por Home Assistant. Los ajustes antiguos se importan cuando todavía no existe una personalización en el panel.

La voz identifica el modo y los sensores correspondientes a cada acción. No es necesario escribir manualmente sus nombres. La configuración de armado en espera se conserva por modo. Consulta la [guía de migración](docs/MIGRATION_3.0.0.md) para conocer la prioridad de ajustes heredados.

---

## 📲 Tarjetas Lovelace

Para añadir la tarjeta de alarma de Argus a cualquier vista de tu Dashboard en Home Assistant:

```yaml
type: custom:argus-card
entity: alarm_control_panel.argus
title: Seguridad del Hogar
```

O si prefieres incrustar el panel completo de Argus con todas sus herramientas:

```yaml
type: custom:argus-panel-card
```

---

## 🛠️ Contribuir y Desarrollo Local

Argus cuenta con una suite completa de pruebas unitarias y verificación de contratos:

```bash
# Compilar el frontend en React 19
pnpm install --frozen-lockfile
pnpm build

# Ejecutar pruebas unitarias de frontend
pnpm test

# Ejecutar suite de pruebas unitarias de backend Python
python3 scripts/test_backend.py
```

---

## 💬 Soporte, Sugerencias y Donaciones

¡La comunidad hace que Argus siga creciendo! Si tienes ideas, comentarios, encuentras un fallo o deseas colaborar:

| Canal | Enlace / Detalle |
|---|---|
| ✉️ **Correo de Sugerencias & Contacto** | [chrisalvir01@gmail.com](mailto:chrisalvir01@gmail.com) |
| ⭐ **Repositorio en GitHub** | [https://github.com/Chrisalvir1/Argus](https://github.com/Chrisalvir1/Argus) |
| ☕ **Donaciones y Apoyo en PayPal** | [https://paypal.me/CEstradaAlvir](https://paypal.me/CEstradaAlvir) |
| 🐛 **Reportar Errores o Solicitar Funciones** | [GitHub Issues](https://github.com/Chrisalvir1/Argus/issues) |
| ✈️ **Telegram** | [@cea1410](https://t.me/cea1410) |
| 📸 **Instagram** | [@chrisalvir1](https://instagram.com/chrisalvir1) |

---

## 📄 Licencia

Este proyecto está bajo la Licencia **MIT**. Consulta el archivo [LICENSE](LICENSE) para más información.

## Documentación de v3.0.0

- [Novedades y funcionamiento](docs/RELEASE_NOTES_3.0.0.md)
- [Migración desde v2.6.8](docs/MIGRATION_3.0.0.md)
- [Validación y limitaciones](docs/RELEASE_VALIDATION_3.0.0.md)
- [YAML opcional de voz](examples/configuration.yaml)
