"""What other parts of the application may use."""

from learniverse.modules.lessons.domain import ActivityName
from learniverse.modules.lessons.ports import Statements

__all__ = ["ActivityName", "Statements"]
