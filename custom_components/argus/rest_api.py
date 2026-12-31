"""REST API v1 and WebSocket stream for Argus inside Home Assistant (Bearer Access Token auth)."""
from __future__ import annotations

import asyncio
from collections import deque
from datetime import datetime, timezone
import logging
from typing import Any

from aiohttp import WSMsgType, web
from homeassistant.components.http import HomeAssistantView
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError

from .access_tokens import ALL_SCOPES, InvalidTokenScopes, async_get_token_manager
from .const import DATA_PANELS, DOMAIN, VERSION
from .storage import async_load_ui_data

_LOGGER = logging.getLogger(__name__)
_REGISTERED_KEY = "rest_api_v1_registered"
_LOG_HUB_KEY = "rest_api_log_hub"


class ArgusLogBufferHandler(logging.Handler):
    """Capture Argus integration logs in a ring buffer for API/WebSocket consumers."""

    def __init__(self, maxlen: int = 500) -> None:
        super().__init__()
        self._buffer: deque[dict[str, Any]] = deque(maxlen=maxlen)
        self._subscribers: set[asyncio.Queue[dict[str, Any]]] = set()
        self._seq = 0

    def emit(self, record: logging.LogRecord) -> None:
        if not record.name.startswith("custom_components.argus"):
            return
        try:
            self._seq += 1
            entry = {
                "seq": self._seq,
                "timestamp": datetime.fromtimestamp(record.created, tz=timezone.utc).isoformat(),
                "level": record.levelname,
                "logger": record.name,
                "message": record.getMessage(),
            }
            self._buffer.append(entry)
            for q in list(self._subscribers):
                if q.full():
                    try:
                        q.get_nowait()
                    except asyncio.QueueEmpty:
                        pass
                try:
                    q.put_nowait(entry)
                except asyncio.QueueFull:
                    pass
        except Exception:
            self.handleError(record)

    def subscribe(self) -> asyncio.Queue[dict[str, Any]]:
        q: asyncio.Queue[dict[str, Any]] = asyncio.Queue(maxsize=200)
        self._subscribers.add(q)
        return q

    def unsubscribe(self, q: asyncio.Queue[dict[str, Any]]) -> None:
        self._subscribers.discard(q)

    def query(self, *, limit: int = 200, level: str | None = None, search: str | None = None) -> list[dict[str, Any]]:
        items = list(self._buffer)
        lvl = level.upper() if level else None
        needle = search.lower().strip() if search else None
        out = []
        for item in items:
            if lvl and item["level"] != lvl:
                continue
            if needle and needle not in item["message"].lower() and needle not in item["logger"].lower():
                continue
            out.append(item)
        return out[-max(1, min(limit, 500)):]


def _extract_token(request: web.Request, *, allow_query: bool = False) -> str | None:
    auth = request.headers.get("Authorization")
    if auth:
        parts = auth.strip().split(" ", 1)
        if len(parts) == 2 and parts[0].lower() == "bearer":
            return parts[1].strip()
        return auth.strip()
    x_tok = request.headers.get("X-Argus-Token")
    if x_tok:
        return x_tok.strip()
    return request.query.get("token") if allow_query else None


async def _authorize(request: web.Request, hass: HomeAssistant, scope: str | None = None) -> dict[str, Any] | None:
    manager = await async_get_token_manager(hass, auto_bootstrap=False)
    return await manager.async_verify(_extract_token(request), required_scope=scope)


def _panel_entity_ids(hass: HomeAssistant) -> set[str]:
    panels = hass.data.get(DOMAIN, {}).get(DATA_PANELS, {})
    return {panel.entity_id for panel in panels.values() if panel.entity_id}


def _alarm_entities(hass: HomeAssistant) -> list[Any]:
    return [state for entity_id in sorted(_panel_entity_ids(hass))
            if (state := hass.states.get(entity_id)) is not None]


class _ArgusHealthView(HomeAssistantView):
    url = "/api/argus/v1/health"
    name = "api:argus:v1:health"
    requires_auth = False

    async def get(self, request: web.Request) -> web.Response:
        return self.json({
            "status": "ok",
            "argus_version": VERSION,
            "runtime": "home_assistant",
        })


class _ArgusStatusView(HomeAssistantView):
    url = "/api/argus/v1/status"
    name = "api:argus:v1:status"
    requires_auth = False

    async def get(self, request: web.Request) -> web.Response:
        hass: HomeAssistant = request.app["hass"]
        token = await _authorize(request, hass)
        scopes = token["scopes"] if token else ()
        can_control = "control" in scopes
        if not can_control and "status:read" not in scopes:
            return self.json_message("Unauthorized", status_code=401)

        panels = _alarm_entities(hass)
        primary = panels[0] if panels else None
        if not can_control:
            # Read-only tokens don't disclose configuration, zones or panel attributes.
            return self.json({
                "argus_version": VERSION,
                "alarm_state": primary.state if primary else "unknown",
                "panels": [{"entity_id": s.entity_id, "state": s.state} for s in panels],
            })

        ui_data = await async_load_ui_data(hass)
        return self.json({
            "argus_version": VERSION,
            "alarm_state": primary.state if primary else "unknown",
            "panels": [
                {"entity_id": s.entity_id, "state": s.state, "attributes": dict(s.attributes)}
                for s in panels
            ],
            "modes": ui_data.get("modes", {}),
            "zones_enabled": bool(ui_data.get("zones_enabled", False)),
            "zones": ui_data.get("zones", []),
        })


class _ArgusAlarmActionView(HomeAssistantView):
    url = "/api/argus/v1/alarm/{action}"
    name = "api:argus:v1:alarm_action"
    requires_auth = False

    async def post(self, request: web.Request, action: str) -> web.Response:
        hass: HomeAssistant = request.app["hass"]
        token = await _authorize(request, hass, "control")
        if token is None:
            return self.json_message("Unauthorized", status_code=401)
        try:
            body = await request.json()
        except ValueError:
            if await request.read():
                return self.json_message("Alarm request contains invalid JSON", status_code=400)
            body = {}
        if not isinstance(body, dict):
            return self.json_message("Alarm request must be an object", status_code=400)
        panel_ids = _panel_entity_ids(hass)
        if not panel_ids:
            return self.json_message("No Argus alarm panel found", status_code=404)
        entity_id = body.get("entity_id")
        if entity_id is None and len(panel_ids) == 1:
            entity_id = next(iter(panel_ids))
        if not isinstance(entity_id, str):
            return self.json_message("An Argus panel entity_id is required", status_code=400)
        if entity_id not in panel_ids:
            return self.json_message("Argus panel not found", status_code=404)

        if action == "arm":
            mode = str(body.get("mode", "away")).removeprefix("armed_")
            service = {"home": "alarm_arm_home", "away": "alarm_arm_away", "night": "alarm_arm_night"}.get(mode)
            if not service:
                return self.json_message("Invalid arm mode", status_code=400)
        elif action == "disarm":
            service = "alarm_disarm"
        elif action == "sos":
            service = "alarm_trigger"
        else:
            return self.json_message("Unsupported action", status_code=404)

        data = {"entity_id": entity_id}
        if action != "sos" and body.get("code"):
            data["code"] = str(body["code"])
        try:
            await hass.services.async_call("alarm_control_panel", service, data, blocking=True)
        except HomeAssistantError:
            return self.json_message("Alarm service rejected the request", status_code=409)

        updated = hass.states.get(entity_id)
        return self.json({
            "success": True,
            "actor": token["name"],
            "entity_id": entity_id,
            "alarm_state": updated.state if updated else "unknown",
        })


class _ArgusLogsView(HomeAssistantView):
    url = "/api/argus/v1/logs"
    name = "api:argus:v1:logs"
    requires_auth = False

    async def get(self, request: web.Request) -> web.Response:
        hass: HomeAssistant = request.app["hass"]
        if await _authorize(request, hass, "logs:read") is None:
            return self.json_message("Unauthorized", status_code=401)
        hub: ArgusLogBufferHandler = hass.data[DOMAIN][_LOG_HUB_KEY]
        try:
            limit = int(request.query.get("limit", "200"))
        except ValueError:
            return self.json_message("Limit must be an integer", status_code=400)
        level = request.query.get("level")
        search = request.query.get("search")
        items = hub.query(limit=limit, level=level, search=search)
        return self.json({"items": items, "count": len(items)})


class _ArgusAuditView(HomeAssistantView):
    url = "/api/argus/v1/audit"
    name = "api:argus:v1:audit"
    requires_auth = False

    async def get(self, request: web.Request) -> web.Response:
        hass: HomeAssistant = request.app["hass"]
        if await _authorize(request, hass, "logs:read") is None:
            return self.json_message("Unauthorized", status_code=401)
        ui_data = await async_load_ui_data(hass)
        try:
            limit = max(1, min(int(request.query.get("limit", "100")), 500))
        except ValueError:
            return self.json_message("Limit must be an integer", status_code=400)
        return self.json({"items": list(ui_data.get("audit_log", []))[:limit]})


class _ArgusTokensListView(HomeAssistantView):
    url = "/api/argus/v1/settings/tokens"
    name = "api:argus:v1:tokens_list"
    requires_auth = False

    async def get(self, request: web.Request) -> web.Response:
        hass: HomeAssistant = request.app["hass"]
        if await _authorize(request, hass, "tokens:manage") is None:
            return self.json_message("Unauthorized", status_code=401)
        manager = await async_get_token_manager(hass, auto_bootstrap=False)
        include_revoked = request.query.get("include_revoked", "false").lower() == "true"
        return self.json({
            "available_scopes": list(ALL_SCOPES),
            "tokens": manager.list_tokens(include_revoked=include_revoked),
        })


class _ArgusTokensGenerateView(HomeAssistantView):
    url = "/api/argus/v1/settings/tokens/generate"
    name = "api:argus:v1:tokens_generate"
    requires_auth = False

    async def post(self, request: web.Request) -> web.Response:
        hass: HomeAssistant = request.app["hass"]
        if await _authorize(request, hass, "tokens:manage") is None:
            return self.json_message("Unauthorized", status_code=401)
        try:
            body = await request.json()
        except ValueError:
            # aiohttp caches the bytes read by json(); accept only a truly empty body.
            if await request.read():
                return self.json_message("Token request contains invalid JSON", status_code=400)
            body = {}
        if not isinstance(body, dict):
            return self.json_message("Token request must be an object", status_code=400)
        if "scopes" in body and body["scopes"] is None:
            return self.json_message("Scopes must be a non-empty list of known scopes", status_code=400)
        expiration = body.get("expires_in_days")
        if expiration is not None and (type(expiration) is not int or not 0 <= expiration <= 3650):
            return self.json_message("Expiration must be an integer from 0 to 3650 days", status_code=400)
        manager = await async_get_token_manager(hass, auto_bootstrap=False)
        try:
            created = await manager.async_generate_token(
                name=str(body.get("name") or "Panel Externo"),
                scopes=body.get("scopes"),
                expires_in_days=expiration,
            )
        except InvalidTokenScopes as err:
            return self.json_message(str(err), status_code=400)
        return self.json(created, status_code=201)


class _ArgusTokenRevokeView(HomeAssistantView):
    url = "/api/argus/v1/settings/tokens/{token_id}"
    name = "api:argus:v1:tokens_revoke"
    requires_auth = False

    async def delete(self, request: web.Request, token_id: str) -> web.Response:
        hass: HomeAssistant = request.app["hass"]
        if await _authorize(request, hass, "tokens:manage") is None:
            return self.json_message("Unauthorized", status_code=401)
        manager = await async_get_token_manager(hass, auto_bootstrap=False)
        if not await manager.async_revoke(token_id):
            return self.json_message("Token not found", status_code=404)
        return self.json({"revoked": True, "id": token_id})


class _ArgusWebSocketView(HomeAssistantView):
    url = "/api/argus/v1/ws"
    name = "api:argus:v1:ws"
    requires_auth = False

    async def get(self, request: web.Request) -> web.StreamResponse:
        hass: HomeAssistant = request.app["hass"]
        manager = await async_get_token_manager(hass, auto_bootstrap=False)
        # Older browser WebSocket clients cannot send an Authorization header.
        token = await manager.async_verify(_extract_token(request, allow_query=True))
        if token is None:
            return self.json_message("Unauthorized", status_code=401)

        channels = {c.strip().lower() for c in request.query.get("channels", "events,logs").split(",") if c.strip()}
        want_events = "events" in channels and "control" in token["scopes"]
        want_logs = "logs" in channels and "logs:read" in token["scopes"]
        if not (want_events or want_logs):
            return self.json_message("Token cannot access the requested channels", status_code=403)

        ws = web.WebSocketResponse(heartbeat=30.0, max_msg_size=1024)
        revoked = asyncio.Event()
        manager.watch_revocation(token["id"], revoked)
        expires = datetime.fromisoformat(token["expires_at"]) if token["expires_at"] else None
        hub: ArgusLogBufferHandler = hass.data[DOMAIN][_LOG_HUB_KEY]
        log_queue = None
        unsub_state = None
        tasks = []

        async def _send_json(payload: dict[str, Any]) -> None:
            if not ws.closed and not revoked.is_set() and (
                expires is None or expires > datetime.now(timezone.utc)
            ):
                await ws.send_json(payload)

        async def _wait_for_token_end() -> None:
            remaining = (expires - datetime.now(timezone.utc)).total_seconds() if expires else None
            try:
                await asyncio.wait_for(revoked.wait(), timeout=remaining)
            except TimeoutError:
                pass

        async def _forward(queue: asyncio.Queue, message_type: str) -> None:
            while not ws.closed:
                await _send_json({"type": message_type, "data": await queue.get()})

        try:
            await ws.prepare(request)
            token_end_task = asyncio.create_task(_wait_for_token_end())
            tasks.append(token_end_task)

            if want_events:
                panels = _alarm_entities(hass)
                await _send_json({
                    "type": "snapshot",
                    "data": {
                        "argus_version": VERSION,
                        "alarm_state": panels[0].state if panels else "unknown",
                        "panels": [{"entity_id": s.entity_id, "state": s.state} for s in panels],
                    },
                })
                state_queue = asyncio.Queue(maxsize=32)

                @callback
                def _on_state(event: Event) -> None:
                    eid = event.data.get("entity_id")
                    if eid not in _panel_entity_ids(hass):
                        return
                    new_state = event.data.get("new_state")
                    if state_queue.full():
                        state_queue.get_nowait()
                    state_queue.put_nowait({"entity_id": eid, "state": new_state.state if new_state else "unknown"})

                unsub_state = hass.bus.async_listen("state_changed", _on_state)
                tasks.append(asyncio.create_task(_forward(state_queue, "state_changed")))

            if want_logs:
                log_queue = hub.subscribe()
                await _send_json({"type": "logs_backlog", "data": hub.query(limit=50)})
                tasks.append(asyncio.create_task(_forward(log_queue, "log")))

            while not ws.closed:
                receive = asyncio.create_task(ws.receive())
                try:
                    done, _ = await asyncio.wait((receive, token_end_task), return_when=asyncio.FIRST_COMPLETED)
                finally:
                    if not receive.done():
                        receive.cancel()
                        await asyncio.gather(receive, return_exceptions=True)
                if token_end_task in done:
                    await ws.close(code=1008, message=b"Token revoked or expired", drain=False)
                    break
                msg = receive.result()
                if msg.type == WSMsgType.TEXT and msg.data.strip().lower() == "ping":
                    await _send_json({"type": "pong"})
                elif msg.type in (WSMsgType.ERROR, WSMsgType.CLOSE, WSMsgType.CLOSING, WSMsgType.CLOSED):
                    break
        finally:
            if log_queue is not None:
                hub.unsubscribe(log_queue)
            if unsub_state:
                unsub_state()
            manager.unwatch_revocation(token["id"], revoked)
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
        return ws


def async_register_rest_api(hass: HomeAssistant) -> None:
    """Register Argus REST API v1 and WebSocket views once in Home Assistant HTTP server."""
    domain_data = hass.data.setdefault(DOMAIN, {})
    if domain_data.get(_REGISTERED_KEY):
        return
    domain_data[_REGISTERED_KEY] = True

    hub = ArgusLogBufferHandler()
    logging.getLogger("custom_components.argus").addHandler(hub)
    domain_data[_LOG_HUB_KEY] = hub

    if getattr(hass, "http", None) is None:
        return
    for view_cls in (
        _ArgusHealthView,
        _ArgusStatusView,
        _ArgusAlarmActionView,
        _ArgusLogsView,
        _ArgusAuditView,
        _ArgusTokensListView,
        _ArgusTokensGenerateView,
        _ArgusTokenRevokeView,
        _ArgusWebSocketView,
    ):
        hass.http.register_view(view_cls)
