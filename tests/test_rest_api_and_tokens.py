"""Tests for Access Tokens, REST API v1, Porton TTS normalization, and wait-complete expected states."""
from __future__ import annotations

import ast
import asyncio
import json
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock

ROOT = Path(__file__).resolve().parents[1]


class PortonTtsNormalizationTests(unittest.TestCase):
    def test_all_caps_device_names_are_normalized_for_tts(self):
        src = (ROOT / "custom_components/argus/arming_voice.py").read_text(encoding="utf-8")
        tree = ast.parse(src)
        ns = {"_TTS_KEEP_UPPER": frozenset({"TV", "AC", "CO", "CO2", "LED", "UPS", "SOS", "HA", "PIN", "USB", "IP", "NVR", "DVR"})}
        fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "_normalize_spoken_name")
        exec(compile(ast.Module(body=[fn], type_ignores=[]), "<norm>", "exec"), ns)
        norm = ns["_normalize_spoken_name"]

        self.assertEqual(norm("PORTÓN VEHICULAR"), "Portón Vehicular")
        self.assertEqual(norm("PORTON VEHICULAR"), "Porton Vehicular")
        self.assertEqual(norm("Portón Vehicular"), "Portón Vehicular")
        self.assertEqual(norm("TV SALA"), "TV Sala")
        self.assertEqual(norm("Puerta principal binary_sensor.puerta_principal", "binary_sensor.puerta_principal"), "Puerta principal")
        self.assertEqual(norm("binary_sensor.puerta_principal"), "puerta principal")


class WaitCompleteExpectedStatesTests(unittest.TestCase):
    def test_all_closed_wait_announcement_allows_committed_target_state(self):
        src = (ROOT / "custom_components/argus/arming_voice.py").read_text(encoding="utf-8")
        self.assertIn('{"arming", target, "disarmed"} if not current', src)


class AccessTokenAndLogBufferTests(unittest.IsolatedAsyncioTestCase):
    async def test_access_token_lifecycle_and_log_buffer(self):
        import importlib.util
        import sys
        import types

        # Provide minimal HA stubs so access_tokens.py & rest_api.py load cleanly without HA
        ha_mod = types.ModuleType("homeassistant")
        ha_mod.__path__ = []
        ha_const = types.ModuleType("homeassistant.const")
        ha_const.CONF_CODE = "code"
        ha_const.CONF_NAME = "name"
        ha_core = types.ModuleType("homeassistant.core")
        ha_core.HomeAssistant = object
        ha_core.Event = object
        ha_core.callback = lambda fn: fn
        ha_http = types.ModuleType("homeassistant.components.http")
        ha_exceptions = types.ModuleType("homeassistant.exceptions")
        ha_exceptions.HomeAssistantError = type("HomeAssistantError", (Exception,), {})

        class FakeView:
            @staticmethod
            def json(payload, *, status_code=200):
                return SimpleNamespace(text=json.dumps(payload), status=status_code)

            @classmethod
            def json_message(cls, message, *, status_code=200):
                return cls.json({"message": message}, status_code=status_code)

        ha_http.HomeAssistantView = FakeView
        ha_helpers = types.ModuleType("homeassistant.helpers")
        ha_helpers.__path__ = []
        ha_storage = types.ModuleType("homeassistant.helpers.storage")

        class FakeStore:
            def __init__(self, hass, version, key, private=False):
                self._data = None

            async def async_load(self):
                return self._data

            async def async_save(self, data):
                self._data = data

            def async_delay_save(self, fn, delay):
                self._data = fn()

        import unittest.mock
        ha_storage.Store = FakeStore
        with unittest.mock.patch.dict(sys.modules, {
            "homeassistant": ha_mod,
            "homeassistant.const": ha_const,
            "homeassistant.core": ha_core,
            "homeassistant.components.http": ha_http,
            "homeassistant.exceptions": ha_exceptions,
            "homeassistant.helpers": ha_helpers,
            "homeassistant.helpers.storage": ha_storage,
        }):
            pkg = types.ModuleType("argus_pkg")
            pkg.__path__ = [str(ROOT / "custom_components/argus")]
            sys.modules["argus_pkg"] = pkg

            const_spec = importlib.util.spec_from_file_location("argus_pkg.const", ROOT / "custom_components/argus/const.py")
            const_mod = importlib.util.module_from_spec(const_spec)
            sys.modules["argus_pkg.const"] = const_mod
            const_spec.loader.exec_module(const_mod)

            tok_spec = importlib.util.spec_from_file_location("argus_pkg.access_tokens", ROOT / "custom_components/argus/access_tokens.py")
            tok_mod = importlib.util.module_from_spec(tok_spec)
            sys.modules["argus_pkg.access_tokens"] = tok_mod
            tok_spec.loader.exec_module(tok_mod)

            hass = SimpleNamespace(data={})
            mgr = await tok_mod.async_get_token_manager(hass, auto_bootstrap=True)
            self.assertIsNotNone(mgr.bootstrap_plaintext_token)
            self.assertTrue(mgr.bootstrap_plaintext_token.startswith("argus_tok_"))

            # Scoped token
            created = await mgr.async_generate_token(name="Panel Logs", scopes=["logs:read"])
            self.assertIsNotNone(await mgr.async_verify(created["token"], required_scope="logs:read"))
            self.assertIsNone(await mgr.async_verify(created["token"], required_scope="control"))

            # Revoke
            revoked = asyncio.Event()
            mgr.watch_revocation(created["id"], revoked)
            self.assertTrue(await mgr.async_revoke(created["id"]))
            self.assertTrue(revoked.is_set())
            self.assertIsNone(await mgr.async_verify(created["token"]))

            storage = types.ModuleType("argus_pkg.storage")
            storage.async_load_ui_data = AsyncMock(return_value={
                "modes": {"away": "configured"},
                "zones_enabled": True,
                "zones": [{"entity_id": "binary_sensor.test_zone"}],
            })
            sys.modules["argus_pkg.storage"] = storage
            rest_spec = importlib.util.spec_from_file_location(
                "argus_pkg.rest_api", ROOT / "custom_components/argus/rest_api.py"
            )
            rest = importlib.util.module_from_spec(rest_spec)
            rest_spec.loader.exec_module(rest)
            await self._check_rest_contract(hass, mgr, tok_mod, rest, storage)

    async def _check_rest_contract(self, hass, mgr, tok_mod, rest, storage):
        panel = SimpleNamespace(
            entity_id="alarm_control_panel.argus_test",
            state="disarmed",
            attributes={"argus_managed": True},
        )
        hass.states = SimpleNamespace(
            async_all=unittest.mock.Mock(return_value=[panel]),
            get=unittest.mock.Mock(return_value=panel),
        )
        hass.services = SimpleNamespace(async_call=AsyncMock())
        hass.data.setdefault("argus", {})[rest.DATA_PANELS] = {"test-entry": panel}

        def request(raw_token=None, **body):
            headers = {"Authorization": f"Bearer {raw_token}"} if raw_token else {}
            return SimpleNamespace(app={"hass": hass}, headers=headers, query={}, json=AsyncMock(return_value=body))

        health = await rest._ArgusHealthView().get(request())
        self.assertEqual(health.status, 200)
        self.assertEqual(json.loads(health.text), {
            "status": "ok", "argus_version": rest.VERSION, "runtime": "home_assistant",
        })
        hass.states.async_all.assert_not_called()

        generate = rest._ArgusTokensGenerateView()
        self.assertIsNone(await mgr.async_verify(mgr.bootstrap_plaintext_token, "tokens:manage"))
        admin = (await mgr.async_generate_token(scopes=["tokens:manage"]))["token"]
        token_count = len(mgr.list_tokens())
        for scopes in ([], ["unrecognized-scope"], ["status:read", "unrecognized-scope"], "status:read"):
            with self.subTest(scopes=scopes):
                with self.assertRaises(tok_mod.InvalidTokenScopes):
                    await mgr.async_generate_token(scopes=scopes)
                invalid = await generate.post(request(admin, scopes=scopes))
                self.assertEqual(invalid.status, 400)
        self.assertEqual((await generate.post(request(admin, scopes=None))).status, 400)
        malformed_body = request(admin)
        malformed_body.json.side_effect = ValueError("invalid JSON")
        malformed_body.read = AsyncMock(return_value=b"{")
        self.assertEqual((await generate.post(malformed_body)).status, 400)
        self.assertEqual(len(mgr.list_tokens()), token_count)

        empty_body = request(admin)
        empty_body.json.side_effect = ValueError("empty JSON")
        empty_body.read = AsyncMock(return_value=b"")
        default = await generate.post(empty_body)
        self.assertEqual(default.status, 201)
        self.assertEqual(json.loads(default.text)["scopes"], ["status:read"])
        self.assertIsNotNone(json.loads(default.text)["expires_at"])
        for days in (0, -1, True, 3651):
            self.assertEqual((await generate.post(request(admin, expires_in_days=days))).status, 400)

        issuance = await generate.post(request(admin, scopes=["status:read"]))
        self.assertEqual(issuance.status, 201)
        reader = json.loads(issuance.text)
        self.assertEqual(reader["scopes"], ["status:read"])

        status = rest._ArgusStatusView()
        self.assertEqual((await status.get(request())).status, 401)
        logs = await mgr.async_generate_token(scopes=["logs:read"])
        self.assertEqual((await status.get(request(logs["token"]))).status, 401)
        limited = await status.get(request(reader["token"]))
        self.assertEqual(limited.status, 200)
        self.assertEqual(json.loads(limited.text), {
            "argus_version": rest.VERSION,
            "alarm_state": "disarmed",
            "panels": [{"entity_id": panel.entity_id, "state": "disarmed"}],
        })
        storage.async_load_ui_data.assert_not_awaited()

        for action in ("arm", "disarm", "sos"):
            rejected = await rest._ArgusAlarmActionView().post(request(reader["token"]), action)
            self.assertEqual(rejected.status, 401)
        hass.services.async_call.assert_not_awaited()
        self.assertEqual((await generate.post(request(reader["token"]))).status, 401)

        legacy = await mgr.async_generate_token(scopes=["control"])
        query_request = request()
        query_request.query = {"token": legacy["token"]}
        self.assertEqual((await status.get(query_request)).status, 401)
        legacy_status = json.loads((await status.get(request(legacy["token"]))).text)
        self.assertEqual(legacy_status["panels"][0]["attributes"], panel.attributes)
        self.assertTrue(legacy_status["zones_enabled"])
        action_view = rest._ArgusAlarmActionView()
        invalid_target = await action_view.post(request(legacy["token"], entity_id="alarm_control_panel.other"), "arm")
        self.assertEqual(invalid_target.status, 404)
        hass.services.async_call.assert_not_awaited()
        armed = await rest._ArgusAlarmActionView().post(request(legacy["token"], mode="away"), "arm")
        self.assertEqual(armed.status, 200)
        hass.services.async_call.assert_awaited_once_with(
            "alarm_control_panel", "alarm_arm_away", {"entity_id": panel.entity_id}, blocking=True
        )

        self.assertTrue(await mgr.async_revoke(reader["id"]))
        self.assertEqual((await status.get(request(reader["token"]))).status, 401)


if __name__ == "__main__":
    unittest.main()
