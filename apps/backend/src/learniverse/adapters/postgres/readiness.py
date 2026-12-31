"""Can this process serve requests with this database?"""

import asyncio
import logging

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncEngine

from learniverse.adapters.postgres.migrations import latest_revision

TIMEOUT_S = 1.5
log = logging.getLogger(__name__)


async def schema_is_ready(engine: AsyncEngine) -> bool:
    """True when the schema is at least the one of this code.

    A newer schema is accepted: migrations stay compatible with the previous release, see ADR 0006.
    """
    try:
        async with asyncio.timeout(TIMEOUT_S), engine.connect() as connection:
            query = text("SELECT version_num FROM ops.alembic_version")
            revision = (await connection.execute(query)).scalar_one_or_none()
    except (SQLAlchemyError, OSError) as error:
        # Only the kind of error: the full text names hosts and roles.
        log.warning("database not ready: %s", type(error).__name__)
        return False
    if revision is None or revision < latest_revision():
        log.warning("database not ready: schema %s, expected %s", revision, latest_revision())
        return False
    return True
