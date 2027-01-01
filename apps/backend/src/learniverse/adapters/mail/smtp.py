"""The letter to the owner, and the mail server that takes it. See docs/runbooks/alert-mail.md."""

import asyncio
import smtplib
import ssl
from collections.abc import Callable, Mapping
from email.message import EmailMessage
from email.utils import formatdate
from pathlib import Path
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, SecretStr, ValidationError

from learniverse.kernel.errors import Unavailable
from learniverse.modules.safeguarding.public import Alert

# For each word exchanged. The worker waits longer than that, and tries again after a minute.
SECONDS = 15.0
type Address = Annotated[str, Field(pattern=r"^[!-?A-~]+@[!-?A-~]+$", max_length=254)]

LETTER = """\
A child opened the page "Talk to someone" of Learniverse and asked for help, on {when}.

Reference: {reference}

This e-mail does not say who the child is, nor what they chose, because it travels through other companies.
To know, sign in and open {page}

Do not tell the family before you are sure that the danger is not there.
The child read at once which numbers to call, and was asked to speak to an adult they trust.
If you believe that a child is in danger now, call yourself. In France: 119, day and night, or 112.
"""
TRIAL = """\
This is a trial. No child asked for anything.

The alerts of Learniverse will arrive at this address.
"""


class Account(BaseModel):
    """Typed by the owner in `.secrets/mail_account.json`. Never in Git, never in a log."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)

    host: str = Field(pattern=r"^[A-Za-z0-9.-]+$")
    # The two that travel encrypted.
    port: Literal[465, 587]
    user: Address
    password: SecretStr = Field(min_length=1)
    to: Address


def read_account(environment: Mapping[str, str]) -> Account:
    """Stop the process when something is wrong, without repeating what the file says."""
    path = environment.get("MAIL_ACCOUNT_FILE")
    if not path:
        raise SystemExit("Missing setting: MAIL_ACCOUNT_FILE")
    try:
        return Account.model_validate_json(Path(path).read_bytes())
    except OSError:
        raise SystemExit(f"{path} cannot be read.") from None
    except ValidationError as error:
        fields = sorted({str(one["loc"][0]) if one["loc"] else "the whole file" for one in error.errors()})
        raise SystemExit(f"{path}: look again at {', '.join(fields)}.") from None


def connect(account: Account) -> smtplib.SMTP:
    """Encrypted, with a certificate that is checked, before the password is said."""
    checked = ssl.create_default_context()
    if account.port == 465:
        server: smtplib.SMTP = smtplib.SMTP_SSL(account.host, 465, timeout=SECONDS, context=checked)
    else:
        server = smtplib.SMTP(account.host, 587, timeout=SECONDS)
        server.starttls(context=checked)
    server.login(account.user, account.password.get_secret_value())
    return server


def letter(account: Account, alert: Alert, page: str) -> EmailMessage:
    when = f"{alert.raised_at.day} {alert.raised_at:%B %Y} at {alert.raised_at:%H:%M} UTC"
    message = _message(
        account, "a child asks for help", LETTER.format(when=when, reference=alert.id, page=page)
    )
    # The same one for a second try: a mail program can show it once.
    message["Message-ID"] = f"<{alert.id}@learniverse.invalid>"
    return message


def trial(account: Account) -> EmailMessage:
    return _message(account, "a trial of the alerts", TRIAL)


def _message(account: Account, subject: str, body: str) -> EmailMessage:
    message = EmailMessage()
    message["From"], message["To"] = account.user, account.to
    message["Subject"], message["Date"] = f"Learniverse: {subject}", formatdate()
    message.set_content(body)
    return message


class SmtpPostbox:
    def __init__(
        self, account: Account, page: str, connect: Callable[[Account], smtplib.SMTP] = connect
    ) -> None:
        self.account, self._page, self._connect = account, page, connect

    async def post(self, alert: Alert) -> None:
        await self.send(letter(self.account, alert, self._page))

    async def send(self, message: EmailMessage) -> None:
        try:
            await asyncio.to_thread(self._send, message)
        except (OSError, smtplib.SMTPException) as error:
            # Its text can hold an address.
            raise Unavailable(f"mail server: {type(error).__name__}") from None

    def _send(self, message: EmailMessage) -> None:
        with self._connect(self.account) as server:
            server.send_message(message)
