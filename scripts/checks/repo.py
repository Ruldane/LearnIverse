"""Access to the repository shared by every check."""

import subprocess
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

Level = Literal["error", "warning"]

GIT_HELP = (
    "Cannot list files with Git. In a linked worktree, the container cannot see the main "
    "repository. Send the list from the host instead:\n"
    "  git -c core.quotepath=off ls-files -co --exclude-standard"
    " | docker compose run --rm -T checks all --paths-from-stdin"
)


@dataclass(frozen=True)
class Finding:
    path: str
    level: Level
    message: str

    def __str__(self) -> str:
        return f"{self.level.upper()} {self.path}: {self.message}"


def error(path: str, message: str) -> Finding:
    return Finding(path, "error", message)


def warning(path: str, message: str) -> Finding:
    return Finding(path, "warning", message)


def list_paths(root: Path, supplied: str | None = None) -> list[str]:
    """Return tracked and new files, sorted. Files ignored by Git are left out."""
    if supplied is not None:
        return sorted({line.strip() for line in supplied.splitlines() if line.strip()})
    command = ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"]
    result = subprocess.run(command, cwd=root, capture_output=True, check=False)
    if result.returncode != 0:
        raise SystemExit(f"{GIT_HELP}\n{result.stderr.decode(errors='replace')}")
    return sorted({name for name in result.stdout.decode("utf-8").split("\0") if name})


def has_errors(findings: Iterable[Finding]) -> bool:
    return any(finding.level == "error" for finding in findings)
