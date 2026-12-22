"""The frontend's Node tests (test/*.test.mjs), run by pytest.

- test/i18n-race.test.mjs: the translations loader (scripts/i18n-split.mjs). A language file loads after the cards
  are built: every card and editor configured so far is redrawn once it is in, attached to the page or not, and a
  file that fails to load is fetched again.
- test/scene.test.mjs: the header scene of each tab, from the data, by day and by night.
- test/charter.test.mjs: no filled button in the panel (ha-* charter), and every language with the English keys.
"""

import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


@pytest.mark.skipif(shutil.which("node") is None, reason="needs Node.js")
def test_frontend_node_tests() -> None:
    """Run the frontend's Node tests."""
    run = subprocess.run(
        [
            "node",
            "--test",
            "test/i18n-race.test.mjs",
            "test/charter.test.mjs",
            "test/available.test.mjs",
            "test/scene.test.mjs",
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert run.returncode == 0, run.stdout + run.stderr
