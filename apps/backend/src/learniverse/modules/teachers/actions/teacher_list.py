"""Who can help a child to start, and who the child chose."""

from pydantic import Field

from learniverse.actions.catalog import Action, Contract
from learniverse.actions.dispatcher import ActionRefused
from learniverse.kernel.access import Actor
from learniverse.kernel.errors import NoActiveProfile
from learniverse.kernel.language import Language
from learniverse.modules.teachers.ports import ChosenTeachers, Teachers


class TeacherListInput(Contract):
    """The language only: the session says which child."""

    locale: Language = Field(description="Language of the sentences.")


class ListedTeacher(Contract):
    """A drawn character with written sentences. Not a person."""

    id: str
    name: str
    about: str = Field(description="What the character is.")
    opening: str = Field(description="How this teacher helps to start any problem, word for word.")
    looking: str = Field(
        description="How this teacher looks at the two strips of a lesson. "
        "It helps: say it with the strips only, never before."
    )
    chosen: bool = Field(description="True for the one that the child chose. None before a choice.")


class TeacherListResult(Contract):
    """Every teacher, always in the same order."""

    teachers: list[ListedTeacher]


def teacher_list(teachers: Teachers, chosen: ChosenTeachers) -> Action[TeacherListInput, TeacherListResult]:
    async def handler(actor: Actor, asked: TeacherListInput) -> TeacherListResult:
        try:
            theirs = await chosen.of(actor)
        except NoActiveProfile:
            raise ActionRefused("no_active_profile") from None
        return TeacherListResult(
            teachers=[
                ListedTeacher(
                    id=one.id,
                    name=one.name,
                    about=one.about,
                    opening=one.opening,
                    looking=one.looking,
                    chosen=one.id == theirs,
                )
                for one in teachers.all(asked.locale)
            ]
        )

    return Action(
        name="teacher_list",
        version=1,
        summary="List the teachers, and say which one the child of this session chose.",
        input_model=TeacherListInput,
        output_model=TeacherListResult,
        required_scopes=frozenset({"teacher:read"}),
        risk="read",
        consent_purposes=frozenset(),
        cost_class="free",
        supports_async=False,
        audit_kind="none",
        agent_callable=True,
        handler=handler,
    )
