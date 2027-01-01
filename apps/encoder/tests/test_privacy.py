"""The library of the model reports to its maker when nobody says no. See ADR 0034."""

import subprocess
import sys

READ = "from encoder.model import Model; Model().question('a')"


def test_the_library_keeps_and_sends_no_report() -> None:
    assert "telemetry" not in _said(READ)


def test_the_test_above_would_see_a_report() -> None:
    """The library is read before the switch. The day it says nothing here, look for another proof."""
    assert "telemetry" in _said(f"import onnxruntime; {READ}")


def _said(code: str) -> str:
    """Without a folder to keep its identifier, the library complains as soon as its reports are on."""
    settings = {"PYTHONPATH": "src", "HOME": "/proc/none"}
    done = subprocess.run(
        [sys.executable, "-c", code], env=settings, capture_output=True, text=True, check=True
    )
    return done.stderr.lower()
