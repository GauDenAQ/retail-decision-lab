"""Command line for the development-only P10 frontier."""

import argparse
import json
import sys

from . import NOTICE
from .artifacts import execute


def main(args=None):
    parser = argparse.ArgumentParser(description=NOTICE)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument(
        "--write", action="store_true", help="create a missing evidence set once"
    )
    mode.add_argument(
        "--check", action="store_true", help="recompute and compare without writing"
    )
    options = parser.parse_args(args)
    try:
        status = execute(writing=options.write)
    except (
        ValueError,
        OSError,
        ArithmeticError,
        KeyError,
        TypeError,
        RuntimeError,
    ) as exc:
        status = dict(notice=NOTICE, verified=False, error=str(exc))
    print(json.dumps(status, ensure_ascii=False))
    return 0 if status["verified"] else 1


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
