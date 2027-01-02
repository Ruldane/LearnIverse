"""Takes the same orders as the real program, and breaks when its text says so. It writes no real sound."""

import os
import sys
import time
from pathlib import Path

if os.environ.get("ORT_DISABLE_TELEMETRY") != "1":
    sys.exit("reports would be sent")
folder = Path(sys.argv[sys.argv.index("-d") + 1])
voice = sys.argv[sys.argv.index("-m") + 1]
held = b""
for number, line in enumerate(sys.stdin):
    text = line.rstrip("\n")
    print(f"WARNING: reading {text}", file=sys.stderr, flush=True)
    if text == "die":
        sys.exit(1)
    if text == "wait":
        time.sleep(60)
    if text == "grow":
        held = b"1" * 200_000_000
    if text == "a moment":
        time.sleep(0.3)
    if text != "forget":
        (folder / f"{number}.wav").write_text(f"{os.getpid()} {voice} {text}", encoding="utf-8")
    if text == "half":
        sys.exit(1)
    print(f"INFO:__main__:Wrote {folder}/{number}.wav", file=sys.stderr, flush=True)
    if text == "the last one":
        sys.exit(0)
