"""One language: a model that can only hear the sentences of a list. It keeps nothing of a sound."""

import json
from collections.abc import Sequence

from vosk import KaldiRecognizer, Model, SetLogLevel

from listener.lines import Line, line_in, words_of
from listener.words import SOMETHING_ELSE, TONGUES, Heard, answer_in, sentences_of

# Whole numbers of 16 bits, one channel, sixteen thousand for each second.
RATE = 16_000
BYTES_A_SECOND = RATE * 2
# The library writes what it does. Below zero, only what breaks.
SetLogLevel(-1)


class Ear:
    def __init__(self, language: str) -> None:
        self._tongue = TONGUES[language]
        self._model = Model(f"/models/{language}")
        self._sentences = sentences_of(self._tongue)

    def hear(self, sound: bytes, first: int, second: int) -> Heard:
        """Which answer was said. Its words stay in this function."""
        return answer_in(self._words(sound, self._sentences), self._tongue, first, second)

    def hear_line(self, sound: bytes, lines: Sequence[str]) -> Line:
        """Which of these lines was said. The words stay in this function too."""
        return line_in(self._words(sound, [" ".join(words_of(line)) for line in lines]), lines)

    def knows(self, line: str) -> bool:
        """False for a line that could never be heard: empty, or with a word that the model never learned."""
        words = words_of(line)
        return bool(words) and all(self._model.vosk_model_find_word(word) >= 0 for word in words)

    def _words(self, sound: bytes, sentences: Sequence[str]) -> str:
        """A new recognizer each time: nothing stays for the next child."""
        # With its accents: the library ignores a word that is written with their codes.
        listened = json.dumps([*sentences, SOMETHING_ELSE], ensure_ascii=False)
        recognizer = KaldiRecognizer(self._model, RATE, listened)
        recognizer.AcceptWaveform(sound)
        words: str = json.loads(recognizer.FinalResult())["text"]
        return words
