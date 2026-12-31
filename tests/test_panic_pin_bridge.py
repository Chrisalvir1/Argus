"""Bridge SOS stop must honor PIN and preserve independent intrusion state."""
import ast
import asyncio
import importlib.util
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock, Mock

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('panic_bridge_security', ROOT/'custom_components/argus/security.py')
security = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = security
spec.loader.exec_module(security)
source = ROOT/'custom_components/argus/alarm_control_panel.py'
tree = ast.parse(source.read_text())
methods = [node for node in ast.walk(tree) if isinstance(node, ast.AsyncFunctionDef)
           and node.name in {'async_stop_panic', '_async_check_alarm_pin'}]
namespace = {'asyncio': asyncio, 'verify_pin': lambda code, stored: code == stored,
             'profile_active': security.profile_active, 'HomeAssistantError': RuntimeError, 'PinAttemptLimiter': security.PinAttemptLimiter, 'DOMAIN': 'argus',
             'AlarmControlPanelState': SimpleNamespace(TRIGGERED='triggered'),
             'persistent_notification': SimpleNamespace(async_dismiss=Mock()), 'async_append_audit_log': AsyncMock()}
exec(compile(ast.Module(body=methods, type_ignores=[]), str(source), 'exec'), namespace)

class PanicPinBridgeTests(IsolatedAsyncioTestCase):
    def panel(self, pin=True, intrusion=False):
        panel = SimpleNamespace(_panic_active=True, _code='fixture-only' if pin else '', _ui_config={},
            _context=SimpleNamespace(user_id='bridge'), _config_entry=SimpleNamespace(entry_id='lab'),
            hass=SimpleNamespace(data={}, async_add_executor_job=AsyncMock(side_effect=lambda f: f())),
            _persist_panic=AsyncMock(), _alarm_pin_credentials=lambda _: ((None, 'fixture-only', False),),
            _require_alarm_actor_permission=AsyncMock(), _alarm_state='triggered' if intrusion else 'armed_away',
            _active_panic_outputs=('siren.shared', 'light.sos'), _get_siren_entities=lambda: ['siren.shared'],
            async_write_ha_state=Mock(), _async_siren=AsyncMock(), _get_context_user=AsyncMock(return_value='lab'))

        panel._async_check_alarm_pin = namespace['_async_check_alarm_pin'].__get__(panel)
        return panel

    async def test_bridge_without_pin_cannot_stop_protected_sos(self):
        panel = self.panel()
        with self.assertRaises(RuntimeError):
            await namespace['async_stop_panic'](panel)
        self.assertTrue(panel._panic_active)
        panel._async_siren.assert_not_awaited()

    async def test_stale_pin_result_cannot_stop_a_new_sos(self):
        panel = self.panel()

        async def replace_panic(verify):
            panel._panic_epoch = getattr(panel, "_panic_epoch", 0) + 1
            return verify()

        panel.hass.async_add_executor_job.side_effect = replace_panic
        with self.assertRaisesRegex(RuntimeError, "changed"):
            await namespace["async_stop_panic"](panel, code="fixture-only")
        self.assertTrue(panel._panic_active)
        panel._async_siren.assert_not_awaited()

    async def test_wrong_pin_does_not_change_state(self):
        panel = self.panel()
        with self.assertRaises(RuntimeError):
            await namespace['async_stop_panic'](panel, code='invalid')
        self.assertTrue(panel._panic_active)
        self.assertEqual(panel._alarm_state, 'armed_away')

    async def test_correct_pin_stops_only_sos_during_intrusion(self):
        panel = self.panel(intrusion=True)
        await namespace['async_stop_panic'](panel, code='fixture-only')
        self.assertFalse(panel._panic_active)
        self.assertEqual(panel._alarm_state, 'triggered')
        panel._async_siren.assert_awaited_once_with(False, ['light.sos'])

    async def test_no_pin_switch_off_preserves_armed_mode(self):
        panel = self.panel(pin=False)
        await namespace['async_stop_panic'](panel)
        self.assertFalse(panel._panic_active)
        self.assertEqual(panel._alarm_state, 'armed_away')

    async def test_blocked_attempts_cannot_be_bypassed_with_valid_pin(self):
        panel = self.panel()
        limiter = security.PinAttemptLimiter()
        for _ in range(20): limiter.record_failure('bridge')
        panel.hass.data['argus_pin_limiter_lab'] = limiter
        with self.assertRaises(RuntimeError):
            await namespace['async_stop_panic'](panel, code='fixture-only')
        self.assertTrue(panel._panic_active)
