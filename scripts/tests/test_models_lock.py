"""The files of a model are named in the lock, for people, and in the image, for Docker. Both say the same."""

import json
import re
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[2]
MODELS: list[dict[str, Any]] = json.loads((ROOT / "infra/models.lock.json").read_text(encoding="utf-8"))[
    "models"
]
TAKEN = re.compile(r"(?m)^ADD .*--checksum=sha256:([0-9a-f]{64}) (https://\S+) ")


@pytest.mark.parametrize("model", MODELS, ids=lambda model: str(model["name"]))
def test_the_image_takes_exactly_the_files_of_the_lock(model: dict[str, Any]) -> None:
    dockerfile = (ROOT / model["used_by"] / "Dockerfile").read_text(encoding="utf-8")
    locked = {
        (file["sha256"], f"{model['source']}/resolve/{model['revision']}/{file['path']}")
        for file in model["files"]
    }
    assert re.fullmatch(r"[0-9a-f]{40}", model["revision"]), "a name such as main can move"
    assert set(TAKEN.findall(dockerfile)) == locked
    assert dockerfile.count("https://") == len(locked), "something is taken without a digest"


@pytest.mark.parametrize(
    "model", [one for one in MODELS if "space" in one], ids=lambda model: str(model["name"])
)
def test_the_code_names_the_same_space(model: dict[str, Any]) -> None:
    code = (ROOT / model["used_by"] / "src/encoder/model.py").read_text(encoding="utf-8")
    assert f'SPACE = "{model["space"]}"' in code
    assert model["revision"][:8] in model["space"]


def test_every_image_with_a_model_is_in_the_lock() -> None:
    taking = {
        path.parent.relative_to(ROOT).as_posix()
        for path in (ROOT / "apps").glob("*/Dockerfile")
        if "https://" in path.read_text(encoding="utf-8")
    }
    assert taking == {model["used_by"] for model in MODELS}
