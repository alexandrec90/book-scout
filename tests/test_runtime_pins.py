"""Every file that pins the Python runtime names the version `.devkit.toml` does.

No updater moves these: Dependabot is told to leave the base image's Python alone, and
nothing reads the workflows' `python-version`. One left behind tests a different
interpreter from the one that ships, and nothing else goes red over it.
"""

import re
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
PINS = {
    "Dockerfile": r"^FROM python:(\d+\.\d+)",
    ".github/workflows/pr-gate.yml": r'^\s*python-version: "([\d.]+)"',
    ".github/workflows/nightly.yml": r'^\s*python-version: "([\d.]+)"',
    ".github/actions/setup-python-env/action.yml": r'^\s*default: "([\d.]+)"',
    "CLAUDE.md": r"^\| Language \| Python ([\d.]+) \|",
}


@pytest.mark.parametrize("path", PINS)
def test_every_python_pin_is_the_projects(path):
    manifest = tomllib.loads((ROOT / ".devkit.toml").read_text(encoding="utf-8"))
    found = re.findall(PINS[path], (ROOT / path).read_text(encoding="utf-8"), re.M)
    assert found, f"{path} no longer pins Python where this test looks"
    assert set(found) == {manifest["python"]["version"]}
