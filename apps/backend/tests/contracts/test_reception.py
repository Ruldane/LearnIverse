"""A file arrives in pieces, from somebody who may be slow, silent or too generous."""

import asyncio
from collections.abc import AsyncIterator
from uuid import uuid4

import pytest
from starlette.requests import ClientDisconnect

from learniverse.kernel.errors import Unavailable
from learniverse.transports.http.errors import ApiError
from learniverse.transports.http.reception import Reception

ANA, BEN = uuid4(), uuid4()


async def pieces(*sent: bytes | float | Exception) -> AsyncIterator[bytes]:
    for one in sent:
        if isinstance(one, Exception):
            raise one
        if isinstance(one, bytes):
            yield one
        else:
            await asyncio.sleep(one)


def test_the_pieces_are_put_together() -> None:
    assert asyncio.run(Reception().read(pieces(b"ab", b"", b"cd"), 4)) == b"abcd"


def test_it_stops_at_the_limit_without_waiting_for_the_rest() -> None:
    after = []

    async def endless() -> AsyncIterator[bytes]:
        while True:
            after.append(1)
            yield b"abc"

    with pytest.raises(ApiError) as refused:
        asyncio.run(Reception().read(endless(), 4))
    assert (refused.value.status, refused.value.code, len(after)) == (413, "too_large", 2)


@pytest.mark.parametrize(
    ("sent", "whole_s"),
    [((b"a", 2.0, b"b"), 60), ((*[b"a", 0.03] * 20,), 0.3), ((b"a", ClientDisconnect()), 60)],
    ids=["silent", "drop by drop", "gone"],
)
def test_nobody_keeps_a_place_by_being_slow(
    sent: tuple[bytes | float | Exception, ...], whole_s: float
) -> None:
    with pytest.raises(ApiError) as refused:
        asyncio.run(Reception(silence_s=0.1, whole_s=whole_s).read(pieces(*sent), 100))
    assert (refused.value.status, refused.value.code) == (408, "too_slow")


def test_one_place_for_each_person_and_a_few_for_everybody() -> None:
    async def scene() -> None:
        reception = Reception(at_once=2)
        async with reception.place(ANA):
            with pytest.raises(Unavailable):
                async with reception.place(ANA):
                    raise AssertionError
            async with reception.place(BEN):
                with pytest.raises(Unavailable):
                    async with reception.place(uuid4()):
                        raise AssertionError
            with pytest.raises(ZeroDivisionError):
                async with reception.place(BEN):
                    raise ZeroDivisionError
            async with reception.place(BEN):
                pass
        async with reception.place(ANA):
            pass

    asyncio.run(scene())
