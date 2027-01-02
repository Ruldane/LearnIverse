"""When a source can be asked again, who writes what was seen, and who reads it."""

import asyncio
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from learniverse.adapters.postgres.connection import async_engine
from learniverse.adapters.postgres.transactions import Transactions
from learniverse.modules.sources.adapters.looks import PostgresLookDesk, PostgresLooks
from learniverse.modules.sources.domain import Look
from tests.fakes.oidc import FakeProvider
from tests.fakes.visitor import sign_in
from tests.integration.conftest import connect, url

BOTH = ["xx-guide", "xx-program"]
DIGEST = "a" * 64
COLUMBIA = "ca-bc-maths-2016"


def as_worker(database: str, statement: str, **values: object) -> Any:
    with connect("learniverse_worker", database).begin() as worker:
        return worker.execute(text(statement), values).scalar_one()


def due(database: str, *ids: str) -> Any:
    return as_worker(database, "SELECT sources.next_look(:ids)", ids=list(ids or BOTH))


def keep(database: str, id: str, sha256: str | None) -> None:
    as_worker(database, "SELECT sources.keep_look(:id, :sha256)", id=id, sha256=sha256)


def later(database: str, wait: str) -> None:
    with connect("postgres", database).begin() as admin:
        admin.execute(text("UPDATE sources.looks SET next_at = next_at - cast(:w AS interval)"), {"w": wait})


def test_each_source_is_given_once_then_left_in_peace(migrated: str) -> None:
    assert [due(migrated) for _ in range(3)] == [*BOTH, None]
    keep(migrated, "xx-guide", DIGEST)
    later(migrated, "23 hours 59 minutes")
    assert due(migrated) is None
    # After a day, the one that did not answer is asked again. The other one answered: it has a week.
    later(migrated, "1 minute")
    assert [due(migrated) for _ in range(2)] == ["xx-program", None]
    later(migrated, "5 days 23 hours 58 minutes")
    assert due(migrated, "xx-guide") is None
    later(migrated, "3 minutes")
    assert due(migrated, "xx-guide") == "xx-guide"


def test_the_one_that_waits_for_the_longest_time_comes_first(migrated: str) -> None:
    due(migrated, "xx-program")
    later(migrated, "3 days")
    due(migrated, "xx-guide")
    later(migrated, "1 day")
    assert [due(migrated) for _ in range(2)] == ["xx-program", "xx-guide"]
    later(migrated, "2 days")
    assert due(migrated, *BOTH, "xx-new") == "xx-new"


def test_nothing_to_ask_is_nothing(migrated: str) -> None:
    assert as_worker(migrated, "SELECT sources.next_look(cast(ARRAY[] AS text[]))") is None


def test_two_workers_never_ask_the_same_site_together(migrated: str) -> None:
    for _ in range(5):
        with ThreadPoolExecutor(8) as workers:
            given = list(workers.map(lambda _: due(migrated, "xx-guide"), range(8)))
        assert sorted(given, key=str) == [None] * 7 + ["xx-guide"]
        later(migrated, "1 day")


def test_what_was_seen_replaces_what_was_seen_before(migrated: str) -> None:
    async def through_the_adapters() -> list[dict[str, Look]]:
        worker = async_engine(url("learniverse_worker", migrated))
        api = async_engine(url("learniverse_app", migrated))
        desk, looks = PostgresLookDesk(Transactions(worker)), PostgresLooks(Transactions(api))
        seen = []
        try:
            assert await desk.next(["xx-guide"]) == "xx-guide"
            seen.append(await looks.all())
            for sha256 in (DIGEST, None):
                await desk.keep("xx-guide", sha256)
                seen.append(await looks.all())
            await desk.keep("nobody-asked", DIGEST)
            seen.append(await looks.all())
        finally:
            await worker.dispose()
            await api.dispose()
        return seen

    day = datetime.now(UTC).date()
    gone = {"xx-guide": Look(day, None)}
    assert asyncio.run(through_the_adapters()) == [{}, {"xx-guide": Look(day, DIGEST)}, gone, gone]


@pytest.mark.parametrize(
    "attack",
    [
        "INSERT INTO sources.looks (source_id, next_at) VALUES ('xx-guide', now())",
        "UPDATE sources.looks SET sha256 = NULL",
        "DELETE FROM sources.looks",
        "SELECT sources.next_look(ARRAY['xx-guide'])",
        "SELECT sources.keep_look('xx-guide', NULL)",
    ],
)
def test_the_api_reads_and_writes_nothing(migrated: str, attack: str) -> None:
    due(migrated)
    with (
        connect("learniverse_app", migrated).begin() as api,
        pytest.raises(DBAPIError, match="permission denied"),
    ):
        api.execute(text(attack))


@pytest.mark.parametrize("sha256", ["", "abc", "A" * 64, "a" * 65])
def test_only_a_digest_is_kept(migrated: str, sha256: str) -> None:
    due(migrated)
    with pytest.raises(DBAPIError, match="check constraint"):
        keep(migrated, "xx-guide", sha256)


@pytest.mark.parametrize("id", ["", "With Spaces", "https://example.org"])
def test_only_the_name_of_a_source_is_kept(migrated: str, id: str) -> None:
    with pytest.raises(DBAPIError, match="check constraint"):
        due(migrated, id)


def test_an_adult_reads_what_was_found(migrated: str, browser: TestClient, provider: FakeProvider) -> None:
    sign_in(browser, provider)

    def told() -> tuple[Any, set[str]]:
        sources = {one["id"]: one["since_read"] for one in browser.get("/api/v1/sources").json()}
        programs = browser.get("/api/v1/programs/compare_unit_fractions", params={"locale": "en"}).json()
        [there] = [one for one in programs if one["jurisdiction"] == "CA-BC"]
        assert {passage["source"]["since_read"] == sources[COLUMBIA] for passage in there["passages"]} == {
            True
        }
        return sources[COLUMBIA], {passage["label"] for passage in there["passages"]}

    assert told() == (None, {"found"})
    assert due(migrated, COLUMBIA) == COLUMBIA
    assert told() == (None, {"found"})
    keep(migrated, COLUMBIA, DIGEST)
    today = datetime.now(UTC).date().isoformat()
    assert told() == ({"found": "changed", "on": today}, {"to_look_at_again"})
    keep(migrated, COLUMBIA, None)
    assert told() == ({"found": "gone", "on": today}, {"to_look_at_again"})
