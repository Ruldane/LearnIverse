"""What an adult said can end, wait, or go back to what it was."""

from typing import Any
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from tests.fakes.oidc import FakeProvider
from tests.integration.families import Families
from tests.integration.test_briefs import CHALLENGE, REPAIR, WRITE, write
from tests.integration.test_first_activity import ask
from tests.integration.test_lesson_records import family
from tests.integration.test_lesson_start import scene
from tests.integration.test_lessons import rows, start
from tests.integration.test_profiles import SAME_ORIGIN, add, enter
from tests.integration.test_skill_memory import day

__all__ = ["family"]
STEADY = {**CHALLENGE, "pace": "steady"}
FORMER = "SELECT pace FROM learn.former_briefs"


def read(browser: TestClient, child: str, subject: str = "mathematics") -> dict[str, Any]:
    [found] = [one for one in browser.get(f"{child}/briefs").json() if one["subject"] == subject]
    return dict(found)


def before(brief: dict[str, Any]) -> list[str]:
    return [one["pace"] for one in brief["before"]]


@pytest.mark.parametrize(
    ("days", "paused", "counts"),
    [(None, False, True), (0, False, True), (-1, False, False), (9, True, False)],
)
def test_only_what_counts_is_used(
    browser: TestClient, family: str, migrated: str, days: int | None, paused: bool, counts: bool
) -> None:
    leo = add(browser, family, "Leo")
    until = None if days is None else day(migrated, days)
    said = write(browser, f"{family}/{leo}", {**CHALLENGE, "until": until, "paused": paused}).json()
    assert (said["until"], said["paused"], said["counts"]) == (until, paused, counts)
    assert read(browser, f"{family}/{leo}") == said
    enter(browser, family, leo)
    assert scene(start(browser)) == ("pizzas" if counts else "strips")
    assert ("675" in ask(browser)["statement"]) is counts


def test_a_pause_keeps_the_answers_and_is_not_a_change_of_them(browser: TestClient, family: str) -> None:
    leo = f"{family}/{add(browser, family, 'Leo')}"
    first = write(browser, leo, CHALLENGE).json()
    science = write(browser, leo, CHALLENGE, subject="science").json()
    waits = write(browser, leo, {**CHALLENGE, "paused": True}, after=first["version"]).json()
    assert (waits["pace"], waits["counts"], waits["before"]) == ("accelerate", False, [])
    late = write(browser, leo, {**CHALLENGE, "until": "2030-01-01"}, after=first["version"])
    assert (late.status_code, late.json()["code"]) == (409, "brief_changed")
    again = write(browser, leo, {**CHALLENGE, "until": "2999-01-01"}, after=waits["version"]).json()
    assert (again["counts"], again["until"], again["before"]) == (True, "2999-01-01", [])
    assert read(browser, leo, "science") == science


def test_what_was_replaced_can_be_put_back(browser: TestClient, family: str, migrated: str) -> None:
    leo, mia = (f"{family}/{add(browser, family, alias)}" for alias in ("Leo", "Mia"))
    said = write(browser, leo, CHALLENGE).json()
    other = write(browser, mia, STEADY).json()
    write(browser, mia, REPAIR, after=other["version"])
    science = write(browser, leo, REPAIR, subject="science").json()
    write(browser, leo, STEADY, after=science["version"], subject="science")
    for answers, left in ((REPAIR, ["accelerate"]), (STEADY, ["rebuild", "accelerate"])):
        said = write(browser, leo, answers, after=said["version"]).json()
        assert before(said) == left
    old = said["before"][1]
    assert old == {**CHALLENGE, "replaced_on": day(migrated, 0)}
    back = {word: old[word] for word in CHALLENGE}
    said = write(browser, leo, back, after=said["version"]).json()
    assert (said["pace"], before(said)) == ("accelerate", ["steady", "rebuild"]), "never twice the same"
    assert read(browser, leo) == said
    assert before(read(browser, mia)) == ["steady"]
    assert before(read(browser, leo, "science")) == ["rebuild"]


def test_five_are_kept_and_an_erasure_takes_them_all(browser: TestClient, family: str, migrated: str) -> None:
    leo = f"{family}/{add(browser, family, 'Leo')}"
    said = write(browser, leo, CHALLENGE).json()
    for pace in ("rebuild", "steady"):
        for minutes in (10, 20, 30):
            answers = {**CHALLENGE, "pace": pace, "minutes": minutes}
            said = write(browser, leo, answers, after=said["version"]).json()
    assert [(one["pace"], one["minutes"]) for one in said["before"]] == [
        ("steady", 20),
        ("steady", 10),
        ("rebuild", 30),
        ("rebuild", 20),
        ("rebuild", 10),
    ]
    assert len(rows(migrated, FORMER)) == 5
    back = {**CHALLENGE, "pace": "rebuild", "minutes": 30}
    said = write(browser, leo, back, after=said["version"]).json()
    assert [(one["pace"], one["minutes"]) for one in said["before"]] == [
        ("steady", 30),
        ("steady", 20),
        ("steady", 10),
        ("rebuild", 20),
        ("rebuild", 10),
    ], "putting one back makes none of the others disappear"
    browser.delete(f"{leo}/briefs/mathematics", headers=SAME_ORIGIN)
    assert rows(migrated, FORMER) == []
    assert write(browser, leo, REPAIR).json()["before"] == []


def test_a_child_reads_nothing_of_it(browser: TestClient, provider: FakeProvider, family: str) -> None:
    child = add(browser, family, "Leo")
    said = write(browser, f"{family}/{child}", CHALLENGE).json()
    write(browser, f"{family}/{child}", REPAIR, after=said["version"])
    enter(browser, family, child)
    assert browser.get(f"{family}/{child}/briefs").json()["code"] == "adult_only"


class TestTheTableAlone:
    def test_only_an_adult_of_the_family_reads_the_past_and_nobody_writes_it(self, migrated: str) -> None:
        families = Families(migrated)
        ana, ben, anas, bens = families.ana, families.ben, families.anas, families.bens
        add_one = "INSERT INTO learn.profiles (workspace_id, alias) VALUES (:space, 'x') RETURNING id"
        leo, zoe = (UUID(str(families.admin(add_one, space=space)[0])) for space in (anas, bens))
        for space, child in ((anas, leo), (bens, zoe)):
            families.admin(WRITE, space=space, child=child, subject="science", minutes=15)
        for who in ((ana, anas), (ben, bens)):
            with families.api(*who) as adult:
                adult.execute(text("UPDATE learn.briefs SET pace = 'rebuild', version = uuidv7()"))
        with families.api(ana, anas) as adult:
            assert adult.execute(text("SELECT profile_id FROM learn.former_briefs")).scalars().all() == [leo]
        for nobody in ((), (ana,), (ana, bens), (ben, anas), (ana, anas, leo)):
            with families.api(*nobody) as api:
                assert api.execute(text(FORMER)).all() == []
        for change in (
            "INSERT INTO learn.former_briefs SELECT * FROM learn.former_briefs",
            "UPDATE learn.former_briefs SET pace = 'accelerate'",
            "DELETE FROM learn.former_briefs",
        ):
            with pytest.raises(DBAPIError, match="permission denied"), families.api(ana, anas) as api:
                api.execute(text(change))
