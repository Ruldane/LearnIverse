"""The words of a web page: title, headings and paragraphs, one on each line. Nothing else comes out."""

from fetcher.address import Refused
from fetcher.letters import read_letters, seen
from fetcher.page import ARTICLE, MAIN, PAGE, Block, Reader

# Under this, a part that says it is the main one is only a frame.
ENOUGH = 250


def article(content: bytes, charset: str | None) -> str:
    reader = Reader()
    reader.feed(read_letters(content, charset))
    reader.close()
    reader.end()
    blocks = _chosen(reader.blocks)
    if not any(letter.isalnum() for block in blocks for letter in block.text):
        raise Refused("no_text")
    lines = [block.text for block in blocks]
    if not any(block.level == 1 for block in blocks):
        titles = [block.text for block in reader.blocks if block.level == 1]
        title = titles[0] if titles else seen("".join(reader.title))
        if title and title not in lines:
            lines.insert(0, title)
    return "\n".join(lines)


def _chosen(blocks: list[Block]) -> list[Block]:
    for least in (MAIN, ARTICLE):
        kept = _kept([block for block in blocks if block.where >= least])
        if sum(len(block.text) for block in kept) >= ENOUGH:
            return kept
    return _kept([block for block in blocks if block.where >= PAGE])


def _kept(blocks: list[Block]) -> list[Block]:
    """Without the lists of links, and without a heading that had nothing else under it."""
    kept: list[Block] = []
    only_links = False
    for block in blocks:
        if block.level and only_links:
            kept.pop()
        if block.level or not block.leads_away:
            kept.append(block)
            only_links = False
        else:
            only_links = bool(kept and kept[-1].level)
    return kept[:-1] if only_links else kept
