"""A family with one child for each language, and another with the same pages. Everything is invented."""

import asyncio
import json
import re
from dataclasses import dataclass
from pathlib import Path

from fastapi.testclient import TestClient
from tests.fakes.oidc import FakeProvider
from tests.fakes.visitor import sign_in
from tests.integration.conftest import url
from tests.integration.test_profiles import add, open_family
from tests.integration.test_search import read

from learniverse.adapters.postgres.connection import async_engine
from learniverse.entrypoints.worker import create_reader_of_meaning
from learniverse.modules.retrieval.public import Encoder

LANGUAGES = ("en", "fr", "es", "ar")
KINDS = ("remembered", "mixed", "question")


@dataclass(frozen=True)
class School:
    """The pages of one language, all in one document: page 3 is the fourth of the file."""

    language: str
    documents: str
    document: str
    texts: list[list[str]]
    asked: dict[str, list[str]]
    nothing: list[str]


def lines(page: str) -> list[str]:
    """One sentence on each line, as on a sheet."""
    return re.split(r"(?<=[.?!؟]) ", page)


def open_school(browser: TestClient, provider: FakeProvider, database: str, encoder: Encoder) -> list[School]:
    for subject in ("another-family", "this-family"):
        browser.cookies.clear()
        sign_in(browser, provider, subject)
        profiles = open_family(browser)
        school = [_child(browser, database, profiles, language) for language in LANGUAGES]
    asyncio.run(_understand(database, encoder))
    return school


def _child(browser: TestClient, database: str, profiles: str, language: str) -> School:
    told = json.loads(Path(f"/school/{language}.json").read_text(encoding="utf-8"))
    documents = f"{profiles}/{add(browser, profiles, language)}/documents"
    texts = [lines(page["page"]) for page in told["pages"]]
    document = read(browser, database, documents, *texts)
    asked = {kind: [page[kind] for page in told["pages"]] for kind in KINDS}
    return School(language, documents, document, texts, asked, told["nothing"])


def keep(
    browser: TestClient, database: str, near: School, encoder: Encoder, alias: str, pages: list[list[str]]
) -> School:
    """Other pages, for a new child of the same family."""
    profiles = near.documents.split("/profiles/")[0] + "/profiles"
    documents = f"{profiles}/{add(browser, profiles, alias)}/documents"
    document = read(browser, database, documents, *pages)
    asyncio.run(_understand(database, encoder))
    return School(near.language, documents, document, pages, {}, [])


async def _understand(database: str, encoder: Encoder) -> None:
    engine = async_engine(url("learniverse_worker", database))
    try:
        while await create_reader_of_meaning(engine, encoder).once():
            pass
    finally:
        await engine.dispose()
