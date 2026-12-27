"""Create or verify the local-only v2.4.1 ZIP."""

import argparse
import json
from pathlib import Path

from .build import build


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path, help="ZIP path outside docs/")
    parser.add_argument("--check", action="store_true", help="Check an existing ZIP, never write")
    args = parser.parse_args()
    print(json.dumps(build(args.out, check=args.check), ensure_ascii=False))


if __name__ == "__main__":
    main()
