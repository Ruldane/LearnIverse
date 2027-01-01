"""Gives the meaning of a text as numbers."""

import os

# ONNX Runtime sends reports of use to its maker unless this is set before it is read (its file Privacy.md).
# This process has no way out either. This is the second lock.
os.environ["ORT_DISABLE_TELEMETRY"] = "1"
