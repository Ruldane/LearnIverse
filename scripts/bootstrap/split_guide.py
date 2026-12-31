"""Split the master plan into one card per section. Runs once per edition of the plan.

Usage: python -m scripts.bootstrap.split_guide GUIDE NEW_FOLDER
"""

import re
import sys
from pathlib import Path

MARK = re.compile(r'^<a id="(s\d{2}[a-z]?)"></a>\s*$', re.M)
JUMP = re.compile(r"\]\(#(s\d{2}[a-z]?)\)")
MAX_LINES = 400


def split_guide(source: Path, destination: Path) -> list[str]:
    """Write the cards into a new folder and return their names. Refuses to overwrite."""
    pages = _pages(source.read_text(encoding="utf-8"))
    destination.mkdir(parents=True, exist_ok=False)
    for name, page in pages.items():
        linked = JUMP.sub(lambda match: f"]({match.group(1)}.md)", page)
        (destination / f"{name}.md").write_text(linked, encoding="utf-8", newline="\n")
    return list(pages)


def _pages(text: str) -> dict[str, str]:
    marks = list(MARK.finditer(text))
    ids = [mark.group(1) for mark in marks]
    if not ids or len(ids) != len(set(ids)):
        raise ValueError("Missing or repeated section IDs")
    if unknown := set(JUMP.findall(text)) - set(ids):
        raise ValueError(f"Links to unknown sections: {sorted(unknown)}")
    ends = [mark.start() for mark in marks[1:]] + [len(text)]
    pages = {"INDEX": text[: marks[0].start()].strip() + "\n"}
    for mark, end in zip(marks, ends, strict=True):
        pages[mark.group(1)] = text[mark.end() : end].strip() + "\n"
    for name, page in pages.items():
        if len(page.splitlines()) > MAX_LINES:
            raise ValueError(f"Section {name} is too long. Split it by responsibility first")
    return pages


if __name__ == "__main__":
    print(f"{len(split_guide(Path(sys.argv[1]), Path(sys.argv[2])))} cards written")
