"""One document, in a process of its own: python -m extractor.reading KIND, in the folder that holds it."""

import json
import sys
from dataclasses import asdict
from pathlib import Path

from extractor.paper import Page, read_paper
from extractor.picture import read_picture
from extractor.programs import CannotRead, Code, accept_limits

DOCUMENT, ANSWER = "document", "answer"
# How the process ends says why it failed. Every other end is a document that broke it.
ENDS: dict[int, Code] = {3: "locked", 4: "too_many_pages", 5: "too_slow"}


def read(folder: Path, kind: str) -> None:
    if kind == "application/pdf":
        pages = read_paper(folder, DOCUMENT)
    else:
        # The application has the picture already: it is the document.
        pages = [Page(read_picture(folder, DOCUMENT, kind), None)]
    pictures = [page.picture or b"" for page in pages]
    said = {
        "pages": [[asdict(line) for line in page.lines] for page in pages],
        "pictures": [len(picture) for picture in pictures],
    }
    with (folder / ANSWER).open("wb") as answer:
        # One line, then the pictures one after the other. A size of 0 is a page without a picture.
        answer.write(json.dumps(said, ensure_ascii=False).encode() + b"\n")
        answer.writelines(pictures)


if __name__ == "__main__":
    accept_limits()
    try:
        read(Path.cwd(), sys.argv[1])
    except CannotRead as refusal:
        sys.exit(next((end for end, code in ENDS.items() if code == refusal.code), 1))
