"""What the two actions say when the child of the session is gone."""

import asyncio
from uuid import uuid4

import pytest

from learniverse.actions.dispatcher import ActionRefused
from learniverse.kernel.access import Actor
from learniverse.kernel.errors import NoActiveProfile
from learniverse.modules.learners.actions.view_choose import ViewChooseInput, view_choose
from learniverse.modules.learners.actions.view_get import ViewGetInput, view_get
from learniverse.modules.learners.public import View, ViewWish


class NoChild:
    async def of(self, actor: Actor) -> View:
        raise NoActiveProfile

    async def choose(self, actor: Actor, wish: ViewWish) -> None:
        raise NoActiveProfile


async def ask_both() -> None:
    actor = Actor(uuid4(), uuid4())
    wish = ViewChooseInput(letters="large", one_at_a_time=True, request_id=uuid4())
    with pytest.raises(ActionRefused, match="no_active_profile"):
        await view_get(NoChild()).handler(actor, ViewGetInput())
    with pytest.raises(ActionRefused, match="no_active_profile"):
        await view_choose(NoChild()).handler(actor, wish)


def test_without_a_child_both_are_refused_with_the_same_word() -> None:
    asyncio.run(ask_both())
