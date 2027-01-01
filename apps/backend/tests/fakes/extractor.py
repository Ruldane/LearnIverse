"""An extractor that says what a test wants, and remembers what it received."""

from collections.abc import Callable

from learniverse.kernel.errors import Unavailable
from learniverse.modules.ingest.public import CannotRead, Kind, Line, Opened, Unreadable
from tests.fakes.pictures import jpeg

PAGES = [
    [
        Line("Léa partage un gâteau.", 0.1, 0.2, 0.5, 0.03, "recognised", 91),
        Line("Combien de parts ?", 0.1, 0.3, 0.4, 0.03, "recognised", 38),
    ],
    [Line("Page 2", 0.4, 0.9, 0.1, 0.02, "written", None)],
]

# The second page alone: the first one could not be drawn.
PICTURE = jpeg(1414, 2000)


class FakeExtractor:
    def __init__(self) -> None:
        self.received: list[tuple[Kind, bytes]] = []
        self.refuses: Unreadable | None = None
        self.stopped = False
        self.pages = PAGES
        self.meanwhile: Callable[[], object] = lambda: None

    async def read(self, kind: Kind, content: bytes) -> Opened:
        self.received.append((kind, content))
        self.meanwhile()
        if self.stopped:
            raise Unavailable("extractor")
        if self.refuses:
            raise CannotRead(self.refuses)
        return Opened(self.pages, [PICTURE if page == 1 else None for page in range(len(self.pages))])
