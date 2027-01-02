"""One language: a model that can only hear the sentences of a list. It keeps nothing of a sound."""

import json

from vosk import KaldiRecognizer, Model, SetLogLevel

from listener.words import TONGUES, Heard, answer_in, sentences_of

# Whole numbers of 16 bits, one channel, sixteen thousand for each second.
RATE = 16_000
BYTES_A_SECOND = RATE * 2
# The library writes what it does. Below zero, only what breaks.
SetLogLevel(-1)


class Ear:
    def __init__(self, language: str) -> None:
        self._tongue = TONGUES[language]
        self._model = Model(f"/models/{language}")
        # With its accents: the library ignores a word that is written with their codes.
        self._sentences = json.dumps(sentences_of(self._tongue), ensure_ascii=False)

    def hear(self, sound: bytes, first: int, second: int) -> Heard:
        """The words stay in this function. A new recognizer each time: nothing stays for the next child."""
        recognizer = KaldiRecognizer(self._model, RATE, self._sentences)
        recognizer.AcceptWaveform(sound)
        words = json.loads(recognizer.FinalResult())["text"]
        return answer_in(words, self._tongue, first, second)
