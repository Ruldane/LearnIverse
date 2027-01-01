"""Which provider answers is decided by who runs the application, before anybody asks."""

import pytest

from learniverse.entrypoints.gateway import provider


def test_the_invented_provider_is_the_first_one() -> None:
    assert provider({"AI_PROVIDER": "fixture"}).name == "fixture"


@pytest.mark.parametrize("name", ["anthropic", "openai", "", "FIXTURE", "other"])
def test_another_name_stops_the_process(name: str) -> None:
    with pytest.raises(SystemExit, match="AI_PROVIDER"):
        provider({"AI_PROVIDER": name})


def test_silence_is_not_a_choice() -> None:
    with pytest.raises(SystemExit, match="AI_PROVIDER"):
        provider({})
