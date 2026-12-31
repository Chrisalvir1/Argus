"""Atomic local storage helpers for Argus with per-instance isolation support."""
from __future__ import annotations

import asyncio
import base64
import copy
import datetime
import logging
import re
import uuid

_LOGGER = logging.getLogger(__name__)

from homeassistant.const import CONF_CODE
from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store

from .const import DOMAIN
from .security import PinAttemptLimiter, hash_legacy_pin, hash_pin, needs_rehash, validate_pin

_STORAGE_VERSION = 1
_STORAGE_KEY_GLOBAL = f"{DOMAIN}.ui"
AUDIT_LOG_MAX = 500
_LOCK_KEY = f"{DOMAIN}_storage_lock"
_MAX_MEDIA_BYTES = 50 * 1024 * 1024


def _storage_lock(hass: HomeAssistant) -> asyncio.Lock:
    return hass.data.setdefault(_LOCK_KEY, asyncio.Lock())


def _store(hass: HomeAssistant, entry_id: str | None = None) -> Store:
    key = f"{_STORAGE_KEY_GLOBAL}.{entry_id}" if entry_id else _STORAGE_KEY_GLOBAL
    return Store(hass, _STORAGE_VERSION, key, private=True)


async def async_restore_pin_limiters(hass: HomeAssistant, entry_id: str) -> None:
    """Hydrate PIN attempt counters before the entry starts handling requests."""
    keys = {
        "websocket": f"{DOMAIN}_limiter_{entry_id}",
        "panel": f"{DOMAIN}_pin_limiter_{entry_id}",
    }
    if all(key in hass.data for key in keys.values()):
        return
    store = Store(hass, 1, f"{DOMAIN}.pin_attempts.{entry_id}", private=True)
    raw = await store.async_load()
    saved = raw if isinstance(raw, dict) else {}
    limiters = {}

    def snapshot():
        return {name: limiter.snapshot() for name, limiter in limiters.items()}

    def persist():
        store.async_delay_save(snapshot, 0)

    for name, key in keys.items():
        limiters[name] = PinAttemptLimiter(saved=saved.get(name), on_change=persist)
        hass.data[key] = limiters[name]


async def _async_hash_legacy_fields(hass: HomeAssistant, fields: list[tuple[dict, str]]) -> bool:
    pending = [
        (record, field, str(value))
        for record, field in fields
        if isinstance(value := record.get(field), (str, int))
        and not isinstance(value, bool)
        and needs_rehash(value)
    ]
    if not pending:
        return False
    hashes = await hass.async_add_executor_job(
        lambda: [hash_legacy_pin(pin) for _, _, pin in pending]
    )
    for (record, field, _), hashed in zip(pending, hashes, strict=True):
        record[field] = hashed
    return True


async def _async_migrate_ui_pins(hass: HomeAssistant, data: dict) -> bool:
    advanced = data.get("advanced")
    fields = []
    if isinstance(advanced, dict):
        fields.extend((advanced, field) for field in ("guest_code", "duress_pin"))
    if isinstance(users := data.get("users"), list):
        fields.extend(
            (user, field)
            for user in users if isinstance(user, dict)
            for field in ("pin", "master_pin_hash", "access_pin_hash", "override_pin_hash")
        )
    return await _async_hash_legacy_fields(hass, fields)


async def async_migrate_pin_credentials(hass: HomeAssistant, entry) -> None:
    """Migrate entry credentials and its historical UI store at startup."""
    async with _storage_lock(hass):
        data, options = dict(entry.data), dict(entry.options)
        if await _async_hash_legacy_fields(hass, [(data, CONF_CODE), (options, CONF_CODE)]):
            hass.config_entries.async_update_entry(entry, data=data, options=options)
        legacy_store = _store(hass)
        legacy = await legacy_store.async_load()
        if isinstance(legacy, dict):
            legacy = copy.deepcopy(legacy)
            if await _async_migrate_ui_pins(hass, legacy):
                await legacy_store.async_save(legacy)
        await async_load_ui_data(hass, entry.entry_id)


def _default_payload() -> dict:
    from .zones import default_zones
    return {
        "first_run": True,
        "zones": default_zones(), "zones_initialized": True,
        "modes": {"home": {}, "away": {}, "night": {}},
        "dashboard": {"layout": "grid", "dense": False}, "audit_log": [],
        "advanced": {"guest_code": None, "guest_code_enabled": False, "duress_pin": None},
        "automations": [], "notif_targets": [], "push_actions_enabled": False, "mqtt": {},
        "emergency_number": "911", "panic_outputs": [], "users": [],
        "home_name": "", "background_mode": "weather", "background_images": [],
        "temperature_source": "auto", "weather_source": "auto", "clock_format": "auto",
        "intelligent_confirmation": {"enabled": False, "window_seconds": 15, "required_signals": 2},
        "state_schedule": [], "runtime": {"alarm_states": {}},
        "panel_bg_file": "", "panel_bg_sound": False,
        "hub_bg_mode": "none", "hub_bg_file": "", "hub_bg_sound": False,
        "language": None,
    }


def _merge_defaults(data: object) -> dict:
    result = _default_payload()
    if isinstance(data, dict):
        result.update(copy.deepcopy(data))
    # Preserve legacy and unknown fields during upgrades; newer UI versions may
    # no longer edit them, but loading configuration must not discard user data.
    if not isinstance(result.get("runtime"), dict):
        result["runtime"] = {"alarm_states": {}}
    result["runtime"].setdefault("alarm_states", {})
    if result.get("clock_format") not in ["auto", "12h", "24h"]:
        result["clock_format"] = "auto"
    return result


def _decode_legacy_media(value: str) -> tuple[str, bytes] | None:
    match = re.match(r"^data:([^;]+);base64,", value)
    extensions = {
        "image/png": "png", "image/jpeg": "jpg", "image/jpg": "jpg",
        "image/gif": "gif", "image/webp": "webp",
        "video/mp4": "mp4", "video/webm": "webm",
    }
    extension = extensions.get(match.group(1)) if match else None
    if not extension or not match:
        return None
    if len(value) - match.end() > (_MAX_MEDIA_BYTES * 4 // 3) + 1024:
        return None
    try:
        content = base64.b64decode(value[match.end():], validate=True)
    except ValueError:
        return None
    if not content or len(content) > _MAX_MEDIA_BYTES:
        return None
    return extension, content


async def _async_migrate_legacy_media(hass: HomeAssistant, value: str) -> str:
    decoded = await hass.async_add_executor_job(_decode_legacy_media, value)
    if decoded is None:
        return ""
    from .media import async_get_media_manager

    extension, content = decoded
    try:
        manager = await async_get_media_manager(hass)
        file = await manager.async_save_bytes(f"migrated.{extension}", content, migrating=True)
    except OSError:
        _LOGGER.warning("Could not migrate an Argus background to private storage")
        return value
    return file["url"]


async def async_load_ui_data(hass: HomeAssistant, entry_id: str | None = None) -> dict:
    store = _store(hass, entry_id)
    raw = await store.async_load()
    # Keep track of whether an empty zone list was an explicit saved choice.
    # Older releases store the legacy UI payload under ``argus.ui`` and do not
    # have a ``zones_initialized`` marker, so the source payload itself is the
    # only reliable signal that an empty list is intentional.
    zones_explicitly_saved = isinstance(raw, dict) and isinstance(raw.get("zones"), list)
    if isinstance(raw, dict) and "first_run" not in raw:
        raw["first_run"] = False
    data = _merge_defaults(raw)
    changed = raw != data
    # Recover the pre-isolation configuration for a single Argus instance.
    # Never mix legacy configurations when multiple config entries exist.
    if (
        entry_id
        and len(hass.config_entries.async_entries(DOMAIN)) == 1
        and not data.get("legacy_migration_complete")
    ):
        legacy_raw = await _store(hass).async_load()
        if isinstance(legacy_raw, dict):
            _LOGGER.info("Recovering legacy Argus configuration from argus.ui")
            default_payload = _default_payload()
            
            # Special case for audit log
            legacy_log = legacy_raw.get("audit_log")
            if not data.get("audit_log") and isinstance(legacy_log, list) and legacy_log:
                data["audit_log"] = copy.deepcopy(legacy_log[:AUDIT_LOG_MAX])
            
            # For each key in legacy_raw, if current data is default/empty, restore it
            for key, val in legacy_raw.items():
                if key == "audit_log":
                    continue
                # If current data for this key is exactly the default or empty, we can safely overwrite it
                if key not in data or data.get(key) == default_payload.get(key) or (isinstance(data.get(key), (list, dict)) and not data.get(key)):
                    data[key] = copy.deepcopy(val)
                    if key == "zones" and isinstance(val, list):
                        zones_explicitly_saved = True
                    
            await _async_migrate_ui_pins(hass, data)
            if "users" in data and isinstance(data["users"], list):
                data["users"] = _sanitize_users(data["users"])
                
        data["legacy_migration_complete"] = True
        changed = True
    # Fresh installs (or old stores that never had a zones field) receive the
    # three empty crystals once. Preserve an explicit empty list during upgrade:
    # an installation without zones must remain zone-free until its admin adds
    # them, and loading an update must never silently change that configuration.
    if not isinstance(raw, dict) or not raw.get("zones_initialized"):
        if not zones_explicitly_saved and not data.get("zones"):
            from .zones import default_zones
            data["zones"] = default_zones()
        data["zones_initialized"] = True
        changed = True
    if "zones_enabled" not in data:
        # Existing assigned zones remain enabled; legacy/no-zone installs opt in.
        configured = data.get("zones", [])
        enabled = any(zone.get("entity_ids") and zone.get("modes") for zone in configured if isinstance(zone, dict))
        data["zones_enabled"] = enabled
        data["zones_saved"] = copy.deepcopy(configured)
        if not enabled:
            data["zones"] = []
        changed = True
    for field in ("panel_bg_file", "hub_bg_file"):
        value = data.get(field, "")
        if isinstance(value, str) and value.startswith("data:"):
            data[field] = await _async_migrate_legacy_media(hass, value)
            changed |= data[field] != value
    images = data.get("background_images", [])
    if isinstance(images, list):
        migrated = []
        for value in images:
            if isinstance(value, str) and value.startswith("data:"):
                private_url = await _async_migrate_legacy_media(hass, value)
                changed |= private_url != value
                value = private_url
            if value:
                migrated.append(value)
        data["background_images"] = migrated

    # Safely migrate legacy vacation mode without reducing sensor coverage
    modes = data.get("modes")
    if isinstance(modes, dict) and "vacation" in modes:
        vacation_cfg = modes.pop("vacation", {})
        if isinstance(vacation_cfg, dict):
            vac_sensors = vacation_cfg.get("sensors") or []
            if vac_sensors and isinstance(modes.get("away"), dict):
                away_sensors = modes["away"].setdefault("sensors", [])
                for s in vac_sensors:
                    if s not in away_sensors:
                        away_sensors.append(s)
        changed = True

    if not data.get("tts_v385_sensors_only_migrated"):
        voice_cfg = data.get("arming_voice")
        if isinstance(voice_cfg, dict):
            for key in list(voice_cfg.keys()):
                if key.startswith("arming_voice_message_"):
                    voice_cfg[key] = ""
        voice_rules = data.get("voice_message_rules")
        if isinstance(voice_rules, dict):
            for rule in voice_rules.values():
                if isinstance(rule, dict):
                    rule["detail_mode"] = "sensors_only"
                    rule["zone_ids"] = None
        data["tts_v385_sensors_only_migrated"] = True
        changed = True

    if await _async_migrate_ui_pins(hass, data):
        changed = True
    if changed:
        await store.async_save(data)
    return data


def _preserve_redacted_user_pins(current: object, incoming: object) -> list[dict]:
    """Keep stored hashes when the browser sends redacted user objects."""
    if not isinstance(incoming, list):
        raise ValueError("users must be a list")
    current_by_id = {
        str(item.get("id")): item for item in (current if isinstance(current, list) else [])
        if isinstance(item, dict) and item.get("id")
    }
    merged = []
    for item in incoming:
        if not isinstance(item, dict):
            raise ValueError("every user must be an object")
        user = copy.deepcopy(item)
        previous = current_by_id.get(str(user.get("id")))
        if previous:
            # Missing fields are redaction; an explicit empty value removes a PIN.
            # Names are editable and cannot identify the credential owner.
            for field in ("pin", "access_pin_hash", "master_pin_hash", "override_pin_hash"):
                if field not in user and field in previous:
                    user[field] = previous[field]
        merged.append(user)

    return merged


async def _count_real_ha_admins(hass: HomeAssistant, users_list: list[dict]) -> int:
    count = 0
    for u in users_list:
        if isinstance(u, dict) and u.get("role") == "admin" and u.get("enabled", True) and u.get("ha_user_id"):
            ha_user = await hass.auth.async_get_user(u["ha_user_id"])
            if ha_user and ha_user.is_admin:
                count += 1
    return count

async def async_save_ui_data(
    hass: HomeAssistant, updates: dict, entry_id: str | None = None
) -> dict:
    async with _storage_lock(hass):
        current = await async_load_ui_data(hass, entry_id)
        safe_updates = copy.deepcopy(updates or {})
        if "users" in safe_updates:
            # Check for ha_user_id uniqueness
            ha_users_seen = set()
            for u in safe_updates["users"]:
                if isinstance(u, dict) and u.get("enabled", True):
                    ha_id = u.get("ha_user_id")
                    if ha_id:
                        if ha_id in ha_users_seen:
                            raise ValueError(f"ha_user_id '{ha_id}' is already linked to another enabled Argus profile.")
                        ha_users_seen.add(ha_id)

            # Check if this change would remove the last real HA admin
            current_users = current.get("users", [])
            new_users = safe_updates["users"]

            current_admin_count = await _count_real_ha_admins(hass, current_users)
            if current_admin_count > 0:
                new_admin_count = await _count_real_ha_admins(hass, new_users)
                if new_admin_count == 0:
                    raise ValueError("Cannot remove, disable, or demote the last Argus administrator linked to a real Home Assistant administrator")

            safe_updates["users"] = _preserve_redacted_user_pins(
                current_users, new_users
            )

        if "panic_outputs" in safe_updates:
            if not isinstance(safe_updates["panic_outputs"], list):
                safe_updates["panic_outputs"] = []
            valid_outputs = []
            for e_id in safe_updates["panic_outputs"]:
                if isinstance(e_id, str) and "." in e_id and len(e_id.split(".")) == 2:
                    valid_outputs.append(e_id)
            safe_updates["panic_outputs"] = valid_outputs

        if "zones" in safe_updates:
            from .zones import sanitize_zones
            safe_updates["zones"] = sanitize_zones(safe_updates["zones"])
            safe_updates["zones_initialized"] = True

        if "clock_format" in safe_updates:
            if safe_updates["clock_format"] not in ["auto", "12h", "24h"]:
                safe_updates["clock_format"] = "auto"

        if "dashboard" in safe_updates:
            from .dashboard_merge import merge_dashboard_patch
            safe_updates["dashboard"] = merge_dashboard_patch(current.get("dashboard"), safe_updates["dashboard"])
        current.update(safe_updates)
        await _store(hass, entry_id).async_save(current)
        return current


def _sanitize_users(users: object) -> list[dict]:
    if not isinstance(users, list):
        raise ValueError("users must be a list")
    result = []
    for item in users:
        if not isinstance(item, dict):
            raise ValueError("every user must be an object")
        user = copy.deepcopy(item)

        if not user.get("id"):
            user["id"] = str(uuid.uuid4())

        user.setdefault("name", "Unknown")
        user.setdefault("ha_user_id", None)

        if "is_admin" in user:
            is_admin = user.pop("is_admin")
            if "role" not in user:
                user["role"] = "admin" if is_admin else "standard"

        user.setdefault("role", "standard")
        if user["role"] not in {"admin", "standard"}:
            user["role"] = "standard"

        user.setdefault("enabled", True)
        user.setdefault("person_entity", None)
        user.setdefault("shared_kiosk_profile", False)

        if user["shared_kiosk_profile"]:
            user["role"] = "standard"

        user.setdefault("theme", {"background_mode": "default", "background_file": ""})

        perms = user.get("permissions", {})
        if not isinstance(perms, dict):
            perms = {}
        user["permissions"] = {
            "view_status": bool(perms.get("view_status", True)),
            "view_history": bool(perms.get("view_history", False)),
            "arm": bool(perms.get("arm", False)),
            "force_arm": bool(perms.get("force_arm", False)),
            "disarm": bool(perms.get("disarm", False)),
            "sos": bool(perms.get("sos", False)),
            "change_pin": bool(perms.get("change_pin", False)),
            "change_master_pin": bool(perms.get("change_master_pin", False)),
            "admin_access": bool(perms.get("admin_access", False)),
            "admin_profiles": bool(perms.get("admin_profiles", False)),
        }

        for field in ("pin", "master_pin_hash", "access_pin_hash", "override_pin_hash"):
            value = user.get(field)
            if needs_rehash(value):
                if not validate_pin(str(value)):
                    raise ValueError(f"backup contains an invalid {field} PIN")
                user[field] = hash_pin(str(value))

        result.append(user)
    return result


def _sanitize_restore(payload: object, runtime: dict) -> dict:
    if not isinstance(payload, dict):
        raise ValueError("backup must be an object")
    defaults = _default_payload()
    restored = copy.deepcopy(defaults)
    for key in defaults:
        if key in payload and key not in {"runtime", "audit_log"}:
            restored[key] = copy.deepcopy(payload[key])
    restored["runtime"] = copy.deepcopy(runtime)
    restored["users"] = _sanitize_users(restored.get("users", []))
    advanced = restored.get("advanced")
    if not isinstance(advanced, dict):
        raise ValueError("advanced must be an object")
    for field in ("guest_code", "duress_pin"):
        value = advanced.get(field)
        if needs_rehash(value):
            if not validate_pin(str(value)):
                raise ValueError(f"backup contains an invalid {field} PIN")
            advanced[field] = hash_pin(str(value))
    return restored


async def async_restore_ui_data(
    hass: HomeAssistant, payload: object, *, actor: str, entry_id: str | None = None
) -> dict:
    async with _storage_lock(hass):
        current = await async_load_ui_data(hass, entry_id)
        restored = _sanitize_restore(payload, current.get("runtime", {}))
        restored["audit_log"] = [{
            "ts": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "action": "configuration_restored", "detail": "Portable configuration restored",
            "user": actor, "severity": "warning", "metadata": {},
        }]
        await _store(hass, entry_id).async_save(restored)
        return restored


async def async_append_audit_log(
    hass: HomeAssistant, action: str, detail: str = "", user: str = "Argus",
    *, severity: str = "info", metadata: dict | None = None, entry_id: str | None = None
) -> None:
    async with _storage_lock(hass):
        current = await async_load_ui_data(hass, entry_id)
        log = current.get("audit_log", [])
        if not isinstance(log, list):
            log = []

        prev_hash = log[0].get("hash", "") if log and isinstance(log[0], dict) else ""
        from .audit.forensics import compute_event_hash
        entry_data = {
            "ts": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "action": str(action)[:64], "detail": str(detail)[:1000],
            "user": str(user)[:128],
            "severity": severity if severity in {"info", "warning", "critical"} else "info",
            "metadata": copy.deepcopy(metadata or {}),
        }
        entry_data.update(hash_version=2, prev_hash=prev_hash)
        entry_data["hash"] = compute_event_hash(entry_data, prev_hash)
        log.insert(0, entry_data)
        current["audit_log"] = log[:AUDIT_LOG_MAX]
        await _store(hass, entry_id).async_save(current)


async def async_clear_audit_log(hass: HomeAssistant, *, actor: str, entry_id: str | None = None) -> None:
    async with _storage_lock(hass):
        current = await async_load_ui_data(hass, entry_id)
        count = len(current.get("audit_log", []))
        current["audit_log"] = [{
            "ts": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "action": "audit_log_cleared", "detail": f"Historial de actividad eliminado por {actor}",
            "user": actor, "severity": "warning", "metadata": {"prior_count": count},
        }]
        from .audit.forensics import compute_event_hash
        entry = current["audit_log"][0]
        entry.update(hash_version=2, prev_hash="")
        entry["hash"] = compute_event_hash(entry)
        await _store(hass, entry_id).async_save(current)


async def async_get_audit_log(hass: HomeAssistant, entry_id: str | None = None) -> list:
    log = (await async_load_ui_data(hass, entry_id)).get("audit_log", [])
    return log if isinstance(log, list) else []


async def async_save_alarm_runtime_state(
    hass: HomeAssistant, entry_id: str, state: str, *, source: str,
    cycle_bypassed_sensors: list[str] | None = None,
    arming: dict | None = None, manual_hold: bool = False,
    triggered_mode: str | None = None,
) -> None:
    # Keep older persisted vacation states secure while exposing only the supported modes.
    if state == "armed_vacation":
        state = "armed_away"
    if state == "arming":
        if not arming or arming.get("target") not in {"armed_home", "armed_away", "armed_night"}:
            return
    elif state not in {"disarmed", "armed_home", "armed_away", "armed_night", "triggered"}:
        return
    async with _storage_lock(hass):
        current = await async_load_ui_data(hass, entry_id)
        current.setdefault("runtime", {}).setdefault("alarm_states", {})[entry_id] = {
            "state": state,
            "updated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "source": str(source)[:64],
            "manual_hold": state == "disarmed" and manual_hold,
            "triggered_mode": triggered_mode if state == "triggered" else None,
            "arming": arming if state == "arming" else None,
            "cycle_bypassed_sensors": cycle_bypassed_sensors or [] if state != "disarmed" else [],
        }
        await _store(hass, entry_id).async_save(current)


async def async_save_panic_state(hass: HomeAssistant, entry_id: str, active: bool, outputs: tuple) -> None:
    # Panic is independent of the intrusion state, including during entry delay.
    async with _storage_lock(hass):
        current = await async_load_ui_data(hass, entry_id)
        current.setdefault("runtime", {}).setdefault("panic", {})[entry_id] = {
            "active": active, "outputs": list(outputs) if active else [],
        }
        await _store(hass, entry_id).async_save(current)


async def async_get_alarm_runtime_state(hass: HomeAssistant, entry_id: str) -> dict:
    runtime = (await async_load_ui_data(hass, entry_id)).get("runtime", {})
    state = runtime.get("alarm_states", {}).get(entry_id, {})
    result = dict(state) if isinstance(state, dict) else {}
    panic = runtime.get("panic", {}).get(entry_id)
    if isinstance(panic, dict):
        result["panic"] = panic
    return result


# ── Default permissions by role ─────────────────────────────────────────────
def _default_permissions_for_role(role: str) -> dict:
    """Return explicit default permissions based on Argus role."""
    if role == "admin":
        return {
            "view_status": True,
            "view_history": True,
            "arm": True,
            "disarm": True,
            "sos": True,
            "change_pin": True,
            "change_master_pin": True,
            "admin_access": True,
            "admin_profiles": True,
        }
    # standard
    return {
        "view_status": True,
        "view_history": False,
        "arm": False,
        "disarm": False,
        "sos": False,
        "change_pin": False,
        "change_master_pin": False,
        "admin_access": False,
        "admin_profiles": False,
    }


async def async_sync_ha_profiles(
    hass: HomeAssistant, entry_id: str | None = None
) -> list[dict]:
    """Atomically synchronise Argus profiles with active human HA accounts.

    Rules:
    - Only active human HA accounts (not system_generated, is_active) get profiles.
    - If an Argus profile with managed_by_ha_sync=True is enabled but the HA
      account has become inactive/gone → set enabled=False (sync-disabled).
    - If a sync-disabled profile (managed_by_ha_sync=True, sync_disabled=True)
      sees its HA account re-appear as active → reactivate it.
    - Profiles disabled manually (enabled=False without sync_disabled=True) are
      NEVER touched.
    - Already-existing profiles are NEVER modified (name, role, permissions, pin,
      access_pin_hash are all preserved).
    - Duplicate ha_user_id creation is prevented.
    - Returns the final users list (after potential changes).
    """
    async with _storage_lock(hass):
        data = await async_load_ui_data(hass, entry_id)

        # Skip sync when first_run is still pending – no onboarding done yet.
        if data.get("first_run", True):
            return data.get("users", [])

        # ── Fetch active human HA accounts ──────────────────────────────────
        try:
            raw_ha_users = await hass.auth.async_get_users()
        except Exception:
            _LOGGER.warning("Argus HA profile sync: could not retrieve HA users")
            return data.get("users", [])

        active_human: dict[str, object] = {}  # ha_user_id → HA user object
        name_counts: dict[str, int] = {}
        for u in raw_ha_users:
            if getattr(u, "system_generated", False):
                continue
            if not getattr(u, "is_active", True):
                continue
            active_human[u.id] = u
            name_counts[u.name] = name_counts.get(u.name, 0) + 1

        # Build display name (disambiguate duplicates)
        def _display_name(ha_u) -> str:
            if name_counts.get(ha_u.name, 0) > 1 and len(ha_u.id) >= 6:
                return f"{ha_u.name} (…{ha_u.id[-6:]})"
            return ha_u.name

        current_users: list[dict] = data.get("users", [])
        changed = False

        # ── Index existing profiles by ha_user_id ────────────────────────
        # Enabled profiles take priority; keep first occurrence per ha_user_id.
        by_ha_id: dict[str, dict] = {}
        for u in current_users:
            if not isinstance(u, dict):
                continue
            ha_id = u.get("ha_user_id")
            if ha_id and ha_id not in by_ha_id:
                by_ha_id[ha_id] = u

        # ── Step 1: disable sync-managed profiles whose HA account left ──
        for u in current_users:
            if not isinstance(u, dict):
                continue
            if not u.get("managed_by_ha_sync"):
                continue  # manually created profile – never touch
            ha_id = u.get("ha_user_id")
            if not ha_id:
                continue
            if ha_id not in active_human and u.get("enabled", True):
                # HA account gone/inactive → sync-disable
                u["enabled"] = False
                u["sync_disabled"] = True
                changed = True
                _LOGGER.info("Argus sync: disabled profile '%s' (HA account inactive)", u.get("name"))

        # ── Step 2: reactivate sync-disabled profiles whose HA account is back ──
        for u in current_users:
            if not isinstance(u, dict):
                continue
            if not u.get("managed_by_ha_sync"):
                continue  # manually created profile – never touch
            if not u.get("sync_disabled"):
                continue  # not sync-disabled
            ha_id = u.get("ha_user_id")
            if ha_id and ha_id in active_human:
                u["enabled"] = True
                u.pop("sync_disabled", None)
                changed = True
                _LOGGER.info("Argus sync: reactivated profile '%s' (HA account active again)", u.get("name"))

        # ── Step 3: create profiles for HA accounts with no Argus profile ──
        # Build set of ha_user_ids already covered by an enabled profile.
        covered_by_enabled: set[str] = {
            u["ha_user_id"]
            for u in current_users
            if isinstance(u, dict) and u.get("ha_user_id") and u.get("enabled", True)
        }

        for ha_id, ha_user in active_human.items():
            if ha_id in covered_by_enabled:
                continue  # already has a profile – idempotent

            # Check if there's a disabled profile we're intentionally not reactivating
            existing = by_ha_id.get(ha_id)
            if existing and existing.get("enabled") is False and not existing.get("sync_disabled"):
                # Manually disabled – do not create a duplicate
                continue

            role = "admin" if getattr(ha_user, "is_admin", False) else "standard"
            new_profile: dict = {
                "id": str(uuid.uuid4()),
                "name": _display_name(ha_user),
                "ha_user_id": ha_id,
                "role": role,
                "enabled": True,
                "managed_by_ha_sync": True,
                "permissions": _default_permissions_for_role(role),
                "shared_kiosk_profile": False,
                # Explicitly NO pin, NO access_pin_hash
            }
            current_users.append(new_profile)
            covered_by_enabled.add(ha_id)
            changed = True
            _LOGGER.info("Argus sync: created profile '%s' (role=%s)", new_profile["name"], role)

        if changed:
            data["users"] = current_users
            await _store(hass, entry_id).async_save(data)

        return current_users
