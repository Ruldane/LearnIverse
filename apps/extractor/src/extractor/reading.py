"""One document, in a process of its own: python -m extractor.reading KIND, in the folder that holds it."""

import json
import sys
from dataclasses import asdict
from pathlib import Path

from extractor.paper import read_paper
from extractor.picture import read_picture
from extractor.programs import CannotRead, Code, accept_limits

DOCUMENT, ANSWER = "document", "answer"
# How the process ends says why it failed. Every other end is a document that broke it.
ENDS: dict[int, Code] = {3: "locked", 4: "too_many_pages", 5: "too_slow"}


def read(folder: Path, kind: str) -> None:
    if kind == "application/pdf":
        pages = read_paper(folder, DOCUMENT)
    else:
        pages = [read_picture(folder, DOCUMENT, kind)]
    said = {"pages": [[asdict(line) for line in page] for page in pages]}
    (folder / ANSWER).write_text(json.dumps(said, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    accept_limits()
    try:
        read(Path.cwd(), sys.argv[1])
    except CannotRead as refusal:
        sys.exit(next((end for end, code in ENDS.items() if code == refusal.code), 1))
