"""Read no trial data. Accept only hypothetical event counts."""

import argparse
import json
from pathlib import Path

from .exact import NOTICE, SIZE, report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("count", nargs="*", type=int, help="Hypothetical count from 0 through 1000")
    parser.add_argument("--check", action="store_true", help="Compare to the published 38/39 calculation")
    args = parser.parse_args()
    if args.check and args.count:
        parser.error("use --check without a count")
    if any(x < 0 or x > SIZE for x in args.count):
        parser.error("count outside 0..1000")
    result = report(args.count or (38, 39))
    text = json.dumps(result, indent=2, ensure_ascii=False, sort_keys=True, allow_nan=False)
    if args.check:
        if text + "\n" != Path(__file__).with_name("evidence.json").read_text(encoding="utf-8"):
            raise SystemExit("calculation differs from evidence.json")
        print(NOTICE)
        print("Verified", result["sweep"])
    else:
        print(text)


if __name__ == "__main__":
    main()
