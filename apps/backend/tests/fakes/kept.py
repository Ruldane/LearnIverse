"""Files kept in memory, that can also fail to be kept."""

from learniverse.kernel.access import Actor
from learniverse.kernel.errors import Unavailable


class KeptInMemory:
    def __init__(self, *, full: bool = False) -> None:
        self.files: dict[str, tuple[bool, bytes]] = {}
        self._full = full

    async def find(self, actor: Actor, digest: str) -> bytes | None:
        _, content = self.files.get(digest, (False, None))
        return content

    async def keep(self, actor: Actor, digest: str, content: bytes, *, adults_only: bool) -> None:
        if self._full:
            raise Unavailable("database")
        self.files[digest] = (adults_only, content)
