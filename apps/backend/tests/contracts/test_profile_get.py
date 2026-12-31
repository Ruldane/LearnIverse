"""`profile_get` alone, over a repository that shows every child to everybody."""

import asyncio
from uuid import UUID

import pytest

from learniverse.actions.dispatcher import ActionRefused, Caller, Dispatcher
from learniverse.bootstrap.catalog import create_catalog
from learniverse.kernel.access import Actor
from learniverse.modules.learners.public import Profile
from tests.fakes.actions import Receipts, Trace
from tests.fakes.chosen import SameTeacher
from tests.fakes.profiles import LEO, MIA, EveryProfile
from tests.fakes.starts import SameStart

ADULT, SPACE = UUID(int=8), UUID(int=9)


def get(actor: Actor, **raw: object) -> dict[str, object]:
    dispatcher = Dispatcher(create_catalog(EveryProfile(), SameStart(), SameTeacher()), Trace(), Receipts())
    caller = Caller(actor, frozenset({"profile:read"}), "http")
    return asyncio.run(dispatcher.invoke(caller, "profile_get", raw)).model_dump()


@pytest.mark.parametrize("child", [LEO, MIA])
def test_only_the_child_of_the_session_is_returned(child: Profile) -> None:
    assert get(Actor(ADULT, SPACE, child.id)) == {"alias": child.alias}


@pytest.mark.parametrize(
    "actor",
    [Actor(ADULT), Actor(ADULT, SPACE), Actor(ADULT, SPACE, UUID(int=3))],
    ids=["adult", "space", "gone"],
)
def test_without_an_active_profile_nothing_is_returned(actor: Actor) -> None:
    with pytest.raises(ActionRefused) as refused:
        get(actor)
    assert refused.value.code == "no_active_profile"


@pytest.mark.parametrize("field", ["profile_id", "workspace_id", "actor_id", "user_id"])
def test_a_caller_cannot_choose_who_is_read(field: str) -> None:
    with pytest.raises(ActionRefused) as refused:
        get(Actor(ADULT, SPACE, LEO.id), **{field: str(MIA.id)})
    assert refused.value.code == "invalid_input"
