"""Build or verify the v2.7.0 ZIP using the standard library."""
import argparse
import json
from pathlib import Path
import sys

from .build import build


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path, help="ZIP outside docs/")
    parser.add_argument("--check", action="store_true", help="Verify without creating files")
    args = parser.parse_args(argv)
    try:
        result = build(args.out, check=args.check)
    except (OSError, ValueError) as error:
        print("Course ZIP:",error,file=sys.stderr)
        return 1
    print(json.dumps(result,ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
