"""What a page shows, one block after another. The reader opens nothing, and keeps no address."""

import re
from collections import Counter
from dataclasses import dataclass, field
from html.parser import HTMLParser

from fetcher.formulas import MISSING, WORDS, after, beside, lowered, over, put
from fetcher.letters import seen


def _names(text: str) -> frozenset[str]:
    return frozenset(text.split())


VOID = _names("area base br col embed hr img input link meta param source track wbr")
BLOCKS = _names(
    """address article aside blockquote body br caption center dd details div dl dt fieldset figcaption figure
    footer form h1 h2 h3 h4 h5 h6 header hr html legend li main menu nav ol p pre section summary table
    tbody tfoot thead tr ul"""
)
# Never the text: programs, drawings, what a person fills in, and the ways to other pages.
OUT = _names(
    """audio button canvas datalist dialog footer head iframe menu nav noscript object rt script select style
    svg template textarea video"""
)
OUT_ROLES = _names("alert alertdialog banner contentinfo dialog menu menubar navigation search toolbar")
# What a site says is not for paper, and the buttons of an encyclopedia.
OUT_CLASSES = _names("noprint mw-editsection catlinks navbox")
HIDDEN = re.compile(r"display\s*:\s*none|visibility\s*:\s*hidden", re.IGNORECASE)
# What a new one closes, and what it cannot go beyond. Many pages do not write the end of a line of a list.
ENDED = {
    "li": ({"li"}, {"ul", "ol", "menu"}),
    "dt": ({"dt", "dd"}, {"dl"}),
    "dd": ({"dt", "dd"}, {"dl"}),
    "tr": ({"tr"}, {"table"}),
    "td": ({"td", "th"}, {"tr", "table"}),
    "th": ({"td", "th"}, {"tr", "table"}),
}
FAR, DEEP = 50, 20
DRAWN_FORMULA = re.compile(r"math|latex|\btex\b", re.IGNORECASE)
TEX = re.compile(r"^\{\\displaystyle\s*(.*)\}$", re.DOTALL)
AROUND, PAGE, ARTICLE, MAIN = range(4)


@dataclass(frozen=True)
class Block:
    text: str
    # 1 to 6 for a heading, 0 for the rest.
    level: int
    where: int
    # More than half of it is the name of another page.
    leads_away: bool


@dataclass
class _Open:
    """An element that is not closed yet."""

    tag: str
    out: bool
    where: int | None
    # For a small text: the block, and where it starts in it.
    small: tuple[int, int] | None


@dataclass
class _Formula:
    instead: str
    parts: list[tuple[str, list[str | None]]] = field(default_factory=list)


class Reader(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.blocks: list[Block] = []
        self.title: list[str] = []
        self._open: list[_Open] = []
        self._tags: Counter[str] = Counter()
        self._where: Counter[int] = Counter()
        self._out = 0
        self._pieces: list[tuple[str, str]] = []
        self._linked = 0
        # After which piece an element ended, and after which one another began at once.
        self._ended = self._apart = -1
        self._formula: _Formula | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        said = {name: value or "" for name, value in attrs}
        self._close_before(tag)
        if tag in BLOCKS:
            self._flush()
        if tag == "img" and not self._out:
            self._drawn(said)
        if tag in VOID:
            return
        if tag in ("td", "th") and self._pieces and not self._out:
            self._pieces.append(("", " | "))
        where = self._place(tag, said)
        out = tag in OUT or _is_out(said)
        if self._ended == len(self._pieces) and not self._out:
            self._apart = self._ended
        small = (len(self.blocks), len(self._pieces)) if self._starts_small(tag) else None
        self._open.append(_Open(tag, out, where, small))
        self._tags[tag] += 1
        self._out += out
        if where is not None:
            self._where[where] += 1
        if tag == "math" and not self._out and self._formula is None:
            self._formula = _Formula(said.get("alttext", ""))
        if self._formula:
            # Deeper than any formula of a school: not understood, and not a page that takes an hour.
            self._formula.parts.append((tag, [None] if len(self._formula.parts) > DEEP else []))

    def handle_endtag(self, tag: str) -> None:
        if tag == "br":
            self._flush()
        elif self._tags[tag]:
            self._close_to(tag)

    def handle_data(self, data: str) -> None:
        if self._tags["title"] and self._open[-1].tag == "title":
            self.title.append(data)
        elif self._out:
            return
        elif self._formula:
            tag, parts = self._formula.parts[-1]
            if data.strip():
                parts.append(data.strip() if tag in WORDS else None)
        elif self._tags["pre"]:
            first, *others = data.split("\n")
            self._add(first)
            for line in others:
                self._flush()
                self._add(line)
        else:
            self._add(data)

    def end(self) -> None:
        while self._open:
            self._close_one()
        self._flush()

    def _add(self, text: str, small: str = "") -> None:
        if text:
            beside_it = self._apart == len(self._pieces) > 0
            if beside_it and text[0].isdigit() and self._pieces[-1][1][-1:].isdigit():
                # Two boxes that a style draws one above the other, perhaps: 1/2, and never 12.
                self._pieces.append(("", f" {MISSING} "))
            self._pieces.append((small, text))
            self._linked += len(text.strip()) if self._tags["a"] else 0

    def _drawn(self, said: dict[str, str]) -> None:
        """A formula that is a picture is often described. Another picture is not a text."""
        words = said.get("alt", "")
        if DRAWN_FORMULA.search(said.get("class", "")) or words.startswith("{\\displaystyle"):
            self._add(TEX.sub(r"\1", words.strip()) or MISSING)

    def _place(self, tag: str, said: dict[str, str]) -> int | None:
        role = said.get("role", "").lower()
        if tag == "main" or role == "main":
            return MAIN
        if tag == "article" or role == "article":
            return ARTICLE
        beside_it = tag in ("header", "aside") or role == "complementary"
        return AROUND if beside_it and not (self._where[MAIN] or self._where[ARTICLE]) else None

    def _starts_small(self, tag: str) -> bool:
        return tag in ("sup", "sub") and self._tags["sup"] + self._tags["sub"] < DEEP

    def _close_before(self, tag: str) -> None:
        if tag in BLOCKS and tag != "br" and self._tags["p"]:
            self._close_to("p")
        if tag not in ENDED:
            return
        ended, limits = ENDED[tag]
        for one in self._open[: -FAR - 1 : -1]:
            if one.tag in limits:
                return
            if one.tag in ended:
                self._close_to(one.tag)
                return

    def _close_to(self, tag: str) -> None:
        while self._close_one() != tag:
            pass

    def _close_one(self) -> str:
        one = self._open.pop()
        if self._formula:
            self._fold()
        if one.small and one.small[0] == len(self.blocks) and not self._out:
            self._make_small(one.tag, one.small[1])
        elif one.tag in BLOCKS:
            self._flush()
        elif not self._out:
            self._ended = len(self._pieces)
        # After the last words: they are still in this element.
        self._tags[one.tag] -= 1
        self._out -= one.out
        if one.where is not None:
            self._where[one.where] -= 1
        return one.tag

    def _fold(self) -> None:
        """An element of a formula ends: it becomes one part of the one around it."""
        assert self._formula
        tag, parts = self._formula.parts.pop()
        made = put(tag, parts)
        if self._formula.parts:
            self._formula.parts[-1][1].append(made)
            return
        instead = TEX.sub(r"\1", self._formula.instead.strip()) or MISSING
        self._formula = None
        self._add(instead if made is None else made)

    def _make_small(self, tag: str, start: int) -> None:
        text = seen("".join(text for _, text in self._pieces[start:]))
        del self._pieces[start:]
        if text:
            self._pieces.append((tag, text))

    def _flush(self) -> None:
        # Inside something hidden, the sentence around it is not over.
        if self._out or not self._pieces:
            return
        text, linked = seen(_line(self._pieces)), self._linked
        self._pieces, self._linked = [], 0
        self._ended = self._apart = -1
        if text:
            level = next((number for number in range(1, 7) if self._tags[f"h{number}"]), 0)
            where = next((where for where in (AROUND, MAIN, ARTICLE) if self._where[where]), PAGE)
            self.blocks.append(Block(text, level, where, linked * 2 > len(text)))


def _is_out(said: dict[str, str]) -> bool:
    return (
        bool(OUT_ROLES & _names(said.get("role", "").lower()))
        or bool(OUT_CLASSES & _names(said.get("class", "").lower()))
        or "hidden" in said
        or said.get("aria-hidden", "").lower() == "true"
        or bool(HIDDEN.search(said.get("style", "")))
    )


def _line(pieces: list[tuple[str, str]]) -> str:
    """Small texts become signs of their own, and two of them around a stroke a fraction."""
    line: list[str] = []
    before = ""
    at = 0
    while at < len(pieces):
        small, text = pieces[at]
        at += 1
        if small == "sup" and _stroke(pieces, at):
            text, at = beside(before, over(text, pieces[at + 1][1])), at + 2
        elif small:
            text = after(before, text) if small == "sup" else lowered(text)
        line.append(text)
        before = (before + text)[-9:]
    return "".join(line)


def _stroke(pieces: list[tuple[str, str]], at: int) -> bool:
    if at + 1 >= len(pieces) or pieces[at + 1][0] != "sub":
        return False
    return pieces[at][0] == "" and pieces[at][1].strip() in ("/", "\N{FRACTION SLASH}")
