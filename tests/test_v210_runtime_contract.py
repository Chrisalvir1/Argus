from pathlib import Path
import sys
try:
    import tomllib
except ImportError:
    pass
import unittest

ROOT = Path(__file__).resolve().parents[1]


class TestV210RuntimeContract(unittest.TestCase):
    @unittest.skipIf("tomllib" not in globals(), "Requires Python 3.11+")
    def test_python_pin_is_in_the_supported_range(self):
        pin = tuple(map(int, (ROOT / ".python-version").read_text().strip().split(".")))
        self.assertGreaterEqual(len(pin), 2)
        self.assertTrue((3, 14) <= pin[:2] < (3, 16))
        project = tomllib.loads((ROOT / "pyproject.toml").read_text())
        self.assertEqual(project["project"]["requires-python"], ">=3.14,<3.16")
        for workflow in ("validate.yml", "release.yml"):
            source = (ROOT / ".github" / "workflows" / workflow).read_text()
            if workflow == "release.yml":
                self.assertIn("python-version-file: '.python-version'", source)
            else:
                self.assertIn("python-version: ${{ matrix.python }}", source)
                self.assertIn("python: ['3.14.10']", source)
            self.assertIn("homeassistant==2026.11.3", source)
            self.assertIn("(3, 14, 0) <= sys.version_info < (3, 16, 0)", source)

    def test_node_26_and_typescript_rc_are_enforced(self):
        package = (ROOT / "package.json").read_text()
        self.assertTrue('"typescript":"7.1.1-rc"' in package or '"typescript": "7.1.1-rc"' in package)
        for workflow in ("validate.yml", "release.yml"):
            source = (ROOT / ".github" / "workflows" / workflow).read_text()
            pin = (ROOT / ".node-version").read_text().strip()
            self.assertEqual(pin, (ROOT / ".nvmrc").read_text().strip())
            self.assertTrue(pin.startswith("26."))
            self.assertIn(f"node-version: '{pin}'", source)
            self.assertIn("Version 7.1.1-rc", source)

    def test_ecmascript_2026_strict_contract(self):
        tsconfig = (ROOT / "tsconfig.json").read_text()
        self.assertIn('"target": "ES2026"', tsconfig)
        import json
        options = json.loads(tsconfig)["compilerOptions"]
        self.assertEqual(options["lib"], ["ES2026", "DOM", "DOM.Iterable"])
        self.assertTrue(options["noUnusedLocals"])
        self.assertTrue(options["noUnusedParameters"])
        self.assertIn("target: 'es2026'", (ROOT / "vite.config.ts").read_text())
        self.assertIn('"strict": true', tsconfig)
        self.assertIn('"noImplicitAny": true', tsconfig)
        self.assertIn('"allowJs": false', tsconfig)

    def test_typed_websocket_contract_has_security_commands(self):
        source = (ROOT / "src" / "core" / "websocket.ts").read_text()
        for command in (
            "argus/dashboard",
            "argus/login_bootstrap",
            "argus/perform_alarm_action",
            "argus/update_master_pin",
            "argus/verify_access_pin",
        ):
            self.assertIn(command, source)
        self.assertNotIn(":any", source.replace(" ", ""))


if __name__ == "__main__":
    unittest.main()
