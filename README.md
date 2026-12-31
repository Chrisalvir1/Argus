<div align="center">
  <img src="./logo.png" alt="Argus Home Hub" width="180">

# Argus Home Hub

Alarma residencial local para Home Assistant con modos de seguridad, zonas, SOS y un panel adaptable.

[![Versión estable en GitHub](https://img.shields.io/github/v/release/Chrisalvir1/Argus?label=Argus%20estable)](https://github.com/Chrisalvir1/Argus/releases/latest)

[Descargar la última versión estable](https://github.com/Chrisalvir1/Argus/releases/latest) · [Changelog](CHANGELOG.md) · [Reportar un problema](https://github.com/Chrisalvir1/Argus/issues)

</div>

## Qué cambia en v3.10.2

- **Recuperación de sirenas y luces.** Si había una intrusión o SOS activo, Argus recupera el estado tras reiniciar y vuelve a solicitar el encendido de las salidas disponibles que quedaron apagadas. Las salidas que reconectan se revisan periódicamente.
- **Los horarios respetan las alarmas activas.** El horario puede cambiar un modo normal o cancelar un armado pendiente. Una intrusión disparada y SOS requieren una acción explícita para terminar.
- **Controles y accesibilidad.** Deslizador de desarmado y SOS con Liquid Glass, Motion y respaldo CSS. Los widgets conservan su distribución y el editor admite arrastre, redimensionado y teclado.
- **Acceso y auditoría.** Los tokens nuevos tienen permisos explícitos y vencimiento. Los PIN de la alarma se verifican fuera del bucle principal de Home Assistant. El registro de auditoría incluye los metadatos en su comprobación de integridad.
- **Laboratorio opcional.** Las reglas Rust se pueden probar con un wheel. Argus Guard ofrece un controlador separado con passkeys y un observador de solo lectura para HA. Ambos se documentan como experimentales.

[Notas de v3.10.2](docs/RELEASE_NOTES_3.10.2.md) · [Cambios por versión](CHANGELOG.md)

## Instalación

La integración estándar incluye el panel compilado y funciona con el entorno Python de Home Assistant.

### Marketplace o HACS

1. Abre **Marketplace** en Home Assistant 2026.11 o posterior, o **HACS** si tu instalación todavía usa ese catálogo.
2. Busca **Argus Home Hub** y elige la versión estable.
3. Descarga la integración y reinicia Home Assistant.
4. Ve a **Ajustes → Dispositivos y servicios → Añadir integración**, busca **Argus Home Hub** y crea la instancia.

Si Argus no aparece en tu catálogo, añade `https://github.com/Chrisalvir1/Argus` como repositorio personalizado de tipo **Integración**.

### Instalación manual

1. Descarga `argus.zip` y `argus.zip.sha256` desde la [release estable](https://github.com/Chrisalvir1/Argus/releases/latest).
2. Comprueba la suma SHA-256 y extrae los archivos en `/config/custom_components/argus/`. El archivo `manifest.json` debe quedar directamente en esa carpeta.
3. Reinicia Home Assistant y añade la integración desde **Dispositivos y servicios**.

## Actualización y configuración inicial

Para actualizar una instalación existente, crea una copia de seguridad de Home Assistant, descarga la versión desde Marketplace o HACS y reinicia. Usa la instancia que ya tienes configurada. Tras actualizar, comprueba un contacto, una sirena, el armado, el desarmado y los avisos de SOS con una prueba controlada.

Si vuelves a v3.10.1, termina la intrusión y SOS antes de detener Home Assistant y restaurar la versión anterior. Las versiones anteriores no recuperan esos estados con el formato nuevo. Las instalaciones desde v2.6.8 tienen una [guía de migración específica](docs/MIGRATION_3.0.0.md).

## Uso diario

| Área | Configuración y uso |
| --- | --- |
| **Modos y sensores** | Configura los modos En casa, Ausente y Noche. Vincula los sensores por modo o agrúpalos en zonas. El panel muestra qué contactos impiden el armado y cuáles tienen una omisión temporal. |
| **Armado en espera** | Argus puede esperar a que se cierren los contactos que bloquean el armado. El panel indica qué queda por cerrar y permite cancelar la solicitud. |
| **SOS e intrusión** | Configura por separado las salidas de pánico y las salidas de cada modo. Detener SOS conserva una intrusión activa. El botón de llamada abre el número de emergencia configurado para tu región. |
| **Voz y notificaciones** | En **Modos / SOS → Voz de Argus**, elige el motor TTS y los reproductores. Los avisos móviles usan los servicios Companion seleccionados. La entrega y las alertas críticas dependen de los permisos del teléfono. |
| **Panel y accesibilidad** | Mantén pulsado y arrastra para mover un widget. Usa la esquina o el menú de tamaños para ajustarlo. El perfil permite elegir contraste y otros ajustes visuales. |
| **Perfiles y PIN** | Gestiona por separado el PIN de la alarma y el PIN de acceso a un perfil. Asigna a cada perfil permisos de estado, historial, armado, desarmado y SOS según corresponda. |
| **Diagnóstico y respaldo** | Los diagnósticos de Home Assistant incluyen conteos y estado básico de voz sin exponer PIN ni identificadores de entidades. Argus permite exportar y recuperar ajustes mediante un archivo de respaldo `.argus`. |

La voz se configura desde el panel. Hay un [ejemplo YAML opcional](examples/configuration.yaml) para instalaciones que conservan esa forma de configuración.

## Lovelace, HomeKit y automatizaciones

Puedes añadir la tarjeta a cualquier vista de Lovelace. Cambia la entidad del ejemplo por la de tu instancia.

```yaml
type: custom:argus-card
entity: alarm_control_panel.argus
title: Seguridad del hogar
```

Para insertar el panel completo, usa `type: custom:argus-panel-card`. Las automatizaciones de Home Assistant y los puentes HomeKit o MQTT usan la entidad de alarma normal y las reglas de Argus.

### Acceso por API

Los tokens nuevos tienen acceso de lectura de estado por defecto y vencen a los 30 días. Selecciona otros ámbitos de forma explícita al generar un token para un cliente externo. Las credenciales existentes conservan los permisos y la caducidad que tenían asignados.

[Hoja de ruta de la API](docs/STANDALONE_API_ROADMAP.md) · [Política de seguridad](SECURITY.md)

## Arquitectura y laboratorio

Home Assistant aloja el motor Python y expone eventos y servicios al panel mediante WebSocket. El frontend usa React, TypeScript, Vite y Motion. Los efectos WebGL conservan una presentación CSS para equipos con compatibilidad limitada y para las preferencias de accesibilidad.

El wheel Rust opcional permite comparar y ejecutar un conjunto de reglas en un entorno de desarrollo. Argus Guard añade un controlador SQLite, un portal HTTPS con passkeys y certificados mTLS por función. Guard se distribuye como código de laboratorio fuera del ZIP de la integración.

[Arquitectura](docs/ARCHITECTURE.md) · [Laboratorio de Guard](docs/ARGUS_GUARD_LAB.md) · [Alcance y pruebas de Rust](docs/RELEASE_NOTES_3.10.2.md#rust)

Argus complementa una instalación domótica. Comprueba periódicamente el funcionamiento real de sensores y salidas, y las condiciones de tu sistema de notificaciones.

## Desarrollo local

Los pines de desarrollo están en `.node-version`, `.python-version`, `package.json`, `pnpm-lock.yaml` y `native/Cargo.lock`.

```sh
pnpm install --frozen-lockfile --strict-peer-dependencies
pnpm exec tsc --noEmit
pnpm test
pnpm build
python scripts/test_backend.py
```

[Contribuir](CONTRIBUTING.md) · [Historial de cambios](CHANGELOG.md) · [Licencia MIT](LICENSE)

## Soporte

[GitHub Issues](https://github.com/Chrisalvir1/Argus/issues) · [Contacto](mailto:chrisalvir01@gmail.com) · [Apoyar el proyecto](https://paypal.me/CEstradaAlvir)
