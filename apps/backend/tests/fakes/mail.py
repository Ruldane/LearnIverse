"""A mail server on this computer that keeps what it receives, or refuses."""

import smtplib
from collections.abc import Iterator
from contextlib import contextmanager
from email import message_from_bytes, policy
from email.message import EmailMessage
from socketserver import StreamRequestHandler, ThreadingTCPServer
from threading import Thread

from learniverse.adapters.mail.smtp import Account

ACCOUNT = Account.model_validate(
    {
        "host": "mail.example",
        "port": 587,
        "user": "app@mail.example",
        "password": "a test",  # of nobody
        "to": "owner@mail.example",
    }
)


class MailServer(ThreadingTCPServer):
    daemon_threads = True

    def __init__(self, refuses: bool) -> None:
        super().__init__(("127.0.0.1", 0), Talk)
        self.refuses, self.letters, self.to = refuses, list[EmailMessage](), list[str]()

    def connect(self, _: Account) -> smtplib.SMTP:
        return smtplib.SMTP("127.0.0.1", self.server_address[1], timeout=5)


class Talk(StreamRequestHandler):
    server: MailServer

    def _say(self, line: str) -> None:
        self.wfile.write(f"{line}\r\n".encode())

    def handle(self) -> None:
        self._say("220 here")
        while line := self.rfile.readline().decode().strip():
            word = line.upper()
            if word.startswith("RCPT") and self.server.refuses:
                self._say("550 owner@mail.example is unknown here")
            elif word.startswith("DATA"):
                self._say("354 go")
                self._keep()
            elif word.startswith("QUIT"):
                return self._say("221 bye")
            else:
                if word.startswith("RCPT"):
                    self.server.to.append(line)
                self._say("250 ok")

    def _keep(self) -> None:
        said = b""
        while not said.endswith(b"\r\n.\r\n"):
            said += self.rfile.readline()
        self.server.letters.append(message_from_bytes(said[:-5], policy=policy.default))
        self._say("250 kept")


@contextmanager
def mail_server(refuses: bool = False) -> Iterator[MailServer]:
    with MailServer(refuses) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            yield server
        finally:
            server.shutdown()
