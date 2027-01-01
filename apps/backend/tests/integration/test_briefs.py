"""What an adult says about how a child learns: theirs to read, change and erase, never the child's."""

from concurrent.futures import ThreadPoolExecutor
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

CHALLENGE = {"pace": "accelerate", "first_help": "question", "minutes": 15}
REPAIR = {"pace": "rebuild", "first_help": "picture", "minutes": 10}


@pytest.fixture
def profiles(browser: TestClient, provider: FakeProvider) -> str:
    sign_in(browser, provider)
    return open_family(browser)


def write(
    browser: TestClient,
    child: str,
    answers: dict[str, Any],
    after: str | None = None,
    subject: str = "mathematics",
) -> Response:
    sent = {**answers, "after": after}
    return browser.put(f"{child}/briefs/{subject}", json=sent, headers=SAME_ORIGIN)


def read(browser: TestClient, child: str) -> dict[str, dict[str, Any]]:
    """The three answers of one child, by subject."""
    found = {brief.pop("subject"): brief for brief in browser.get(f"{child}/briefs").json()}
    assert all(UUID(brief["version"]) for brief in found.values())
    return {subject: {word: brief[word] for word in CHALLENGE} for subject, brief in found.items()}


def refusal(answer: Response) -> tuple[int, str]:
    return answer.status_code, answer.json()["code"]


def test_each_subject_of_each_child_has_its_own_answers(
    browser: TestClient, provider: FakeProvider, profiles: str
) -> None:
    leo, mia = (f"{profiles}/{add(browser, profiles, alias)}" for alias in ("Leo", "Mia"))
    assert read(browser, leo) == {}
    assert write(browser, leo, CHALLENGE).status_code == 200
    write(browser, leo, REPAIR, subject="foreign_language")
    write(browser, mia, REPAIR)
    browser.post(LOGOUT, headers=SAME_ORIGIN)
    sign_in(browser, provider)
    assert read(browser, leo) == {"foreign_language": REPAIR, "mathematics": CHALLENGE}
    assert read(browser, mia) == {"mathematics": REPAIR}


def test_a_change_made_elsewhere_is_never_erased_without_knowing(browser: TestClient, profiles: str) -> None:
    leo = f"{profiles}/{add(browser, profiles, 'Leo')}"
    first = write(browser, leo, CHALLENGE).json()["version"]
    second = write(browser, leo, REPAIR, after=first).json()["version"]
    assert first != second
    for after in (first, None, str(uuid4())):
        late = write(browser, leo, {**CHALLENGE, "minutes": 30}, after=after)
        assert refusal(late) == (409, "brief_changed")
    assert read(browser, leo) == {"mathematics": REPAIR}
    # The answer of the server was lost, and the page sends the same thing again.
    assert write(browser, leo, REPAIR, after=first).json()["version"] == second


def test_a_change_or_an_erasure_touches_one_subject_of_one_child(browser: TestClient, profiles: str) -> None:
    leo, mia = (f"{profiles}/{add(browser, profiles, alias)}" for alias in ("Leo", "Mia"))
    write(browser, leo, CHALLENGE)
    others = [
        write(browser, leo, REPAIR, subject="science").json()["version"],
        write(browser, mia, REPAIR).json()["version"],
    ]
    for version in others:
        mistaken = write(browser, leo, {**CHALLENGE, "minutes": 30}, after=version)
        assert refusal(mistaken) == (409, "brief_changed")
    assert read(browser, leo) == {"mathematics": CHALLENGE, "science": REPAIR}
    assert read(browser, mia) == {"mathematics": REPAIR}
    browser.delete(f"{leo}/briefs/mathematics", headers=SAME_ORIGIN)
    assert read(browser, leo) == {"science": REPAIR}
    assert read(browser, mia) == {"mathematics": REPAIR}


def test_two_pages_at_once_leave_one_answer(browser: TestClient, profiles: str) -> None:
    leo = f"{profiles}/{add(browser, profiles, 'Leo')}"
    with ThreadPoolExecutor(4) as pool:
        times = [10, 15, 20, 30]
        sent = list(pool.map(lambda minutes: write(browser, leo, {**REPAIR, "minutes": minutes}), times))
    assert sorted(answer.status_code for answer in sent) == [200, 409, 409, 409]


def test_an_erased_answer_is_gone_and_an_old_page_does_not_bring_it_back(
    browser: TestClient, profiles: str, migrated: str
) -> None:
    leo = f"{profiles}/{add(browser, profiles, 'Leo')}"
    before = write(browser, leo, CHALLENGE).json()["version"]
    write(browser, leo, REPAIR, subject="science")
    for _ in range(2):
        erased = browser.delete(f"{leo}/briefs/mathematics", headers=SAME_ORIGIN)
        assert erased.status_code == 204
    assert read(browser, leo) == {"science": REPAIR}
    assert refusal(write(browser, leo, CHALLENGE, after=before)) == (409, "brief_changed")


@pytest.mark.parametrize(
    "wrong",
    [{"pace": "He is slow"}, {"first_help": ""}, {"minutes": 11}, {"minutes": "15"}, {"note": "He is ill"}],
    ids=str,
)
def test_no_text_about_a_child_can_enter(browser: TestClient, profiles: str, wrong: dict[str, Any]) -> None:
    leo = f"{profiles}/{add(browser, profiles, 'Leo')}"
    refused = write(browser, leo, {**CHALLENGE, **wrong})
    assert refusal(refused) == (422, "invalid_request")
    assert "He is" not in refused.text
    assert refusal(write(browser, leo, CHALLENGE, subject="private words")) == (422, "invalid_request")
    assert read(browser, leo) == {}


def test_a_child_neither_reads_nor_writes_them(browser: TestClient, profiles: str) -> None:
    child = add(browser, profiles, "Leo")
    leo = f"{profiles}/{child}"
    write(browser, leo, REPAIR)
    enter(browser, profiles, child)
    erase = browser.delete(f"{leo}/briefs/mathematics", headers=SAME_ORIGIN)
    for answer in (browser.get(f"{leo}/briefs"), write(browser, leo, CHALLENGE), erase):
        assert refusal(answer) == (403, "adult_only")


def test_a_child_who_is_not_in_this_family_does_not_exist(browser: TestClient, profiles: str) -> None:
    child = add(browser, profiles, "Leo")
    elsewhere = profiles.replace(profiles.split("/")[4], str(uuid4()))
    for place in (f"{profiles}/{uuid4()}", f"{elsewhere}/{child}"):
        erase = browser.delete(f"{place}/briefs/mathematics", headers=SAME_ORIGIN)
        for answer in (browser.get(f"{place}/briefs"), write(browser, place, CHALLENGE), erase):
            assert refusal(answer) == (404, "no_such_profile")


SEEN = "SELECT profile_id FROM learn.briefs"
WRITE = """
    INSERT INTO learn.briefs (workspace_id, profile_id, subject, pace, first_help, minutes)
    VALUES (:space, :child, :subject, 'steady', 'example', :minutes) RETURNING profile_id
"""


class TestTheDatabaseAlone:
    @pytest.fixture
    def families(self, migrated: str) -> Families:
        found = Families(migrated)
        add = "INSERT INTO learn.profiles (workspace_id, alias) VALUES (:space, 'x') RETURNING id"
        self.leo, self.zoe = (
            UUID(str(found.admin(add, space=space)[0])) for space in (found.anas, found.bens)
        )
        for space, child in ((found.anas, self.leo), (found.bens, self.zoe)):
            found.admin(WRITE, space=space, child=child, subject="science", minutes=15)
        return found

    def test_only_an_adult_of_the_family_reaches_them(self, families: Families) -> None:
        ana, ben, anas, bens = families.ana, families.ben, families.anas, families.bens
        with families.api(ana, anas) as adult:
            assert list(adult.execute(text(SEEN)).scalars()) == [self.leo]
        nobodies: list[tuple[UUID, ...]] = [
            (),
            (ana,),
            (ana, bens),
            (ben, anas),
            (ana, anas, self.leo),
            (ana, bens, self.zoe),
        ]
        for nobody in nobodies:
            with families.api(*nobody) as api:
                assert api.execute(text(SEEN)).all() == []
                assert api.execute(text("UPDATE learn.briefs SET minutes = 5")).rowcount == 0
                assert api.execute(text("DELETE FROM learn.briefs")).rowcount == 0

    def test_nobody_writes_for_another_family_or_as_a_child(self, families: Families) -> None:
        ana, anas, bens = families.ana, families.anas, families.bens
        attacks: list[tuple[tuple[UUID, ...], UUID, UUID]] = [
            ((ana, anas), bens, self.zoe),
            ((ana, bens), bens, self.zoe),
            ((ana, anas, self.leo), anas, self.leo),
        ]
        for actor, space, child in attacks:
            values = {"space": space, "child": child, "subject": "mathematics", "minutes": 15}
            with pytest.raises(DBAPIError, match="row-level security"), families.api(*actor) as api:
                api.execute(text(WRITE), values)
        # A child of another family, under the name of one's own.
        values = {"space": anas, "child": self.zoe, "subject": "mathematics", "minutes": 15}
        with pytest.raises(IntegrityError, match="foreign key"), families.api(ana, anas) as api:
            api.execute(text(WRITE), values)

    @pytest.mark.parametrize(
        "change", ["profile_id = profile_id", "subject = 'art'", "workspace_id = workspace_id"]
    )
    def test_an_answer_never_moves_to_another_child(self, families: Families, change: str) -> None:
        with (
            pytest.raises(DBAPIError, match="permission denied"),
            families.api(families.ana, families.anas) as api,
        ):
            api.execute(text(f"UPDATE learn.briefs SET {change}"))

    @pytest.mark.parametrize(
        "change", ["pace = 'He is slow'", "first_help = 'x'", "minutes = 0", "subject = 'He is ill'"]
    )
    def test_the_table_refuses_a_text_too(self, families: Families, change: str) -> None:
        with pytest.raises(IntegrityError, match="check constraint"):
            families.admin(f"UPDATE learn.briefs SET {change}")

    def test_the_answers_go_with_the_child(self, families: Families) -> None:
        families.admin("DELETE FROM learn.profiles WHERE id = :leo", leo=self.leo)
        assert families.admin(SEEN) == [self.zoe]
