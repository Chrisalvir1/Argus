# Arquitectura de Argus

## Principios

1. **Home Assistant es la frontera de autorización.** Las operaciones administrativas requieren usuario administrador.
2. **Las credenciales nunca regresan al frontend.** El navegador recibe estados booleanos, no hashes.
3. **El estado operativo no forma parte de respaldos portátiles.** Reinicios y restauraciones no deben reactivar estados transitorios.
4. **Los medios son privados por defecto.** Nuevas cargas viven bajo `.storage`, con URL firmada.
5. **Una responsabilidad por módulo.** Registro, seguridad, auditoría y medios se extienden sin modificar el panel monolítico.

## Backend

| Módulo | Responsabilidad |
|---|---|
| `__init__.py` | Ciclo de vida y composición |
| `panel.py` | Registro del panel y recursos estáticos |
| `media.py` | Almacenamiento privado, firmas y vistas HTTP |
| `media_websocket.py` | Compatibilidad de clientes WebSocket anteriores |
| `security.py` | Política, hash, verificación y rate limiting |
| `storage.py` | Configuración, runtime y auditoría atómicos |
| `websocket_api.py` | Contrato administrativo del panel |
| `alarm_control_panel.py` | Máquina de estados y servicios de alarma |

## Frontend

`argus-bootstrap.js` importa el paquete de Vite. `src/app/index.ts` conecta el panel de Home Assistant con los clientes TypeScript de seguridad y medios, y carga por separado el editor React. El panel usa elementos web y Shadow DOM. El editor mantiene la geometría y los gestos, y carga Motion al soltar un widget cuando están habilitadas las animaciones.

## Medios firmados

1. Una persona administradora sube mediante `/api/argus/upload`.
2. El servidor valida extensión y tamaño.
3. El contenido se escribe atómicamente en `.storage/argus_media`.
4. La respuesta contiene una URL con firma HMAC.
5. La vista de contenido verifica firma, ruta y extensión antes de servir.
6. Listar y eliminar requieren autenticación administradora.

Las URL firmadas son secretos de acceso. No deben publicarse fuera del hogar.
