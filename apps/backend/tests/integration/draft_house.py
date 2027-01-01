"""Two families whose adults ask for lessons, with the real worker and the invented provider."""

import asyncio
from collections.abc import Callable
from uuid import UUID

from sqlalchemy import text

from learniverse.adapters.postgres.connection import async_engine
from learniverse.adapters.postgres.transactions import Transactions
from learniverse.adapters.providers.fixture import FixtureProvider
from learniverse.ai.gateway.budgets import Accounts
from learniverse.ai.gateway.contracts import Answer, Gateway, Order
from learniverse.ai.gateway.contracts import Unavailable as Away
from learniverse.ai.gateway.doorkeeper import PURPOSES, Doorkeeper
from learniverse.ai.writer.drafting import drafting
from learniverse.ai.writer.writing import Writer
from learniverse.entrypoints.worker import create_writer
from learniverse.kernel.access import Actor
from learniverse.kernel.language import Language
from learniverse.modules.lessons.adapters.draft_desk import KIND, PostgresDraftDesk
from learniverse.modules.lessons.adapters.drafts import PostgresDrafts
from learniverse.modules.lessons.adapters.facts import WrittenFacts
from learniverse.modules.lessons.public import Draft
from learniverse.modules.operations.adapters.calls import PostgresCalls
from learniverse.modules.operations.public import Job, SpendingLimits
from tests.integration.conftest import url
from tests.integration.families import Families

LIMITS = SpendingLimits(family=300_000, everybody=1_000_000)
NOW = "UPDATE ops.jobs SET due_at = now()"
CALLS = "SELECT prompt || ' ' || outcome FROM ops.model_calls ORDER BY id"
OPEN = text("SELECT language, pace, first_help, pages FROM content.open_draft(:job, :attempt)")
WRITE = text("SELECT content.keep_draft(:job, cast(:lesson AS jsonb), 'fake/1', 'writer/1.1.0') = 'written'")
FINISH = text("SELECT ops.finish_job(:job, :attempt)")
BRIEF = """
    INSERT INTO learn.briefs (workspace_id, profile_id, subject, pace, first_help, minutes)
    SELECT workspace_id, id, :subject, :pace, 'picture', 20 FROM learn.profiles WHERE id = :child
"""


class Counting:
    """The invented provider behind the real rules, and what it received."""

    def __init__(self) -> None:
        self.inside = Doorkeeper(FixtureProvider(), PURPOSES)
        self.received: list[Order] = []
        self.away = False
        self.during: Callable[[], object] = list

    async def ask(self, order: Order) -> Answer:
        if self.away:
            reason = Away(reason="gateway_down")
            return Answer(request_id=order.request_id, provider="none", model="none", outcome=reason)
        self.received.append(order)
        self.during()
        return await self.inside.ask(order)


class House:
    """Ana has two children, Leo and Zoe. Ben has one."""

    def __init__(self, families: Families) -> None:
        self.families = families
        self.leo, self.zoe = self._child(families.anas, "Leo"), self._child(families.anas, "Zoe")
        self.bens_child = self._child(families.bens, "Max")
        self.ana = Actor(families.ana, families.anas)
        self.gateway = Counting()

    def _child(self, space: UUID, alias: str) -> UUID:
        add = "INSERT INTO learn.profiles (workspace_id, alias) VALUES (:space, :alias) RETURNING id"
        [child] = self.families.admin(add, space=space, alias=alias)
        assert isinstance(child, UUID)
        return child

    def ask(
        self, child: UUID | None = None, language: Language = "fr", who: Actor | None = None
    ) -> Draft | None:
        return self._drafts(lambda drafts: drafts.ask(who or self.ana, child or self.leo, language))

    def last(self, child: UUID | None = None, who: Actor | None = None) -> Draft | None:
        return self._drafts(lambda drafts: drafts.last(who or self.ana, child or self.leo))

    def _drafts(self, use: Callable[..., object]) -> Draft | None:
        async def told() -> object:
            engine = async_engine(url("learniverse_app", self.families.database))
            try:
                return await use(PostgresDrafts(Transactions(engine), "fixture"))  # type: ignore[misc]
            finally:
                await engine.dispose()

        found = asyncio.run(told())
        assert found is None or isinstance(found, Draft)
        return found

    def work(self, limits: SpendingLimits = LIMITS, gateway: Gateway | None = None) -> bool:
        """One turn of the real loop, with the role of the worker."""

        async def once() -> bool:
            engine = async_engine(url("learniverse_worker", self.families.database))
            try:
                return await create_writer(engine, gateway or self.gateway, limits).once()
            finally:
                await engine.dispose()

        return asyncio.run(once())

    def die_after_the_answer(self) -> None:
        """A worker that takes the job, asks the model, and never comes back to write."""

        async def half() -> None:
            engine = async_engine(url("learniverse_worker", self.families.database))
            begin = Transactions(engine)
            accounts = Accounts(self.gateway, PostgresCalls(begin, LIMITS))
            try:
                await drafting(PostgresDraftDesk(begin), WrittenFacts(), accounts, Writer())(self.claim())
            finally:
                await engine.dispose()

        asyncio.run(half())

    def claim(self) -> Job:
        with self.families.worker() as worker:
            row = worker.execute(text("SELECT * FROM ops.claim_job(:kinds, 60)"), {"kinds": [KIND]}).one()
        who = Actor(row.user_id, row.workspace_id, row.profile_id)
        return Job(row.id, who, row.kind, row.target, row.attempt)
