"""A network that answers what a test wants, and remembers each request. Nothing leaves this computer."""

import json
from collections.abc import Callable
from typing import Any

import httpx2

KEY = "a-false-key-for-tests"
SECRET = "Le gâteau de Zélie"


class Network:
    def __init__(
        self,
        body: object,
        status: int = 200,
        headers: dict[str, str] | None = None,
        breaks: Callable[[httpx2.Request], Exception] | None = None,
    ) -> None:
        self.body, self.status, self.headers, self.breaks = body, status, headers, breaks
        self.received: list[httpx2.Request] = []

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        self.received.append(request)
        if self.breaks:
            raise self.breaks(request)
        return httpx2.Response(self.status, json=self.body, headers=self.headers)

    def sent(self) -> Any:
        (request,) = self.received
        return json.loads(request.content)
