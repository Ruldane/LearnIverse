"""What other parts of the application may use."""

from learniverse.modules.teachers.domain import TeacherId
from learniverse.modules.teachers.ports import ChosenTeachers

__all__ = ["ChosenTeachers", "TeacherId"]
