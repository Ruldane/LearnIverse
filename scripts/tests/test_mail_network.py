"""Who can send an e-mail, and what the process that sends can reach."""

from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[2]
MAIL = "infra/compose/mail.yaml"


def _read(name: str) -> dict[str, Any]:
    told: dict[str, Any] = yaml.safe_load((ROOT / name).read_text(encoding="utf-8"))
    return told


def test_the_sender_has_the_account_and_no_database() -> None:
    mailer = _read(MAIL)["services"]["mailer"]
    assert mailer["secrets"] == ["mail_account"]
    assert mailer["networks"] == ["mail_net", "mail_out"]
    assert mailer["environment"] == {
        "MAIL_ACCOUNT_FILE": "/run/secrets/mail_account",
        "PUBLIC_URL": "${PUBLIC_URL:-http://127.0.0.1:8080}",
    }
    assert not {"ports", "volumes", "network_mode"} & mailer.keys()


def test_who_reads_the_alerts_has_no_way_out() -> None:
    told = _read(MAIL)
    assert set(told["services"]) == {"mailer", "worker"}
    assert told["services"]["worker"] == {
        "environment": {"MAILER_ORIGIN": "http://mailer:8000"},
        "networks": ["mail_net"],
    }
    assert told["networks"]["mail_net"]["internal"] is True
    assert "internal" not in told["networks"]["mail_out"]


def test_nothing_is_sent_without_the_second_file() -> None:
    for path in [ROOT / "compose.yaml", *ROOT.glob("infra/**/*.yaml"), *ROOT.glob(".github/**/*.yml")]:
        if path != ROOT / MAIL:
            lines = path.read_text(encoding="utf-8").splitlines()
            told = "\n".join(line for line in lines if not line.lstrip().startswith("#"))
            assert "mail_account" not in told and "MAILER_ORIGIN" not in told, path
            assert "compose/mail.yaml" not in told, path
