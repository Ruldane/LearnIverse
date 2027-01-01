"""What other parts of the application may use."""

from learniverse.modules.ingest.application import reading, receive
from learniverse.modules.ingest.domain.documents import LARGEST, Document, Examined, Kind, NoRoom, examine
from learniverse.modules.ingest.domain.readings import (
    MOST_LETTERS,
    MOST_LINES,
    MOST_PAGES,
    CannotRead,
    Correction,
    Line,
    LineChanged,
    NoSuchLine,
    Opened,
    Place,
    Reading,
    Unreadable,
    one_line,
)
from learniverse.modules.ingest.domain.refusals import Reason, Refused
from learniverse.modules.ingest.ports import Extractor, Readings, Shelf

__all__ = [
    "LARGEST",
    "MOST_LETTERS",
    "MOST_LINES",
    "MOST_PAGES",
    "CannotRead",
    "Correction",
    "Document",
    "Examined",
    "Extractor",
    "Kind",
    "Line",
    "LineChanged",
    "NoRoom",
    "NoSuchLine",
    "Opened",
    "Place",
    "Reading",
    "Readings",
    "Reason",
    "Refused",
    "Shelf",
    "Unreadable",
    "examine",
    "one_line",
    "reading",
    "receive",
]
