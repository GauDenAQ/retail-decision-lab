"""Run from repository root with python -B -S -m quality.p02_education."""
import argparse
import json
from pathlib import Path
import sys

from .audit import inspect, review, same
from .oracle import NOTICE


def main(argv=None):
    parser = argparse.ArgumentParser(description=NOTICE, allow_abbrev=False)
    options = parser.add_mutually_exclusive_group()
    options.add_argument("--check", action="store_true", help="So tổng hợp với evidence.json")
    options.add_argument("--seed", type=int, help="Xem sổ đầy đủ, 0–100 hoặc 2147483647")
    args = parser.parse_args(argv)
    try:
        result = review() if args.seed is None else inspect(args.seed)
        if args.check:
            saved = Path(__file__).with_name("evidence.json").read_text(encoding="utf-8")
            same(result, json.loads(saved), "evidence.json")
    except (ValueError, OSError, KeyError, TypeError) as exc:
        print(json.dumps(dict(disclaimer=NOTICE, error=str(exc)), ensure_ascii=False))
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
