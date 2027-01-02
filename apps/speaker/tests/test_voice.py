"""One program for each voice: it stays, it is made again when it breaks, and it leaves nothing behind."""

import array
import io
import logging
import time
import wave
from concurrent.futures import ThreadPoolExecutor

import pytest
from tests.conftest import FAKE

from speaker.voice import MOST_BYTES, Silent, Voice, speaking


def _pid(said: bytes) -> str:
    return said.decode().split()[0]


@pytest.mark.parametrize(
    ("language", "short", "long"),
    [
        ("en", "One third.", "You take one third of the first strip and one sixth of the second strip."),
        ("fr", "Un tiers.", "Tu prends un tiers de la première bande et un sixième de la deuxième bande."),
    ],
)
def test_a_real_voice_speaks(voices: dict[str, Voice], language: str, short: str, long: str) -> None:
    seconds = []
    for text in (short, long):
        with wave.open(io.BytesIO(voices[language].say(text))) as sound:
            assert (sound.getnchannels(), sound.getsampwidth(), sound.getframerate()) == (1, 2, 22_050)
            heard = array.array("h", sound.readframes(sound.getnframes()))
            seconds.append(len(heard) / 22_050)
        assert max(heard) > 10_000
    assert 0.4 < seconds[0] < 2
    assert 3 < seconds[1] < 8


def test_it_speaks_with_its_own_voice_and_the_program_stays(fake: Voice) -> None:
    first, second = fake.say("one"), fake.say("été ½")
    assert first.decode().split(maxsplit=1)[1] == "/voices/en.onnx one"
    assert second.decode().split(maxsplit=1)[1] == "/voices/en.onnx été ½"
    assert _pid(first) == _pid(second)


@pytest.mark.parametrize("breaks", ["die", "half", "wait", "forget"])
def test_a_program_that_breaks_is_replaced(fake: Voice, breaks: str) -> None:
    before = _pid(fake.say("one"))
    began = time.monotonic()
    with pytest.raises(Silent):
        fake.say(breaks)
    assert time.monotonic() - began < 5
    after = fake.say("two")
    assert after.decode().endswith(" two")
    assert _pid(after) != before


def test_a_program_that_was_stopped_from_outside_is_replaced(fake: Voice) -> None:
    fake.say("one")
    fake.stop()
    assert fake.say("two").decode().endswith(" two")


def test_a_program_that_ended_by_itself_is_replaced_before_it_is_asked(fake: Voice) -> None:
    before = _pid(fake.say("the last one"))
    time.sleep(0.3)
    assert _pid(fake.say("two")) != before


def test_nobody_waits_for_a_program_that_ended() -> None:
    with Voice("en", FAKE, patience_s=20) as voice:
        began = time.monotonic()
        with pytest.raises(Silent):
            voice.say("die")
        assert time.monotonic() - began < 5


def test_a_program_that_cannot_start_says_nothing() -> None:
    with Voice("en", ["/nowhere"], patience_s=1) as voice, pytest.raises(Silent):
        voice.say("one")


def test_one_sentence_at_a_time(fake: Voice) -> None:
    texts = ["a moment", "two", "three"]
    with ThreadPoolExecutor(3) as pool:
        said = [one.decode() for one in pool.map(fake.say, texts)]
    assert [one.split(maxsplit=2)[2] for one in said] == texts
    assert len({_pid(one.encode()) for one in said}) == 1


def test_a_program_that_has_grown_is_replaced_and_what_it_said_is_kept(fake: Voice) -> None:
    before = fake.say("one")
    with Voice("en", FAKE, patience_s=5, most_bytes=100_000_000) as voice:
        small = voice.say("one")
        grown = voice.say("grow")
        assert grown.decode().endswith(" grow")
        assert _pid(grown) == _pid(small)
        assert _pid(voice.say("two")) != _pid(small)
    assert _pid(fake.say("two")) == _pid(before)


def test_the_real_program_never_keeps_the_memory_of_long_sentences(voices: dict[str, Voice]) -> None:
    """Without a full stop, a long sentence costs it 0.5 GB, and it gives nothing back."""
    for length in (600, 590, 580, 570):
        assert voices["en"].say(("one half and a third " * 30)[:length].strip())[:4] == b"RIFF"
        assert voices["en"].held() <= MOST_BYTES


def test_two_languages_speak_one_after_the_other() -> None:
    """Two programs that grow at the same time need twice the memory, and are not faster."""
    with speaking("en", "fr", command=FAKE) as both, ThreadPoolExecutor(1) as pool:
        both["fr"].say("one")
        english = pool.submit(both["en"].say, "a moment")
        time.sleep(0.1)
        began = time.monotonic()
        assert both["fr"].say("two").decode().endswith("/voices/fr.onnx two")
        assert time.monotonic() - began > 0.15
        assert english.result(1).decode().endswith("/voices/en.onnx a moment")


def test_who_waits_too_long_for_a_turn_is_told(fake: Voice) -> None:
    with ThreadPoolExecutor(1) as pool:
        waiting = pool.submit(fake.say, "wait")
        time.sleep(0.2)
        quick = Voice("en", FAKE, patience_s=0.1)
        quick.turn = fake.turn
        began = time.monotonic()
        with pytest.raises(Silent):
            quick.say("two")
        assert time.monotonic() - began < 0.5
        with pytest.raises(Silent):
            waiting.result(10)


def test_nothing_is_left_behind(fake: Voice, caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.DEBUG):
        fake.say("a secret of a child")
        folder = fake.folder
        assert folder is not None
        assert folder.is_dir()
        assert list(folder.iterdir()) == []
        with pytest.raises(Silent):
            fake.say("die")
        assert not folder.exists()
        fake.say("one")
        last = fake.folder
        fake.stop()
    assert last is not None
    assert not last.exists()
    assert "secret" not in caplog.text


def test_what_the_program_says_is_not_shown(fake: Voice, capfd: pytest.CaptureFixture[str]) -> None:
    """Its messages can hold the text."""
    fake.say("a secret of a child")
    with pytest.raises(Silent):
        fake.say("die")
    assert "secret" not in "".join(capfd.readouterr())
