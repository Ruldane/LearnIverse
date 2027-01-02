"""The letters of a page, from the bytes that a site sent."""

import codecs
import re

MARKS = ((codecs.BOM_UTF8, "utf-8"), (codecs.BOM_UTF16_LE, "utf-16-le"), (codecs.BOM_UTF16_BE, "utf-16-be"))
# A name that a stranger wrote never chooses a codec of Python: some of them decompress or run for long.
NAMES = {
    "utf-8": "utf-8",
    "utf8": "utf-8",
    "gb2312": "gb18030",
    "gbk": "gb18030",
    "iso-8859-15": "iso8859-15",
    **{name: name for name in ("gb18030", "big5", "shift_jis", "euc-jp", "euc-kr", "koi8-r")},
    **{f"windows-125{number}": f"cp125{number}" for number in range(9)},
    **{f"iso-8859-{number}": f"iso8859-{number}" for number in (*range(2, 9), 10, 13, 14, 16)},
    # As browsers do: pages that say Latin 1 were written on Windows.
    **dict.fromkeys(("iso-8859-1", "latin1", "us-ascii", "ascii"), "cp1252"),
    "iso-8859-9": "cp1254",
}
WRITTEN = re.compile(rb"<meta[^>]{0,200}charset\s*=\s*[\"']?\s*([a-z0-9_-]{1,40})", re.IGNORECASE)
WHERE = 2048


def read_letters(content: bytes, charset: str | None) -> str:
    """What the file shows, then what the site says, then what the page says, then what fits."""
    for mark, name in MARKS:
        if content.startswith(mark):
            return content[len(mark) :].decode(name, "replace")
    written = WRITTEN.search(content[:WHERE])
    for said in (charset, written and written[1].decode("ascii")):
        if said and said.lower() in NAMES:
            return content.decode(NAMES[said.lower()], "replace")
    try:
        return content.decode("utf-8")
    except UnicodeDecodeError:
        return content.decode("cp1252", "replace")


def seen(text: str) -> str:
    """One line, without what nobody sees: soft hyphens, marks that turn the text, icons of a font."""
    kept = (letter if letter.isprintable() else " " if letter.isspace() else "" for letter in text)
    return " ".join("".join(kept).replace("\N{FRACTION SLASH}", "/").split())
