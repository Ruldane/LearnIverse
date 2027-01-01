"""The only process that talks to a provider. It has no password and no database. See ADR 0037."""

import logging
import os
from collections.abc import Mapping

import uvicorn

from learniverse.adapters.gateway.server import create_app
from learniverse.adapters.providers.anthropic import AnthropicProvider
from learniverse.adapters.providers.fixture import FixtureProvider
from learniverse.ai.gateway.contracts import Provider
from learniverse.ai.gateway.doorkeeper import PURPOSES, Doorkeeper
from learniverse.bootstrap.secret_files import secret

# Each one was asked for real. Another may think, refuse or count in another way: try it, then add it.
TRIED = ("claude-opus-5-6",)


def provider(environment: Mapping[str, str]) -> Provider:
    """A name that is not known stops the process: nobody finds out later that another provider answered."""
    name = environment.get("AI_PROVIDER", "")
    if name == "fixture":
        return FixtureProvider()
    if name != "anthropic":
        raise SystemExit(f"AI_PROVIDER is {name!r}, see docs/ai/providers.md.")
    model = environment.get("ANTHROPIC_MODEL", "")
    if model not in TRIED:
        raise SystemExit(f"ANTHROPIC_MODEL is {model!r}. Tried: {', '.join(TRIED)}.")
    return AnthropicProvider(secret(environment, "ANTHROPIC_API_KEY_FILE"), model)


if __name__ == "__main__":
    logging.basicConfig(level=logging.WARNING, format="%(message)s")
    logging.getLogger("learniverse").setLevel(logging.INFO)
    proof = secret(os.environ, "GATEWAY_TOKEN_FILE")
    app = create_app(Doorkeeper(provider(os.environ), PURPOSES), proof)
    uvicorn.run(app, host="0.0.0.0", port=8000, log_config=None, access_log=False, server_header=False)
