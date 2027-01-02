"""The entry never sends a request on a connection that the server behind it is closing.

Uvicorn closes a connection after five seconds of silence. When the entry keeps it longer, the answer
of a child can meet a closed door: a 502, and nobody sends a POST again. It was seen one time in 480.
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
# Seconds. The value of uvicorn when its command does not give one.
UVICORN = 5
PYTHON = re.compile(r"reverse_proxy (api|mcp):8000 \{(.*?)\n\t\t\}", re.DOTALL)


def test_the_entry_lets_a_connection_go_before_the_server_does() -> None:
    proxies = PYTHON.findall((ROOT / "infra/proxy/Caddyfile").read_text("utf-8"))
    assert [name for name, _ in proxies] == ["api", "api", "mcp"]
    for name, block in proxies:
        kept = re.search(r"keepalive (\d+)s\n", block)
        assert kept and int(kept[1]) < UVICORN - 1, name


def test_no_server_closes_sooner_than_that() -> None:
    assert "--timeout-keep-alive" not in (ROOT / "compose.yaml").read_text("utf-8")
