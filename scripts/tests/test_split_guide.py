"""The master plan is split once into addressable cards."""

from pathlib import Path

import pytest

from scripts.bootstrap.split_guide import split_guide

GUIDE = """# Guide

[One](#s01) and [Two](#s02b)

<a id="s01"></a>
## 01 One

See [two](#s02b).

<a id="s02b"></a>
## 02B Two

End.
"""


def run(tmp_path: Path, text: str) -> Path:
    source = tmp_path / "guide.md"
    source.write_text(text, encoding="utf-8")
    split_guide(source, tmp_path / "v1")
    return tmp_path / "v1"


def test_one_card_per_section_plus_an_index(tmp_path: Path) -> None:
    out = run(tmp_path, GUIDE)
    assert sorted(p.name for p in out.iterdir()) == ["INDEX.md", "s01.md", "s02b.md"]


def test_internal_links_point_to_cards(tmp_path: Path) -> None:
    out = run(tmp_path, GUIDE)
    assert "[two](s02b.md)" in (out / "s01.md").read_text(encoding="utf-8")
    assert "[One](s01.md)" in (out / "INDEX.md").read_text(encoding="utf-8")


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("# No section\n", "section IDs"),
        (GUIDE + '\n<a id="s01"></a>\n', "section IDs"),
        (GUIDE + "\n[lost](#s09)\n", "s09"),
        (GUIDE + "line\n" * 401, "s02b"),
    ],
)
def test_invalid_guide_writes_nothing(tmp_path: Path, text: str, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        run(tmp_path, text)
    assert not (tmp_path / "v1").exists()


def test_existing_cards_are_never_overwritten(tmp_path: Path) -> None:
    out = run(tmp_path, GUIDE)
    (out / "s01.md").write_text("annotated", encoding="utf-8")
    with pytest.raises(FileExistsError):
        split_guide(tmp_path / "guide.md", out)
    assert (out / "s01.md").read_text(encoding="utf-8") == "annotated"
