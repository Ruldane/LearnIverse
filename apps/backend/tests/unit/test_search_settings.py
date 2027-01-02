"""Which search engine the API asks. A name that it does not know stops it."""

import pytest

from learniverse.entrypoints.api import search_engine


def test_the_invented_engine_is_the_only_one() -> None:
    assert search_engine({"SEARCH_ENGINE": "fixture"}).name == "fixture"


@pytest.mark.parametrize("settings", [{}, {"SEARCH_ENGINE": ""}, {"SEARCH_ENGINE": "brave"}], ids=str)
def test_another_name_stops_the_process(settings: dict[str, str]) -> None:
    with pytest.raises(SystemExit, match="SEARCH_ENGINE"):
        search_engine(settings)
