"""The only process that sends an e-mail. It has the mail account and no database. See ADR 0049."""

import asyncio
import logging
import os
import sys

import uvicorn

from learniverse.adapters.mail.server import create_app
from learniverse.adapters.mail.smtp import SmtpPostbox, read_account, trial
from learniverse.kernel.errors import Unavailable


def try_it(postbox: SmtpPostbox) -> None:
    """One letter that says it is a trial, to the address of the owner."""
    try:
        asyncio.run(postbox.send(trial(postbox.account)))
    except Unavailable as problem:
        raise SystemExit(f"Not sent. {problem}. See docs/runbooks/alert-mail.md.") from None
    print("Sent. Look in the box of the address that you wrote, and among the unwanted ones.")


if __name__ == "__main__":
    logging.basicConfig(level=logging.WARNING, format="%(message)s")
    box = SmtpPostbox(read_account(os.environ), f"{os.environ['PUBLIC_URL']}/alerts")
    if sys.argv[1:] == ["trial"]:
        try_it(box)
    else:
        uvicorn.run(
            create_app(box), host="0.0.0.0", port=8000, log_config=None, access_log=False, server_header=False
        )
