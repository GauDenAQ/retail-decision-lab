"""Read the committed text artifacts from the current worktree. No network or solver."""
import argparse
import json
import sys

from . import NOTICE
from .check import check


def main():
    parser = argparse.ArgumentParser(description=NOTICE, allow_abbrev=False)
    parser.add_argument("--check", action="store_true", required=True,
                        help="Kiểm nội dung và dấu của bộ bảng P07 đã bàn giao")
    parser.parse_args()
    try:
        output = check()
    except (ValueError, TypeError, KeyError, IndexError, OSError, ArithmeticError,
            AttributeError, RecursionError) as exc:
        print(json.dumps(dict(verified=False, notice=NOTICE, error=str(exc)[:180]),
                         ensure_ascii=False), file=sys.stderr)
        return 1
    print(json.dumps(output, ensure_ascii=False, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
