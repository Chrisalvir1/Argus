"""Exercise startup against the real HA entity with mocked I/O."""
import asyncio
from contextlib import ExitStack
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock, Mock, patch

from custom_components.argus import alarm_control_panel as alarm
from custom_components.argus.sensor_state_runtime import open_blocking_sensors

State = alarm.AlarmControlPanelState


class Restart(IsolatedAsyncioTestCase):
    async def start(self, runtime, schedule=None, outputs=None):
        panel = object.__new__(alarm.ArgusAlarmPanel)
        panel.hass = Mock(data={})
        panel.hass.states = dict(outputs or {})
        panel._panic_active = False
        panel._active_panic_outputs = ()
        panel._siren_lock = asyncio.Lock()
        panel._async_dispatch_sirens = AsyncMock()
        panel._config_entry = SimpleNamespace(entry_id="test")
        panel._arm_generation = 0
        panel._arm_request = None
        panel._alarm_state = State.DISARMED
        panel._cycle_bypassed = set()
        panel._mode_config = lambda key: {"sensors": ["binary_sensor.door"]}
        panel._sensors_for_state = lambda target: ["binary_sensor.door"]
        panel._open_blocking_sensors = lambda target: open_blocking_sensors(panel, target)
        panel._all_sensors = lambda: []
        panel.async_get_last_state = AsyncMock(return_value=None)
        panel._latest_scheduled_transition = lambda: schedule
        panel._mqtt_enabled = False
        panel._apply_mqtt_topics = Mock()
        panel._get_mode_val = lambda *args: False
        panel.async_on_remove = Mock()
        panel._async_arm = AsyncMock()
        panel._async_siren = AsyncMock()
        panel._async_persist_stable_state = AsyncMock()
        panel._async_mqtt_publish = AsyncMock()
        panel.async_write_ha_state = Mock()
        panel._get_siren_entities = lambda: ["siren.shared", "siren.intrusion"]
        panel._arming_listener = panel._entry_listener = panel._trigger_listener = panel._confirmation_listener = None
        panel._confirmation_events = {}
        with ExitStack() as stack:
            stack.enter_context(patch.object(alarm.AlarmControlPanelEntity, "async_added_to_hass", AsyncMock()))
            for name in ("async_append_audit_log", "async_dispatcher_connect", "async_track_time_interval",
                         "persistent_notification", "async_call_later"):
                stack.enter_context(patch.object(alarm, name))
            stack.enter_context(patch.object(alarm, "async_load_ui_data", AsyncMock(return_value={})))
            stack.enter_context(patch.object(alarm, "async_get_alarm_runtime_state", AsyncMock(return_value=runtime)))
            await panel.async_added_to_hass()
        return panel

    async def test_trigger_and_sos_survive_together(self):
        panel = await self.start({"state": "triggered", "triggered_mode": "night",
                                  "panic": {"active": True, "outputs": ["siren.patio"]}})
        self.assertEqual(panel._alarm_state, State.TRIGGERED)
        self.assertEqual(panel._triggered_mode, "night")
        self.assertTrue(panel._panic_active)
        self.assertEqual(panel._active_panic_outputs, ("siren.patio",))

    async def test_restores_outputs_and_retries_when_they_are_available(self):
        runtime = {
            "state": "triggered",
            "triggered_mode": "night",
            "panic": {"active": True, "outputs": ["siren.shared", "siren.patio"]},
        }
        outputs = {f"siren.{name}": SimpleNamespace(state=state) for name, state in
                   [("shared", "off"), ("patio", "unavailable"), ("intrusion", "on")]}
        panel = await self.start(runtime, outputs=outputs)
        panel._async_dispatch_sirens.assert_awaited_once_with(True, ["siren.shared"])
        panel.hass.states["siren.shared"].state = "on"
        panel.hass.states["siren.patio"].state = "off"
        panel._async_dispatch_sirens.reset_mock()
        await panel._async_reconcile_alarm_outputs()
        panel._async_dispatch_sirens.assert_awaited_once_with(True, ["siren.patio"])

        panel._panic_active = False
        panel._async_dispatch_sirens.reset_mock()
        await panel._async_reconcile_alarm_outputs()
        panel._async_dispatch_sirens.assert_not_awaited()
        panel.hass.states["siren.intrusion"].state = "off"
        await panel._async_reconcile_alarm_outputs()
        panel._async_dispatch_sirens.assert_awaited_once_with(True, ["siren.intrusion"])

    async def test_reload_restarts_required_light_effect_and_cancels_old_task(self):
        panel = await self.start({
            "state": "disarmed",
            "panic": {"active": True, "outputs": ["light.patio"]},
        }, outputs={"light.patio": SimpleNamespace(state="on")})
        panel._async_dispatch_sirens.assert_awaited_once_with(True, ["light.patio"])
        old_task = asyncio.create_task(asyncio.sleep(60))
        panel._argus_flash_tasks = {"light.patio": old_task}
        panel._unsub_sensors = panel._mqtt_unsub = None
        panel._cancel_timers = Mock()
        await panel.async_will_remove_from_hass()
        self.assertTrue(old_task.cancelled())
        self.assertFalse(panel._output_recovery_enabled)
        self.assertEqual(panel._argus_flash_tasks, {})

    async def test_disarm_schedule_cannot_clear_an_active_intrusion(self):
        now = datetime.now(timezone.utc)
        runtime = {"state": "triggered", "triggered_mode": "away"}
        panel = await self.start(runtime, (now, "disarmed", "morning"))
        self.assertEqual(panel._alarm_state, State.TRIGGERED)
        await panel._async_reconcile_state_schedule(runtime)
        self.assertEqual(panel._alarm_state, State.TRIGGERED)
        panel._async_siren.assert_not_awaited()
        panel._async_persist_stable_state.assert_not_awaited()

    async def test_wait_and_schedule(self):
        now = datetime.now(timezone.utc)
        runtime = {"state": "arming", "updated_at": (now - timedelta(hours=1)).isoformat(),
                   "arming": {"target": "armed_night", "deadline": (now + timedelta(minutes=1)).isoformat(),
                              "wait_for_sensors": True}}
        panel = await self.start(runtime)
        self.assertEqual(panel._alarm_state, State.ARMING)
        self.assertFalse(panel._arm_request["delay_elapsed"])
        self.assertIsNotNone(panel._arming_listener)
        for value, blocked in [("unavailable", True), ("off", False), ("on", True)]:
            panel.hass.states["binary_sensor.door"] = SimpleNamespace(state=value)
            self.assertEqual(bool(panel._open_blocking_sensors(State.ARMED_NIGHT)), blocked)
        runtime["arming"]["deadline"] = (now - timedelta(seconds=1)).isoformat()
        self.assertTrue((await self.start(runtime))._arm_request["delay_elapsed"])
        panel = await self.start(runtime, (now, "disarmed", "morning"))
        self.assertEqual(panel._alarm_state, State.DISARMED)
        self.assertIsNone(panel._arm_request)

    async def test_manual_hold_survives_later_schedule(self):
        panel = await self.start({"state": "disarmed", "manual_hold": True},
                                 (datetime.now(timezone.utc), "armed_away", "night"))
        panel._async_arm.assert_not_awaited()
