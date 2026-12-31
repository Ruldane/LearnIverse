"""One request of one child has one effect, sent again, at the same moment or after a failure."""

import asyncio
from collections.abc import Awaitable, Callable
from uuid import UUID, uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from learniverse.adapters.postgres.connection import async_engine
from learniverse.adapters.postgres.transactions import Transactions
from learniverse.kernel.access import Actor
from learniverse.kernel.errors import NoActiveProfile, RequestReused
from learniverse.modules.operations.adapters.receipts import PostgresReceipts
from tests.integration.conftest import connect, url
from tests.integration.families import Families

DONE = "SELECT body FROM notes WHERE body <> 'private' ORDER BY body"
NOTE = text("INSERT INTO public.notes (workspace_id, body) VALUES (iam.allowed_workspace(), :body)")
RECEIPT = """
    INSERT INTO ops.receipts (workspace_id, profile_id, user_id, action, request_id, asked)
    VALUES (:space, :child, :person, 'write', uuidv7(), repeat('a', 64))
"""
A, B = "a" * 64, "b" * 64
ONE = uuid4()


class Home:
    """Leo and Mia at Ana's, Zoe at Ben's. Each one can write a note once."""

    def __init__(self, database: str) -> None:
        self.families = found = Families(database)
        self.leo = Actor(found.ana, found.anas, self._child(found.anas, "Leo"))
        self.mia = Actor(found.ana, found.anas, self._child(found.anas, "Mia"))
        self.zoe = Actor(found.ben, found.bens, self._child(found.bens, "Zoe"))

    def _child(self, space: UUID, alias: str) -> UUID:
        add = "INSERT INTO learn.profiles (workspace_id, alias) VALUES (:space, :alias) RETURNING id"
        return UUID(str(self.families.admin(add, space=space, alias=alias)[0]))

    def use[Told](self, story: Callable[[Transactions, PostgresReceipts], Awaitable[Told]]) -> Told:
        async def told() -> Told:
            engine = async_engine(url("learniverse_app", self.families.database))
            begin = Transactions(engine)
            try:
                async with asyncio.timeout(20):
                    return await story(begin, PostgresReceipts(begin))
            finally:
                await engine.dispose()

        return asyncio.run(told())

    def write(self, actor: Actor, body: str, request: UUID = ONE, asked: str = A) -> str:
        async def story(begin: Transactions, receipts: PostgresReceipts) -> str:
            return await receipts.once(actor, "write", request, asked, writing(begin, actor, body))

        return self.use(story)

    def notes(self) -> list[object]:
        return self.families.admin(DONE)


def writing(begin: Transactions, actor: Actor, body: str) -> Callable[[], Awaitable[str]]:
    """Opens its own transaction, like every adapter: it must not know about receipts."""

    async def act() -> str:
        async with begin(actor) as connection:
            await connection.execute(NOTE, {"body": body})
        return f'{{"wrote": "{body}"}}'

    return act


@pytest.fixture
def home(migrated: str) -> Home:
    return Home(migrated)


def test_the_same_request_has_one_effect_and_one_answer(home: Home) -> None:
    assert home.write(home.leo, "first") == home.write(home.leo, "again") == '{"wrote": "first"}'
    assert home.notes() == ["first"]
    assert home.write(home.leo, "other", uuid4()) == '{"wrote": "other"}'


def test_two_copies_at_the_same_moment_have_one_effect(home: Home) -> None:
    async def story(begin: Transactions, receipts: PostgresReceipts) -> tuple[str, str, bool]:
        inside, go = asyncio.Event(), asyncio.Event()

        async def slow() -> str:
            inside.set()
            await go.wait()
            return await writing(begin, home.leo, "first")()

        first = asyncio.create_task(receipts.once(home.leo, "write", ONE, A, slow))
        await inside.wait()
        second = asyncio.create_task(
            receipts.once(home.leo, "write", ONE, A, writing(begin, home.leo, "second"))
        )
        waited = not (await asyncio.wait({second}, timeout=0.5))[0]
        go.set()
        return await first, await second, waited

    assert home.use(story) == ('{"wrote": "first"}', '{"wrote": "first"}', True)
    assert home.notes() == ["first"]


def test_another_content_under_the_same_identifier_changes_nothing(home: Home) -> None:
    home.write(home.leo, "first")
    with pytest.raises(RequestReused):
        home.write(home.leo, "second", asked=B)
    assert home.notes() == ["first"]


def test_children_and_actions_do_not_share_identifiers(home: Home) -> None:
    for child, body in ((home.leo, "1"), (home.mia, "2"), (home.zoe, "3")):
        assert home.write(child, body) == f'{{"wrote": "{body}"}}'

    async def another_action(begin: Transactions, receipts: PostgresReceipts) -> str:
        return await receipts.once(home.leo, "erase", ONE, B, writing(begin, home.leo, "4"))

    assert home.use(another_action) == '{"wrote": "4"}'
    assert home.notes() == ["1", "2", "3", "4"]


def test_two_adults_with_the_same_child_do_not_share_identifiers(home: Home) -> None:
    found = home.families
    join = "INSERT INTO iam.memberships (workspace_id, user_id, role) VALUES (:space, :person, 'guardian')"
    found.admin(join, space=found.anas, person=found.ben)
    home.write(home.leo, "1")
    assert home.write(Actor(found.ben, found.anas, home.leo.profile_id), "2") == '{"wrote": "2"}'


def test_a_failure_leaves_nothing_and_can_be_tried_again(home: Home) -> None:
    async def story(begin: Transactions, receipts: PostgresReceipts) -> None:
        async def broken() -> str:
            await writing(begin, home.leo, "half")()
            raise ZeroDivisionError

        await receipts.once(home.leo, "write", ONE, A, broken)

    with pytest.raises(ZeroDivisionError):
        home.use(story)
    assert home.notes() == []
    assert home.write(home.leo, "second") == '{"wrote": "second"}'


def test_an_effect_without_its_receipt_does_not_exist(home: Home) -> None:
    async def story(begin: Transactions, receipts: PostgresReceipts) -> None:
        async def talkative() -> str:
            await writing(begin, home.leo, "half")()
            return f'"{"a" * 5000}"'

        await receipts.once(home.leo, "write", ONE, A, talkative)

    with pytest.raises(DBAPIError, match="receipts_result_check"):
        home.use(story)
    assert home.notes() == []


def test_a_repeat_needs_access_again(home: Home) -> None:
    home.write(home.leo, "first")
    for nobody in (Actor(home.leo.user_id), Actor(home.leo.user_id, home.leo.workspace_id)):
        with pytest.raises(NoActiveProfile):
            home.write(nobody, "adult")
    home.families.admin("UPDATE iam.memberships SET revoked_at = now()")
    for request in (ONE, uuid4()):
        with pytest.raises(NoActiveProfile):
            home.write(home.leo, "second", request)
    assert home.notes() == ["first"]


def test_a_receipt_ends_after_a_day(home: Home) -> None:
    found = home.families
    home.write(home.leo, "1")
    home.write(home.leo, "2", uuid4())
    found.admin("UPDATE ops.receipts SET created_at = now() - interval '23 hours 59 minutes'")
    assert home.write(home.leo, "again") == '{"wrote": "1"}'
    found.admin("UPDATE ops.receipts SET created_at = now() - interval '24 hours 1 minute'")
    assert home.write(home.leo, "3") == '{"wrote": "3"}'
    assert found.admin("SELECT count(*) FROM ops.receipts") == [1]


def test_nobody_else_enters_the_transaction_of_a_change(home: Home) -> None:
    async def story(begin: Transactions, receipts: PostgresReceipts) -> None:
        await receipts.once(home.leo, "write", ONE, A, writing(begin, home.mia, "in her name"))

    with pytest.raises(RuntimeError, match="somebody else"):
        home.use(story)
    assert home.notes() == []


def test_after_a_change_transactions_are_separate_again(home: Home) -> None:
    async def story(begin: Transactions, receipts: PostgresReceipts) -> bool:
        await receipts.once(home.leo, "write", ONE, A, writing(begin, home.leo, "1"))
        async with begin(home.leo) as one, begin(home.mia) as other:
            return one is not other

    assert home.use(story)


def test_a_child_reaches_their_own_receipts_only(home: Home) -> None:
    found = home.families
    for child in (home.mia, home.zoe):
        home.write(child, "x")
    leo = (home.leo.user_id, home.leo.workspace_id, home.leo.profile_id)
    with found.api(*leo) as api:
        assert api.execute(text("SELECT count(*) FROM ops.receipts")).scalar_one() == 0
        assert api.execute(text("DELETE FROM ops.receipts")).rowcount == 0
    for other in (home.mia, home.zoe, Actor(found.ben, found.anas, home.leo.profile_id)):
        values = {"space": other.workspace_id, "child": other.profile_id, "person": other.user_id}
        with pytest.raises(DBAPIError, match="row-level security"), found.api(*leo) as api:
            api.execute(text(RECEIPT), values)


@pytest.mark.parametrize(("column", "words"), [("action", "Leo is slow"), ("asked", "Leo is slow")])
def test_no_text_about_a_child_can_enter(home: Home, column: str, words: str) -> None:
    home.write(home.leo, "1")
    with pytest.raises(DBAPIError, match=f"receipts_{column}_check"):
        home.families.admin(f"UPDATE ops.receipts SET {column} = :words", words=words)


def test_it_goes_with_the_child_and_the_account(home: Home) -> None:
    for child in (home.leo, home.zoe):
        home.write(child, "1")
    for delete, left in (
        ("learn.profiles WHERE alias = 'Leo'", 1),
        (f"iam.users WHERE id = '{home.zoe.user_id}'", 0),
    ):
        with connect("postgres", home.families.database).begin() as admin:
            admin.execute(text(f"DELETE FROM {delete}"))
        assert home.families.admin("SELECT count(*) FROM ops.receipts") == [left]
