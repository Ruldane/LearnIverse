"""Which school program a child follows: said by an adult of the family, and read by nobody else."""

import re
from typing import Any
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from httpx2 import Response
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError, IntegrityError

from tests.fakes.oidc import FakeProvider
from tests.fakes.visitor import LOGOUT, sign_in
from tests.integration.families import Families
from tests.integration.test_profiles import SAME_ORIGIN, add, enter, open_family

GRADES = "/api/v1/grades"


@pytest.fixture
def profiles(browser: TestClient, provider: FakeProvider) -> str:
    sign_in(browser, provider)
    return open_family(browser)


@pytest.fixture
def leo(browser: TestClient, profiles: str) -> str:
    return f"{profiles}/{add(browser, profiles, 'Leo')}"


def write(
    browser: TestClient, child: str, follows: object, after: str | None = None, subject: str = "mathematics"
) -> Response:
    sent = {"follows": follows, "after": after}
    return browser.put(f"{child}/programs/{subject}", json=sent, headers=SAME_ORIGIN)


def erase(browser: TestClient, child: str) -> Response:
    return browser.delete(f"{child}/programs/mathematics", headers=SAME_ORIGIN)


def read(browser: TestClient, child: str) -> list[tuple[str, str]]:
    return [(one["subject"], one["follows"]) for one in browser.get(f"{child}/programs").json()]


def refusal(answer: Response) -> tuple[int, str]:
    return answer.status_code, answer.json()["code"]


def test_an_adult_reads_the_grades_and_nobody_else(browser: TestClient, provider: FakeProvider) -> None:
    assert browser.get(GRADES).status_code == 401
    sign_in(browser, provider)
    first = browser.get(GRADES).json()[0]
    assert first == {"id": "fr-ce1", "jurisdiction": "FR", "language": "fr", "name": "CE1"}
    family = open_family(browser)
    enter(browser, family, add(browser, family, "Leo"))
    assert refusal(browser.get(GRADES)) == (403, "adult_only")


def test_each_child_has_their_own_answer(
    browser: TestClient, provider: FakeProvider, profiles: str, leo: str
) -> None:
    mia = f"{profiles}/{add(browser, profiles, 'Mia')}"
    assert read(browser, leo) == []
    assert write(browser, leo, "fr-ce1").status_code == 200
    write(browser, mia, "unknown")
    browser.post(LOGOUT, headers=SAME_ORIGIN)
    sign_in(browser, provider)
    assert read(browser, leo) == [("mathematics", "fr-ce1")]
    assert read(browser, mia) == [("mathematics", "unknown")]
    assert erase(browser, leo).status_code == 204
    assert erase(browser, leo).status_code == 204
    assert (read(browser, leo), read(browser, mia)) == ([], [("mathematics", "unknown")])


def test_a_change_has_its_own_day(browser: TestClient, leo: str, migrated: str) -> None:
    first = write(browser, leo, "fr-ce1").json()
    base = Families(migrated)
    today = base.admin("SELECT (now() AT TIME ZONE 'UTC')::date")
    assert first["said_on"] == str(today[0])
    base.admin("UPDATE learn.followed_programs SET said_on = '2026-01-01'")
    assert browser.get(f"{leo}/programs").json()[0]["said_on"] == "2026-01-01"
    # The same answer said again the year after is a new answer.
    again = write(browser, leo, "fr-ce1", after=first["version"]).json()
    assert (again["said_on"], again["version"] != first["version"]) == (str(today[0]), True)


def test_a_change_made_elsewhere_is_never_erased_without_knowing(browser: TestClient, leo: str) -> None:
    first = write(browser, leo, "fr-ce1").json()["version"]
    second = write(browser, leo, "gb-eng-year-3", after=first).json()["version"]
    for after in (first, None, str(uuid4())):
        assert refusal(write(browser, leo, "fr-cm2", after=after)) == (409, "program_changed")
    assert read(browser, leo) == [("mathematics", "gb-eng-year-3")]
    # The answer of the server was lost, and the page sends the same thing again.
    assert write(browser, leo, "gb-eng-year-3", after=first).json()["version"] == second
    erase(browser, leo)
    assert refusal(write(browser, leo, "fr-ce1", after=second)) == (409, "program_changed")


def test_the_version_of_one_child_never_changes_another(browser: TestClient, profiles: str, leo: str) -> None:
    mia = f"{profiles}/{add(browser, profiles, 'Mia')}"
    write(browser, leo, "fr-ce1")
    of_mia = write(browser, mia, "fr-cm2").json()["version"]
    assert refusal(write(browser, leo, "unknown", after=of_mia)) == (409, "program_changed")
    assert (read(browser, leo), read(browser, mia)) == (
        [("mathematics", "fr-ce1")],
        [("mathematics", "fr-cm2")],
    )


@pytest.mark.parametrize("answer", ["unknown", "not_listed", "ca-bc-mathematics-k"])
def test_an_adult_may_not_know_or_not_find(browser: TestClient, leo: str, answer: str) -> None:
    assert write(browser, leo, answer).json()["follows"] == answer


def test_only_what_is_in_the_list_can_enter(browser: TestClient, leo: str) -> None:
    assert refusal(write(browser, leo, "us-ca-grade-3")) == (422, "no_such_grade")
    for wrong in ("He goes to the school of the park", "", 3, None):
        refused = write(browser, leo, wrong)
        assert refused.status_code == 422
        assert "park" not in refused.text
    assert refusal(write(browser, leo, "fr-ce1", subject="science")) == (422, "invalid_request")
    assert read(browser, leo) == []


def test_a_child_neither_reads_nor_writes_it(browser: TestClient, profiles: str) -> None:
    child = add(browser, profiles, "Leo")
    leo = f"{profiles}/{child}"
    write(browser, leo, "fr-ce1")
    enter(browser, profiles, child)
    for answer in (browser.get(f"{leo}/programs"), write(browser, leo, "fr-cm2"), erase(browser, leo)):
        assert refusal(answer) == (403, "adult_only")


def test_a_child_who_is_not_in_this_family_does_not_exist(browser: TestClient, profiles: str) -> None:
    child = add(browser, profiles, "Leo")
    elsewhere = profiles.replace(profiles.split("/")[4], str(uuid4()))
    for place in (f"{profiles}/{uuid4()}", f"{elsewhere}/{child}"):
        answers = (browser.get(f"{place}/programs"), write(browser, place, "fr-ce1"), erase(browser, place))
        for answer in answers:
            assert refusal(answer) == (404, "no_such_profile")


IDENTIFIER = re.compile(r"[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}")
SEEN = "SELECT profile_id FROM learn.followed_programs"
WRITE = """
    INSERT INTO learn.followed_programs (workspace_id, profile_id, subject, follows)
    VALUES (:space, :child, 'mathematics', 'fr-ce1') RETURNING profile_id
"""


class TestTheDatabaseAlone:
    @pytest.fixture
    def families(self, migrated: str) -> Families:
        found = Families(migrated)
        new = "INSERT INTO learn.profiles (workspace_id, alias) VALUES (:space, 'x') RETURNING id"
        self.leo, self.zoe, self.mia = (
            UUID(str(found.admin(new.replace("'x'", f"'{name}'"), space=space)[0]))
            for name, space in (("leo", found.anas), ("zoe", found.bens), ("mia", found.anas))
        )
        for space, child in ((found.anas, self.leo), (found.bens, self.zoe)):
            found.admin(WRITE, space=space, child=child)
        return found

    def test_only_an_adult_of_the_family_reaches_it(self, families: Families) -> None:
        ana, ben, anas, bens = families.ana, families.ben, families.anas, families.bens
        with families.api(ana, anas) as adult:
            assert list(adult.execute(text(SEEN)).scalars()) == [self.leo]
        nobodies: list[tuple[UUID, ...]] = [
            (),
            (ana,),
            (ana, bens),
            (ben, anas),
            (ana, anas, self.leo),
            (ana, anas, self.mia),
        ]
        for nobody in nobodies:
            with families.api(*nobody) as api:
                assert api.execute(text(SEEN)).all() == []
                change = text("UPDATE learn.followed_programs SET follows = 'unknown'")
                assert api.execute(change).rowcount == 0
                assert api.execute(text("DELETE FROM learn.followed_programs")).rowcount == 0

    def test_nobody_writes_for_another_family_or_as_a_child(self, families: Families) -> None:
        ana, anas, bens = families.ana, families.anas, families.bens
        attacks: list[tuple[tuple[UUID, ...], UUID, UUID]] = [
            ((ana, anas), bens, self.zoe),
            ((ana, bens), bens, self.zoe),
            ((ana, anas, self.mia), anas, self.mia),
        ]
        for actor, space, child in attacks:
            with pytest.raises(DBAPIError, match="row-level security"), families.api(*actor) as api:
                api.execute(text(WRITE), {"space": space, "child": child})
        with pytest.raises(IntegrityError, match="foreign key"), families.api(ana, anas) as api:
            api.execute(text(WRITE), {"space": anas, "child": self.zoe})

    @pytest.mark.parametrize("column", ["workspace_id", "profile_id", "subject"])
    def test_an_answer_never_moves_to_another_child(self, families: Families, column: str) -> None:
        with (
            pytest.raises(DBAPIError, match="permission denied"),
            families.api(families.ana, families.anas) as api,
        ):
            api.execute(text(f"UPDATE learn.followed_programs SET {column} = {column}"))

    @pytest.mark.parametrize("change", ["follows = 'School of the park'", "follows = ''", "subject = 'A b'"])
    def test_the_table_refuses_a_sentence_too(self, families: Families, change: str) -> None:
        with pytest.raises(IntegrityError, match="check constraint"):
            families.admin(f"UPDATE learn.followed_programs SET {change}")

    def test_the_answer_goes_with_the_child(self, families: Families) -> None:
        families.admin("DELETE FROM learn.profiles WHERE id = :leo", leo=self.leo)
        assert families.admin(SEEN) == [self.zoe]


def test_nothing_about_the_program_leaves_with_an_answer_about_the_child(
    browser: TestClient, profiles: str
) -> None:
    child = add(browser, profiles, "Leo")
    write(browser, f"{profiles}/{child}", "fr-ce1")
    enter(browser, profiles, child)
    seen: list[Any] = [browser.get("/api/v1/me").text]
    asked = browser.post("/api/v1/actions/profile_get", json={}, headers=SAME_ORIGIN)
    assert asked.status_code == 200
    assert "ce1" not in written_by_us("".join([*seen, asked.text]).lower())


def written_by_us(answer: str) -> str:
    """An identifier is made at random, and can hold the three letters of a grade. Every one goes."""
    return IDENTIFIER.sub("", answer)


def test_an_identifier_is_not_read_as_a_grade() -> None:
    # The first one is the identifier that stopped a run on GitHub.
    said = '{"id":"01a2d541-ce1a-7b24-af28-a0eea7e45ceb","follows":"fr-ce1"}'
    assert written_by_us(said) == '{"id":"","follows":"fr-ce1"}'
