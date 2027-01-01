"""Alerts in PostgreSQL. Nobody reads the table: a child adds by one function, the worker takes by two."""

from uuid import UUID

from sqlalchemy import text

from learniverse.kernel.access import Actor
from learniverse.kernel.errors import NoActiveProfile
from learniverse.modules.safeguarding.adapters.transactions import Begin
from learniverse.modules.safeguarding.domain import Alert, Reason

# No row for an adult, or for a profile that is out of reach.
RAISE = text("SELECT ops.raise_alert(:reason) FROM learn.profiles WHERE id = iam.acting_profile()")
NEXT = text("SELECT id, raised_at, tries FROM ops.next_alert()")
LEFT = text("SELECT ops.alert_left(:id)")


class PostgresAlerts:
    def __init__(self, begin: Begin) -> None:
        self._begin = begin

    async def keep(self, actor: Actor, reason: Reason) -> None:
        async with self._begin(actor) as connection:
            if (await connection.execute(RAISE, {"reason": reason})).one_or_none() is None:
                raise NoActiveProfile


class PostgresAlertDesk:
    def __init__(self, begin: Begin) -> None:
        self._begin = begin

    async def next(self) -> Alert | None:
        async with self._begin() as connection:
            row = (await connection.execute(NEXT)).one_or_none()
        return Alert(row.id, row.raised_at, row.tries) if row else None

    async def left(self, alert_id: UUID) -> None:
        async with self._begin() as connection:
            await connection.execute(LEFT, {"id": alert_id})
