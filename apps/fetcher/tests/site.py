"""An invented web: names, the addresses that they give, and one server that answers for all of them."""

import socket
import ssl
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread

import trustme

from fetcher.network import Ways

# Real public addresses that nobody reaches from here: every connection goes to the server of the test.
PUBLIC = "93.184.215.14"
OTHER = "2606:2800:21f:cb07:6820:80da:af6b:8b2c"
type Page = Callable[[BaseHTTPRequestHandler], None]


def says(
    body: bytes = b"<p>Hello</p>", kind: str | None = "text/html", status: int = 200, **more: str
) -> Page:
    def page(asked: BaseHTTPRequestHandler) -> None:
        asked.send_response(status)
        headers = {"Content-Length": str(len(body)), **{k.replace("_", "-"): v for k, v in more.items()}}
        if kind:
            headers["Content-Type"] = kind
        for name, value in headers.items():
            asked.send_header(name, value)
        asked.end_headers()
        asked.wfile.write(body)

    return page


def moves(to: str, status: int = 302) -> Page:
    return says(b"", None, status, Location=to)


def drips(seconds: float) -> Page:
    """One letter from time to time: never silent, never done."""

    def page(asked: BaseHTTPRequestHandler) -> None:
        asked.send_response(200)
        asked.send_header("Content-Type", "text/html")
        asked.end_headers()
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            asked.wfile.write(b"a")
            time.sleep(0.05)

    return page


class Site:
    """`names` says what a name gives each time that it is asked, the last answer again at the end."""

    def __init__(self) -> None:
        self.pages: dict[str, Page] = {}
        self.names: dict[str, list[list[str]]] = {}
        self.asked: list[tuple[str, dict[str, str]]] = []
        self.looked_up: list[str] = []
        self.connected: list[tuple[str, int]] = []
        self.closed: set[str] = set()
        self.silence_s = 5.0
        self.authority = trustme.CA()
        self.signer = self.authority
        self.ports: dict[int, int] = {}

    def resolve(self, host: str, port: int) -> list[str]:
        self.looked_up.append(host)
        answers = self.names.get(host, [[PUBLIC]])
        return answers.pop(0) if len(answers) > 1 else answers[0]

    def connect(self, ip: str, port: int) -> socket.socket:
        self.connected.append((ip, port))
        if ip in self.closed:
            raise ConnectionRefusedError
        return socket.create_connection(("127.0.0.1", self.ports[port]), timeout=self.silence_s)

    def trust(self) -> ssl.SSLContext:
        context = ssl.create_default_context()
        self.authority.configure_trust(context)
        return context

    @property
    def ways(self) -> Ways:
        return Ways(self.resolve, self.connect, self.trust)


@contextmanager
def invented() -> Iterator[Site]:
    site = Site()

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            site.asked.append((self.path, dict(self.headers.items())))
            try:
                site.pages.get(self.path, says(b"", None, 404))(self)
            except OSError:
                self.close_connection = True

        def log_message(self, format: str, *args: object) -> None: ...

    class Quiet(ThreadingHTTPServer):
        daemon_threads = True

        def handle_error(self, request: object, client_address: object) -> None: ...

    class Secure(Quiet):
        def finish_request(self, request: object, client_address: object) -> None:
            assert isinstance(request, socket.socket)
            context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            site.signer.issue_cert("school.example").configure_cert(context)
            with context.wrap_socket(request, server_side=True) as secure:
                Handler(secure, client_address, self)

    servers = {80: Quiet(("127.0.0.1", 0), Handler), 443: Secure(("127.0.0.1", 0), Handler)}
    for port, server in servers.items():
        site.ports[port] = server.server_address[1]
        Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True).start()
    try:
        yield site
    finally:
        for server in servers.values():
            server.shutdown()
            server.server_close()
