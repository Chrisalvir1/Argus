"""Tests for permanent and timed sensor bypass inside Argus zones."""
from __future__ import annotations

import importlib.util
from pathlib import Path
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("argus_zones", ROOT / "custom_components/argus/zones.py")
ZONES = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(ZONES)


class ZoneBypassTests(unittest.TestCase):
    def test_permanent_zone_bypass_projects_into_mode_bypassed_sensors(self):
        zones = ZONES.sanitize_zones([
            {
                "id": "zone-1",
                "number": 1,
                "area": "Entrada",
                "modes": ["home", "away"],
                "entity_ids": ["binary_sensor.puerta", "binary_sensor.ventana"],
                "sensor_settings": {
                    "binary_sensor.puerta": {
                        "condition": "open",
                        "delay": 0,
                        "delay_unit": "seconds",
                        "bypassed": True,
                        "bypass_duration": 0,
                        "bypass_unit": "minutes",
                    }
                },
            }
        ])
        modes = ZONES.project_zone_modes({}, [], zones)
        home = modes["home"]
        self.assertEqual(home["bypassed_sensors"], ["binary_sensor.puerta"])
        self.assertTrue(ZONES.is_sensor_bypassed(home, "binary_sensor.puerta"))
        self.assertFalse(ZONES.is_sensor_bypassed(home, "binary_sensor.ventana"))

    def test_timed_zone_bypass_expires_automatically(self):
        now = time.time()
        zones = ZONES.sanitize_zones([
            {
                "id": "zone-1",
                "number": 1,
                "area": "Patio",
                "modes": ["night"],
                "entity_ids": ["binary_sensor.porton"],
                "sensor_settings": {
                    "binary_sensor.porton": {
                        "condition": "open",
                        "delay": 0,
                        "delay_unit": "seconds",
                        "bypassed": True,
                        "bypass_until": now + 300,
                        "bypass_duration": 5,
                        "bypass_unit": "minutes",
                    }
                },
            }
        ])
        modes = ZONES.project_zone_modes({}, [], zones)
        night = modes["night"]
        self.assertTrue(ZONES.is_sensor_bypassed(night, "binary_sensor.porton", now=now + 100))
        self.assertFalse(ZONES.is_sensor_bypassed(night, "binary_sensor.porton", now=now + 301))


if __name__ == "__main__":
    unittest.main()
