"""Local initialization creates what is missing and never touches what exists."""

import os
import stat
from pathlib import Path

import pytest

from scripts.bootstrap.init_local import LOCAL_SECRETS, init_local

EXAMPLE = "APP_ENV=development\nAI_PROVIDER=fixture\n"


@pytest.fixture
def root(tmp_path: Path) -> Path:
    (tmp_path / ".env.example").write_text(EXAMPLE, encoding="utf-8")
    return tmp_path


def secrets(root: Path) -> dict[str, bytes]:
    return {path.name: path.read_bytes() for path in (root / ".secrets").iterdir()}


def test_first_run_creates_settings_and_every_secret(root: Path) -> None:
    init_local(root)
    assert (root / ".env").read_text(encoding="utf-8") == EXAMPLE
    created = secrets(root)
    assert set(created) == set(LOCAL_SECRETS)
    assert all(len(value) >= 32 for value in created.values())
    assert len(set(created.values())) == len(LOCAL_SECRETS)


def test_the_proof_of_the_gateway_is_made_and_a_provider_key_never_is() -> None:
    assert "gateway_token" in LOCAL_SECRETS
    assert [name for name in LOCAL_SECRETS if "api_key" in name] == []


def test_second_run_changes_no_byte(root: Path) -> None:
    init_local(root)
    (root / ".env").write_text("APP_ENV=test\n", encoding="utf-8")
    before = secrets(root)
    init_local(root)
    assert secrets(root) == before
    assert (root / ".env").read_text(encoding="utf-8") == "APP_ENV=test\n"


def test_interrupted_run_is_completed(root: Path) -> None:
    init_local(root)
    before = secrets(root)
    lost, emptied, *_ = LOCAL_SECRETS
    (root / ".secrets" / lost).unlink()
    (root / ".secrets" / emptied).chmod(0o600)
    (root / ".secrets" / emptied).write_bytes(b"")
    (root / ".secrets" / f"{lost}.tmp").write_bytes(b"half")
    init_local(root)
    after = secrets(root)
    assert set(after) == set(LOCAL_SECRETS)
    assert after[emptied]
    assert all(after[name] == before[name] for name in LOCAL_SECRETS if name not in {lost, emptied})


def test_report_names_files_but_never_values(root: Path) -> None:
    report = "\n".join(init_local(root) + init_local(root))
    assert LOCAL_SECRETS[0] in report
    assert not [value for value in secrets(root).values() if value.decode() in report]


def test_new_setting_is_announced_not_written(root: Path) -> None:
    (root / ".env").write_text("APP_ENV=test\n", encoding="utf-8")
    assert any("AI_PROVIDER" in line for line in init_local(root))
    assert "AI_PROVIDER" not in (root / ".env").read_text(encoding="utf-8")


def test_unknown_files_of_the_operator_are_kept(root: Path) -> None:
    (root / ".secrets").mkdir()
    (root / ".secrets" / "openai_api_key").write_text("operator-value", encoding="utf-8")
    init_local(root)
    assert secrets(root)["openai_api_key"] == b"operator-value"


@pytest.mark.skipif(os.name == "nt", reason="POSIX permissions")
def test_other_host_users_cannot_enter_but_containers_can_read(root: Path) -> None:
    init_local(root)
    folder = root / ".secrets"
    assert stat.S_IMODE(folder.stat().st_mode) == 0o700
    assert stat.S_IMODE((folder / LOCAL_SECRETS[0]).stat().st_mode) == 0o444


def test_missing_example_is_explained(tmp_path: Path) -> None:
    with pytest.raises(SystemExit, match=r"\.env\.example"):
        init_local(tmp_path)
