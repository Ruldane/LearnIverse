"""The child of the session chooses who helps them to start."""

from pydantic import Field

from learniverse.actions.catalog import Action, Change, Contract
from learniverse.actions.dispatcher import ActionRefused
from learniverse.kernel.access import Actor
from learniverse.kernel.errors import NoActiveProfile
from learniverse.modules.teachers.domain import TeacherId
from learniverse.modules.teachers.ports import ChosenTeachers


class TeacherChooseInput(Change):
    """The teacher only: the session says which child."""

    teacher: TeacherId = Field(description="An `id` given by `teacher_list`.")


class TeacherChooseResult(Contract):
    """What this request chose. A later request can have chosen another one."""

    teacher: TeacherId


def teacher_choose(chosen: ChosenTeachers) -> Action[TeacherChooseInput, TeacherChooseResult]:
    async def handler(actor: Actor, asked: TeacherChooseInput) -> TeacherChooseResult:
        try:
            await chosen.choose(actor, asked.teacher)
        except NoActiveProfile:
            raise ActionRefused("no_active_profile") from None
        return TeacherChooseResult(teacher=asked.teacher)

    return Action(
        name="teacher_choose",
        version=1,
        summary="Change the teacher of the child of this session, when the child asks for it.",
        input_model=TeacherChooseInput,
        output_model=TeacherChooseResult,
        required_scopes=frozenset({"teacher:write"}),
        risk="write",
        consent_purposes=frozenset(),
        cost_class="free",
        supports_async=False,
        audit_kind="none",
        agent_callable=True,
        handler=handler,
    )
