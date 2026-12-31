"""The child that the assistants of an adult act for. PostgreSQL lets nobody else choose."""

from uuid import UUID

from sqlalchemy import text

from learniverse.kernel.access import Actor
from learniverse.modules.identity.adapters.transactions import Begin
from learniverse.modules.identity.domain import AssistantToken, Refused

OPEN = text("""
    INSERT INTO iam.assistants AS opened (user_id, workspace_id, profile_id)
    VALUES (:user_id, :workspace_id, :profile_id)
    ON CONFLICT (user_id) DO UPDATE
    SET workspace_id = excluded.workspace_id, profile_id = excluded.profile_id, opened_at = now()
    WHERE opened.profile_id <> excluded.profile_id
""")
CLOSE = text("DELETE FROM iam.assistants")
OPENED = text("SELECT profile_id FROM iam.assistants")
WHO = text("SELECT id, status FROM iam.users WHERE issuer = :issuer AND subject = :subject")
# A token says its second, not its fraction: one made in the same second as the choice is too old.
CHILD = text("""
    SELECT workspace_id, profile_id, opened_at < CAST(:issued_at AS timestamptz) AS chosen_before
    FROM iam.assistants
""")


class PostgresAssistants:
    def __init__(self, begin: Begin) -> None:
        self._begin = begin

    async def open_to(self, actor: Actor, profile_id: UUID) -> None:
        place = {"user_id": actor.user_id, "workspace_id": actor.workspace_id, "profile_id": profile_id}
        async with self._begin(actor) as connection:
            await connection.execute(OPEN, place)

    async def close(self, actor: Actor) -> None:
        async with self._begin(actor) as connection:
            await connection.execute(CLOSE)

    async def profile_of(self, actor: Actor) -> UUID | None:
        async with self._begin(actor) as connection:
            return (await connection.execute(OPENED)).scalar_one_or_none()

    async def child_for(self, token: AssistantToken) -> Actor | None:
        async with self._begin() as connection:
            who = {"issuer": token.issuer, "subject": token.subject}
            person = (await connection.execute(WHO, who)).one_or_none()
        if person is None:
            return None
        if person.status != "active":
            raise Refused("the account is disabled")
        async with self._begin(Actor(person.id)) as connection:
            child = (await connection.execute(CHILD, {"issued_at": token.issued_at})).one_or_none()
        if child is None:
            return None
        if not child.chosen_before:
            raise Refused("token: older than the choice of the child")
        return Actor(person.id, child.workspace_id, child.profile_id, by_assistant=True)
