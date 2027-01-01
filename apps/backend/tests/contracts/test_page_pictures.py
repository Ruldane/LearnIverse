"""The pictures of the pages that the extractor sends are checked like a photo that somebody sends."""

import pytest

from learniverse.modules.ingest.public import CannotRead
from tests.contracts.test_extractor import LINE, Answer, ask, says
from tests.fakes.pictures import HOME, exif, jpeg, png

PICTURE = jpeg(1414, 2000)


def test_each_picture_goes_with_its_page() -> None:
    other = jpeg(2000, 1414)
    read = ask(says([[LINE], [], [LINE]], PICTURE, b"", other))
    assert read.pictures == [PICTURE, None, other]
    assert len(read.pages) == 3


def test_what_a_picture_hides_is_taken_away() -> None:
    hiding = jpeg(1414, 2000, exif(1), after=b"more")
    assert HOME in hiding
    assert ask(says([[LINE]], hiding)).pictures == [PICTURE]


@pytest.mark.parametrize(
    "answer",
    [
        says([[LINE]], PICTURE, sizes=[len(PICTURE) + 1]),
        says([[LINE]], PICTURE, sizes=[len(PICTURE) - 1]),
        says([[LINE]], PICTURE, sizes=[0]),
        says([[LINE]], PICTURE, sizes=[-1]),
        says([[LINE], [], [LINE]], PICTURE, sizes=[len(PICTURE), -len(PICTURE), len(PICTURE)]),
        says([[LINE]], PICTURE, sizes=[True]),
        says([[LINE]], PICTURE, sizes=[]),
        says([[LINE]], PICTURE, PICTURE),
        says([[LINE], []], PICTURE),
        says([[LINE]], png(1414, 2000)),
        says([[LINE]], b"<svg/>"),
        says([[LINE]], b"x" + PICTURE),
        says([[LINE]], b"<!" + PICTURE[2:]),
        says([[LINE]], PICTURE[:40]),
        says([[LINE]], jpeg(1414, 2001)),
        says([[LINE]], jpeg(2001, 1414)),
    ],
    ids=[
        "too short",
        "too long",
        "not said",
        "less than nothing",
        "twice the same",
        "not a number",
        "no size",
        "one page, two pictures",
        "two pages, one picture",
        "png",
        "svg",
        "something before",
        "another start",
        "cut",
        "too high",
        "too wide",
    ],
)
def test_an_answer_with_something_else_is_refused(answer: Answer) -> None:
    with pytest.raises(CannotRead) as refusal:
        ask(answer)
    assert refusal.value.code == "unreadable"
