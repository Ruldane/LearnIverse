"""The only way out. The address that was checked is the one that is used: a name cannot change its answer."""

import socket
import ssl
from collections.abc import Callable
from dataclasses import dataclass
from http.client import HTTPConnection
from ipaddress import IPv6Address, IPv6Network, ip_address

from fetcher.address import Address, Refused

# The part of IPv6 that is given to the world. An older address that travels inside another one is out of it.
WORLD = IPv6Network("2000::/3")
SILENCE_S = 10.0
MOST_TRIED = 4


@dataclass(frozen=True)
class Ways:
    """How names are looked up, how a connection is made, and who is trusted. The tests give others."""

    resolve: Callable[[str, int], list[str]]
    connect: Callable[[str, int], socket.socket]
    trust: Callable[[], ssl.SSLContext]


def is_public(text: str) -> bool:
    try:
        ip = ip_address(text)
    except ValueError:
        return False
    if isinstance(ip, IPv6Address):
        return ip in WORLD and ip.is_global
    return ip.is_global and not ip.is_multicast


def open_way(address: Address, ways: Ways) -> HTTPConnection:
    """One address that is not public is enough to refuse the name: nobody knows which one comes next."""
    found = ways.resolve(address.host, address.port)
    if not found:
        raise Refused("not_found")
    if not all(is_public(ip) for ip in found):
        raise Refused("not_public")
    connection = HTTPConnection(address.host, address.port)
    connection.sock = _first(found[:MOST_TRIED], address.port, ways)
    if address.scheme == "https":
        try:
            connection.sock = ways.trust().wrap_socket(connection.sock, server_hostname=address.host)
        except ssl.SSLCertVerificationError:
            connection.close()
            raise Refused("not_secure") from None
    return connection


def _first(found: list[str], port: int, ways: Ways) -> socket.socket:
    for ip in found:
        try:
            return ways.connect(ip, port)
        except OSError:
            continue
    raise Refused("unreachable")


def _resolve(host: str, port: int) -> list[str]:
    try:
        answers = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except socket.gaierror as error:
        raise Refused("not_found" if error.errno == socket.EAI_NONAME else "unreachable") from None
    return [str(where[0]) for *_, where in answers]


def _connect(ip: str, port: int) -> socket.socket:
    return socket.create_connection((ip, port), timeout=SILENCE_S)


REAL = Ways(_resolve, _connect, ssl.create_default_context)
