"""How a process finds its database, and what it says when a setting is missing."""

from pathlib import Path

import pytest

from learniverse.adapters.postgres.connection import database_url


def settings(folder: Path, password: str = "p@ss/word\n") -> dict[str, str]:
    file = folder / "password"
    file.write_text(password, encoding="utf-8")
    return {"DATABASE_HOST": "postgres", "DATABASE_USER": "someone", "DATABASE_PASSWORD_FILE": str(file)}


def test_the_password_comes_from_its_file_and_is_hidden_when_printed(tmp_path: Path) -> None:
    url = database_url(settings(tmp_path))

    assert (url.host, url.username, url.password) == ("postgres", "someone", "p@ss/word")
    assert "p@ss" not in f"{url} {url!r}"


@pytest.mark.parametrize("name", ["DATABASE_HOST", "DATABASE_USER", "DATABASE_PASSWORD_FILE"])
def test_a_missing_setting_is_named(tmp_path: Path, name: str) -> None:
    incomplete = settings(tmp_path)
    del incomplete[name]

    with pytest.raises(SystemExit, match=name):
        database_url(incomplete)


def test_an_empty_password_file_is_refused(tmp_path: Path) -> None:
    with pytest.raises(SystemExit, match="empty"):
        database_url(settings(tmp_path, password="\n"))
