"""A web that holds what a test wants, and remembers who was asked."""

from collections.abc import Callable

from learniverse.kernel.errors import Unavailable
from learniverse.modules.ingest.public import CannotOpen, Fetched, Unopened
from tests.fakes.pictures import PDF


class FakeFetcher:
    def __init__(self) -> None:
        self.asked: list[str] = []
        self.brings = Fetched("https://school.example/new/paper.pdf", "application/pdf", PDF)
        self.refuses: Unopened | None = None
        self.stopped = False
        self.meanwhile: Callable[[], object] = lambda: None

    async def open(self, address: str) -> Fetched:
        self.asked.append(address)
        self.meanwhile()
        if self.stopped:
            raise Unavailable("fetcher")
        if self.refuses:
            raise CannotOpen(self.refuses)
        return self.brings
