"""Which provider answers is decided by who runs the application, before anybody asks."""

from pathlib import Path

import pytest
from tests.fakes.network import KEY as FALSE_KEY

from learniverse.adapters.providers.anthropic import AnthropicProvider
from learniverse.bootstrap.secret_files import secret
from learniverse.entrypoints.gateway import provider

LONG = FALSE_KEY * 3


@pytest.fixture
def anthropic(tmp_path: Path) -> dict[str, str]:
    (tmp_path / "key").write_text(f"{LONG}\n", encoding="utf-8")
    return {
        "AI_PROVIDER": "anthropic",
        "ANTHROPIC_MODEL": "claude-opus-5-6",
        "ANTHROPIC_API_KEY_FILE": str(tmp_path / "key"),
    }


def test_the_invented_provider_is_the_first_one() -> None:
    assert provider({"AI_PROVIDER": "fixture"}).name == "fixture"


@pytest.mark.parametrize("name", ["openai", "", "FIXTURE", "Anthropic", "other"])
def test_another_name_stops_the_process(name: str) -> None:
    with pytest.raises(SystemExit, match="AI_PROVIDER"):
        provider({"AI_PROVIDER": name})


def test_silence_is_not_a_choice() -> None:
    with pytest.raises(SystemExit, match="AI_PROVIDER"):
        provider({})


def test_anthropic_takes_its_key_from_a_file(anthropic: dict[str, str]) -> None:
    made = provider({**anthropic, "ANTHROPIC_API_KEY": "another-key"})
    assert isinstance(made, AnthropicProvider)
    assert (made.model, made._client.api_key) == ("claude-opus-5-6", LONG)


@pytest.mark.parametrize("model", [None, "", "claude-opus-latest", "gpt-6.3-astra"])
def test_a_model_that_was_not_tried_stops_the_process(anthropic: dict[str, str], model: str | None) -> None:
    del anthropic["ANTHROPIC_MODEL"]
    with pytest.raises(SystemExit, match="ANTHROPIC_MODEL"):
        provider(anthropic if model is None else {**anthropic, "ANTHROPIC_MODEL": model})


def test_a_key_that_is_not_there_stops_the_process(anthropic: dict[str, str]) -> None:
    del anthropic["ANTHROPIC_API_KEY_FILE"]
    with pytest.raises(SystemExit, match="ANTHROPIC_API_KEY_FILE"):
        provider(anthropic)


def test_a_secret_is_one_long_line(tmp_path: Path) -> None:
    (tmp_path / "one").write_bytes(b"  " + b"a" * 32 + b"\r\n")
    assert secret({"ONE_FILE": str(tmp_path / "one")}, "ONE_FILE") == "a" * 32


@pytest.mark.parametrize(
    "content",
    [
        b"",
        b"\n",
        b"zelie" * 6 + b"a",
        b"zelie" * 8 + b"\n" + b"zelie" * 8,
        b"zelie " * 8,
        "zélie".encode() * 8,
        b"zelie" * 8 + b"\x00",
        b"zelie" * 8 + b"\xff",
    ],
)
def test_what_is_not_a_secret_is_named_by_its_file_only(tmp_path: Path, content: bytes) -> None:
    (tmp_path / "one").write_bytes(content)
    with pytest.raises(SystemExit) as stopped:
        secret({"ONE_FILE": str(tmp_path / "one")}, "ONE_FILE")
    assert str(tmp_path / "one") in str(stopped.value)
    assert "elie" not in str(stopped.value)
    assert stopped.value.__suppress_context__, "a trace would show the content"


def test_a_file_that_is_not_there_is_named(tmp_path: Path) -> None:
    with pytest.raises(SystemExit, match="nothing-here"):
        secret({"ONE_FILE": str(tmp_path / "nothing-here")}, "ONE_FILE")
