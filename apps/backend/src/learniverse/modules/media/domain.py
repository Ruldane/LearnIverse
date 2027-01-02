"""What can be read aloud, and what can be understood when a child speaks."""

from typing import Literal

# The longest text of a lesson has 400 letters. `apps/speaker` refuses more than this too.
MOST_LETTERS = 600
# Eight seconds: 16,000 numbers of two bytes for each. The page stops after six.
# `apps/listener` refuses more too.
MOST_SOUND = 8 * 16_000 * 2
# Twelve for a line of a conversation: the page stops after ten.
MOST_LINE_SOUND = 12 * 16_000 * 2

# Which answer a child said. Never their words.
type Heard = Literal["first", "second", "unsure", "nothing"]
# Which of three written lines.
type HeardLine = Literal["first", "second", "third", "nothing"]


class MicrophoneClosed(Exception):
    """No adult allows this child to answer aloud, or not any more."""


class NotASound(Exception):
    """Nothing, or half a number at the end."""
