"""Access Token management for Argus REST API v1 and WebSocket."""
from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import logging
import secrets
from typing import Any
import uuid

from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)

TOKEN_PREFIX = "argus_tok_"
ALL_SCOPES = (
    "control",
    "status:read",
    "logs:read",
    "sensors:write",
    "config:write",
    "tokens:manage",
)
_MANAGER_KEY = "access_token_manager"


class InvalidTokenScopes(ValueError):
    """The requested token scope list is empty or contains unknown scopes."""


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _hash_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


class AccessTokenManager:
    """Manage Bearer Access Tokens stored hashed in private HA storage."""

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self._store = Store(hass, 1, f"{DOMAIN}.access_tokens", private=True)
        self._lock = asyncio.Lock()
        self._data: dict[str, Any] = {"tokens": []}
        self._loaded = False
        self._revocation_listeners: dict[str, set[asyncio.Event]] = {}
        self.bootstrap_plaintext_token: str | None = None

    async def async_ensure_loaded(self, *, auto_bootstrap: bool = False) -> None:
        async with self._lock:
            if self._loaded:
                return
            raw = await self._store.async_load()
            if isinstance(raw, dict) and isinstance(raw.get("tokens"), list):
                self._data = {"tokens": list(raw["tokens"])}
            else:
                self._data = {"tokens": []}
            self._loaded = True
            if auto_bootstrap and not self.list_tokens(include_revoked=False):
                created = await self._async_generate_unlocked(
                    name="Panel Principal (Auto)",
                    scopes=["status:read"],
                    expires_in_days=None,
                    auto_generated=True,
                )
                self.bootstrap_plaintext_token = created["token"]
                _LOGGER.info(
                    "Argus Access Token inicial generado automáticamente (%s, prefijo %s...)",
                    created["name"],
                    created["prefix"],
                )

    async def async_generate_token(
        self,
        *,
        name: str = "Panel Externo",
        scopes: list[str] | None = None,
        expires_in_days: int | None = None,
        auto_generated: bool = False,
    ) -> dict[str, Any]:
        await self.async_ensure_loaded(auto_bootstrap=False)
        async with self._lock:
            return await self._async_generate_unlocked(
                name=name,
                scopes=scopes,
                expires_in_days=expires_in_days,
                auto_generated=auto_generated,
            )

    async def _async_generate_unlocked(
        self,
        *,
        name: str,
        scopes: list[str] | None,
        expires_in_days: int | None,
        auto_generated: bool,
    ) -> dict[str, Any]:
        clean_name = (name or "Panel Externo").strip()[:80] or "Panel Externo"
        if scopes is None:
            clean_scopes = ["status:read"]
        elif (
            not isinstance(scopes, list)
            or not scopes
            or any(not isinstance(scope, str) or scope not in ALL_SCOPES for scope in scopes)
        ):
            raise InvalidTokenScopes("Scopes must be a non-empty list of known scopes")
        else:
            clean_scopes = scopes

        plaintext = f"{TOKEN_PREFIX}{secrets.token_urlsafe(32)}"
        token_id = f"tok_{uuid.uuid4().hex[:12]}"
        created_at = _now_iso()
        days = 30 if expires_in_days is None else expires_in_days
        if type(days) is not int or not 1 <= days <= 3650:
            raise ValueError("Expiration must be an integer from 1 to 3650 days")
        expires_at = (datetime.now(timezone.utc) + timedelta(days=days)).isoformat()

        record = {
            "id": token_id,
            "name": clean_name,
            "prefix": plaintext[:18],
            "hash": _hash_token(plaintext),
            "scopes": list(dict.fromkeys(clean_scopes)),
            "created_at": created_at,
            "expires_at": expires_at,
            "last_used_at": None,
            "revoked": False,
            "revoked_at": None,
            "auto_generated": bool(auto_generated),
        }
        self._data.setdefault("tokens", []).append(record)
        await self._store.async_save(self._data)
        public = self._public_record(record)
        public["token"] = plaintext
        return public

    def list_tokens(self, *, include_revoked: bool = False) -> list[dict[str, Any]]:
        result = []
        for item in self._data.get("tokens", []):
            if not include_revoked and item.get("revoked"):
                continue
            result.append(self._public_record(item))
        return result

    async def async_verify(self, raw_token: str | None, required_scope: str | None = None) -> dict[str, Any] | None:
        await self.async_ensure_loaded(auto_bootstrap=False)
        if not raw_token or not isinstance(raw_token, str):
            return None
        candidate_hash = _hash_token(raw_token.strip())
        now = datetime.now(timezone.utc)
        async with self._lock:
            for item in self._data.get("tokens", []):
                if item.get("revoked"):
                    continue
                if not hmac.compare_digest(str(item.get("hash", "")), candidate_hash):
                    continue
                expires_at = item.get("expires_at")
                if expires_at:
                    try:
                        if datetime.fromisoformat(expires_at) <= now:
                            return None
                    except (TypeError, ValueError):
                        return None
                if required_scope and required_scope not in (item.get("scopes") or []):
                    return None
                item["last_used_at"] = _now_iso()
                self._store.async_delay_save(lambda: self._data, 5)
                return self._public_record(item)
        return None

    async def async_revoke(self, token_id: str) -> bool:
        await self.async_ensure_loaded(auto_bootstrap=False)
        async with self._lock:
            for item in self._data.get("tokens", []):
                if item.get("id") == token_id and not item.get("revoked"):
                    item["revoked"] = True
                    item["revoked_at"] = _now_iso()
                    for listener in self._revocation_listeners.pop(token_id, ()):
                        listener.set()
                    await self._store.async_save(self._data)
                    return True
        return False

    def watch_revocation(self, token_id: str, event: asyncio.Event) -> None:
        self._revocation_listeners.setdefault(token_id, set()).add(event)

    def unwatch_revocation(self, token_id: str, event: asyncio.Event) -> None:
        listeners = self._revocation_listeners.get(token_id)
        if listeners is not None:
            listeners.discard(event)
            if not listeners:
                del self._revocation_listeners[token_id]

    @staticmethod
    def _public_record(record: dict[str, Any]) -> dict[str, Any]:
        return {
            "id": record["id"],
            "name": record["name"],
            "prefix": record["prefix"],
            "scopes": list(record.get("scopes") or []),
            "created_at": record.get("created_at"),
            "expires_at": record.get("expires_at"),
            "last_used_at": record.get("last_used_at"),
            "revoked": bool(record.get("revoked", False)),
            "revoked_at": record.get("revoked_at"),
            "auto_generated": bool(record.get("auto_generated", False)),
        }


async def async_get_token_manager(hass: HomeAssistant, *, auto_bootstrap: bool = False) -> AccessTokenManager:
    domain_data = hass.data.setdefault(DOMAIN, {})
    manager = domain_data.get(_MANAGER_KEY)
    if manager is None:
        manager = AccessTokenManager(hass)
        domain_data[_MANAGER_KEY] = manager
    await manager.async_ensure_loaded(auto_bootstrap=auto_bootstrap)
    return manager
