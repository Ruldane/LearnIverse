"""Boundaries of the 400 line rule."""

from pathlib import Path

import pytest

from scripts.checks.file_size import MAX_BYTES, check


def write(root: Path, name: str, data: bytes) -> str:
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return name


@pytest.mark.parametrize(
    ("lines", "expected"),
    [(300, []), (301, ["warning"]), (400, ["warning"]), (401, ["error"])],
)
def test_line_count_boundaries(tmp_path: Path, lines: int, expected: list[str]) -> None:
    name = write(tmp_path, "app.py", b"x = 1\n" * lines)
    assert [f.level for f in check(tmp_path, [name])] == expected


def test_last_line_without_newline_counts(tmp_path: Path) -> None:
    name = write(tmp_path, "app.py", b"x = 1\n" * 400 + b"x = 1")
    assert [f.level for f in check(tmp_path, [name])] == ["error"]


def test_blank_lines_and_comments_count(tmp_path: Path) -> None:
    name = write(tmp_path, "app.py", b"\n" * 200 + b"# note\n" * 201)
    assert [f.level for f in check(tmp_path, [name])] == ["error"]


def test_deleted_file_is_ignored(tmp_path: Path) -> None:
    assert check(tmp_path, ["gone.py"]) == []


def test_only_exact_lockfiles_are_exempt(tmp_path: Path) -> None:
    exempt = write(tmp_path, "apps/backend/uv.lock", b"a\n" * 900)
    lookalike = write(tmp_path, "docs/uv.lock", b"a\n" * 900)
    assert [f.path for f in check(tmp_path, [exempt, lookalike])] == [lookalike]


def test_known_binary_is_accepted_and_unknown_binary_refused(tmp_path: Path) -> None:
    image = write(tmp_path, "logo.png", b"\x89PNG\x00\x00")
    blob = write(tmp_path, "tool.bin", b"MZ\x00\x00")
    assert [(f.path, f.level) for f in check(tmp_path, [image, blob])] == [(blob, "error")]


def test_source_must_be_utf8(tmp_path: Path) -> None:
    name = write(tmp_path, "app.py", "é".encode("latin-1"))
    assert "UTF-8" in check(tmp_path, [name])[0].message


def test_few_very_long_lines_are_refused(tmp_path: Path) -> None:
    name = write(tmp_path, "app.py", b"x" * (MAX_BYTES + 1))
    assert "bytes" in check(tmp_path, [name])[0].message


def test_symbolic_link_is_refused(tmp_path: Path) -> None:
    write(tmp_path, "real.py", b"x = 1\n")
    (tmp_path / "link.py").symlink_to("real.py")
    assert "symbolic link" in check(tmp_path, ["link.py"])[0].message
