"""What the two actions say when the child of the session is gone."""

import asyncio
from uuid import uuid4

import pytest

from learniverse.actions.dispatcher import ActionRefused
from learniverse.kernel.access import Actor
from learniverse.kernel.errors import NoActiveProfile
from learniverse.modules.learners.actions.world_choose import WorldChooseInput, world_choose
from learniverse.modules.learners.actions.world_get import WorldGetInput, world_get
from learniverse.modules.learners.public import World


class NoChild:
    async def of(self, actor: Actor) -> str | None:
        raise NoActiveProfile

    async def choose(self, actor: Actor, world: World) -> None:
        raise NoActiveProfile


async def ask_both() -> None:
    actor = Actor(uuid4(), uuid4())
    with pytest.raises(ActionRefused, match="no_active_profile"):
        await world_get(NoChild()).handler(actor, WorldGetInput())
    with pytest.raises(ActionRefused, match="no_active_profile"):
        await world_choose(NoChild()).handler(actor, WorldChooseInput(world="harbour", request_id=uuid4()))


def test_without_a_child_both_are_refused_with_the_same_word() -> None:
    asyncio.run(ask_both())
