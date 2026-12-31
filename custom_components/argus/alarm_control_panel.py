"""Argus alarm entity and local automation runtime."""
from __future__ import annotations

import asyncio

import json
import logging
import copy

from homeassistant.components.alarm_control_panel import (
    AlarmControlPanelEntity,
    AlarmControlPanelEntityFeature,
    AlarmControlPanelState,
    CodeFormat,
)
from homeassistant.components import persistent_notification
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import STATE_OFF, STATE_ON
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.event import (
    async_track_state_change_event,
    async_call_later,
    async_track_time_interval,
)
from datetime import datetime, timedelta, timezone
from homeassistant.helpers.restore_state import RestoreEntity
from homeassistant.util import dt as dt_util

from .const import (
    DOMAIN,
    DATA_PANELS,
    SIGNAL_CONFIG_UPDATED,
    CONF_NAME,
    CONF_CODE,
    CONF_CODE_ARM_REQUIRED,
    CONF_ARMING_TIME,
    CONF_TRIGGER_TIME,
    CONF_ENTRY_DELAY,
    CONF_SENSORS_AWAY,
    CONF_SENSORS_HOME,
    CONF_SENSORS_NIGHT,
    CONF_ENTRY_SENSORS,
    CONF_LINKED_ALARM_PANELS,
    CONF_SIREN_ENTITY,
    CONF_MQTT_ENABLED,
    CONF_MQTT_TOPIC_STATE,
    CONF_MQTT_TOPIC_COMMAND,
    DEFAULT_NAME,
    DEFAULT_ARMING_TIME,
    DEFAULT_TRIGGER_TIME,
    DEFAULT_ENTRY_DELAY,
    MQTT_COMMAND_DISARM,
    MQTT_COMMAND_ARM_HOME,
    MQTT_COMMAND_ARM_AWAY,
    MQTT_COMMAND_ARM_NIGHT,
)
from .mode_policy import mode_change_block_reason
from .storage import (
    async_load_ui_data, async_append_audit_log,
    async_get_alarm_runtime_state, async_save_alarm_runtime_state, async_save_panic_state,
)
from .security import PinAttemptLimiter, verify_pin, profile_active
from .arming_voice import async_announce_arming_wait_update

_LOGGER = logging.getLogger(__name__)


async def _async_deliver_notify(hass, service: str, payload: dict, entity_id: str | None = None, is_current=None) -> None:
    """Deliver optional notifications without letting offline targets pollute HA core logs."""
    if is_current is not None and not is_current():
        return
    try:
        await asyncio.wait_for(
            hass.services.async_call(
                "notify", service, payload,
                target={"entity_id": entity_id} if entity_id else None,
                blocking=True,
            ),
            timeout=3.0,
        )
    except asyncio.TimeoutError:
        _LOGGER.warning("Argus: notify.%s timed out for %s", service, entity_id or "configured target")
    except Exception as err:  # noqa: BLE001 — notifications are best effort.
        _LOGGER.warning("Argus: notify.%s failed for %s: %s", service, entity_id or "configured target", err)

_MODE_LABELS = {
    'armed_home': 'En Casa',
    'armed_away': 'Ausente',
    'armed_night': 'Noche',
}

_SOS_TEXT = {
    "es": ("ARGUS — SOS / PÁNICO", "🚨 Botón SOS activado desde {home}. Revisa el estado de la alarma de inmediato.", "Llamar al {number}"),
    "en": ("ARGUS — SOS / PANIC", "🚨 SOS button activated from {home}. Check the alarm status immediately.", "Call {number}"),
}

ARMED_STATES = {
    AlarmControlPanelState.ARMED_HOME,
    AlarmControlPanelState.ARMED_AWAY,
    AlarmControlPanelState.ARMED_NIGHT,
}

# Argus accepts locks and several binary-sensor style entities as intrusion
# sensors.  Home Assistant represents their active state with different values.
# Tuya Local / Omni Tuya Local integrations may report "true"/"false", "1"/"0",
# "detected", "tamper", or "vibration" instead of standard HA "on"/"off".
_INTRUSION_ACTIVE_STATES = {
    STATE_ON,
    "open", "unlocked", "active", "motion", "recording",
    # Tuya Local / Omni Tuya Local boolean representations
    "true", "1", "detected", "tamper", "vibration",
}


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Argus alarm panel from a config entry."""
    panel = ArgusAlarmPanel(hass, config_entry)
    hass.data.setdefault(DOMAIN, {}).setdefault(DATA_PANELS, {})[config_entry.entry_id] = panel
    async_add_entities([panel], update_before_add=True)



class ArgusAlarmPanel(AlarmControlPanelEntity, RestoreEntity):
    """Argus Smart Alarm Control Panel with sensor monitoring."""

    _attr_has_entity_name = True
    _attr_should_poll = False
    _attr_supported_features = (
        AlarmControlPanelEntityFeature.ARM_HOME
        | AlarmControlPanelEntityFeature.ARM_AWAY
        | AlarmControlPanelEntityFeature.ARM_NIGHT
        | AlarmControlPanelEntityFeature.TRIGGER
    )

    def __init__(self, hass: HomeAssistant, config_entry: ConfigEntry) -> None:
        self.hass = hass
        self._config_entry = config_entry
        self._load_config()
        self._alarm_state = AlarmControlPanelState.DISARMED
        self._attr_unique_id = config_entry.entry_id

        # Core Engines
        from .core.incidents import IncidentEngine
        self._incident_engine = IncidentEngine(correlation_window_seconds=60)

        # Timers
        self._arming_listener = None
        self._entry_listener = None
        self._trigger_listener = None
        self._arming_target = None
        self._arm_request: dict | None = None
        self._cycle_bypassed: set[str] = set()
        self._cycle_reincluded_at: dict[str, datetime] = {}
        self._arm_generation = 0
        self._triggered_mode: str | None = None  # modo activo al momento del disparo
        self._zone_disarmed_trigger = False
        self._zone_pending_sensor: str | None = None
        self._zone_pending_condition: str | None = None
        self._zone_pending_previous_state: AlarmControlPanelState | None = None
        self._panic_active = False
        self._active_panic_outputs: tuple[str, ...] = ()
        self._siren_lock = asyncio.Lock()
        self._output_recovery_enabled = False

        # Tracking
        self._unsub_sensors = None
        self._triggered_by: str | None = None
        self._mqtt_unsub = None
        
        # UI/Mode config
        self._ui_config = {}

        # ARM-LOCK v2: timestamp (monotonic) until which forced-Home is blocked
        self._arm_lock_until: float = 0.0
        self._unsub_schedule = None
        self._confirmation_events: dict[str, float] = {}
        self._confirmation_listener = None

    async def _get_context_user(self, context=None, action_record=None) -> str:
        """Get the user name from the current context."""
        ctx = context if context is not None else self._context
        records = self.hass.data.get(DOMAIN, {}).get("voice_action_contexts", {})
        record = action_record if action_record is not None else records.get(getattr(ctx, "id", None), {})
        if record.get("entity_id") == self.entity_id and record.get("profile_name"):
            return str(record["profile_name"])
        if record.get("entity_id") == self.entity_id and record.get("source") == "HomeKit":
            return "HomeKit (persona no identificada por Apple Casa)"
        if ctx and ctx.user_id:
            try:
                user = await self.hass.auth.async_get_user(ctx.user_id)
                if user:
                    return user.name
            except Exception:
                pass
        if getattr(ctx, "parent_id", None):
            return "automatización de Home Assistant"
        return "origen no identificado"

    def _advance_output_revision(self):
        revision = self.hass.data.get(DOMAIN, {}).get("voice_revisions", {}).get(self._config_entry.entry_id, 0) + 1
        self._output_revision = revision
        self.hass.data.setdefault(DOMAIN, {}).setdefault("voice_revisions", {})[self._config_entry.entry_id] = revision
        return revision

    def _language(self) -> str:
        """Return the supported Home Assistant language for server-side output."""
        language = str(getattr(self.hass.config, "language", "en")).split("-", 1)[0]
        return language if language in _SOS_TEXT else "en"

    async def _async_notify_configured(self, title: str, message: str, data: dict | None = None) -> None:
        """Send an Argus event to the notify services chosen in Access Control.

        This runs in the alarm entity, rather than in the browser, so it covers
        HomeKit, MQTT, services and the Argus panel equally.
        """
        revision = getattr(self, "_output_revision", 0)
        # Duress alerts report a security event even if the visible state changes.
        is_current = lambda: title == "ARGUS — Coacción / Duress" or revision == getattr(self, "_output_revision", 0)
        targets = self._ui_config.get("notif_targets", [])
        if not isinstance(targets, list):
            return
        sent: set[str] = set()
        for raw_target in targets:
            target = str(raw_target or "").strip()
            entity_id = ""
            if target.startswith("entity:notify."):
                entity_id = target.removeprefix("entity:")
            if entity_id:
                if entity_id in sent:
                    continue
                sent.add(entity_id)
                try:
                    has_service = getattr(self.hass.services, "has_service", None)
                    if callable(has_service) and not has_service("notify", "send_message"):
                        _LOGGER.warning("Argus: notify.send_message is unavailable for %s", entity_id)
                        continue
                    payload = {"title": str(title)[:128], "message": str(message)[:2000]}
                    if isinstance(data, dict):
                        payload["data"] = data
                    self.hass.async_create_task(
                        _async_deliver_notify(self.hass, "send_message", payload, entity_id, is_current)
                    )
                except Exception:  # noqa: BLE001
                    _LOGGER.exception("Argus: notification error for %s", entity_id)
                continue
            if target.startswith("notify."):
                target = target.split(".", 1)[1]
            if not target or target in sent or not target.replace("_", "").isalnum():
                continue
            sent.add(target)
            try:
                has_service = getattr(self.hass.services, "has_service", None)
                if callable(has_service) and not has_service("notify", target):
                    _LOGGER.warning("Argus: configured notification service notify.%s is unavailable", target)
                    continue
                payload = {"title": str(title)[:128], "message": str(message)[:2000]}
                if isinstance(data, dict):
                    payload["data"] = data
                self.hass.async_create_task(
                    _async_deliver_notify(self.hass, target, payload, is_current=is_current)
                )
            except Exception:  # noqa: BLE001
                _LOGGER.exception("Argus: notification error for notify.%s", target)

    # ── Config loading ──────────────────────────────────────────────
    def _load_config(self):
        d = dict(self._config_entry.data)
        if self._config_entry.options:
            d.update(self._config_entry.options)
        self._name = d.get(CONF_NAME, DEFAULT_NAME)
        self._code = d.get(CONF_CODE) or None
        self._code_arm_required = d.get(CONF_CODE_ARM_REQUIRED, False)
        # Safe int cast — el config entry puede traer None si el usuario no
        # configuró el campo; int(None) lanza TypeError → usamos fallback.
        def _safe_int(val, default):
            try:
                return int(val) if val is not None else int(default)
            except (TypeError, ValueError):
                return int(default)
        self._arming_time  = _safe_int(d.get(CONF_ARMING_TIME),  DEFAULT_ARMING_TIME)
        self._trigger_time = _safe_int(d.get(CONF_TRIGGER_TIME), DEFAULT_TRIGGER_TIME)
        self._entry_delay  = _safe_int(d.get(CONF_ENTRY_DELAY),  DEFAULT_ENTRY_DELAY)
        
        # Base sensors (defaults if no per-mode UI config exists)
        self._sensors_away = list(d.get(CONF_SENSORS_AWAY, []))
        # Migrate legacy vacation sensors to away so coverage is never reduced
        vac_legacy = d.get("sensors_vacation", [])
        if isinstance(vac_legacy, list):
            for s in vac_legacy:
                if s and s not in self._sensors_away:
                    self._sensors_away.append(s)
        self._sensors_home = d.get(CONF_SENSORS_HOME, [])
        self._sensors_night = d.get(CONF_SENSORS_NIGHT, [])
        self._entry_sensors = d.get(CONF_ENTRY_SENSORS, [])
        self._siren_entity = d.get(CONF_SIREN_ENTITY)
        
        self._mqtt_enabled = d.get(CONF_MQTT_ENABLED, False)
        self._mqtt_topic_state = d.get(CONF_MQTT_TOPIC_STATE, "argus/alarm/state")
        self._mqtt_topic_command = d.get(CONF_MQTT_TOPIC_COMMAND, "argus/alarm/set")

    # ── Properties ────────────────────────────────────────────────
    @property
    def name(self) -> str:
        return self._name

    @property
    def device_info(self) -> dict:
        return {"identifiers": {(DOMAIN, self._config_entry.entry_id)}, "name": self._name, "manufacturer": "Argus", "model": "Argus Home Hub"}

    @property
    def state(self) -> AlarmControlPanelState | None:
        """Return the state of the device."""
        return self._alarm_state

    @property
    def alarm_state(self) -> AlarmControlPanelState | None:
        """Return the state (modern property name)."""
        return self._alarm_state

    @property
    def code_arm_required(self) -> bool:
        # FIX: Si se devuelve True, HomeKit asume que armar fallará porque no puede enviar PIN,
        # lo que provoca que el botón rebote a "Desactivado" inmediatamente.
        return False

    @property
    def code_format(self):
        if self._code:
            return CodeFormat.NUMBER
        return None

    @property
    def extra_state_attributes(self) -> dict:
        attrs = {
            "config_entry_id": self._config_entry.entry_id,
            # HA exposes code_arm_required=False so HomeKit can arm without
            # bouncing state; Argus still gives its own UI this policy flag.
            "argus_arm_pin_required": bool(self._code_arm_required),
        }
        if getattr(self, "_arm_lock_bounces", 0) > 0:
            attrs["arm_lock_bounces"] = self._arm_lock_bounces
        if self._triggered_mode:
            attrs["triggered_mode"] = self._triggered_mode
        if self._triggered_by:
            attrs["triggered_by"] = self._triggered_by
        attrs["arming_generation"] = self._arm_generation
        if self._cycle_bypassed:
            attrs["cycle_bypassed_sensors"] = sorted(self._cycle_bypassed)
            attrs["bypassed_sensors"] = attrs["cycle_bypassed_sensors"]
        if self._panic_active:
            attrs["argus_panic_active"] = True
        if self._alarm_state in (
            AlarmControlPanelState.ARMING,
            AlarmControlPanelState.PENDING,
        ):
            delay = (
                self._arming_time
                if self._alarm_state == AlarmControlPanelState.ARMING
                else self._entry_delay
            )
            attrs["delay"] = delay
        if self._arm_request:
            attrs["arming_target"] = self._arm_request["target"].value
            attrs["arming_origin"] = self._arm_request["origin"]
            attrs["arming_blocking_sensors"] = list(self._arm_request["blocking_sensors"])
            attrs["arming_bypass_eligible_sensors"] = [
                sensor for sensor in self._arm_request["blocking_sensors"]
                if self._arm_request["wait_for_sensors"] and self._can_omit_blocker(sensor)
            ]
            attrs["arming_waiting_for_sensors"] = bool(self._arm_request["wait_for_sensors"])
            attrs["argus_arming_transition"] = (
                self._alarm_state == AlarmControlPanelState.ARMING
            )
            # Retained for the built-in HomeKit-specific target adapter.
            attrs["argus_homekit_transition"] = (
                self._alarm_state == AlarmControlPanelState.ARMING
            )

        # Spatial Model & Master Alarm Attributes
        from .core.spatial import Property, Building, Floor, Area, MasterAlarm
        st_val = self._alarm_state.value if hasattr(self._alarm_state, "value") else str(self._alarm_state)
        area_house = Area("area_house", "Main House", state=st_val)
        prop = Property("prop_home", self._name, buildings=[Building("bld_main", "Main Residence", floors=[Floor("floor_1", "Main Floor", areas=[area_house])])])
        master = MasterAlarm(prop)
        attrs["spatial_summary"] = master.get_summary()
        attrs["combined_state"] = master.get_combined_state()

        # Health Diagnostic Attributes
        from .core.health import evaluate_system_health
        sensors = self._all_sensors()
        health_entities = set(sensors)
        if self._siren_entity:
            health_entities.add(self._siren_entity)
        states_dict = {
            entity_id: {"state": state.state, "attributes": dict(state.attributes)}
            for entity_id in health_entities
            if (state := self.hass.states.get(entity_id)) is not None
        }
        health_rep = evaluate_system_health(states_dict, sensors, self._siren_entity, self._mqtt_enabled)
        attrs["health_readiness_score"] = health_rep.readiness_score
        attrs["health_status"] = health_rep.status
        return attrs

    # ── Sensor helpers ─────────────────────────────────────────────
    def _get_mode_val(self, mode_key, key, default):
        """Get value from UI mode config, fallback to self, then global default.

        FIX-2: reads __by_entity__ first (canonical path written by JS panel),
        then falls back to flat legacy modes[mode_key].
        Also casts numeric values safely so None never reaches comparisons.
        """
        modes = self._ui_config.get("modes", {})

        # Priority 1: per-entity config (canonical path)
        if mode_key:
            by_entity = modes.get("__by_entity__", {})
            per_entity_cfg = by_entity.get(self.entity_id, {}).get(mode_key, {})
            if key in per_entity_cfg:
                val = per_entity_cfg[key]
                if key in ("arming_time", "entry_delay") and val is not None:
                    try:
                        return int(val)
                    except (TypeError, ValueError):
                        pass
                return val

        # Priority 2: flat legacy config
        if mode_key and self.entity_id not in modes.get("__by_entity__", {}):
            flat_cfg = modes.get(mode_key, {})
            if key in flat_cfg:
                val = flat_cfg[key]
                if key in ("arming_time", "entry_delay") and val is not None:
                    try:
                        return int(val)
                    except (TypeError, ValueError):
                        pass
                return val

        # Priority 3: component-level defaults
        attr_map = {
            "arming_time": self._arming_time,
            "entry_delay": self._entry_delay,
            "mqtt_enabled": self._mqtt_enabled,
        }
        val = attr_map.get(key, default)
        if key in ("arming_time", "entry_delay") and val is not None:
            try:
                return int(val)
            except (TypeError, ValueError):
                pass
        return val if val is not None else default

    def _sensors_for_state(self, state: AlarmControlPanelState) -> list[str]:
        """Return active sensors for the given state, excluding bypassed ones.

        Priority:
          1. Per-entity config  → modes["__by_entity__"][entity_id][mode_key]
          2. Flat/legacy config → modes[mode_key]
          3. Static YAML config (fallback)
        """
        mode_key = state.value.replace("armed_", "")
        modes = self._ui_config.get("modes", {})
        by_entity = modes.get("__by_entity__", {})
        scoped = by_entity.get(self.entity_id)
        m_cfg = self._mode_config(mode_key)
        if isinstance(scoped, dict) or "sensors" in m_cfg:
            sensors = m_cfg.get("sensors") or []
        elif state == AlarmControlPanelState.ARMED_HOME:
            sensors = self._sensors_home or []
        elif state == AlarmControlPanelState.ARMED_NIGHT:
            sensors = self._sensors_night or []
        else:
            sensors = self._sensors_away or []

        import time as _time

        bypassed = set(m_cfg.get("bypassed_sensors") or m_cfg.get("bypassedSensors") or [])
        settings = m_cfg.get("sensor_settings") or {}
        now = _time.time()

        def is_bypassed(sensor_id: str) -> bool:
            sensor_settings = settings.get(sensor_id) or {}
            if sensor_id not in bypassed and not sensor_settings.get("bypassed"):
                return False
            until = sensor_settings.get("bypass_until")
            return now < float(until) if isinstance(until, (int, float)) and until > 0 else True

        return [sensor for sensor in dict.fromkeys(sensors) if not is_bypassed(sensor)]

    def _all_sensors(self) -> list[str]:
        """Return the union of all sensors across every mode config source."""
        s: set[str] = set()

        # 1 – static YAML config
        s.update(self._sensors_away     or [])
        s.update(self._sensors_home     or [])
        s.update(self._sensors_night    or [])

        modes = self._ui_config.get("modes", {})

        # 2 – flat / legacy mode configs  (modes["home"], modes["away"] …)
        for key, cfg in modes.items():
            if key == "__by_entity__":
                continue
            if isinstance(cfg, dict) and cfg.get("sensors"):
                s.update(cfg["sensors"])

        # 3 – per-entity configs  (modes["__by_entity__"][entity_id][mode_key])
        for _eid, entity_modes in modes.get("__by_entity__", {}).items():
            for _mode_key, cfg in entity_modes.items():
                if isinstance(cfg, dict) and cfg.get("sensors"):
                    s.update(cfg["sensors"])

        return list(s)

    def _mode_config(self, mode_key: str) -> dict:
        modes = self._ui_config.get("modes", {})
        scoped = modes.get("__by_entity__", {}).get(self.entity_id)
        if isinstance(scoped, dict):
            config = scoped.get(mode_key)
            return config if isinstance(config, dict) else {}
        config = modes.get(mode_key)
        return config if isinstance(config, dict) else {}

    def _open_blocking_sensors(self, target: AlarmControlPanelState) -> list[str]:
        return [
            sensor for sensor in self._sensors_for_state(target)
            if sensor not in self._cycle_bypassed and (
                (state := self.hass.states.get(sensor)) is None
                or state.state in _INTRUSION_ACTIVE_STATES
                or state.state in {"unknown", "unavailable", "offline"}
            )
        ]

    def _can_omit_blocker(self, entity_id: str) -> bool:
        state = self.hass.states.get(entity_id)
        registry_entry = er.async_get(self.hass).async_get(entity_id)
        original_class = registry_entry.original_device_class if registry_entry else None
        if original_class in {"smoke", "gas", "carbon_monoxide", "safety", "tamper", "heat"}:
            return False
        return not self._requires_immediate_trigger(entity_id) and (
            state is None or state.attributes.get("device_class") != "heat"
        ) and (
            state is None
            or state.state in {"unknown", "unavailable", "offline"}
            or state.attributes.get("device_class") in {"door", "window", "garage_door", "opening"}
        )

    async def async_set_cycle_bypass(self, entity_id: str, bypass: bool, generation: int | None = None) -> None:
        """Change protection for one sensor during the current cycle."""
        if generation is not None and generation != self._arm_generation:
            raise HomeAssistantError("El ciclo de armado cambió. Revisa el estado antes de continuar")
        request = self._arm_request
        if bypass:
            if (not request or not request["wait_for_sensors"]
                    or entity_id not in self._open_blocking_sensors(request["target"])):
                raise HomeAssistantError("El sensor no bloquea el armado en espera")
            if not self._can_omit_blocker(entity_id):
                raise HomeAssistantError("La política no permite omitir este sensor")
            self._cycle_bypassed.add(entity_id)
        else:
            if (self._alarm_state not in ARMED_STATES or entity_id not in self._cycle_bypassed
                    or entity_id not in self._sensors_for_state(self._alarm_state)):
                raise HomeAssistantError("El sensor no puede reincorporarse a este armado")
            state = self.hass.states.get(entity_id)
            if (state is None or state.state not in {"off", "closed", "locked", "clear", "idle"}
                    or any(state.attributes.get(key) is False for key in ("available", "online", "connected", "is_online"))):
                raise HomeAssistantError("El sensor debe estar disponible y en reposo")
            # Validate and commit in one event-loop turn. Ignore any queued
            # events that occurred while this sensor was still excluded.
            self._cycle_reincluded_at[entity_id] = dt_util.utcnow()
            self._cycle_bypassed.remove(entity_id)
        self.async_write_ha_state()
        if request:
            await self._async_recheck_arm_request()
        else:
            await self._async_persist_stable_state("sensor_reincluded")

    async def async_force_waiting_arm(self, generation: int | None = None) -> None:
        """Bypass only eligible blockers in the pending arm request."""
        request = self._arm_request
        if generation is not None and generation != self._arm_generation:
            raise HomeAssistantError("The pending arm request has changed")
        if not request or not request["wait_for_sensors"] or request.get("completing"):
            raise HomeAssistantError("No pending arm request")
        blockers = self._open_blocking_sensors(request["target"])
        if any(not self._can_omit_blocker(sensor) for sensor in blockers):
            raise HomeAssistantError("A protected sensor still blocks arming")
        self._cycle_bypassed.update(blockers)
        self.async_write_ha_state()
        await self._async_recheck_arm_request()
        await async_append_audit_log(
            self.hass, "forced_arm_bypass", "Authorized forced arm",
            severity="warning", metadata={"sensors": blockers}, entry_id=self._config_entry.entry_id,
        )

    def _open_sensor_policy(self, mode_key: str) -> str:
        config = self._mode_config(mode_key)
        if config.get("require_closed") or config.get("requireClosed"):
            return "block"
        policy = config.get("open_sensors_policy") or config.get("openSensorsPolicy")
        return policy if policy in {"allow", "pending", "block"} else "allow"

    # ── Lifecycle ──────────────────────────────────────────────────
    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        self._advance_output_revision()

        # Load dynamic mode configuration from storage
        self._ui_config = await async_load_ui_data(self.hass, self._config_entry.entry_id)

        runtime_state = await async_get_alarm_runtime_state(
            self.hass, self._config_entry.entry_id
        )
        restored_from_runtime = False
        runtime_value = runtime_state.get("state")
        panic = runtime_state.get("panic")
        self._manual_hold = runtime_value == "disarmed" and runtime_state.get("manual_hold") is True
        saved = runtime_state.get("arming")
        if runtime_value == "arming" and isinstance(saved, dict):
            try:
                target = AlarmControlPanelState(saved["target"])
                deadline = datetime.fromisoformat(saved["deadline"])
                remaining = max(0, (deadline - datetime.now(timezone.utc)).total_seconds())
            except (KeyError, ValueError, TypeError, OverflowError):
                _LOGGER.error("Invalid Argus arming checkpoint")
            else:
                if target in ARMED_STATES:
                    self._alarm_state = AlarmControlPanelState.ARMING
                    self._arming_target = target
                    self._arm_output_origin = "recovery"
                    self._arm_request = {
                        "generation": self._arm_generation, "target": target,
                        "origin": "recovery", "deadline": saved["deadline"],
                        "blocking_sensors": [], "recovered": True,
                        "wait_for_sensors": saved.get("wait_for_sensors", True),
                        "sensor_wait_started": saved.get("sensor_wait_started", False),
                        "delay_elapsed": not remaining,
                    }
                    self._cycle_bypassed.update(
                        sensor for sensor in self._sensors_for_state(target)
                        if sensor in (runtime_state.get("cycle_bypassed_sensors") or [])
                    )
                    self._arm_request["blocking_sensors"] = self._open_blocking_sensors(target)
                    restored_from_runtime = True
        if runtime_value:
            try:
                candidate = AlarmControlPanelState("armed_away" if runtime_value == "armed_vacation" else runtime_value)
                if candidate in (
                    AlarmControlPanelState.DISARMED,
                    AlarmControlPanelState.ARMED_HOME,
                    AlarmControlPanelState.ARMED_AWAY,
                    AlarmControlPanelState.ARMED_NIGHT,
                    AlarmControlPanelState.TRIGGERED,
                ):
                    self._alarm_state = candidate
                    restored_from_runtime = True
            except ValueError:
                pass

        # RestoreEntity is the compatibility fallback for installations made
        # before runtime persistence existed.
        last = await self.async_get_last_state()
        if last is not None and not restored_from_runtime:
            try:
                restored = AlarmControlPanelState("armed_away" if last.state == "armed_vacation" else last.state)
                if restored in (
                    AlarmControlPanelState.DISARMED,
                    AlarmControlPanelState.ARMED_HOME,
                    AlarmControlPanelState.ARMED_AWAY,
                    AlarmControlPanelState.ARMED_NIGHT,
                    AlarmControlPanelState.TRIGGERED,
                ):
                    self._alarm_state = restored
                    runtime_state = {
                        "state": restored.value,
                        "updated_at": last.last_updated.isoformat(),
                        "source": "restore_entity",
                        "cycle_bypassed_sensors": last.attributes.get("cycle_bypassed_sensors", []),
                    }
            except ValueError:
                self._alarm_state = AlarmControlPanelState.DISARMED

        if self._alarm_state == AlarmControlPanelState.TRIGGERED:
            mode = runtime_state.get("triggered_mode")
            self._triggered_mode = mode if mode in ("away", "home", "night") else None
        if isinstance(panic, dict) and panic.get("active") is True:
            self._panic_active = True
            outputs = panic.get("outputs")
            self._active_panic_outputs = tuple(x for x in outputs if isinstance(x, str)) if isinstance(outputs, list) else ()
        if self._alarm_state in ARMED_STATES:
            # Restore only omissions belonging to the recovered armed mode.
            saved_bypass = runtime_state.get("cycle_bypassed_sensors", [])
            if isinstance(saved_bypass, list):
                self._cycle_bypassed.update(
                    sensor for sensor in self._sensors_for_state(self._alarm_state)
                    if sensor in saved_bypass
                )

        if restored_from_runtime:
            await async_append_audit_log(
                self.hass, "state_restored",
                f"Estado local restaurado: {self._alarm_state.value}", user="Argus",
                entry_id=self._config_entry.entry_id,
            )

        await self._async_reconcile_state_schedule(runtime_state, recovering=True)
        request = self._arm_request
        if request and request.get("recovered"):
            seconds = (datetime.fromisoformat(request["deadline"]) - datetime.now(timezone.utc)).total_seconds()
            request["delay_elapsed"] = seconds <= 0
            if seconds > 0:
                self._arming_listener = async_call_later(
                    self.hass, seconds,
                    lambda now, generation=request["generation"]: self._async_finish_arming(now, generation),
                )
        if not runtime_value:
            await self._async_persist_stable_state("legacy_restore")

        # Subscribe to sensor state changes
        all_sensors = self._all_sensors()
        if all_sensors:
            self._unsub_sensors = async_track_state_change_event(
                self.hass, all_sensors, self._async_sensor_changed
            )

        from .push_actions import handle_notification_action

        async def on_notification_action(event):
            await handle_notification_action(self, event)

        self.async_on_remove(self.hass.bus.async_listen("mobile_app_notification_action", on_notification_action))

        # MQTT
        self._apply_mqtt_topics()
        if self._mqtt_enabled or any(self._get_mode_val(mode, "mqtt_enabled", False) for mode in ("home", "away", "night")):
            await self._async_setup_mqtt()

        # Re-subscribe sensors & reload config when panel saves changes
        self.async_on_remove(
            async_dispatcher_connect(
                self.hass, SIGNAL_CONFIG_UPDATED, self._async_reload_config
            )
        )

        self._output_recovery_enabled = True
        self._unsub_schedule = async_track_time_interval(
            self.hass, self._async_check_state_schedule, timedelta(seconds=30)
        )
        await self._async_reconcile_alarm_outputs(restore_effects=True)

    def _latest_scheduled_transition(self):
        """Return the most recent enabled local schedule occurrence."""
        schedule = self._ui_config.get("state_schedule", [])
        if not isinstance(schedule, list):
            return None
        now = dt_util.now()
        candidates = []
        valid_states = {
            "disarmed", "armed_home", "armed_away", "armed_night",
        }
        for item in schedule:
            if not isinstance(item, dict) or item.get("enabled", True) is False:
                continue
            state = item.get("state")
            time_value = str(item.get("time", ""))
            days = item.get("days", list(range(7)))
            if state not in valid_states or not isinstance(days, list):
                continue
            try:
                hour, minute = (int(part) for part in time_value.split(":", 1))
                if not (0 <= hour <= 23 and 0 <= minute <= 59):
                    continue
            except (TypeError, ValueError):
                continue
            for days_ago in range(8):
                date = (now - timedelta(days=days_ago)).date()
                if date.weekday() not in days:
                    continue
                occurrence = now.replace(
                    year=date.year, month=date.month, day=date.day,
                    hour=hour, minute=minute, second=0, microsecond=0,
                )
                if occurrence <= now:
                    candidates.append((occurrence, state, item.get("id", "schedule")))
                    break
        return max(candidates, key=lambda value: value[0]) if candidates else None

    async def _async_reconcile_state_schedule(self, runtime_state: dict, *, recovering=False) -> None:
        """Apply only a schedule transition newer than the committed state."""
        if self._alarm_state == AlarmControlPanelState.TRIGGERED or getattr(self, "_panic_active", False):
            return

        latest = self._latest_scheduled_transition()
        if not latest:
            return
        occurrence, state_value, schedule_id = latest

        updated_at = runtime_state.get("updated_at")
        if updated_at:
            try:
                committed = datetime.fromisoformat(str(updated_at).replace("Z", "+00:00"))
                if committed.tzinfo is None:
                    committed = committed.replace(tzinfo=timezone.utc)
                if occurrence.astimezone(timezone.utc) <= committed.astimezone(timezone.utc):
                    return
            except (TypeError, ValueError):
                pass
        try:
            scheduled_state = AlarmControlPanelState(state_value)
        except ValueError:
            return

        # A schedule may cancel a pending arm before the alarm has triggered.
        if self._alarm_state in (
            AlarmControlPanelState.PENDING,
            AlarmControlPanelState.ARMING,
        ):
            if scheduled_state != AlarmControlPanelState.DISARMED:
                return

        scheduled_value = getattr(scheduled_state, "value", scheduled_state)
        is_scheduled_arm = scheduled_value in {
            "armed_home", "armed_away", "armed_night"
        }
        if is_scheduled_arm and getattr(self, "_manual_hold", False):
            return
        if self._alarm_state != scheduled_state and is_scheduled_arm:
            # Schedules must take the same pending/bypass-aware path as every
            # other arm request; never write an armed state directly.
            await self._async_arm(scheduled_state, origin="schedule_recovery" if recovering else "schedule")
        elif self._alarm_state != scheduled_state:
            outputs = self._get_siren_entities()
            self._cancel_timers()
            self._alarm_state = scheduled_state
            if scheduled_state == AlarmControlPanelState.DISARMED:
                await self._async_siren(False, outputs)
                persistent_notification.async_dismiss(self.hass, "argus_triggered")
                self._triggered_by = None
                self._triggered_mode = None
                self._cycle_bypassed.clear()
                getattr(self, "_cycle_reincluded_at", {}).clear()
            self._advance_output_revision()
            self.async_write_ha_state()
            await self._async_mqtt_publish()
        await self._async_persist_stable_state("schedule_recovery")
        await async_append_audit_log(
            self.hass, "schedule_reconciled",
            f"Horario {schedule_id}: {state_value}", user="Argus",
            entry_id=self._config_entry.entry_id,
        )

    @callback
    def _async_check_state_schedule(self, _now=None) -> None:
        """Keep local schedules working even when internet/cloud services fail."""
        async def _check():
            await self._async_reconcile_alarm_outputs()
            runtime = await async_get_alarm_runtime_state(
                self.hass, self._config_entry.entry_id
            )
            await self._async_reconcile_state_schedule(runtime)
        self.hass.async_create_task(_check())

    async def _async_reload_config(self, changed_entry_id: str | None = None) -> None:
        """Reload UI config, re-subscribe sensors, and update MQTT subscriptions after panel saves configuration."""
        # A mode save in one Argus instance must never cancel an arming
        # request in another instance.  Older dispatcher sends did not carry
        # an entry id, so preserve that behaviour for compatibility.
        if changed_entry_id and changed_entry_id != self._config_entry.entry_id:
            return
        self._ui_config = await async_load_ui_data(self.hass, self._config_entry.entry_id)
        if self._arm_request:
            await self._async_recheck_arm_request()
        # Re-subscribe sensors (picks up newly added/removed sensors from UI)
        if self._unsub_sensors:
            self._unsub_sensors()
            self._unsub_sensors = None
        all_sensors = self._all_sensors()
        if all_sensors:
            self._unsub_sensors = async_track_state_change_event(
                self.hass, all_sensors, self._async_sensor_changed
            )

        self._apply_mqtt_topics()
        # Update MQTT status dynamically on config reload
        global_mqtt = self._get_mode_val(None, "mqtt_enabled", self._mqtt_enabled)
        any_mode_mqtt = any(self._get_mode_val(m, "mqtt_enabled", False) for m in ["home", "away", "night"])
        should_mqtt = global_mqtt or any_mode_mqtt

        if should_mqtt:
            await self._async_setup_mqtt()
            await self._async_mqtt_publish()
        elif self._mqtt_unsub:
            try:
                self._mqtt_unsub()
            except Exception:  # noqa: BLE001
                pass
            self._mqtt_unsub = None
            _LOGGER.info("Argus: MQTT unsubscribed due to configuration reload")

        _LOGGER.info(
            "Argus: Config reloaded — monitoreando %d sensores: %s",
            len(all_sensors), all_sensors
        )

    async def _evaluate_automations(self, event_type: str, **kwargs) -> None:
        """Execute only validated, local automation actions."""
        rules = self._ui_config.get("automations", [])
        if not isinstance(rules, list):
            return
        sensor_id = str(kwargs.get("sensor", ""))
        sensor = self.hass.states.get(sensor_id) if sensor_id else None
        sensor_name = str(sensor.attributes.get("friendly_name", sensor_id) if sensor else sensor_id or "sensor")
        allowed_domains = {"cover", "fan", "input_boolean", "light", "lock", "siren", "switch"}
        allowed_services = {"cover": {"open_cover", "close_cover", "stop_cover"}, "lock": {"lock", "unlock"}}

        def replace_tokens(value):
            if isinstance(value, str):
                return (value.replace("{{sensor}}", sensor_name).replace("{{ sensor }}", sensor_name)
                        .replace("{sensor}", sensor_name).replace("{{entity_id}}", sensor_id)
                        .replace("{{ entity_id }}", sensor_id))
            if isinstance(value, dict):
                return {key: replace_tokens(item) for key, item in value.items()}
            if isinstance(value, list):
                return [replace_tokens(item) for item in value]
            return value

        for rule in rules:
            if not isinstance(rule, dict) or rule.get("event") != event_type:
                continue
            condition = rule.get("condition") or {}
            if not isinstance(condition, dict):
                continue
            if condition.get("type") == "mode" and self._alarm_state.value.replace("armed_", "") != condition.get("value"):
                continue
            if condition.get("type") == "entity_id" and sensor_id != condition.get("value"):
                continue
            actions = rule.get("actions", [])
            if not isinstance(actions, list):
                continue
            for raw_action in actions:
                if not isinstance(raw_action, dict):
                    continue
                action = replace_tokens(copy.deepcopy(raw_action))
                action_type = str(action.get("type", ""))
                try:
                    if action_type in {"turn_on", "turn_off"}:
                        entities = action.get("entities", [])
                        if not isinstance(entities, list):
                            continue
                        for entity_id in entities:
                            domain, separator, _ = str(entity_id).partition(".")
                            if separator and domain in allowed_domains:
                                await self.hass.services.async_call(domain, action_type, {"entity_id": str(entity_id)}, blocking=False)
                    elif action_type == "notify":
                        target = str(action.get("target", ""))
                        if not target.startswith("notify.") or target.count(".") != 1:
                            continue
                        await self.hass.services.async_call("notify", target.split(".", 1)[1], {"title": str(action.get("title", "Argus"))[:128], "message": str(action.get("message", ""))[:2000]}, blocking=False)
                    elif action_type == "service":
                        domain, separator, service = str(action.get("service", "")).partition(".")
                        data = action.get("data", {})
                        if not separator or service not in allowed_services.get(domain, set()) or not isinstance(data, dict):
                            continue
                        await self.hass.services.async_call(domain, service, copy.deepcopy(data), blocking=False)
                    elif action_type == "trigger_alarm":
                        if event_type == "triggered" or self._alarm_state not in ARMED_STATES:
                            continue
                        self._triggered_by = f"Rule: {str(rule.get('name') or 'Local rule')}" + (f" (Sensor: {sensor_id})" if sensor_id else "")
                        await self._async_trigger()
                    else:
                        continue
                    await async_append_audit_log(self.hass, "automation_executed", f"{event_type}: {action_type}", user="Argus", metadata={"sensor_entity_id": sensor_id}, entry_id=self._config_entry.entry_id)
                except Exception:  # noqa: BLE001
                    _LOGGER.exception("Argus local automation failed")


    async def async_will_remove_from_hass(self) -> None:
        self._output_recovery_enabled = False
        async with self._siren_lock:
            flash_tasks = getattr(self, "_argus_flash_tasks", {})
            stopping = tuple(flash_tasks.values())
            flash_tasks.clear()
            for task in stopping:
                task.cancel()
            if stopping:
                await asyncio.gather(*stopping, return_exceptions=True)
        if self._unsub_sensors:
            self._unsub_sensors()
        if self._mqtt_unsub:
            self._mqtt_unsub()
        if self._unsub_schedule:
            self._unsub_schedule()
        self.hass.data.get(DOMAIN, {}).get(DATA_PANELS, {}).pop(
            self._config_entry.entry_id, None
        )
        self._cancel_timers()

    def _cancel_timers(self):
        self._arm_generation += 1
        for attr in (
            "_arming_listener", "_entry_listener", "_trigger_listener",
            "_confirmation_listener",
        ):
            lst = getattr(self, attr)
            if lst:
                lst()
                setattr(self, attr, None)
        self._arming_target = None
        self._arm_request = None
        self._confirmation_events.clear()
        self._zone_pending_sensor = None
        self._zone_pending_condition = None
        self._zone_pending_previous_state = None

    async def _async_cancel_arming_request(self, reason: str, *, disarm: bool = False) -> None:
        had_request = self._arm_request is not None
        if not had_request and self._alarm_state != AlarmControlPanelState.ARMING:
            return
        self._cancel_timers()
        self._advance_output_revision()
        self._cycle_bypassed.clear()
        getattr(self, "_cycle_reincluded_at", {}).clear()
        if disarm and (had_request or self._alarm_state == AlarmControlPanelState.ARMING):
            self._alarm_state = AlarmControlPanelState.DISARMED
            self.async_write_ha_state()
            await self._async_persist_stable_state(reason)
            await self._async_mqtt_publish()
        await async_append_audit_log(self.hass, "arming_cancelled", f"Armado cancelado: {reason}", user="Argus", metadata={"reason": reason}, entry_id=self._config_entry.entry_id)

    async def _async_persist_stable_state(self, source: str) -> None:
        """Store an absolute UTC deadline so downtime counts toward exit delay."""
        request = getattr(self, "_arm_request", None)
        arming = None
        if request and self._alarm_state == AlarmControlPanelState.ARMING:
            arming = {
                "target": request["target"].value,
                "deadline": request.get("deadline") or datetime.now(timezone.utc).isoformat(),
                "wait_for_sensors": request["wait_for_sensors"],
                "sensor_wait_started": request.get("sensor_wait_started", False),
            }
        if source in {"disarm", "cancelled_from_off"}:
            self._manual_hold = True
        elif arming or self._alarm_state in ARMED_STATES:
            self._manual_hold = False
        await async_save_alarm_runtime_state(
            self.hass, self._config_entry.entry_id, self._alarm_state.value,
            triggered_mode=getattr(self, "_triggered_mode", None),
            source=source, arming=arming, manual_hold=getattr(self, "_manual_hold", False),
            cycle_bypassed_sensors=sorted(self._cycle_bypassed),
        )

    def _requires_immediate_trigger(self, entity_id: str) -> bool:
        """Critical life-safety devices always bypass intelligent confirmation."""
        state = self.hass.states.get(entity_id)
        device_class = str(state.attributes.get("device_class", "")).lower() if state else ""
        return device_class in {"smoke", "gas", "carbon_monoxide", "safety", "tamper"}

    def _request_intelligent_confirmation(self, entity_id: str) -> bool:
        """Collect corroborating intrusion signals without weakening life safety."""
        import time as _time

        policy = self._ui_config.get("intelligent_confirmation", {})
        if not policy.get("enabled") or self._requires_immediate_trigger(entity_id):
            return False
        try:
            window = max(3, min(120, int(policy.get("window_seconds", 15))))
            required = max(2, min(5, int(policy.get("required_signals", 2))))
        except (TypeError, ValueError):
            return False

        now = _time.monotonic()
        self._confirmation_events = {
            sensor: seen for sensor, seen in self._confirmation_events.items()
            if now - seen <= window
        }
        self._confirmation_events[entity_id] = now
        if len(self._confirmation_events) >= required:
            if self._confirmation_listener:
                self._confirmation_listener()
                self._confirmation_listener = None
            return False

        self.hass.async_create_task(async_append_audit_log(
            self.hass, "confirmation_pending",
            f"Esperando confirmación: {entity_id} ({len(self._confirmation_events)}/{required})",
            user="Argus",
            entry_id=self._config_entry.entry_id,
        ))
        if self._confirmation_listener:
            self._confirmation_listener()
        self._confirmation_listener = async_call_later(
            self.hass, window, self._async_finish_confirmation
        )
        return True

    @callback
    def _async_finish_confirmation(self, _now) -> None:
        """Close an unconfirmed incident; no stale event can trigger later."""
        self._confirmation_listener = None
        self._confirmation_events.clear()
        if self._alarm_state in ARMED_STATES:
            self._triggered_by = None

    # ── Sensor monitoring ───────────────────────────────────────────
    def _async_zone_sensor_trigger(self, entity_id: str, mode_key: str) -> None:
        """Latch a configured zone event using the sensor's own delay."""
        mode_config = self._mode_config(mode_key)
        settings = mode_config.get("sensor_settings", {})
        setting = settings.get(entity_id, {}) if isinstance(settings, dict) else {}
        try:
            delay = max(0, int(setting.get("delay", 0)))
        except (TypeError, ValueError):
            delay = 0
        self._triggered_by = entity_id
        self._triggered_mode = mode_key
        self._zone_disarmed_trigger = self._alarm_state == AlarmControlPanelState.DISARMED
        if delay:
            self._zone_pending_sensor = entity_id
            self._zone_pending_condition = str(setting.get("condition", "open"))
            self._zone_pending_previous_state = self._alarm_state
            self._alarm_state = AlarmControlPanelState.PENDING
            self.async_write_ha_state()
            if self._entry_listener:
                self._entry_listener()
            self._entry_listener = async_call_later(self.hass, delay, self._async_trigger_now)
        elif not self._request_intelligent_confirmation(entity_id):
            self.hass.async_create_task(self._async_trigger())

    @callback
    def _async_sensor_changed(self, event):
        """React when a monitored sensor changes state."""
        new_state = event.data.get("new_state")
        entity_id = event.data.get("entity_id")

        old_state = event.data.get("old_state")
        if entity_id and getattr(old_state, "state", None) != getattr(new_state, "state", None):
            from .zones import zone_event_payloads
            for payload in zone_event_payloads(self._ui_config.get("zones", []), entity_id, self.hass.states):
                self.hass.bus.async_fire("argus_zone_changed", {
                    **payload, "alarm_entity_id": self.entity_id,
                    "entry_id": self._config_entry.entry_id,
                })

        if entity_id and self._arm_request:
            self.hass.async_create_task(self._async_recheck_arm_request())

        if new_state is None or entity_id in self._cycle_bypassed:
            return
        gate = getattr(self, "_argus_recovery_gate", None)
        if (
            gate is not None
            and not self._requires_immediate_trigger(entity_id)
            and not gate.allow(entity_id, new_state.state, new_state.state in _INTRUSION_ACTIVE_STATES)
        ):
            return
        reincluded_at = getattr(self, "_cycle_reincluded_at", {}).get(entity_id)
        if reincluded_at and event.time_fired <= reincluded_at:
            return
        if new_state.state not in _INTRUSION_ACTIVE_STATES:
            old_state = event.data.get("old_state")
            if (self._zone_pending_sensor == entity_id
                    and self._zone_pending_condition == "open"
                    and self._entry_listener):
                # An "espera de abierto" is a hold-to-trigger condition. If
                # the contact closes before the timer expires, cancel only
                # this pending zone event; a latched alarm is never silenced.
                self._entry_listener()
                self._entry_listener = None
                self._zone_pending_sensor = None
                self._zone_pending_condition = None
                self._triggered_by = None
                self._triggered_mode = None
                self._zone_disarmed_trigger = False
                if self._alarm_state == AlarmControlPanelState.PENDING:
                    self._alarm_state = self._zone_pending_previous_state or AlarmControlPanelState.DISARMED
                    self._zone_pending_previous_state = None
                    self.async_write_ha_state()
                return
            if old_state and (self._alarm_state in ARMED_STATES or self._alarm_state == AlarmControlPanelState.DISARMED):
                mode_key = "disarmed" if self._alarm_state == AlarmControlPanelState.DISARMED else self._alarm_state.value.replace("armed_", "")
                mode_config = self._mode_config(mode_key)
                settings = mode_config.get("sensor_settings", {})
                setting = settings.get(entity_id, {}) if isinstance(settings, dict) else {}
                if (entity_id in self._sensors_for_state(self._alarm_state)
                        and setting.get("condition") == "close"):
                    from .zones import condition_matches
                    if condition_matches("close", old_state.state, new_state.state,
                                         new_state.attributes.get("device_class")):
                        self._async_zone_sensor_trigger(entity_id, mode_key)
            return

        # Fire "sensor_opened" automations globally (before filtering by alarm state)
        self.hass.create_task(self._evaluate_automations("sensor_opened", sensor=entity_id))
        try:
            asyncio.get_running_loop()
        except RuntimeError:
            self.hass.add_job(self.hass.bus.async_fire, "argus_sensor_opened", {

            "entity_id": entity_id, "state": new_state.state, "alarm_entity_id": self.entity_id, "entry_id": self._config_entry.entry_id
        })
        else:
            self.hass.bus.async_fire("argus_sensor_opened", {
                "entity_id": entity_id, "state": new_state.state, "alarm_entity_id": self.entity_id, "entry_id": self._config_entry.entry_id
            })

        # Process incident correlation
        from .core.incidents import IncidentEvent
        dev_cls = str(new_state.attributes.get("device_class", "")) if new_state else ""
        inc_event = IncidentEvent(sensor_id=entity_id, area_id="main_house", state_value=new_state.state, device_class=dev_cls)
        self._incident_engine.process_sensor_event(inc_event, mode=str(self._alarm_state))

        if self._alarm_state == AlarmControlPanelState.DISARMED:
            mode_config = self._mode_config("disarmed")
            if entity_id not in mode_config.get("sensors", []):
                return
            settings = mode_config.get("sensor_settings", {})
            setting = settings.get(entity_id, {}) if isinstance(settings, dict) else {}
            condition = setting.get("condition", "open")
            if condition == "close":
                return
            if condition in {"motion", "detected"}:
                from .zones import condition_matches
                if not condition_matches(condition,
                                         event.data.get("old_state").state if event.data.get("old_state") else None,
                                         new_state.state,
                                         new_state.attributes.get("device_class")):
                    return
            self._async_zone_sensor_trigger(entity_id, "disarmed")
            return
        if self._alarm_state not in ARMED_STATES:
            return

        active = self._sensors_for_state(self._alarm_state)
        if entity_id not in active:
            return

        mode_cfg = self._mode_config(self._alarm_state.value.replace("armed_", ""))
        sensor_settings = mode_cfg.get("sensor_settings", {})
        sensor_setting = sensor_settings.get(entity_id, {}) if isinstance(sensor_settings, dict) else {}
        if sensor_setting.get("condition") == "close":
            return
        if sensor_setting.get("condition") in {"motion", "detected"}:
            from .zones import condition_matches
            if not condition_matches(sensor_setting["condition"],
                                     event.data.get("old_state").state if event.data.get("old_state") else None,
                                     new_state.state,
                                     new_state.attributes.get("device_class")):
                return

        if mode_cfg.get("sensor_groups"):
            from .sensor_state_runtime import sensor_group_ready

            if old_state and old_state.state in _INTRUSION_ACTIVE_STATES:
                return
            if not sensor_group_ready(self, entity_id):
                return

        _LOGGER.warning("Argus: Sensor %s tripped while %s", entity_id, self._alarm_state)
        self._triggered_by = entity_id
        # Guardar el modo activo antes del disparo para que _get_siren_entities
        # pueda resolver las sirenas correctas cuando el estado sea TRIGGERED
        self._triggered_mode = self._alarm_state.value.replace("armed_", "")

        mode_key = self._alarm_state.value.replace("armed_", "")
        mode_cfg = self._mode_config(mode_key)

        # Per-mode entry list or global entry list
        entry_list = mode_cfg.get("entry_sensors")
        if not isinstance(entry_list, list):
            entry_list = self._entry_sensors
        if not isinstance(entry_list, list):
            entry_list = []

        # Per-sensor delay configuration or global entry delay
        custom_delay = sensor_setting.get("delay")
        is_instant = sensor_setting.get("type") == "instant" or custom_delay == 0

        _raw_delay = mode_cfg.get("entry_delay", self._entry_delay)
        try:
            entry_delay = int(_raw_delay) if _raw_delay is not None else 0
        except (TypeError, ValueError):
            entry_delay = 0

        if custom_delay is not None:
            try:
                entry_delay = max(0, int(custom_delay))
            except (TypeError, ValueError):
                pass

        if is_instant:
            entry_delay = 0

        is_delayed = (entity_id in entry_list or custom_delay is not None) and not is_instant

        if is_delayed and entry_delay > 0:
            # Entry delay → PENDING
            self._alarm_state = AlarmControlPanelState.PENDING
            self.async_write_ha_state()
            if self._entry_listener:
                self._entry_listener()
            self._entry_listener = async_call_later(
                self.hass, entry_delay, self._async_trigger_now
            )
        elif self._request_intelligent_confirmation(entity_id):
            return
        else:
            self.hass.async_create_task(self._async_trigger())

    @callback
    def _async_trigger_now(self, _now):
        """Entry delay expired — trigger immediately."""
        self._zone_pending_sensor = None
        self._zone_pending_condition = None
        self._zone_pending_previous_state = None
        if self._alarm_state == AlarmControlPanelState.PENDING:
            self.hass.async_create_task(self._async_trigger())

    async def _async_trigger(self):
        """Activate the alarm."""
        if self._alarm_state == AlarmControlPanelState.ARMING and self._arm_request:
            await self._async_cancel_arming_request("triggered", disarm=True)
        if self._alarm_state not in ARMED_STATES and self._alarm_state != AlarmControlPanelState.PENDING and not self._zone_disarmed_trigger:
            return

        self._cancel_timers()
        
        # v0.9.33 Fix #1: si la alarma se dispara sin pasar por un sensor normal (ej. botón SOS manual),
        # _triggered_mode sería None y las sirenas nunca sonarían. Asignar un fallback si falta.
        if not self._triggered_mode and self._alarm_state in ARMED_STATES:
            self._triggered_mode = self._alarm_state.value.replace("armed_", "")
        elif not self._triggered_mode:
            self._triggered_mode = "away" # Fallback universal para pánico/SOS
            
        revision = self._advance_output_revision()
        self._alarm_state = AlarmControlPanelState.TRIGGERED
        self._zone_disarmed_trigger = False
        self.async_write_ha_state()
        _LOGGER.warning("Argus: ALARM TRIGGERED by %s", self._triggered_by)

        await asyncio.gather(self._async_siren(True), self._async_persist_trigger())
        if self._alarm_state != AlarmControlPanelState.TRIGGERED or revision != self._output_revision:
            return
        self.hass.async_create_task(self._evaluate_automations("triggered", sensor=self._triggered_by))

        persistent_notification.async_create(
            self.hass,
            f"⚠️ Sensor: **{self._triggered_by or 'desconocido'}**\n\nModo activo: `{self._alarm_state.value}`",
            title="🚨 ARGUS — ALARMA DISPARADA",
            notification_id="argus_triggered",
        )
        sensor_name = "desconocido"
        if self._triggered_by:
            state_obj = self.hass.states.get(self._triggered_by)
            if state_obj:
                sensor_name = state_obj.attributes.get("friendly_name", self._triggered_by)
            else:
                sensor_name = self._triggered_by

        from .push_actions import notification_actions

        await self._async_notify_configured(
            "🚨 ARGUS — ALARMA DISPARADA",
            f"Sensor: {sensor_name}\nModo activo: {self._triggered_mode or 'desconocido'}",
            {"priority": "high", "ttl": 0, **notification_actions(self, "ARGUS_DISARM")},
        )

        mode_label = self._alarm_state.value.replace("armed_", "").capitalize()
        # If triggered by a rule, mention it
        trigger_detail = f"Sensor: {sensor_name} (Modo: {mode_label})"
        if "Regla" in str(self._triggered_by):
            trigger_detail = f"Disparado por {self._triggered_by} ({mode_label})"

        self.hass.async_create_task(self._async_finish_trigger(trigger_detail))

        # Intrusion and SOS remain latched until an explicit stop/disarm.
        # Neither sensor closure nor trigger_time may silently end an incident.

    async def _async_persist_trigger(self) -> None:
        try:
            await self._async_persist_stable_state("trigger")
        except Exception:  # noqa: BLE001
            _LOGGER.exception("Argus: failed to persist triggered state")

    async def _async_finish_trigger(self, trigger_detail: str) -> None:
        """Synchronize and audit a latched alarm after publishing TRIGGERED."""
        try:
            await self._async_sync_panels(AlarmControlPanelState.TRIGGERED)
        except Exception:  # noqa: BLE001
            _LOGGER.exception("Argus: failed to dispatch triggered state to linked panels")
        try:
            await async_append_audit_log(
                self.hass, "triggered", trigger_detail, user="Argus",
                entry_id=self._config_entry.entry_id,
            )
        except Exception:  # noqa: BLE001
            _LOGGER.exception("Argus: failed to record triggered event")

    async def _async_sync_external_panels(self, action: str) -> None:
        """Trigger or disarm linked external alarm panels (like camera sirens)."""
        linked_panels = self._config_entry.options.get(CONF_LINKED_ALARM_PANELS, [])
        if not linked_panels:
            return
            
        service = "alarm_trigger" if action == "trigger" else "alarm_disarm"
        for panel in linked_panels:
            try:
                # Do not trigger ourselves to prevent loops
                if panel != self.entity_id:
                    await self.hass.services.async_call(
                        "alarm_control_panel",
                        service,
                        {"entity_id": panel},
                        blocking=False,
                    )
            except Exception as e:
                _LOGGER.warning("Argus: Failed to %s external panel %s: %s", service, panel, e)

    @callback
    def _async_reset_triggered(self, _now):
        """Auto-disarm after trigger_time expires."""
        # FIX v0.9.31: apagar sirenas primero, LUEGO limpiar estado
        async def _do_reset():
            if self._alarm_state != AlarmControlPanelState.TRIGGERED:
                return
            outputs = self._get_siren_entities()
            self._alarm_state = AlarmControlPanelState.DISARMED
            await self._async_siren(False, outputs)
            self._triggered_mode = None
            self._triggered_by = None
            self.async_write_ha_state()
            await self._async_mqtt_publish()
            await self._async_persist_stable_state("trigger_timeout")
        self.hass.async_create_task(_do_reset())

    # ── Siren ───────────────────────────────────────────────────────
    def _get_siren_entities(self) -> list[str]:
        """Return list of siren entities from UI config or fallback to single entity.

        FIX (v0.9.30 Bug crítico): TRIGGERED y PENDING no están en ARMED_STATES,
        por lo que antes la sirena NUNCA se activaba al dispararse la alarma.
        Ahora resuelve el mode_key así:
          - ARMED_*   → del estado actual
          - TRIGGERED / PENDING → de _triggered_mode (guardado al momento del disparo)
          - Cualquier otro → sin modo, solo fallback global
        """
        modes = self._ui_config.get("modes", {})

        # Resolver mode_key según estado actual
        if self._alarm_state in ARMED_STATES:
            mode_key = self._alarm_state.value.replace("armed_", "")
        elif self._alarm_state in (
            AlarmControlPanelState.TRIGGERED,
            AlarmControlPanelState.PENDING,
        ):
            # Usar el modo que estaba activo antes del disparo
            mode_key = self._triggered_mode
        else:
            mode_key = None

        if mode_key:
            # Priority 1: per-entity config (canonical path written by JS panel)
            by_entity = modes.get("__by_entity__", {})
            pe_sirens = (
                by_entity.get(self.entity_id, {})
                .get(mode_key, {})
                .get("sirens", [])
            )
            if pe_sirens:
                return [entity for entity in pe_sirens if not entity.startswith("alarm_control_panel.")]

            # Priority 2: flat legacy config for the ACTIVE mode only
            flat_sirens = modes.get(mode_key, {}).get("sirens", [])
            if flat_sirens:
                return [entity for entity in flat_sirens if not entity.startswith("alarm_control_panel.")]

        # Priority 3: single siren from initial YAML config (global fallback)
        if self._siren_entity:
            return [self._siren_entity]
        return []

    def _required_alarm_outputs(self) -> tuple[str, ...]:
        outputs = list(self._active_panic_outputs) if self._panic_active else []
        if self._alarm_state == AlarmControlPanelState.TRIGGERED:
            outputs.extend(self._get_siren_entities())
        return tuple(dict.fromkeys(outputs))

    async def _async_reconcile_alarm_outputs(self, *, restore_effects=False) -> None:
        """Retry available outputs that still belong to a latched incident."""
        if not self._output_recovery_enabled or not (
            self._panic_active or self._alarm_state == AlarmControlPanelState.TRIGGERED
        ):
            return
        async with self._siren_lock:
            if not self._output_recovery_enabled:
                return
            flash_tasks = getattr(self, "_argus_flash_tasks", {})
            retry = []
            for entity_id in self._required_alarm_outputs():
                flash_task = flash_tasks.get(entity_id)
                if flash_task and not flash_task.done():
                    continue
                state = self.hass.states.get(entity_id)
                if state and (state.state == STATE_OFF or (
                    restore_effects and entity_id.startswith("light.") and state.state == STATE_ON
                ) or (
                    entity_id.startswith("alarm_control_panel.")
                    and state.state in ARMED_STATES | {AlarmControlPanelState.DISARMED}
                )):
                    retry.append(entity_id)
            if retry:
                await self._async_dispatch_sirens(True, retry)

    async def _async_siren(self, activate: bool, outputs=None):
        """Activate or deactivate all configured siren entities.

        FIX (v0.9.30): usa homeassistant.turn_on/turn_off como servicio universal
        para cubrir plugs Tuya, Wi-Fi y cualquier entidad que no responda
        a su dominio nativo. Orden de intento:
          1. Dominio nativo (light con brightness, siren/switch/fan/input_boolean)
          2. Si falla → homeassistant.turn_on / homeassistant.turn_off (universal)
        """
        async with self._siren_lock:
            sirens = self._get_siren_entities() if outputs is None else outputs
            if not activate:
                if self._alarm_state == AlarmControlPanelState.DISARMED:
                    sirens = list(dict.fromkeys([*sirens, *getattr(self, "_argus_light_restore", {}),
                                                 *getattr(self, "_argus_flash_tasks", {})]))
                required = set(self._required_alarm_outputs())
                sirens = [entity for entity in sirens if entity not in required]
            await self._async_dispatch_sirens(activate, sirens)

    async def _async_dispatch_sirens(self, activate, sirens):
        if not sirens:
            _LOGGER.warning("Argus: _async_siren(%s) — sin sirenas configuradas (estado=%s, modo=%s)",
                            activate, self._alarm_state, self._triggered_mode)
            return
        service = "turn_on" if activate else "turn_off"
        for entity_id in sirens:
            domain = entity_id.split(".")[0]
            _LOGGER.info("Argus: siren %s → %s (domain=%s)", entity_id, service, domain)
            try:
                if domain == "light":
                    svc_data = {"entity_id": entity_id}
                    if activate:
                        svc_data["brightness_pct"] = 100
                        mode_cfg = self._mode_config(self._triggered_mode) if self._triggered_mode else {}
                        settings = (mode_cfg.get("light_siren_settings") or {}).get(entity_id, {})
                        # Legacy global colour is retained as a safe fallback.
                        legacy_color = mode_cfg.get("light_color")
                        state_obj = self.hass.states.get(entity_id)
                        attrs = state_obj.attributes if state_obj else {}
                        supported = set(attrs.get("supported_color_modes") or [])
                        rgb = settings.get("rgb_color")
                        hs = settings.get("hs_color")
                        if rgb and (supported.intersection({"hs", "xy", "rgb", "rgbw", "rgbww"}) or not supported or "rgb" in supported):
                            svc_data["rgb_color"] = rgb
                        elif hs and ("hs" in supported or not supported):
                            svc_data["hs_color"] = hs
                        elif legacy_color:
                            svc_data["color_name"] = legacy_color
                        if not rgb and settings.get("gentle_flash"):
                            effects = list(attrs.get("effect_list") or [])
                            effect = next((item for item in effects if str(item).lower() in {"flash", "slow flash", "slow_flash", "blink"}), None)
                            if effect:
                                svc_data["effect"] = effect
                    await self.hass.services.async_call(
                        "light",
                        "turn_on" if activate else "turn_off",
                        svc_data,
                        blocking=False,
                    )
                else:
                    # Intento 1: dominio nativo (switch, siren, fan, input_boolean…)
                    await self.hass.services.async_call(
                        domain, service, {"entity_id": entity_id}, blocking=False
                    )
            except Exception as e:  # noqa: BLE001
                # Intento 2: servicio universal homeassistant (cubre Tuya/Wi-Fi)
                _LOGGER.warning(
                    "Argus: native call failed for %s (%s), retrying via homeassistant.%s — %s",
                    entity_id, domain, service, e
                )
                try:
                    await self.hass.services.async_call(
                        "homeassistant", service, {"entity_id": entity_id}, blocking=False
                    )
                except Exception as e2:  # noqa: BLE001
                    _LOGGER.error("Argus: siren control failed for %s: %s", entity_id, e2)

    # ── MQTT ────────────────────────────────────────────────────────
    def _apply_mqtt_topics(self) -> None:
        entry_config = {**self._config_entry.data, **self._config_entry.options}
        self._mqtt_enabled = entry_config.get(CONF_MQTT_ENABLED, False)
        self._mqtt_topic_state = entry_config.get(CONF_MQTT_TOPIC_STATE, "argus/alarm/state")
        self._mqtt_topic_command = entry_config.get(CONF_MQTT_TOPIC_COMMAND, "argus/alarm/set")
        config = self._ui_config.get("mqtt")
        if not isinstance(config, dict) or not config:
            return
        state_topic = config.get("state_topic")
        command_topic = config.get("command_topic")
        if (
            isinstance(state_topic, str) and isinstance(command_topic, str)
            and state_topic and command_topic and state_topic != command_topic
            and not any(character in state_topic + command_topic for character in "+#\x00")
        ):
            self._mqtt_enabled = config.get("enabled") is True
            self._mqtt_topic_state = state_topic
            self._mqtt_topic_command = command_topic

    async def _async_setup_mqtt(self):
        """Subscribe to MQTT command topic."""
        if "mqtt" not in self.hass.config.components:
            _LOGGER.error("Argus: MQTT integration is not configured in Home Assistant. Please set up the MQTT integration first.")
            return

        if self._mqtt_unsub:
            try:
                self._mqtt_unsub()
            except Exception:  # noqa: BLE001
                pass
            self._mqtt_unsub = None

        try:
            from homeassistant.components import mqtt  # noqa: PLC0415
            self._mqtt_unsub = await mqtt.async_subscribe(
                self.hass, self._mqtt_topic_command, self._async_mqtt_message
            )
            _LOGGER.info("Argus: MQTT subscribed to %s", self._mqtt_topic_command)
        except Exception as e:  # noqa: BLE001
            _LOGGER.error("Argus: MQTT setup failed (broker may not be available or connected): %s", e)

    @callback
    def _async_mqtt_message(self, msg):
        cmd = ""
        code = None
        if getattr(msg, "retain", False):
            _LOGGER.warning("Argus: ignored retained MQTT alarm command")
            return
        payload_str = str(msg.payload or "").strip()

        # Try to parse as JSON first
        try:
            payload = json.loads(payload_str)
            if isinstance(payload, dict):
                cmd = str(payload.get("command", "")).upper()
                code = payload.get("code")
            else:
                cmd = str(payload).upper()
        except (TypeError, ValueError, json.JSONDecodeError):
            # Fallback to raw string command
            cmd = payload_str.upper()

        dispatch = {
            MQTT_COMMAND_DISARM: self.async_alarm_disarm,
            MQTT_COMMAND_ARM_HOME: self.async_alarm_arm_home,
            MQTT_COMMAND_ARM_AWAY: self.async_alarm_arm_away,
            MQTT_COMMAND_ARM_NIGHT: self.async_alarm_arm_night,
        }
        if cmd in dispatch:
            self.hass.async_create_task(dispatch[cmd](code=code))
        else:
            _LOGGER.warning("Argus: Unknown MQTT command: %s", cmd)

    async def _async_mqtt_publish(self):
        """Publish status to MQTT if enabled globally or for any mode."""
        # Ensure we don't spam if strictly disabled everywhere
        global_mqtt = self._get_mode_val(None, "mqtt_enabled", self._mqtt_enabled)
        any_mode_mqtt = any(self._get_mode_val(m, "mqtt_enabled", False) for m in ["home", "away", "night"])
        
        if not global_mqtt and not any_mode_mqtt:
             return

        try:
            from homeassistant.components import mqtt  # noqa: PLC0415
            state_val = self._alarm_state.value if self._alarm_state else None
            if state_val:
                await mqtt.async_publish(
                    self.hass,
                    self._mqtt_topic_state,
                    state_val,
                    retain=True,
                )
        except Exception as e:  # noqa: BLE001
            _LOGGER.warning("Argus: MQTT publish failed: %s", e)

    # ── Arm / Disarm ───────────────────────────────────────────────
    def _alarm_pin_credentials(self, include_duress: bool) -> tuple:
        advanced = self._ui_config.get("advanced", {})
        credentials = [
            ("Master Admin", self._code, False),
            ("Invitado", advanced.get("guest_code") if advanced.get("guest_code_enabled") else None, False),
        ]
        if include_duress:
            credentials.insert(0, (None, advanced.get("duress_pin"), True))
        for user in self._ui_config.get("users", []):
            if profile_active(user) and user.get("permissions", {}).get("disarm", False):
                credentials.extend(
                    (user.get("name"), user.get(key), False)
                    for key in ("master_pin_hash", "pin", "access_pin_hash")
                )
        return tuple(item for item in credentials if item[1])

    async def _async_check_alarm_pin(self, code, actor_id: str, *, include_duress=False):
        """Verify against a snapshot off the HA event loop and serialize attempts."""
        entry_id = self._config_entry.entry_id
        lock = self.hass.data.setdefault(f"{DOMAIN}_alarm_pin_lock_{entry_id}", asyncio.Lock())
        if lock.locked():
            raise HomeAssistantError("Another alarm PIN verification is pending")
        limiter = self.hass.data.setdefault(f"{DOMAIN}_pin_limiter_{entry_id}", PinAttemptLimiter())
        async with lock:
            if limiter.is_blocked(actor_id):
                raise HomeAssistantError("Too many failed PIN attempts; try again later")
            credentials = self._alarm_pin_credentials(include_duress)
            revision = getattr(self, "_output_revision", 0)
            panic_epoch = getattr(self, "_panic_epoch", 0)

            def match():
                for name, stored, duress in credentials:
                    if verify_pin(code, stored):
                        return True, name, duress
                return False, None, False

            valid, name, duress = await self.hass.async_add_executor_job(match) if code and credentials else (False, None, False)
            if (credentials != self._alarm_pin_credentials(include_duress)
                    or revision != getattr(self, "_output_revision", 0)
                    or panic_epoch != getattr(self, "_panic_epoch", 0)):
                raise HomeAssistantError("Alarm or credentials changed. Check the state and retry")
            if valid:
                limiter.reset(actor_id)
            else:
                limiter.record_failure(actor_id)
            return valid, name, duress

    async def async_alarm_disarm(self, code=None) -> bool | None:
        await self._require_alarm_actor_permission("disarm")
        has_personal_pin = any(
            user.get("enabled", True)
            and user.get("permissions", {}).get("disarm", False)
            and (user.get("master_pin_hash") or user.get("pin") or user.get("access_pin_hash"))
            for user in self._ui_config.get("users", [])
        )
        # Off cancels a pending request without a PIN; the alarm is not armed yet.
        if getattr(self, "_arm_request", None) and self._alarm_state in (AlarmControlPanelState.DISARMED, AlarmControlPanelState.ARMING):
            if not self._code and not has_personal_pin:
                await self._async_cancel_arming_request("cancelled_from_off", disarm=True)
                return
        actor_context = getattr(self, "_context", None)
        context_user_id = getattr(actor_context, "user_id", None)
        user_id = str(context_user_id or "default")
        limiter_key = f"{DOMAIN}_pin_limiter_{self._config_entry.entry_id}"
        limiter = self.hass.data.setdefault(limiter_key, PinAttemptLimiter())

        if limiter.is_blocked(user_id or "default"):
            _LOGGER.warning("Argus: Disarm rejected — too many failed PIN attempts")
            await async_append_audit_log(
                self.hass, "disarm_blocked", "Too many failed attempts", user=user_id, entry_id=self._config_entry.entry_id
            )
            raise HomeAssistantError("Too many failed PIN attempts; try again later")

        caller_name, is_duress = None, False
        if self._code or has_personal_pin or (code and self._ui_config.get("advanced", {}).get("duress_pin")):
            valid, caller_name, is_duress = await self._async_check_alarm_pin(code, user_id, include_duress=True)
            if (self._code or has_personal_pin) and not valid:
                await async_append_audit_log(
                    self.hass, "disarm_rejected", "Invalid or missing code", user=user_id, entry_id=self._config_entry.entry_id
                )
                raise HomeAssistantError("Invalid or missing alarm PIN")
        if self._alarm_state == AlarmControlPanelState.DISARMED and not is_duress:
            return False

        if not caller_name:
            caller_name = await self._get_context_user(actor_context)
        # Another concurrent request may have completed during actor resolution.
        if self._alarm_state == AlarmControlPanelState.DISARMED and not is_duress:
            return False
        revision = self._advance_output_revision()
        # Commit the canonical state before dispatching any external output.
        # The panel must not wait for a siren, linked alarm, storage or notify
        # integration to acknowledge the user's disarm action.
        sirens = [entity for entity in self._get_siren_entities() if entity not in getattr(self, "_active_panic_outputs", ())]
        self._cancel_timers()
        persistent_notification.async_dismiss(self.hass, "argus_triggered")
        self._zone_disarmed_trigger = False
        self._triggered_mode = None
        self._arm_lock_until = 0.0
        self._cycle_bypassed.clear()
        getattr(self, "_cycle_reincluded_at", {}).clear()
        self._alarm_state = AlarmControlPanelState.DISARMED
        self._triggered_by = None
        self.async_write_ha_state()
        self._manual_hold = True
        self.hass.async_create_task(self._async_finish_disarm(
            caller_name, user_id, is_duress, sirens, revision
        ))
        try:
            await self._async_persist_stable_state("disarm")
        except Exception:  # noqa: BLE001
            _LOGGER.exception("Argus: failed to persist disarmed state")
        return True

    async def _async_finish_disarm(self, caller_name, user_id, is_duress, sirens=None, revision=None) -> None:
        """Dispatch disarm effects after the state has reached the UI."""
        if is_duress:
            await async_append_audit_log(
                self.hass, "duress_pin_triggered", "Coercion PIN entered",
                user=user_id, severity="critical", entry_id=self._config_entry.entry_id,
            )
            self.hass.bus.async_fire("argus_duress_activated", {
                "entity_id": self.entity_id, "entry_id": self._config_entry.entry_id,
            })
            await self._async_notify_configured(
                "ARGUS — Coacción / Duress",
                "PIN de coacción utilizado. Revisa la situación de inmediato.",
                {"priority": "high", "ttl": 0},
            )
        def current():
            return self._alarm_state == AlarmControlPanelState.DISARMED and (revision is None or revision == getattr(self, "_output_revision", None))
        if not current():
            return
        try:
            await self._async_siren(False, sirens)
        except Exception:  # noqa: BLE001
            _LOGGER.exception("Argus: failed to switch off configured sirens")
        if not current():
            return
        try:
            await self._async_sync_panels(AlarmControlPanelState.DISARMED)
        except Exception:  # noqa: BLE001
            _LOGGER.exception("Argus: failed to dispatch disarm to linked panels")
        if not current():
            return
        self.hass.async_create_task(self._evaluate_automations("disarmed"))
        self.hass.bus.async_fire("argus_state_changed", {
            "entity_id": self.entity_id, "state": "disarmed", "user": caller_name,
            "entry_id": self._config_entry.entry_id,
        })
        self.hass.bus.async_fire("argus_disarmed", {
            "entity_id": self.entity_id, "user": caller_name,
            "entry_id": self._config_entry.entry_id,
        })
        if not is_duress:
            await self._async_notify_configured(
                "🔓 ARGUS — Desarmado",
                f"El sistema fue desarmado por {caller_name or 'Argus'}.",
            )
        await async_append_audit_log(
            self.hass, "disarmed", f"Sistema desarmado por {caller_name}",
            user=caller_name, entry_id=self._config_entry.entry_id,
        )
        _LOGGER.info("Argus: Disarmed by %s", caller_name)

    async def _async_arm(self, target: AlarmControlPanelState, code=None, *, origin: str = "service") -> None:
        import time as _time
        # ── ARM-LOCK v2 (Anti-Rebote HomeKit) ──────────────────────────
        # Cuando Argus está en Away/Night y algo externo (HomeKit
        # sincronizando con Aqara) intenta forzarlo a Home dentro de los
        # primeros 120 segundos, rechazamos la orden y re-publicamos
        # nuestro estado real para corregir la UI de HomeKit.
        #
        # Reglas:
        #   - Solo bloquea transiciones HACIA Home desde Away/Night
        #   - Permite cambiar entre Away ↔ Night libremente
        #   - Permite desarmar siempre (disarm no pasa por _async_arm)
        #   - No causa ningún congelamiento ni retraso
        if (
            target == AlarmControlPanelState.ARMED_HOME
            and self._alarm_state in ARMED_STATES
            and self._alarm_state != AlarmControlPanelState.ARMED_HOME
            and _time.monotonic() < self._arm_lock_until
        ):
            _LOGGER.warning(
                "Argus ARM-LOCK: Bloqueado intento externo de forzar Home. "
                "Estado actual protegido: %s", self._alarm_state
            )
            # Re-publicar estado real cambiando un atributo para forzar evento en HA
            # Esto evita que HomeKit asuma que falló y devuelva la UI a 'Desarmado'
            self._arm_lock_bounces = getattr(self, "_arm_lock_bounces", 0) + 1
            self.async_write_ha_state()
            return

        if self._alarm_state == target:
            return

        # Enforce the disarm-before-switch rule at the entity boundary so
        # service, HomeKit, MQTT, and automation callers share the same policy.
        blocked_reason = mode_change_block_reason(
            self._alarm_state,
            target,
            alarm_active=False,
        )
        if blocked_reason:
            _LOGGER.warning(
                "Argus: Blocked mode request from %s to %s: %s",
                self._alarm_state, target, blocked_reason
            )
            raise HomeAssistantError(blocked_reason)

        if self._code_arm_required:
            actor_id = str(getattr(getattr(self, "_context", None), "user_id", None) or "default")
            valid, _, _ = await self._async_check_alarm_pin(code, actor_id)
        if self._code_arm_required and not valid:
            _LOGGER.warning("Argus: Arm rejected — invalid code")
            await async_append_audit_log(self.hass, "arm_rejected", f"Invalid code for {target.value}", user="Argus", entry_id=self._config_entry.entry_id)
            raise HomeAssistantError("Invalid or missing alarm PIN")

        # Every source shares the policy/bypass evaluator.
        _MODE_KEY_MAP = {
            AlarmControlPanelState.ARMED_HOME:     "home",
            AlarmControlPanelState.ARMED_AWAY:     "away",
            AlarmControlPanelState.ARMED_NIGHT:    "night",
        }
        mode_key = _MODE_KEY_MAP.get(target)

        policy = self._open_sensor_policy(mode_key) if mode_key else "allow"
        open_sensors = self._open_blocking_sensors(target) if mode_key else []
        _LOGGER.info("Argus arm request: entity=%s target=%s origin=%s policy=%s sensors=%s blockers=%s",
                     self.entity_id, target.value, origin, policy, self._sensors_for_state(target), open_sensors)
        if open_sensors and policy == "block":
            open_names = [
                self.hass.states.get(eid).attributes.get("friendly_name", eid)
                if self.hass.states.get(eid) else eid
                for eid in open_sensors
            ]
            msg = f"Sensores abiertos: {', '.join(open_names)}"
            _LOGGER.warning("Argus: Arm rejected — %s", msg)
            await async_append_audit_log(
                self.hass, "arm_rejected", msg, user="Argus",
                entry_id=self._config_entry.entry_id,
            )
            persistent_notification.async_create(
                self.hass,
                title="🔒 Argus — No se pudo armar",
                message=(
                    "El sistema **no se armó** porque los siguientes "
                    "sensores están abiertos o activos:\n\n"
                    + "\n".join(f"• {n}" for n in open_names)
                    + "\n\nCiérralos o activa el bypass antes de armar."
                ),
                notification_id="argus_arm_blocked",
            )
            self.hass.bus.async_fire(
                "argus_arm_blocked",
                {
                    "entity_id": self.entity_id,
                    "mode": mode_key,
                    "open_sensors": open_names,
                    "entry_id": self._config_entry.entry_id,
                },
            )
            return

        if self._alarm_state == AlarmControlPanelState.ARMING and self._arm_request:
            await self._async_cancel_arming_request("replaced_by_new_arm", disarm=True)

        self._cancel_timers()

        self._arm_output_origin = origin
        self._arm_output_context = getattr(self, "_context", None)
        self._arm_output_actor_record = dict(self.hass.data.get(DOMAIN, {}).get("voice_action_contexts", {}).get(getattr(self._arm_output_context, "id", None), {}))
        self._advance_output_revision()
        arming_delay = self._get_mode_val(
            mode_key, "arming_time", self._arming_time
        )
        try:
            arming_delay = max(0, int(arming_delay or 0))
        except (TypeError, ValueError):
            arming_delay = 0

        if arming_delay or (open_sensors and policy == "pending"):
            self._arming_target = target
            self._arm_request = {"generation": self._arm_generation, "target": target, "origin": origin, "blocking_sensors": open_sensors, "wait_for_sensors": policy == "pending", "delay_elapsed": not bool(arming_delay)}
            self._arm_request["deadline"] = (datetime.now(timezone.utc) + timedelta(seconds=arming_delay)).isoformat()
            self._arm_request["sensor_wait_started"] = bool(open_sensors and policy == "pending")
            # Publish the genuine transition. The Argus HomeKit adapter keeps
            # the requested Casa/Ausente/Noche target while CurrentState remains
            # disarmed, which is how Apple Home represents “Armando…”.
            self._alarm_state = AlarmControlPanelState.ARMING
            self.async_write_ha_state()
            if open_sensors and policy == "pending":
                if self._ui_config.get("push_actions_enabled") is True:
                    from .push_actions import notification_actions

                    actions = ["ARGUS_RETRY_ARM"]
                    if not self._code_arm_required and all(self._can_omit_blocker(sensor) for sensor in open_sensors):
                        actions.append("ARGUS_FORCE_ARM")
                    self.hass.async_create_task(self._async_notify_configured(
                        "Argus — Armado en espera",
                        "Revisa los sensores que bloquean el armado.",
                        notification_actions(self, *actions),
                    ))
                # Voice feedback is helpful, never a prerequisite for the
                # security state machine.  A temporary TTS/storage failure
                # must not leave the request half-created in ARMING.
                self.hass.async_create_task(async_announce_arming_wait_update(
                    self.hass, self._config_entry, alarm_entity_id=self.entity_id,
                    target=target.value, previous_open=[], current_open=open_sensors,
                ))
            if arming_delay:
                self._arming_listener = async_call_later(self.hass, arming_delay, lambda now, generation=self._arm_generation: self._async_finish_arming(now, generation))
            await self._async_persist_stable_state("arming")
            _LOGGER.info("Argus: HomeKit-safe arming request %s in %s seconds", target, arming_delay)
            return

        await self._async_complete_arming(target)

    @callback
    def _async_finish_arming(self, _now, generation: int | None = None) -> None:
        """Finish an arming countdown unless it was cancelled by disarm."""
        request = self._arm_request
        if request and generation is not None and request["generation"] != generation:
            return
        if request:
            request["delay_elapsed"] = True
            self.hass.async_create_task(self._async_recheck_arm_request())
            return
        target = self._arming_target
        self._arming_listener = None
        self._arming_target = None
        if target:
            self.hass.async_create_task(self._async_complete_arming(target))

    async def _async_recheck_arm_request(self) -> None:
        request = self._arm_request
        if not request:
            return
        previous_open = list(request.get("blocking_sensors") or [])
        open_sensors = self._open_blocking_sensors(request["target"]) if request["wait_for_sensors"] else []
        request["blocking_sensors"] = open_sensors
        self.async_write_ha_state()
        if request["wait_for_sensors"] and previous_open != open_sensors:
            if not open_sensors:
                request["announced_complete"] = True
            await async_announce_arming_wait_update(
                self.hass, self._config_entry, alarm_entity_id=self.entity_id,
                target=request["target"].value, previous_open=previous_open, current_open=open_sensors,
            )
        if open_sensors or not request["delay_elapsed"] or (
            request["wait_for_sensors"] and self._open_blocking_sensors(request["target"])
        ):
            return
        # A stale callback must never complete a replacement/cancelled request.
        if request is not self._arm_request or request["generation"] != self._arm_generation:
            return
        target = request["target"]
        announced_complete = bool(request.get("announced_complete"))
        self._arm_request = None
        self._arming_target = None
        await self._async_complete_arming(target, skip_voice=announced_complete)

    async def _async_complete_arming(self, target: AlarmControlPanelState, *, skip_voice: bool = False) -> None:
        """Commit an armed state and publish the completed transition."""
        import time as _time
        if self._alarm_state == target:
            return
        revision = self._advance_output_revision()
        actor_context = getattr(self, "_arm_output_context", getattr(self, "_context", None))
        self._alarm_state = target
        self.async_write_ha_state()

        # ARM-LOCK: protección de 30s contra rebote automático de HomeKit.
        # Solo bloquea intentos de forzar Home. Desarmar siempre funciona.
        if target != AlarmControlPanelState.ARMED_HOME:
            self._arm_lock_until = _time.monotonic() + 30.0
        else:
            self._arm_lock_until = 0.0

        skip_voice = skip_voice or bool(getattr(self, "_argus_skip_armed_voice", False))
        self._argus_skip_armed_voice = False
        self.hass.async_create_task(self._async_finish_arm(target, revision, actor_context, getattr(self, "_arm_output_origin", "service"), getattr(self, "_arm_output_actor_record", None), skip_voice=skip_voice))

    async def _async_finish_arm(self, target: AlarmControlPanelState, revision=None, actor_context=None, origin="service", actor_record=None, *, skip_voice: bool = False) -> None:
        """Run persistence, integrations and notifications after arming commits."""
        def current():
            return self._alarm_state == target and (revision is None or revision == getattr(self, "_output_revision", None))
        if not current():
            return
        mode = target.value if hasattr(target, "value") else str(target)
        try:
            await self._async_persist_stable_state("arm")
        except Exception:  # noqa: BLE001
            _LOGGER.exception("Argus: failed to persist armed state %s", mode)
        user_name = ({"schedule": "horario de Argus", "schedule_recovery": "horario recuperado tras reinicio de Argus"}.get(origin) or await self._get_context_user(actor_context, actor_record))
        if not current():
            return
        self.hass.async_create_task(self._evaluate_automations("armed", target=target))
        self.hass.bus.async_fire("argus_state_changed", {
            "entity_id": self.entity_id, "state": mode, "user": user_name,
            "entry_id": self._config_entry.entry_id,
        })
        self.hass.bus.async_fire("argus_armed", {
            "entity_id": self.entity_id, "mode": mode, "user": user_name,
            "entry_id": self._config_entry.entry_id,
        })
        await self._async_notify_configured(
            "🔒 ARGUS — Armado",
            f"El sistema se armó en modo {_MODE_LABELS.get(mode, mode)}. Origen: {user_name}.",
        )
        await async_append_audit_log(
            self.hass, "armed", f"Modo: {_MODE_LABELS.get(mode, mode)}",
            user=user_name, entry_id=self._config_entry.entry_id,
        )
        if not current():
            return
        if not skip_voice:
            self.hass.async_create_task(async_announce_arming_wait_update(
                self.hass, self._config_entry, alarm_entity_id=self.entity_id,
                target=mode, previous_open=[], current_open=[], committed=True, event_revision=revision,
            ))
        _LOGGER.info("Argus: Armado → %s", target)
        if not current():
            return
        try:
            await self._async_sync_panels(target)
        except Exception:  # noqa: BLE001
            _LOGGER.exception("Argus: failed to dispatch armed mode %s", mode)

    async def _require_alarm_actor_permission(self, permission: str, context=None) -> None:
        """Enforce Argus permissions on HA calls attributed to a standard user."""
        from homeassistant.exceptions import HomeAssistantError
        from .auth import _get_argus_profile
        from .session import async_get_session_manager

        actor_id = getattr(context or getattr(self, "_context", None), "user_id", None)
        if not actor_id:
            return
        actor = await self.hass.auth.async_get_user(actor_id)
        if actor and actor.is_active and actor.is_admin:
            return
        entry_id = self._config_entry.entry_id
        session = async_get_session_manager(self.hass).get_session(actor_id, entry_id)
        profile = await _get_argus_profile(self.hass, entry_id, session.argus_user_id) if session else None
        if (not actor or not actor.is_active or not profile
                or not profile.get("enabled", True)
                or not profile.get("permissions", {}).get(permission, False)):
            raise HomeAssistantError(f"Argus permission required: {permission}")

    async def async_alarm_arm_home(self, code=None) -> None:
        await self._require_alarm_actor_permission("arm")
        await self._async_arm(AlarmControlPanelState.ARMED_HOME, code)

    async def async_alarm_arm_away(self, code=None) -> None:
        await self._require_alarm_actor_permission("arm")
        await self._async_arm(AlarmControlPanelState.ARMED_AWAY, code)

    async def async_alarm_arm_night(self, code=None) -> None:
        await self._require_alarm_actor_permission("arm")
        await self._async_arm(AlarmControlPanelState.ARMED_NIGHT, code)

    async def _persist_panic(self) -> None:
        try:
            await async_save_panic_state(self.hass, self._config_entry.entry_id,
                                         self._panic_active, self._active_panic_outputs)
        except Exception:
            _LOGGER.exception("Failed to persist Argus SOS")

    async def async_alarm_trigger(self, code=None) -> None:
        """Trigger the alarm from an explicit SOS/manual panic action."""
        await self._require_alarm_actor_permission("sos")
        if self._panic_active:
            return
        self._active_panic_outputs = tuple(dict.fromkeys(
            self._ui_config.get("panic_outputs") or self._get_siren_entities()
        ))
        self._panic_active = True
        self._panic_epoch = getattr(self, "_panic_epoch", 0) + 1
        self.async_write_ha_state()
        self.hass.async_create_task(self._async_fire_panic_activated())
        await asyncio.gather(self._async_siren(True, self._active_panic_outputs), self._persist_panic())
        emergency_number = self._ui_config.get("emergency_number", "911")
        loc = self._ui_config.get("home_name", "Mi Casa") or "Mi Casa"
        sos_title, sos_message, call_title = _SOS_TEXT[self._language()]
        sos_message = sos_message.format(home=loc)
        await self._async_notify_configured(
            sos_title,
            sos_message,
            {
                "push": {"sound": "alarm.caf", "badge": 1},
                "priority": "high",
                "ttl": 0,
                "actions": [
                    {
                        "action": "URI",
                        "title": call_title.format(number=emergency_number),
                        "uri": f"tel:{emergency_number}",
                    }
                ],
            },
        )
        if self._panic_active:
            sos_title, sos_message, _ = _SOS_TEXT[self._language()]
            persistent_notification.async_create(
                self.hass,
                sos_message.format(home=self._ui_config.get("home_name") or self._name),
                title=f"🚨 {sos_title}",
                notification_id=f"argus_sos_{self._config_entry.entry_id}",
            )

    async def _async_fire_panic_activated(self) -> None:
        """Resolve the actor name without delaying the SOS state transition."""
        self.hass.bus.async_fire("argus_panic_activated", {
            "entity_id": self.entity_id,
            "user": await self._get_context_user(),
            "entry_id": self._config_entry.entry_id,
        })

    async def async_stop_panic(self, code=None, context=None) -> None:
        """Stop the manual emergency while preserving the intrusion state."""
        if not self._panic_active:
            return
        await self._require_alarm_actor_permission("sos", context=context)
        personal_pin = any(user.get("enabled", True) and user.get("permissions", {}).get("disarm", False)
                           and (user.get("master_pin_hash") or user.get("pin") or user.get("access_pin_hash"))
                           for user in self._ui_config.get("users", []))
        if self._code or personal_pin:
            actor_id = str(getattr(context or getattr(self, "_context", None), "user_id", None) or "default")
            valid, _, _ = await self._async_check_alarm_pin(code, actor_id)
            if not valid:
                raise HomeAssistantError("Invalid or missing alarm PIN; stop SOS from Argus with your PIN")
        self._panic_epoch = getattr(self, "_panic_epoch", 0) + 1
        intrusion_outputs = self._get_siren_entities() if self._alarm_state == AlarmControlPanelState.TRIGGERED else ()
        outputs = [entity for entity in self._active_panic_outputs if entity not in intrusion_outputs]
        self._panic_active = False
        self._active_panic_outputs = ()
        self.async_write_ha_state()
        persistent_notification.async_dismiss(self.hass, f"argus_sos_{self._config_entry.entry_id}")
        await asyncio.gather(self._async_siren(False, outputs), self._persist_panic())
        await async_append_audit_log(
            self.hass, "panic_stopped", "SOS detenido",
            user=await self._get_context_user(), entry_id=self._config_entry.entry_id,
        )

    @callback
    def async_write_ha_state(self) -> None:
        """Write entity state and send a dispatcher signal."""
        super().async_write_ha_state()
        from homeassistant.helpers.dispatcher import async_dispatcher_send
        async_dispatcher_send(self.hass, f"{DOMAIN}_state_changed")
        if self.hass.is_running:
            self.hass.async_create_task(self._async_mqtt_publish())
    async def _async_sync_panels(self, state: AlarmControlPanelState) -> None:
        """Sincroniza el estado de Argus con los paneles esclavos configurados."""
        try:
            modes = self._ui_config.get("modes", {})
            by_entity = modes.get("__by_entity__", {}).get(self.entity_id, {})
            
            # Obtener todos los paneles sincronizados de todos los modos para el disarm/trigger
            all_sync_panels = set()
            for mode_key in ["home", "away", "night"]:
                cfg = by_entity.get(mode_key) or modes.get(mode_key) or {}
                for p in (cfg.get("external_panels") or cfg.get("sync_panels") or []):
                    all_sync_panels.add(p)
            
            panels_to_sync = []
            service = "alarm_disarm"
            
            if state == AlarmControlPanelState.DISARMED:
                panels_to_sync = list(all_sync_panels)
                service = "alarm_disarm"
            elif state == AlarmControlPanelState.TRIGGERED:
                # Disparar solo los paneles sincronizados del modo actual, o todos si fue pánico
                if self._triggered_mode:
                    cfg = by_entity.get(self._triggered_mode) or modes.get(self._triggered_mode) or {}
                    panels_to_sync = cfg.get("external_panels") or cfg.get("sync_panels", [])
                else:
                    panels_to_sync = list(all_sync_panels)
                service = "alarm_trigger"
            elif state in ARMED_STATES:
                # Armar solo los paneles del modo correspondiente
                _MODE_MAP = {
                    AlarmControlPanelState.ARMED_HOME: ("home", "alarm_arm_home"),
                    AlarmControlPanelState.ARMED_AWAY: ("away", "alarm_arm_away"),
                    AlarmControlPanelState.ARMED_NIGHT: ("night", "alarm_arm_night"),
                }
                mode_key, service = _MODE_MAP.get(state, ("away", "alarm_arm_away"))
                cfg = by_entity.get(mode_key) or modes.get(mode_key) or {}
                panels_to_sync = cfg.get("external_panels") or cfg.get("sync_panels", [])
            
            if not panels_to_sync:
                return

            for panel in panels_to_sync:
                if panel == self.entity_id or not str(panel).startswith("alarm_control_panel."):
                    continue
                try:
                    _LOGGER.info("Argus Sync Panel: %s -> %s", panel, service)
                    await self.hass.services.async_call(
                        "alarm_control_panel", service, {"entity_id": panel}, blocking=False
                    )
                except Exception as err:  # A third-party panel cannot interrupt Argus.
                    _LOGGER.warning("Argus: external panel %s rejected %s: %s", panel, service, err)
        except Exception as e:
            _LOGGER.error("Argus: Error sincronizando paneles esclavos: %s", e)
