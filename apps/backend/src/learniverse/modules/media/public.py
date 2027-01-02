"""What other parts of the application may use."""

from learniverse.modules.media.application import SpokenAnswers
from learniverse.modules.media.domain import MOST_LETTERS, MOST_SOUND, Heard, MicrophoneClosed, NotASound
from learniverse.modules.media.ports import Listener, Speaker

__all__ = [
    "MOST_LETTERS",
    "MOST_SOUND",
    "Heard",
    "Listener",
    "MicrophoneClosed",
    "NotASound",
    "Speaker",
    "SpokenAnswers",
]
