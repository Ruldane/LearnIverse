"""What a site asks of robots is read before its page, and obeyed. See RFC 9309."""

import json
import time
from pathlib import Path

import pytest

from fetcher.address import Refused
from fetcher.robots import MOST_BYTES, welcomes
from fetcher.visit import ANSWER, visit
from tests.site import Page, Site, moves, says

HOME = "https://school.example/"


def rules(*lines: str) -> Page:
    return says("\n".join(lines).encode(), "text/plain")


def look(site: Site, folder: Path, address: str = HOME) -> list[str]:
    """What the site was asked, in order."""
    visit(address, folder, site.ways, as_robot=True)
    return [path for path, _ in site.asked]


def refusal(site: Site, folder: Path, address: str = HOME) -> str:
    with pytest.raises(Refused) as refused:
        visit(address, folder, site.ways, as_robot=True)
    assert not (folder / ANSWER).exists()
    return refused.value.code


def test_a_robot_asks_first_and_a_person_does_not(site: Site, tmp_path: Path) -> None:
    site.pages |= {"/": says(), "/robots.txt": rules("User-agent: *", "Disallow: /private")}
    assert look(site, tmp_path) == ["/robots.txt", "/"]
    first, _, content = (tmp_path / ANSWER).read_bytes().partition(b"\n")
    assert (json.loads(first)["address"], content) == (HOME, b"Hello")
    site.asked.clear()
    site.pages["/robots.txt"] = rules("User-agent: *", "Disallow: /")
    visit(HOME, tmp_path, site.ways)
    assert [path for path, _ in site.asked] == ["/"]


def test_a_page_that_robots_may_not_read_is_not_asked(site: Site, tmp_path: Path) -> None:
    site.pages |= {"/": says(), "/robots.txt": rules("User-agent: *", "Disallow: /")}
    assert refusal(site, tmp_path) == "not_for_robots"
    assert [path for path, _ in site.asked] == ["/robots.txt"]
    asked = site.asked[0][1]
    assert (asked["User-Agent"], asked["Accept"]) == ("Learniverse", "text/plain")


def test_rules_that_would_grow_when_they_are_opened_are_not_read(site: Site, tmp_path: Path) -> None:
    site.pages |= {"/": says(), "/robots.txt": says(b"", "text/plain", Content_Encoding="gzip")}
    assert refusal(site, tmp_path) == "unknown_type"


@pytest.mark.parametrize("status", [404, 410])
def test_a_site_without_rules_allows(site: Site, tmp_path: Path, status: int) -> None:
    site.pages |= {"/": says(), "/robots.txt": says(b"Disallow: /", "text/plain", status)}
    assert look(site, tmp_path) == ["/robots.txt", "/"]


@pytest.mark.parametrize(
    ("status", "code"),
    [
        (401, "refused_by_site"),
        (403, "refused_by_site"),
        (429, "refused_by_site"),
        (500, "unreachable"),
        (503, "unreachable"),
    ],
)
def test_when_the_rules_cannot_be_read_nothing_more_is_asked(
    site: Site, tmp_path: Path, status: int, code: str
) -> None:
    site.pages |= {"/": says(), "/robots.txt": says(b"", "text/plain", status)}
    assert refusal(site, tmp_path) == code
    assert [path for path, _ in site.asked] == ["/robots.txt"]


def test_a_page_that_is_gone_is_said_by_the_site_only(site: Site, tmp_path: Path) -> None:
    """A name that nobody knows can be our own network that is broken."""
    assert refusal(site, tmp_path) == "not_found"
    assert [path for path, _ in site.asked] == ["/robots.txt", "/"]
    site.names["school.example"] = [[]]
    assert refusal(site, tmp_path) == "unreachable"


def test_each_address_on_the_way_is_checked(site: Site, tmp_path: Path) -> None:
    site.pages |= {
        "/": moves("/new"),
        "/new": says(),
        "/robots.txt": rules("User-agent: *", "Disallow: /new"),
    }
    assert refusal(site, tmp_path) == "not_for_robots"
    assert "/new" not in [path for path, _ in site.asked]


def test_rules_that_moved_are_followed_a_few_times(site: Site, tmp_path: Path) -> None:
    site.pages |= {
        "/": says(),
        "/robots.txt": moves("/rules"),
        "/rules": rules("User-agent: *", "Disallow: /"),
    }
    assert refusal(site, tmp_path) == "not_for_robots"
    site.pages["/rules"] = moves("/robots.txt")
    assert refusal(site, tmp_path) == "too_many_moves"
    site.names["inside.example"] = [["10.0.0.1"]]
    site.pages["/robots.txt"] = moves("https://inside.example/")
    assert refusal(site, tmp_path) == "not_public"


def test_only_the_beginning_of_endless_rules_is_read(site: Site, tmp_path: Path) -> None:
    # With the mark that some editors leave before the first letter, and a letter that is not UTF-8.
    first = b"\xef\xbb\xbfUser-agent: *\nDisallow: / # priv\xe9\n"
    last = b"\nUser-agent: learniverse\nAllow: /\n"
    site.pages |= {"/": says(), "/robots.txt": says(first + b"#" * MOST_BYTES + last, "text/plain")}
    assert refusal(site, tmp_path) == "not_for_robots"
    site.pages["/robots.txt"] = says(first + b"#" * 1000 + last, "text/plain")
    assert look(site, tmp_path)[-1] == "/"


@pytest.mark.parametrize(
    ("said", "target", "welcome"),
    [
        ("", "/a", True),
        ("<html>no rules here</html>", "/a", True),
        ("User-agent: *\nDisallow:", "/a", True),
        ("User-agent: *\nDisallow: /a", "/a/b.pdf", False),
        ("User-agent: *\nDisallow: /a", "/b/a", True),
        ("user-AGENT:*\r\ndisallow :/a # a note", "/a", False),
        ("User-agent: other\nDisallow: /", "/a", True),
        ("User-agent: LearniVerse\nDisallow: /", "/a", False),
        ("User-agent: Learniverse/1.0\nDisallow: /", "/a", False),
        # Somebody else, whose name only begins like ours.
        ("User-agent: learniversebot\nDisallow: /", "/a", True),
        # What is said to us alone counts alone, wherever it is.
        ("User-agent: *\nDisallow: /\n\nUser-agent: learniverse\nAllow: /", "/a", True),
        ("User-agent: learniverse\nDisallow: /a\n\nUser-agent: *\nDisallow: /b", "/b", True),
        ("User-agent: learniverse\nDisallow: /a\nUser-agent: learniverse\nDisallow: /b", "/a", False),
        ("User-agent: other\nUser-agent: *\nDisallow: /", "/a", False),
        ("User-agent: *\nCrawl-delay: 5\nUser-agent: other\nDisallow: /", "/a", False),
        ("User-agent: a\nDisallow: /b\nUser-agent: *\nUser-agent: c\nDisallow: /a", "/a", False),
        ("Disallow: /\nUser-agent: *\nDisallow: /b", "/a", True),
        # The longest rule wins, and the kindest of two equal ones.
        ("User-agent: *\nDisallow: /a\nAllow: /a/b", "/a/b/c", True),
        ("User-agent: *\nAllow: /a\nDisallow: /a/b", "/a/b/c", False),
        ("User-agent: *\nDisallow: /a\nAllow: /a", "/a", True),
        ("User-agent: *\nDisallow: /*.pdf$", "/a/b.pdf", False),
        ("User-agent: *\nDisallow: /*.pdf$", "/a/b.pdf?c=1", True),
        ("User-agent: *\nDisallow: /*.pdf$", "/a.pdf/b.pdf", False),
        ("User-agent: *\nDisallow: /*/print", "/a/b/print?c", False),
        ("User-agent: *\nDisallow: /a$", "/a", False),
        ("User-agent: *\nDisallow: /a$", "/ab", True),
        ("User-agent: *\nDisallow: /a*b*a$", "/aba", False),
        ("User-agent: *\nDisallow: /ab*b$", "/ab", True),
        ("User-agent: *\nDisallow: *", "/a", False),
        # No letter is used twice, and each part must be there.
        ("User-agent: *\nDisallow: /*b*b$", "/b", True),
        ("User-agent: *\nDisallow: /*ab*ab", "/ab", True),
        ("User-agent: *\nDisallow: /*b*c", "/ab", True),
        # The same letter, written in two ways.
        ("User-agent: *\nDisallow: /é", "/%C3%A9t%C3%A9", False),
        ("User-agent: *\nDisallow: /%c3%a9", "/%C3%A9", False),
        ("User-agent: *\nDisallow: /é", "/%c3%a9", False),
        ("User-agent: *\nDisallow: /a%7Eb", "/a~b", False),
        ("User-agent: *\nDisallow: /a%2Fb", "/a/b", True),
    ],
)  # fmt: skip
def test_the_rules_are_read_as_they_are_written(said: str, target: str, welcome: bool) -> None:
    assert welcomes(said, target) is welcome


def test_rules_made_to_be_slow_are_not() -> None:
    began = time.monotonic()
    assert welcomes("User-agent: *\nDisallow: /" + "*a" * 900 + "b$", "/" + "a" * 1999)
    assert time.monotonic() - began < 1
