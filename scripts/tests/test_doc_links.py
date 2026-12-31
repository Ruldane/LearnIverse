"""Relative links in Markdown files must resolve for a fresh clone."""

from pathlib import Path

import pytest

from scripts.checks.doc_links import check


def messages(root: Path, text: str) -> list[str]:
    (root / "docs" / "adr").mkdir(parents=True)
    (root / "docs" / "adr" / "one.md").write_text("# First Rule: it holds\n", encoding="utf-8")
    (root / "docs" / "page.md").write_text(text, encoding="utf-8")
    return [f.message for f in check(root, ["docs/adr/one.md", "docs/page.md"])]


@pytest.mark.parametrize(
    "text",
    [
        "[ok](adr/one.md)",
        "[ok](adr/)",
        "[ok](../docs/adr/one.md)",
        "[ok](adr/one.md#first-rule-it-holds)",
        "[ok](https://example.org/x) [mail](mailto:a@example.org)",
        "```md\n[sample](missing.md)\n```",
        "`[sample](missing.md)`",
    ],
)
def test_valid_or_out_of_scope_links(tmp_path: Path, text: str) -> None:
    assert messages(tmp_path, text) == []


@pytest.mark.parametrize(
    "text",
    [
        "[gone](missing.md)",
        "[wrong case](adr/One.md)",
        "[outside](../../elsewhere.md)",
        "[anchor](adr/one.md#second-rule)",
    ],
)
def test_broken_links(tmp_path: Path, text: str) -> None:
    assert len(messages(tmp_path, text)) == 1


def test_link_to_a_file_ignored_by_git_is_broken(tmp_path: Path) -> None:
    (tmp_path / "local.md").write_text("x", encoding="utf-8")
    (tmp_path / "page.md").write_text("[local](local.md)", encoding="utf-8")
    assert len(check(tmp_path, ["page.md"])) == 1
