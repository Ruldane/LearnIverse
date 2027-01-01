"""The table of Poppler and Tesseract, without the programs."""

from extractor.lines import Line, lines

HEAD = "level\tpage\tblock\tpar\tline\tword\tleft\ttop\twidth\theight\tconf\ttext"


def row(level: int, place: tuple[int, int, int, int], score: float = -1, text: str = "") -> str:
    return "\t".join(map(str, (level, 1, 1, 1, 1, 1, *place, score, text)))


def table(*words: tuple[str, float], place: tuple[int, int, int, int] = (10, 20, 50, 10)) -> str:
    return "\n".join([HEAD, row(4, place), *(row(5, place, score, text) for text, score in words), ""])


def test_the_score_is_the_one_of_the_worst_word() -> None:
    told = lines(table(("Qui", 96.4), ("rnange", 41.6), ("?", 90)), 100, 100, "recognised")
    assert told == [Line("Qui rnange ?", 0.1, 0.2, 0.5, 0.1, "recognised", 42)]
    [written] = lines(table(("Qui", 100)), 100, 100, "written")
    assert written.score is None


def test_signs_that_cannot_be_seen_are_left_out() -> None:
    [line] = lines(table(("\x07a\u202eb\x00", 90), ("\x0c", 90), ("c", 90)), 100, 100, "recognised")
    assert line.text == "ab c"
    assert lines(table(("\x0c", 90)), 100, 100, "recognised") == []


def test_a_place_stays_on_the_page() -> None:
    [line] = lines(table(("a", 90), place=(-10, 95, 130, 10)), 100, 100, "written")
    assert (line.left, line.top, line.width, line.height) == (0, 0.95, 1, 0.05)
