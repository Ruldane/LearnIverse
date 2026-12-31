"""The command line reports honestly what ran and what failed."""

from pathlib import Path

import pytest

from scripts.checks.__main__ import main


def test_a_long_file_fails_the_command(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (tmp_path / "long.py").write_text("x = 1\n" * 401, encoding="utf-8")
    assert main(["lines"], root=tmp_path, supplied="long.py") == 1
    assert "401 lines" in capsys.readouterr().out


def test_a_warning_does_not_fail_the_command(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (tmp_path / "long.py").write_text("x = 1\n" * 301, encoding="utf-8")
    assert main(["lines"], root=tmp_path, supplied="long.py") == 0
    assert "WARNING" in capsys.readouterr().out


def test_an_empty_scope_is_named(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (tmp_path / "a.md").write_text("x", encoding="utf-8")
    assert main(["boundaries"], root=tmp_path, supplied="a.md") == 0
    assert "nothing to check" in capsys.readouterr().out


def test_no_file_at_all_is_an_error(tmp_path: Path) -> None:
    assert main(["lines"], root=tmp_path, supplied="") == 1


def test_unknown_check_is_refused(tmp_path: Path) -> None:
    with pytest.raises(SystemExit):
        main(["mcp-parity"], root=tmp_path, supplied="a.md")
