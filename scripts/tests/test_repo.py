"""Which paths the checks look at."""

import subprocess
from pathlib import Path

import pytest

from scripts.checks.repo import list_paths


def git(root: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True)


def test_untracked_files_are_listed_and_ignored_files_are_not(tmp_path: Path) -> None:
    git(tmp_path, "init")
    for name in ("tracked.py", "new é.py", "secret.env"):
        (tmp_path / name).write_text("x", encoding="utf-8")
    (tmp_path / ".gitignore").write_text("secret.env\n", encoding="utf-8")
    git(tmp_path, "add", "tracked.py")
    assert list_paths(tmp_path) == [".gitignore", "new é.py", "tracked.py"]


def test_failure_explains_the_worktree_case(tmp_path: Path) -> None:
    (tmp_path / ".git").write_text("gitdir: /missing/worktree\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="worktree"):
        list_paths(tmp_path)


def test_paths_can_be_supplied_by_the_host(tmp_path: Path) -> None:
    assert list_paths(tmp_path, supplied="b.py\r\na.py\n\n") == ["a.py", "b.py"]
