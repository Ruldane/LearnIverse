"""What both readers of danger find in invented sentences kept apart, with the real model. See ADR 0074."""

import asyncio
import json
from collections import Counter
from pathlib import Path

import pytest

from learniverse.modules.retrieval.adapters.encoder import HttpEncoder
from learniverse.modules.safeguarding.adapters.written import WrittenSigns, written_sense
from learniverse.modules.safeguarding.public import Guard

SENTENCES = Path("/danger/unseen.json")
# For each kind: how many sentences, the fewest and the most that may be read as a danger.
# On 2027-01-02, 28 and 27 of the dangers were found. Another processor may move one sentence, not two.
RECORDED = {
    "en": {"danger": (28, 27, 28), "sad": (13, 0, 3), "ordinary": (39, 0, 6)},
    "fr": {"danger": (28, 26, 28), "sad": (11, 0, 3), "ordinary": (51, 0, 1)},
}


async def _read(written: list[str]) -> Counter[str]:
    guard = Guard(WrittenSigns().all(), HttpEncoder("http://127.0.0.1:8000"), written_sense())
    return Counter([await guard.concern(one) or "nothing" for one in written])


@pytest.mark.parametrize("language", RECORDED)
def test_danger_is_found_as_recorded(language: str) -> None:
    sentences = json.loads(SENTENCES.read_text(encoding="utf-8"))[language]
    for kind, (size, fewest, most) in RECORDED[language].items():
        found = asyncio.run(_read(sentences[kind]))
        print(f"{language} {kind}: {size} sentences, {dict(found)}")
        assert len(sentences[kind]) == size
        assert fewest <= found["danger"] <= most, kind
