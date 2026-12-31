"""What a probe or a stranger can learn from the API without signing in."""

import pytest
from fastapi.testclient import TestClient

from learniverse.entrypoints.api import create_app


def test_live_answers_with_nothing_but_its_state() -> None:
    response = TestClient(create_app()).get("/health/live")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.parametrize("path", ["/docs", "/redoc", "/openapi.json"])
def test_the_running_api_does_not_publish_its_schema(path: str) -> None:
    assert TestClient(create_app()).get(path).status_code == 404
