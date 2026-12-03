"""Read-only release preflight; publishing is handled by GitHub Actions."""
from pathlib import Path
import json
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    manifest = json.loads((ROOT / "custom_components/argus/manifest.json").read_text())
    package = json.loads((ROOT / "package.json").read_text())
    version = manifest["version"]
    const = (ROOT / "custom_components/argus/const.py").read_text()
    match = re.search(r'^VERSION = "([^"]+)"$', const, re.M)
    if package["version"] != version or not match or match.group(1) != version:
        raise SystemExit("Version mismatch: manifest, package.json and const.py")
    if not (ROOT / "docs" / f"RELEASE_NOTES_{version}.md").is_file():
        raise SystemExit("Missing release notes")
    if f"## [{version}]" not in (ROOT / "CHANGELOG.md").read_text():
        raise SystemExit("Missing changelog entry")
    status = subprocess.run(["git", "status", "--porcelain"], cwd=ROOT, check=True, capture_output=True, text=True)
    if status.stdout.strip():
        raise SystemExit("Working tree is not clean; review changes before release")
    print(f"Version {version}: preflight passed. Run CI before creating a release tag manually.")


if __name__ == "__main__":
    main()
