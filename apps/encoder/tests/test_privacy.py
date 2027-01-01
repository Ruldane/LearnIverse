"""The library of the model reports to its maker when nobody says no. See ADR 0034."""

import subprocess
import sys

READ = "from encoder.model import Model; Model().question('a')"


def test_the_library_keeps_and_sends_no_report() -> None:
    """Without a folder to keep its identifier, the library complains as soon as its reports are on."""
    settings = {"PYTHONPATH": "src", "HOME": "/proc/none"}
    done = subprocess.run(
        [sys.executable, "-c", READ], env=settings, capture_output=True, text=True, check=True
    )
    assert done.stderr == ""
