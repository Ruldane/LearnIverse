"""What other parts of the application may use."""

from learniverse.modules.tutoring.application.lessons import SkillMemory, Starts
from learniverse.modules.tutoring.application.problems import Problems
from learniverse.modules.tutoring.application.proposals import Reasons, reasons_to_change
from learniverse.modules.tutoring.application.questions import MOST_LETTERS, Answered, InDanger, Questions
from learniverse.modules.tutoring.application.records import (
    LessonRecord,
    LessonRecords,
    PractisedSkill,
    ProblemRecord,
    ProblemRecords,
)
from learniverse.modules.tutoring.application.today import Today, TodayForAdults, UsedToday
from learniverse.modules.tutoring.ports import (
    EndedSession,
    PastSession,
    PastSessions,
    Session,
    Sessions,
    Trouble,
    Troubles,
)

__all__ = [
    "MOST_LETTERS",
    "Answered",
    "EndedSession",
    "InDanger",
    "LessonRecord",
    "LessonRecords",
    "PastSession",
    "PastSessions",
    "PractisedSkill",
    "ProblemRecord",
    "ProblemRecords",
    "Problems",
    "Questions",
    "Reasons",
    "Session",
    "Sessions",
    "SkillMemory",
    "Starts",
    "Today",
    "TodayForAdults",
    "Trouble",
    "Troubles",
    "UsedToday",
    "reasons_to_change",
]
