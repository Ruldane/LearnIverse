"""Commands that prepare a computer: docker compose -f infra/compose/bootstrap.yaml run --rm bootstrap init"""

import argparse
from pathlib import Path

from scripts.bootstrap.init_local import init_local


def main() -> None:
    parser = argparse.ArgumentParser(prog="bootstrap")
    parser.add_argument("command", choices=["init"], help="create the missing local settings and passwords")
    parser.parse_args()
    print("\n".join(init_local(Path.cwd())))


if __name__ == "__main__":
    main()
