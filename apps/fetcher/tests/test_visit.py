"""One page is brought back, or a code says why not. Nothing connects to what is not public."""

import json
import time
from pathlib import Path
from typing import Any

import pytest
import trustme

from fetcher.address import Refused
from fetcher.asking import MOST, MOST_MOVES
from fetcher.network import MOST_TRIED, is_public
from fetcher.visit import ANSWER, visit
from tests.site import OTHER, PUBLIC, Site, moves, says

HOME = "https://school.example/"


def bring(site: Site, folder: Path, address: str = HOME) -> tuple[dict[str, Any], bytes]:
    visit(address, folder, site.ways)
    said, _, content = (folder / ANSWER).read_bytes().partition(b"\n")
    return json.loads(said), content


def refusal(site: Site, folder: Path, address: str = HOME) -> str:
    with pytest.raises(Refused) as refused:
        visit(address, folder, site.ways)
    return refused.value.code


@pytest.mark.parametrize(
    ("sent", "kind"),
    [
        ("application/pdf", "application/pdf"),
        ("Application/PDF; a=b", "application/pdf"),
        ("image/jpeg", "image/jpeg"),
        ("image/png", "image/png"),
    ],
)
def test_a_file_comes_back_as_it_is(site: Site, tmp_path: Path, sent: str, kind: str) -> None:
    content = b"\x00\n{}\n" * 50_000
    site.pages["/"] = says(content, sent)
    assert bring(site, tmp_path) == ({"address": HOME, "kind": kind}, content)
    assert site.connected == [(PUBLIC, 443)]


@pytest.mark.parametrize(
    "sent", ["text/html; charset=ISO-8859-1", 'Text/HTML;Charset="windows-1252"', "text/html"]
)
def test_of_a_web_page_only_the_words_come_back(site: Site, tmp_path: Path, sent: str) -> None:
    page = "<title>Été</title><script>secret()</script><p>Trois parts.</p>".encode("cp1252")
    site.pages["/"] = says(page, sent)
    said, content = bring(site, tmp_path)
    assert said == {"address": HOME, "kind": "text/plain"}
    assert content.decode() == "Été\nTrois parts."


def test_a_web_page_without_words_says_so(site: Site, tmp_path: Path) -> None:
    site.pages["/"] = says(b"<div id=root></div><script>run()</script>")
    assert refusal(site, tmp_path) == "no_text"


def test_the_site_learns_nothing_about_who_asks(site: Site, tmp_path: Path) -> None:
    site.pages["/a?b=1"] = says(b"", None, 302, Location="/c", Set_Cookie="who=me")
    site.pages["/c"] = says()
    bring(site, tmp_path, HOME + "a?b=1#private")
    assert [path for path, _ in site.asked] == ["/a?b=1", "/c"]
    for _, headers in site.asked:
        assert set(headers) == {"Host", "User-Agent", "Accept", "Accept-Encoding", "Connection"}
        assert headers["Host"] == "school.example"
        assert headers["User-Agent"] == "Learniverse"
        assert headers["Accept-Encoding"] == "identity"


@pytest.mark.parametrize(
    "inside",
    [
        "127.0.0.1", "0.0.0.0", "10.213.77.5", "172.17.0.1", "192.168.1.1", "169.254.169.254", "100.64.0.1",
        "192.0.2.1", "198.18.0.1", "224.0.0.1", "239.1.2.3", "240.0.0.1", "255.255.255.255",
        "::", "::1", "fe80::1", "fe80::1%eth0", "fc00::1", "fd12::1", "ff02::1", "2001:db8::1",
        # A private address that travels inside another one.
        "::ffff:127.0.0.1", "::ffff:10.0.0.1", "::127.0.0.1", "64:ff9b::7f00:1", "64:ff9b::a00:1",
        "2002:7f00:1::", "2002:5db8:d70e::", "2001:0:7f00:1::", "not an address",
    ],
)  # fmt: skip
def test_nothing_connects_to_what_is_not_public(site: Site, tmp_path: Path, inside: str) -> None:
    site.pages["/"] = says()
    assert not is_public(inside)
    for answer in ([inside], [PUBLIC, inside], [inside, PUBLIC]):
        site.names["school.example"] = [answer]
        for scheme in ("http", "https"):
            assert refusal(site, tmp_path, f"{scheme}://school.example/") == "not_public"
    assert (site.connected, site.asked) == ([], [])


def test_a_site_cannot_send_inside(site: Site, tmp_path: Path) -> None:
    site.names["inside.example"] = [["10.213.77.5"]]
    for to, code in (
        ("https://inside.example/", "not_public"),
        ("http://127.0.0.1/", "not_an_address"),
        ("http://extractor:8000/health", "not_an_address"),
        ("file:///etc/passwd", "not_an_address"),
        ("//inside.example/", "not_public"),
        ("", "unreachable"),
    ):
        site.pages["/"] = moves(to)
        assert refusal(site, tmp_path) == code, to
    assert {ip for ip, _ in site.connected} == {PUBLIC}


def test_a_name_that_changes_its_answer_changes_nothing(site: Site, tmp_path: Path) -> None:
    """The address that was checked is the one that is used. Each move asks again, and checks again."""
    site.pages["/"] = says()
    site.names["school.example"] = [[PUBLIC], ["127.0.0.1"]]
    bring(site, tmp_path)
    assert (site.looked_up, site.connected) == (["school.example"], [(PUBLIC, 443)])
    site.pages["/"] = moves("/again")
    site.pages["/again"] = says()
    site.names["school.example"] = [[PUBLIC], ["127.0.0.1"]]
    assert refusal(site, tmp_path) == "not_public"
    assert site.connected[1:] == [(PUBLIC, 443)]


def test_the_next_address_is_tried_when_one_does_not_answer(site: Site, tmp_path: Path) -> None:
    site.pages["/"] = says()
    site.names["school.example"] = [[OTHER, PUBLIC]]
    site.closed = {OTHER}
    bring(site, tmp_path)
    assert site.connected == [(OTHER, 443), (PUBLIC, 443)]
    site.closed = {OTHER, PUBLIC}
    assert refusal(site, tmp_path) == "unreachable"
    site.names["school.example"] = [[]]
    assert refusal(site, tmp_path) == "not_found"


@pytest.mark.parametrize("status", [301, 302, 303, 307, 308])
def test_it_follows_a_site_that_moved_and_says_where(site: Site, tmp_path: Path, status: int) -> None:
    site.pages["/"] = moves("new/page?x=1", status)
    site.pages["/new/page?x=1"] = says()
    said, _ = bring(site, tmp_path, "http://school.example/")
    assert said["address"] == "http://school.example/new/page?x=1"
    site.pages["/"] = moves("https://school.example/new/page?x=1", status)
    assert bring(site, tmp_path, "http://school.example/")[0]["address"] == HOME + "new/page?x=1"


def test_it_does_not_follow_for_ever(site: Site, tmp_path: Path) -> None:
    site.pages["/"] = moves("/")
    assert refusal(site, tmp_path) == "too_many_moves"
    assert len(site.asked) == MOST_MOVES + 1
    for step in range(MOST_MOVES):
        site.pages[f"/{step}"] = moves(f"/{step + 1}")
    site.pages[f"/{MOST_MOVES}"] = says()
    assert bring(site, tmp_path, HOME + "0")[1]


def test_what_is_secure_stays_secure(site: Site, tmp_path: Path) -> None:
    site.pages["/"] = moves("http://school.example/plain")
    site.pages["/plain"] = says()
    assert refusal(site, tmp_path) == "not_secure"
    assert [port for _, port in site.connected] == [443]
    site.pages["/"] = says()
    # Made for another name, then signed by somebody that nobody knows.
    assert refusal(site, tmp_path, "https://other.example/") == "not_secure"
    site.signer = trustme.CA()
    assert refusal(site, tmp_path) == "not_secure"
    assert len(site.asked) == 1


@pytest.mark.parametrize(
    ("status", "code"),
    [
        (404, "not_found"), (410, "not_found"), (401, "refused_by_site"), (403, "refused_by_site"),
        (429, "refused_by_site"), (451, "refused_by_site"), (500, "unreachable"), (503, "unreachable"),
        (204, "unreachable"), (206, "unreachable"), (304, "unreachable"), (400, "unreachable"),
    ],
)  # fmt: skip
def test_what_a_site_answers_is_told_with_our_words(
    site: Site, tmp_path: Path, status: int, code: str
) -> None:
    site.pages["/"] = says(b"", "text/html", status)
    assert refusal(site, tmp_path) == code


@pytest.mark.parametrize(
    "page",
    [
        says(kind=None),
        says(kind="application/zip"),
        says(kind="text/plain"),
        says(kind="image/svg+xml"),
        says(kind="text/html2"),
        says(Content_Encoding="gzip"),
        says(Content_Encoding="br"),
    ],
)
def test_another_type_is_refused(site: Site, tmp_path: Path, page: Any) -> None:
    site.pages["/"] = page
    assert refusal(site, tmp_path) == "unknown_type"


def test_too_large_is_said_before_the_end(
    site: Site, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setitem(MOST, "text/html", 1000)
    site.pages["/"] = says(b"a" * 1000)
    assert len(bring(site, tmp_path)[1]) == 1000
    assert bring(site, tmp_path)[0]["kind"] == "text/plain"
    site.pages["/"] = says(b"a" * 1001)
    assert refusal(site, tmp_path) == "too_large"

    def without_a_size(asked: Any) -> None:
        asked.send_response(200)
        asked.send_header("Content-Type", "text/html")
        asked.end_headers()
        for _ in range(100):
            asked.wfile.write(b"a" * 1000)

    site.pages["/"] = without_a_size
    assert refusal(site, tmp_path) == "too_large"


def test_a_page_that_was_cut_is_not_a_page(site: Site, tmp_path: Path) -> None:
    site.pages["/"] = says(b"half", Content_Length="8")
    assert refusal(site, tmp_path) == "unreachable"


def test_noise_is_not_an_answer(site: Site, tmp_path: Path) -> None:
    for noise in (
        b"",
        b"hello\r\n\r\n",
        b"HTTP/1.1 200 OK\r\n" + b"A: b\r\n" * 200,
        b"HTTP/1.1 200 " + b"a" * 99_999,
    ):
        site.pages["/"] = lambda asked, noise=noise: asked.wfile.write(noise)  # type: ignore[misc]
        assert refusal(site, tmp_path) == "unreachable"


@pytest.mark.parametrize("coding", ["utf-8", "latin-1"])
def test_a_move_written_with_accents_is_read(site: Site, tmp_path: Path, coding: str) -> None:
    def moved(asked: Any) -> None:
        asked.wfile.write("HTTP/1.1 302 Found\r\nLocation: /été\r\n\r\n".encode(coding))

    site.pages["/"] = moved
    site.pages["/%C3%A9t%C3%A9"] = says()
    assert bring(site, tmp_path)[0]["address"] == HOME + "%C3%A9t%C3%A9"


def test_not_every_address_of_a_name_is_tried(site: Site, tmp_path: Path) -> None:
    found = [f"93.184.215.{last}" for last in range(1, 9)]
    site.names["school.example"], site.closed = [found], set(found)
    assert refusal(site, tmp_path) == "unreachable"
    assert [ip for ip, _ in site.connected] == found[:MOST_TRIED]


def test_a_size_that_is_said_is_believed_when_it_is_too_large(site: Site, tmp_path: Path) -> None:
    site.pages["/"] = says(b"half", Content_Length=str(MOST["text/html"] + 1))
    assert refusal(site, tmp_path) == "too_large"


def test_a_site_that_says_nothing_is_too_slow(site: Site, tmp_path: Path) -> None:
    site.silence_s = 0.2
    site.pages["/"] = lambda _: time.sleep(1)
    assert refusal(site, tmp_path) == "too_slow"


def test_a_secure_port_that_is_not_secure_is_not_read(site: Site, tmp_path: Path) -> None:
    site.ports[443] = site.ports[80]
    assert refusal(site, tmp_path) == "unreachable"
