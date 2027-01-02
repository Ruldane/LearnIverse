"""What is an address of the web for us, before anybody is asked about it."""

import pytest

from fetcher.address import Refused, read_address


@pytest.mark.parametrize(
    ("text", "read"),
    [
        ("https://school.example", "https://school.example/"),
        ("  HTTPS://School.Example/Page?a=1&b=2#part \n", "https://school.example/Page?a=1&b=2"),
        ("http://school.example:80/a", "http://school.example/a"),
        ("https://school.example:443/a%20b", "https://school.example/a%20b"),
        ("https://école.example/été?q=à b", "https://xn--cole-9oa.example/%C3%A9t%C3%A9?q=%C3%A0%20b"),
        ("https://school.example./a", "https://school.example/a"),
        (
            "https://a-b.c1.example/x?u=https://other.example/",
            "https://a-b.c1.example/x?u=https://other.example/",
        ),
    ],
)
def test_an_address_is_written_in_one_way(text: str, read: str) -> None:
    assert read_address(text).text == read
    assert read_address(read).text == read


@pytest.mark.parametrize(
    "text",
    [
        "",
        "school.example",
        "//school.example/a",
        "ftp://school.example/a",
        "file:///etc/passwd",
        "gopher://school.example/",
        "data:text/html,a",
        "javascript:alert(1)",
        "https://",
        "https:///a",
        # Another port is another service.
        "http://school.example:8000/",
        "https://school.example:80/",
        "http://school.example:443/",
        "https://school.example:0/",
        "https://school.example:99999/",
        "https://school.example:x/",
        # A password in an address, or a name that hides the real one.
        "https://me:secret@school.example/",
        "https://school.example@other.example/",
        "https://@school.example/",
        "https://school.example\\@other.example/",
        # A number in place of a name, in every form that a system accepts.
        "http://127.0.0.1/",
        "http://127.1/",
        "http://2130706433/",
        "http://0x7f000001/",
        "http://0x7f.0.0.0x1/",
        "http://0177.0.0.1/",
        "http://93.184.215.14/",
        "http://[::1]/",
        "http://[::ffff:127.0.0.1]/",
        "http://\uff11\uff12\uff17.0.0.1/",
        "http://127\u30020\u30020\u30021/",
        # Names of this computer and of our services.
        "http://localhost/",
        "http://extractor/",
        "http://postgres/",
        # What is not a name.
        "https://school_example.example/",
        "https://-a.example/",
        "https://a..example/",
        "https://school.example%2eother.example/",
        "https://" + "a" * 64 + ".example/",
        "https://" + "abcdefghi." * 25 + "example/",
        # Signs that could become a second request.
        "https://school.example/a\r\nHost: other.example",
        "https://school.example/a\nb",
        "https://school.example/a\tb",
        "https://school.example/a\x00b",
        "https://school.ex\u00adample\u202e/",
        "https://school.example/" + "a" * 2000,
        # Short as it is typed, too long once it is written for the site.
        "https://school.example/" + "\u00e9" * 700,
    ],
)
def test_anything_else_is_not_an_address(text: str) -> None:
    with pytest.raises(Refused) as refusal:
        read_address(text)
    assert refusal.value.code == "not_an_address"
