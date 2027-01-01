"""A prompt is a folder: its rules, its manifest, its history and its cases. See ADR 0045."""

import tomllib
from pathlib import Path

from pydantic import BaseModel, ConfigDict

from learniverse.ai.context.wanted import Prompt

PROMPTS = Path(__file__).parent


class Manifest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    name: str
    version: str
    purpose: str
    most_output_tokens: int


def prompt(folder: str) -> Prompt:
    """Read when a process starts, so that a missing file stops it there and not in a lesson."""
    said = Manifest.model_validate(tomllib.loads((PROMPTS / folder / "manifest.toml").read_text("utf-8")))
    return Prompt(
        name=f"{said.name}/{said.version}",
        purpose=said.purpose,
        instructions=(PROMPTS / folder / "system.md").read_text("utf-8").strip(),
        most_output_tokens=said.most_output_tokens,
    )
