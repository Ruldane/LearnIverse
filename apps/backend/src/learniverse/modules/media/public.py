"""What other parts of the application may use."""

from learniverse.modules.media.application import Receive, SpokenAnswers
from learniverse.modules.media.domain import (
    MOST_LETTERS,
    MOST_LINE_SOUND,
    MOST_SOUND,
    Heard,
    HeardLine,
    MicrophoneClosed,
    NotASound,
)
from learniverse.modules.media.ports import Listener, Speaker

__all__ = [
    "MOST_LETTERS",
    "MOST_LINE_SOUND",
    "MOST_SOUND",
    "Heard",
    "HeardLine",
    "Listener",
    "MicrophoneClosed",
    "NotASound",
    "Receive",
    "Speaker",
    "SpokenAnswers",
]
