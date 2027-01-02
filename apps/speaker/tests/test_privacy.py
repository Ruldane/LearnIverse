"""The library of the model reports to its maker when nobody says no. See ADR 0034."""

import os
import subprocess

from speaker.voice import COMMAND, SETTINGS


def _said(settings: dict[str, str]) -> str:
    """Without a folder to keep its identifier, the library complains as soon as its reports are on."""
    done = subprocess.run(
        [*COMMAND, "-m", "/voices/en.onnx", "-f", "-", "--", "one"],
        env={"PATH": os.environ["PATH"], **settings, "HOME": "/proc/none"},
        capture_output=True,
        check=True,
    )
    return done.stderr.decode().lower()


def test_the_program_keeps_and_sends_no_report() -> None:
    assert "telemetry" not in _said(SETTINGS)


def test_the_test_above_would_see_a_report() -> None:
    """The day the library says nothing here, look for another proof."""
    assert "telemetry" in _said({})
