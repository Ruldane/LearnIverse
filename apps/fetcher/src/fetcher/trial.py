"""Asks the server of this container for one address, and says how it went: python -m fetcher.trial ADDRESS"""

import json
import sys
from http.client import HTTPConnection


def trial(address: str, port: int = 8000) -> int:
    connection = HTTPConnection("127.0.0.1", port, timeout=90)
    try:
        connection.request("POST", "/open", address.encode())
        answer = connection.getresponse()
        first, _, content = answer.read().partition(b"\n")
    finally:
        connection.close()
    said = json.loads(first)
    if answer.status != 200:
        print(f"not opened: {said['code']}")
        return 1
    print(f"opened: {said['address']}, {said['kind']}, {len(content)} bytes")
    return 0


if __name__ == "__main__":
    sys.exit(trial(sys.argv[1]))
