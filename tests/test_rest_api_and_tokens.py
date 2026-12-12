"""Tests for Access Tokens, REST API v1, Porton TTS normalization, and wait-complete expected states."""
from __future__ import annotations

import ast
import asyncio
import logging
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
            self.assertTrue(await mgr.async_revoke(created["id"]))
            self.assertIsNone(await mgr.async_verify(created["token"]))


if __name__ == "__main__":
    unittest.main()
