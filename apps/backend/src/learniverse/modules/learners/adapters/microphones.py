"""What adults allow with the microphone, in PostgreSQL. It hides the rows of others, so no query has one."""

from typing import Any
from uuid import UUID

from sqlalchemy import RowMapping, text

from learniverse.kernel.access import Actor
from learniverse.kernel.errors import NoActiveProfile
from learniverse.modules.learners.adapters.transactions import Begin
from learniverse.modules.learners.domain import Allows, Microphone, MicrophoneChoice

# Two choices for one child come one after the other. It ends with the transaction.
ONE_AT_A_TIME = text("""
    SELECT pg_advisory_xact_lock(hashtextextended('learn.microphone_choices ' || id, 0))
    FROM learn.profiles WHERE id = :child AND iam.acting_profile() IS NULL
""")
# A child reads none of these rows, and would look like somebody for whom nobody chose.
OF = """
    SELECT child.id AS profile_id, coalesce(last.allows, 'nothing') AS allows, last.by_me, last.chosen_at
    FROM learn.profiles AS child LEFT JOIN LATERAL (
        SELECT allows, chosen_by IS NOT DISTINCT FROM iam.actor() AS by_me, chosen_at
        FROM learn.microphone_choices WHERE profile_id = child.id ORDER BY id DESC LIMIT 1
    ) AS last ON true
    WHERE iam.acting_profile() IS NULL
"""
ALL = text(f"{OF} ORDER BY child.id")
ONE = text(f"{OF} AND child.id = :child")
CHOOSE = text("""
    INSERT INTO learn.microphone_choices (workspace_id, profile_id, allows)
    SELECT workspace_id, id, :allows FROM learn.profiles WHERE id = :child
""")
# No row for an adult, or for a profile that is out of reach.
MINE = text("SELECT learn.microphone_allows() FROM learn.profiles WHERE id = iam.acting_profile()")


class PostgresMicrophones:
    def __init__(self, begin: Begin) -> None:
        self._begin = begin

    async def of(self, actor: Actor) -> list[Microphone]:
        async with self._begin(actor) as connection:
            return [_microphone(row) for row in (await connection.execute(ALL)).mappings()]

    async def choose(self, actor: Actor, profile_id: UUID, allows: Allows) -> Microphone | None:
        child: dict[str, Any] = {"child": profile_id}
        async with self._begin(actor) as connection:
            await connection.execute(ONE_AT_A_TIME, child)
            row = (await connection.execute(ONE, child)).mappings().one_or_none()
            if row is not None and row["allows"] != allows:
                await connection.execute(CHOOSE, {**child, "allows": allows})
                row = (await connection.execute(ONE, child)).mappings().one()
            return _microphone(row) if row is not None else None

    async def mine(self, actor: Actor) -> Allows:
        async with self._begin(actor) as connection:
            allows: Allows | None = (await connection.execute(MINE)).scalar_one_or_none()
        if allows is None:
            raise NoActiveProfile
        return allows


def _microphone(row: RowMapping) -> Microphone:
    last = MicrophoneChoice(row["by_me"], row["chosen_at"]) if row["chosen_at"] else None
    return Microphone(row["profile_id"], row["allows"], last)
