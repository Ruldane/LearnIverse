"""What a probe or a stranger can learn from the API without signing in."""

import pytest
from fastapi.testclient import TestClient

from learniverse.entrypoints.api import create_app


def client(*, ready: bool = True) -> TestClient:
    async def is_ready() -> bool:
        return ready

    return TestClient(create_app(is_ready))


def test_live_answers_with_nothing_but_its_state_even_without_database() -> None:
    response = client(ready=False).get("/health/live")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.parametrize(("ready", "code", "status"), [(True, 200, "ok"), (False, 503, "unavailable")])
def test_ready_follows_the_dependencies_and_gives_no_detail(ready: bool, code: int, status: str) -> None:
    response = client(ready=ready).get("/health/ready")

    assert response.status_code == code
    assert response.json() == {"status": status}


@pytest.mark.parametrize("path", ["/docs", "/redoc", "/openapi.json"])
def test_the_running_api_does_not_publish_its_schema(path: str) -> None:
    assert client().get(path).status_code == 404
