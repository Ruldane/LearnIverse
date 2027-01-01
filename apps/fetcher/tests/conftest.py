from collections.abc import Iterator

import pytest

from tests.site import Site, invented


@pytest.fixture
def site() -> Iterator[Site]:
    with invented() as site:
        yield site
