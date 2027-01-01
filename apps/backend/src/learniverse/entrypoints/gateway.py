"""The only process that talks to a provider. It has no password and no database. See ADR 0037."""

import logging
import os
from collections.abc import Mapping

import uvicorn

from learniverse.adapters.gateway.server import create_app
from learniverse.adapters.providers.fixture import FixtureProvider
from learniverse.ai.gateway.contracts import Provider
from learniverse.ai.gateway.doorkeeper import PURPOSES, Doorkeeper


def provider(environment: Mapping[str, str]) -> Provider:
    """A name that is not known stops the process: nobody finds out later that another provider answered."""
    name = environment.get("AI_PROVIDER", "")
    if name != "fixture":
        raise SystemExit(f"AI_PROVIDER is {name!r}. Only 'fixture' works today, see docs/ai/providers.md.")
    return FixtureProvider()


if __name__ == "__main__":
    logging.basicConfig(level=logging.WARNING, format="%(message)s")
    logging.getLogger("learniverse").setLevel(logging.INFO)
    app = create_app(Doorkeeper(provider(os.environ), PURPOSES))
    uvicorn.run(app, host="0.0.0.0", port=8000, log_config=None, access_log=False, server_header=False)
