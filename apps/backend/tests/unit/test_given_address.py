"""What an adult types or pastes as an address, before it is kept. The fetcher decides the rest."""

import pytest

from learniverse.modules.ingest.public import given_address


@pytest.mark.parametrize(
    ("typed", "kept"),
    [
        ("https://school.example/a?b=1", "https://school.example/a?b=1"),
        ("  https://school.example/a \n", "https://school.example/a"),
        ("HTTP://school.example", "HTTP://school.example"),
        ("https://school.example/a#where-i-was", "https://school.example/a"),
        ("https://école.example/été", "https://école.example/été"),
        ("https://school.example/@teacher", "https://school.example/@teacher"),
    ],
)
def test_an_address_is_kept_as_it_was_given(typed: str, kept: str) -> None:
    assert given_address(typed) == kept


@pytest.mark.parametrize(
    "typed",
    [
        "", "school.example", "ftp://school.example/a", "javascript:alert(1)", "https://", "https:///a",
        # A password is never kept.
        "https://me:secret@school.example/", "https://me@school.example/",
        "https://school.example/a\nb", "https://school.example/a\u202eb", "https://[school",
        "https://school.example/" + "a" * 2000,
    ],
)  # fmt: skip
def test_anything_else_is_refused(typed: str) -> None:
    with pytest.raises(ValueError, match="not an address") as refusal:
        given_address(typed)
    assert "secret" not in str(refusal.value)
