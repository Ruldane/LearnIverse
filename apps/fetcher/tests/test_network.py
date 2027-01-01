"""The real ways out, tried on this computer only: who is trusted, how long a silence lasts, a name."""

import socket
import ssl
from typing import Any

import pytest

from fetcher.address import Refused
from fetcher.network import REAL, SILENCE_S


def test_a_certificate_is_always_checked() -> None:
    trusted = REAL.trust()
    assert (trusted.verify_mode, trusted.check_hostname) == (ssl.CERT_REQUIRED, True)
    assert trusted.get_ca_certs()


def test_a_silence_has_an_end() -> None:
    with (
        socket.create_server(("127.0.0.1", 0)) as server,
        REAL.connect("127.0.0.1", server.getsockname()[1]) as way,
    ):
        assert way.gettimeout() == SILENCE_S


def test_a_name_gives_its_addresses() -> None:
    assert set(REAL.resolve("localhost", 80)) & {"127.0.0.1", "::1"}


@pytest.mark.parametrize(
    ("error", "code"), [(socket.EAI_NONAME, "not_found"), (socket.EAI_AGAIN, "unreachable")]
)
def test_a_name_that_gives_nothing_is_told(monkeypatch: pytest.MonkeyPatch, error: int, code: str) -> None:
    def nothing(*_: Any, **__: Any) -> None:
        raise socket.gaierror(error, "")

    monkeypatch.setattr(socket, "getaddrinfo", nothing)
    with pytest.raises(Refused) as refusal:
        REAL.resolve("school.example", 443)
    assert refusal.value.code == code
