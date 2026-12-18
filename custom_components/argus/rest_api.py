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

from .access_tokens import ALL_SCOPES, InvalidTokenScopes, async_get_token_manager
from .const import DOMAIN, VERSION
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


def _extract_token(request: web.Request) -> str | None:
    auth = request.headers.get("Authorization")
    if auth:
        parts = auth.strip().split(" ", 1)
        if len(parts) == 2 and parts[0].lower() == "bearer":
            return parts[1].strip()
        return auth.strip()
    x_tok = request.headers.get("X-Argus-Token")
    if x_tok:
        return x_tok.strip()
    return request.query.get("token")


async def _authorize(request: web.Request, hass: HomeAssistant, scope: str | None = None) -> dict[str, Any] | None:
    manager = await async_get_token_manager(hass, auto_bootstrap=False)
    return await manager.async_verify(_extract_token(request), required_scope=scope)


def _alarm_entities(hass: HomeAssistant) -> list[Any]:
    return [
        state
        for state in hass.states.async_all("alarm_control_panel")
        if state.attributes.get("argus_managed") or "argus" in state.entity_id
    ]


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
        except Exception:
            body = {}
        panels = _alarm_entities(hass)
        entity_id = body.get("entity_id") or (panels[0].entity_id if panels else None)
        if not entity_id:
            return self.json_message("No Argus alarm panel found", status_code=404)

        if action == "arm":
            mode = str(body.get("mode", "away")).replace("armed_", "")
            service = {"home": "alarm_arm_home", "away": "alarm_arm_away", "night": "alarm_arm_night"}.get(mode)
            if not service:
                return self.json_message("Invalid arm mode", status_code=400)
            data = {"entity_id": entity_id}
            if body.get("code"):
                data["code"] = str(body["code"])
            await hass.services.async_call("alarm_control_panel", service, data, blocking=True)
        elif action == "disarm":
            data = {"entity_id": entity_id}
            if body.get("code"):
                data["code"] = str(body["code"])
            await hass.services.async_call("alarm_control_panel", "alarm_disarm", data, blocking=True)
        elif action == "sos":
            await hass.services.async_call("alarm_control_panel", "alarm_trigger", {"entity_id": entity_id}, blocking=True)
        else:
            return self.json_message("Unsupported action", status_code=404)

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
        limit = int(request.query.get("limit", "200"))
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
        limit = max(1, min(int(request.query.get("limit", "100")), 500))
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
        manager = await async_get_token_manager(hass, auto_bootstrap=False)
        try:
            created = await manager.async_generate_token(
                name=str(body.get("name") or "Panel Externo"),
                scopes=body.get("scopes"),
                expires_in_days=body.get("expires_in_days"),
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
        token = await _authorize(request, hass)
        if token is None:
            return self.json_message("Unauthorized", status_code=401)

        channels = {c.strip().lower() for c in request.query.get("channels", "events,logs").split(",") if c.strip()}
        want_events = "events" in channels and "control" in token["scopes"]
        want_logs = "logs" in channels and "logs:read" in token["scopes"]

        ws = web.WebSocketResponse(heartbeat=30.0)
        await ws.prepare(request)

        hub: ArgusLogBufferHandler = hass.data[DOMAIN][_LOG_HUB_KEY]
        log_queue = hub.subscribe() if want_logs else None
        unsub_state = None

        async def _send_json(payload: dict[str, Any]) -> None:
            if not ws.closed:
                await ws.send_json(payload)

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

            @callback
            def _on_state(event: Event) -> None:
                eid = str(event.data.get("entity_id") or "")
                if eid.startswith("alarm_control_panel.") and "argus" in eid:
                    new_state = event.data.get("new_state")
                    hass.async_create_task(_send_json({
                        "type": "state_changed",
                        "data": {"entity_id": eid, "state": new_state.state if new_state else "unknown"},
                    }))

            unsub_state = hass.bus.async_listen("state_changed", _on_state)

        if want_logs and log_queue is not None:
            await _send_json({"type": "logs_backlog", "data": hub.query(limit=50)})

        async def _forward_logs() -> None:
            assert log_queue is not None
            while not ws.closed:
                entry = await log_queue.get()
                await _send_json({"type": "log", "data": entry})

        log_task = asyncio.create_task(_forward_logs()) if log_queue is not None else None
        try:
            async for msg in ws:
                if msg.type == WSMsgType.TEXT and msg.data.strip().lower() == "ping":
                    await _send_json({"type": "pong"})
                elif msg.type in (WSMsgType.ERROR, WSMsgType.CLOSE):
                    break
        finally:
            if log_task:
                log_task.cancel()
            if log_queue is not None:
                hub.unsubscribe(log_queue)
            if unsub_state:
                unsub_state()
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
