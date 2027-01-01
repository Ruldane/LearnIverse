"""Drafts in PostgreSQL, for the adults who ask. It hides them from children and from other families."""

from uuid import UUID

from pydantic import TypeAdapter
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

from learniverse.kernel.access import Actor
from learniverse.kernel.language import Language
from learniverse.modules.lessons.adapters.draft_desk import KIND
from learniverse.modules.lessons.adapters.transactions import Begin
from learniverse.modules.lessons.domain import Decision, Draft

# Two adults who ask together ask one after the other. It ends with the transaction.
ONE_AT_A_TIME = text("SELECT pg_advisory_xact_lock(hashtextextended('content.lesson_drafts ' || :child, 0))")
# A lesson was written, or the job says where it is. Between two attempts there is no failure yet.
LAST = text("""
    SELECT draft.id, draft.language, draft.asked_at, draft.lesson, draft.model, draft.prompt, draft.decision,
           cardinality(draft.agreements) AS pages,
           (SELECT coalesce(jsonb_object_agg(yes.id, yes.text), '{}')
            FROM content.page_agreements AS yes
            WHERE yes.workspace_id = draft.workspace_id AND yes.id = ANY (draft.agreements)) AS page_texts,
           CASE WHEN draft.lesson IS NULL THEN coalesce(job.state, 'failed') ELSE 'completed' END AS state,
           CASE WHEN draft.lesson IS NULL AND coalesce(job.state, 'failed') = 'failed'
                THEN coalesce(job.failure, 'worker_lost') END AS failure
    FROM content.lesson_drafts AS draft
    LEFT JOIN LATERAL ops.job_state(draft.job_id) AS job ON true
    WHERE draft.profile_id = :profile_id
    ORDER BY draft.id DESC LIMIT 1
""")
# The pages are those to which an adult agrees at this moment. A later yes is for the next lesson.
# A child sees their own profile, so this says by itself that only an adult asks.
ASK = text("""
    WITH new AS (SELECT uuidv7() AS id)
    INSERT INTO content.lesson_drafts
        (workspace_id, id, profile_id, job_id, language, pace, first_help, agreements)
    SELECT profile.workspace_id, new.id, profile.id, ops.ask_job(:kind, new.id),
           :language, brief.pace, brief.first_help, ARRAY(
               SELECT yes.id FROM content.page_agreements AS yes
               WHERE yes.workspace_id = profile.workspace_id AND yes.profile_id = profile.id
                 AND yes.taken_back_at IS NULL AND yes.recipient = :recipient
                 AND yes.text = search.text_of(yes.workspace_id, yes.reading_id, yes.page)
               ORDER BY yes.id
           )
    FROM new, learn.profiles AS profile
    LEFT JOIN learn.briefs AS brief ON brief.workspace_id = profile.workspace_id
        AND brief.profile_id = profile.id AND brief.subject = 'mathematics'
        AND learn.counts(brief.until, brief.paused)
    WHERE profile.id = :profile_id AND iam.acting_profile() IS NULL
""")
# A refusal is final, and only a refused draft is ever replaced: a late click brings none back.
# Said twice, it is the same decision.
DECIDE = text("""
    UPDATE content.lesson_drafts AS draft SET decision = :decision,
           decided_at = CASE WHEN draft.decision = :decision THEN draft.decided_at ELSE now() END
    WHERE draft.id = :draft_id AND draft.profile_id = :profile_id AND draft.lesson IS NOT NULL
      AND (draft.decision IS NULL OR draft.decision = :decision OR :decision = 'refused')
""")
TOLD = TypeAdapter(Draft)


class PostgresDrafts:
    def __init__(self, begin: Begin, recipient: str) -> None:
        """`recipient`: the provider that would receive a page today."""
        self._begin, self._recipient = begin, recipient

    async def ask(self, actor: Actor, profile_id: UUID, language: Language) -> Draft | None:
        """The one that is there, whatever its language, unless it failed or was refused."""
        async with self._begin(actor) as connection:
            await connection.execute(ONE_AT_A_TIME, {"child": str(profile_id)})
            last = await _last(connection, profile_id)
            if last and last.state != "failed" and last.decision != "refused":
                return last
            said = {"profile_id": profile_id, "language": language, "kind": KIND}
            await connection.execute(ASK, {**said, "recipient": self._recipient})
            return await _last(connection, profile_id)

    async def decide(
        self, actor: Actor, profile_id: UUID, draft_id: UUID, decision: Decision
    ) -> Draft | None:
        said = {"profile_id": profile_id, "draft_id": draft_id, "decision": decision}
        async with self._begin(actor) as connection:
            if not (await connection.execute(DECIDE, said)).rowcount:
                return None
            return await _last(connection, profile_id)

    async def last(self, actor: Actor, profile_id: UUID) -> Draft | None:
        async with self._begin(actor) as connection:
            return await _last(connection, profile_id)


async def _last(connection: AsyncConnection, profile_id: UUID) -> Draft | None:
    row = (await connection.execute(LAST, {"profile_id": profile_id})).mappings().one_or_none()
    return TOLD.validate_python(dict(row)) if row else None
