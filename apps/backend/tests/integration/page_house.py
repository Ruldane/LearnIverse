"""A family whose adult reads a page of a child, and says if it may be sent. Through HTTP."""

import asyncio
from typing import Any

from fastapi.testclient import TestClient
from sqlalchemy import text

from learniverse.adapters.postgres.connection import async_engine
from learniverse.ai.gateway.contracts import Gateway
from learniverse.entrypoints.worker import create_writer
from tests.integration.conftest import connect, url
from tests.integration.draft_house import LIMITS, Counting
from tests.integration.test_profiles import SAME_ORIGIN
from tests.integration.test_search import read

CAKE = ["Exercice 4.", "Léa partage un gâteau.", "Combien font 1/6 et 1/8 ?"]
SAID = "\n".join(CAKE)


def told(answer: Any) -> Any:
    return answer.json() if answer.is_success else (answer.status_code, answer.json()["code"])


def admin(database: str, statement: str, **values: object) -> list[Any]:
    with connect("postgres", database).begin() as connection:
        result = connection.execute(text(statement), values)
        return list(result.scalars()) if result.returns_rows else []


class PageHouse:
    def __init__(self, browser: TestClient, database: str, child: str) -> None:
        """`child` is the address of the profile."""
        self.browser, self.database, self.child = browser, database, child
        self.gateway = Counting()

    def read(self, *pages: list[str]) -> dict[str, Any]:
        """A document of this child with this text, and what an adult sends to agree to its first page."""
        document = read(self.browser, self.database, f"{self.child}/documents", *pages)
        reading = self.browser.get(f"{self.child}/documents/{document}/reading").json()["id"]
        said = "\n".join(pages[0])
        where = {"document_id": document, "reading_id": reading, "page": 0}
        return {**where, "text": said, "recipient": "fixture"}

    def pages(self) -> Any:
        return told(self.browser.get(f"{self.child}/lesson-pages"))

    def agree(self, seen: dict[str, Any], /, **over: object) -> Any:
        said = {**seen, **over}
        return told(self.browser.post(f"{self.child}/lesson-pages", json=said, headers=SAME_ORIGIN))

    def take_back(self, agreement: str) -> Any:
        return told(self.browser.delete(f"{self.child}/lesson-pages/{agreement}", headers=SAME_ORIGIN))

    def agreed(self, *lines: str) -> str:
        """A page that was read and agreed to. Its agreement."""
        answer = self.agree(self.read(list(lines or CAKE)))
        return str(answer["pages"][-1]["id"])

    def ask(self, language: str = "fr") -> Any:
        address = f"{self.child}/lesson-draft"
        return told(self.browser.post(address, json={"language": language}, headers=SAME_ORIGIN))

    def draft(self) -> Any:
        return told(self.browser.get(f"{self.child}/lesson-draft"))

    def work(self, gateway: Gateway | None = None) -> None:
        """One turn of the worker that writes lessons."""

        async def once() -> None:
            engine = async_engine(url("learniverse_worker", self.database))
            try:
                assert await create_writer(engine, gateway or self.gateway, LIMITS).once()
            finally:
                await engine.dispose()

        asyncio.run(once())

    def sent(self) -> list[list[str]]:
        """The pages of each order that left. Facts are not pages."""
        return [
            [one.text for one in order.material if one.handle.startswith("page_")]
            for order in self.gateway.received
        ]
