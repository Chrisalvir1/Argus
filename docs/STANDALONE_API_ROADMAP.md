# Argus REST API v1, WebSocket & Access Tokens (HA + Standalone Engine)

Este documento define la capa de **API REST v1**, **WebSocket en tiempo real** y **generación automática de Access Tokens** en Argus Home Assistant, alineada con el motor independiente **Argus Standalone Engine** (`argus-engine` para Apple Container).

---

## 1. Generación automática de Access Tokens

- Al iniciar Argus, `AccessTokenManager` (`custom_components/argus/access_tokens.py`) genera automáticamente un token inicial (`argus_tok_...`) si no existe ninguno activo.
- Los tokens se almacenan con hash **SHA-256** en almacenamiento privado (`argus.access_tokens`) y se validan en tiempo constante (`hmac.compare_digest`).
- Desde **Configuraciones de Argus → Control de Acceso y Usuarios → Access Tokens**, los administradores pueden:
  - Generar nuevos tokens automáticamente (`argus/generate_access_token`).
  - Copiar el token Bearer y revocar tokens activos (`argus/revoke_access_token`).

### Scopes
- `control`: leer estado completo, armar, desarmar y activar SOS.
- `status:read`: leer únicamente el estado y los identificadores de los paneles. No da acceso a modos, zonas, atributos de panel, registros, eventos en vivo ni acciones.
- `logs:read`: leer logs de integración (`/api/argus/v1/logs`), historial de auditoría (`/api/argus/v1/audit`) y canal `logs` del WebSocket.
- `sensors:write`, `config:write`, `tokens:manage`: administración y escritura granular.

---

## 2. Endpoints REST v1 y WebSocket en Home Assistant

La API acepta `Authorization: Bearer argus_tok_...` o `X-Argus-Token: argus_tok_...`. El parámetro `token` se conserva en el WebSocket para clientes web anteriores. Las URLs con credenciales deben excluirse de los registros de acceso.

| Método | Ruta en HA | Scope | Descripción |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/argus/v1/health` | Público | Disponibilidad, versión y runtime; no devuelve datos de paneles |
| `GET` | `/api/argus/v1/status` | `status:read` o `control` | Estado mínimo con `status:read`; respuesta completa existente con `control` |
| `POST` | `/api/argus/v1/alarm/arm` | `control` | Armar (`home`, `away`, `night`) |
| `POST` | `/api/argus/v1/alarm/disarm` | `control` | Desarmar (con PIN opcional) |
| `POST` | `/api/argus/v1/alarm/sos` | `control` | Activar alarma / SOS |
| `GET` | `/api/argus/v1/logs` | `logs:read` | Logs en buffer de `custom_components.argus` |
| `GET` | `/api/argus/v1/audit` | `logs:read` | Historial de auditoría de Argus |
| `GET` | `/api/argus/v1/settings/tokens` | `tokens:manage` | Listar tokens activos |
| `POST` | `/api/argus/v1/settings/tokens/generate` | `tokens:manage` | Generar nuevo Access Token |
| `DELETE` | `/api/argus/v1/settings/tokens/{token_id}` | `tokens:manage` | Revocar Access Token |
| `WS` | `/api/argus/v1/ws?channels=events,logs` | `control` / `logs:read` | Stream en vivo de cambios de estado y logs. Se cierra al revocar o vencer el token. |

Si hay varios paneles Argus cargados, las acciones requieren `entity_id` explícito. El destino debe ser un panel cargado por la integración.

Para un widget o monitor, emite un token con `{"scopes":["status:read"]}` en el endpoint autorizado de generación de tokens o en `argus/generate_access_token`. Envíalo como Bearer por HTTPS y guárdalo como secreto. No uses un token de control. Los tokens existentes con `control` siguen funcionando sin regenerarlos. Si especificas `scopes`, la lista debe ser no vacía y contener únicamente permisos conocidos; si la omites se conserva el comportamiento legado. Si un monitor leía el estado desde `/health`, migra la lectura de panel a `/status` con la credencial de solo lectura.

---

## 3. Ruta futura hacia motor independiente (Apple Container)

El proyecto aislado `argus-engine` implementa este mismo contrato (`/api/v1/*`) sin depender de Home Assistant, permitiendo que cualquier panel nuevo cambie entre Home Assistant y el contenedor independiente simplemente apuntando la URL base y usando el mismo patrón de Bearer Access Token.
