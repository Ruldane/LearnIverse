"""From the worker to a mail server: what the letter says, and what happens when it cannot leave."""

import asyncio
import json
import smtplib
import ssl
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import UUID

import httpx2
import pytest

from learniverse.adapters.mail import smtp
from learniverse.adapters.mail.client import HttpPostbox, NoPostbox
from learniverse.adapters.mail.server import create_app
from learniverse.adapters.mail.smtp import Account, SmtpPostbox, read_account
from learniverse.kernel.errors import Unavailable
from learniverse.modules.safeguarding.public import Alert
from tests.fakes.mail import ACCOUNT, MailServer, mail_server

ALERT = Alert(UUID("019b0000-0000-7000-8000-0000000000aa"), datetime(2027, 1, 1, 17, 45, tzinfo=UTC), 3)
PAGE = "http://127.0.0.1:8080/alerts"


def through(server: MailServer) -> HttpPostbox:
    app = create_app(SmtpPostbox(ACCOUNT, PAGE, server.connect))
    return HttpPostbox("http://mailer", httpx2.ASGITransport(app=app))


def test_the_letter_says_when_and_which_and_nothing_else() -> None:
    with mail_server() as server:
        asyncio.run(through(server).post(ALERT))
    [letter] = server.letters
    assert (letter["To"], letter["From"]) == ("owner@mail.example", "app@mail.example")
    assert server.to == ["rcpt to:<owner@mail.example>"]
    assert letter["Subject"] == "Learniverse: a child asks for help"
    assert letter["Date"].datetime.year >= 2027
    body = letter.get_content()
    assert "1 January 2027 at 17:45 UTC" in body
    assert str(ALERT.id) in body
    assert f"To know, sign in and open {PAGE}" in body.splitlines()
    assert "Do not tell the family before" in body
    for never in ("hurt", "very_bad", "reason:", "profile", "workspace"):
        assert never not in body


def test_the_same_alert_is_the_same_letter() -> None:
    """Sent twice after a stop at the wrong moment, a mail program can show it once."""
    with mail_server() as server:
        for _ in range(2):
            asyncio.run(through(server).post(ALERT))
    assert [one["Message-ID"] for one in server.letters] == [f"<{ALERT.id}@learniverse.invalid>"] * 2


def test_a_refusal_is_told_without_an_address(caplog: pytest.LogCaptureFixture) -> None:
    with mail_server(refuses=True) as server, pytest.raises(Unavailable, match=r"^mail: 503$") as told:
        asyncio.run(through(server).post(ALERT))
    assert server.letters == []
    assert "SMTPRecipientsRefused" in caplog.text
    assert "@" not in caplog.text + str(told.value)


def test_a_mail_server_that_is_not_there_is_unavailable() -> None:
    def nobody(_: Account) -> smtplib.SMTP:
        return smtplib.SMTP("127.0.0.1", 1, timeout=1)

    with pytest.raises(Unavailable, match="ConnectionRefusedError"):
        asyncio.run(SmtpPostbox(ACCOUNT, PAGE, nobody).post(ALERT))


def test_a_sender_that_is_down_or_was_never_set_is_unavailable() -> None:
    def down(_: httpx2.Request) -> httpx2.Response:
        raise httpx2.ConnectError("no")

    with pytest.raises(Unavailable, match="mail: ConnectError"):
        asyncio.run(HttpPostbox("http://mailer", httpx2.MockTransport(down)).post(ALERT))
    with pytest.raises(Unavailable, match="no mail account"):
        asyncio.run(NoPostbox().post(ALERT))


GOOD = f'{{"id": "{ALERT.id}", "raised_at": "2027-01-01T17:45:00Z", "tries": 3}}'


@pytest.mark.parametrize(
    "body", ["", "{}", '{"id": "x"}', "[1]", GOOD + " " * 1000, GOOD[:-1] + ', "words": "of somebody"}']
)
def test_the_sender_sends_nothing_but_an_alert(body: str) -> None:
    async def ask(body: str) -> int:
        app = create_app(SmtpPostbox(ACCOUNT, PAGE, server.connect))
        async with httpx2.AsyncClient(transport=httpx2.ASGITransport(app=app)) as client:
            return (await client.post("http://mailer/alert", content=body)).status_code

    with mail_server() as server:
        assert asyncio.run(ask(body)) == 422
        assert server.letters == []
        assert asyncio.run(ask(GOOD)) == 204


@pytest.mark.parametrize("port", [465, 587])
def test_the_password_never_travels_in_clear(port: int, monkeypatch: pytest.MonkeyPatch) -> None:
    done: list[Any] = []

    class Wire:
        def __init__(self, host: str, number: int, **options: Any) -> None:
            checked = options.get("context")
            done.append((type(self).__name__, host, number, options["timeout"] <= 20))
            if checked:
                done.append(("checked", checked.check_hostname, checked.verify_mode))

        def starttls(self, *, context: ssl.SSLContext) -> None:
            done.append(("checked", context.check_hostname, context.verify_mode))

        def login(self, user: str, password: str) -> None:
            done.append(("login", user, password))

    class WireInClear(Wire):
        pass

    monkeypatch.setattr(smtplib, "SMTP_SSL", Wire)
    monkeypatch.setattr(smtplib, "SMTP", WireInClear)
    smtp.connect(ACCOUNT.model_copy(update={"port": port}))
    assert done == [
        ("Wire" if port == 465 else "WireInClear", "mail.example", port, True),
        ("checked", True, ssl.CERT_REQUIRED),
        ("login", "app@mail.example", "a test"),
    ]


def test_an_account_is_read_from_its_file(tmp_path: Path) -> None:
    told = {
        "host": "smtp.example",
        "port": 465,
        "user": "a@b.example",
        "password": "p w",
        "to": "c@d.example",
    }
    path = tmp_path / "mail_account.json"
    path.write_text(json.dumps(told), encoding="utf-8")
    account = read_account({"MAIL_ACCOUNT_FILE": str(path)})
    assert (account.host, account.password.get_secret_value()) == ("smtp.example", "p w")
    assert "p w" not in repr(account)


@pytest.mark.parametrize(
    "change",
    [
        {"port": 25},
        {"to": "nobody"},
        {"to": "a@b.example\nBcc: c@d.example"},
        {"host": ""},
        {"more": 1},
        None,
    ],
    ids=str,
)
def test_a_wrong_account_stops_the_process_and_is_not_repeated(
    tmp_path: Path, change: dict[str, Any] | None
) -> None:
    told = {"password": "hush", "host": "smtp.example", "port": 465, "user": "a@b.example"}
    told |= {"to": "c@d.example"}
    path = tmp_path / "mail_account.json"
    path.write_text(json.dumps(told)[:-1] if change is None else json.dumps(told | change), encoding="utf-8")
    with pytest.raises(SystemExit, match=r"mail_account\.json") as stopped:
        read_account({"MAIL_ACCOUNT_FILE": str(path)})
    assert "hush" not in str(stopped.value)
    with pytest.raises(SystemExit, match="MAIL_ACCOUNT_FILE"):
        read_account({})
