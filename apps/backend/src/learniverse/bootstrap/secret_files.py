"""A secret is a file with one line. It is read once, at the start, and is never in a setting or a message."""

import re
from collections.abc import Mapping
from pathlib import Path


def secret(environment: Mapping[str, str], name: str) -> str:
    """Stop the process when it is not there or does not look like one."""
    path = environment.get(name)
    if not path:
        raise SystemExit(f"Missing setting: {name}")
    try:
        said = Path(path).read_bytes().decode("ascii").strip()
    except (OSError, UnicodeDecodeError):
        said = ""
    if not re.fullmatch(r"[!-~]{32,}", said):
        raise SystemExit(f"{path} is not one line of 32 characters or more, or cannot be read.") from None
    return said
