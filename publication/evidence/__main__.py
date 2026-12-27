"""CLI to check the source matrix and optionally rescore every submitted plan in a pinned ZIP."""

import argparse
import json
from pathlib import Path
import sys
from zipfile import BadZipFile

from .archive import verify
from .checks import HERE, NOTICE, require
from .ledger import build
from .page import page


def documents(index):
    return {
        "index.json": json.dumps(index, ensure_ascii=False, allow_nan=False, indent=2) + "\n",
        "README.md": page(index),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--check", action="store_true", help="Read and compare the published index and README")
    modes.add_argument("--write", action="store_true", help="Rebuild index.json and README.md in this folder")
    parser.add_argument("--archive", type=Path, help="Verify and rescore portfolio-100.zip, without extraction")
    parser.add_argument("--regenerate", action="store_true", help="Also regenerate inputs and compare each byte")
    args = parser.parse_args(argv)
    if args.regenerate and not args.archive:
        parser.error("--regenerate requires --archive")
    try:
        index = build()
        files = documents(index)
        if args.check:
            for name, expected in files.items():
                require((HERE / name).read_text(encoding="utf-8") == expected, name)
        archive = verify(args.archive, index, args.regenerate) if args.archive else None
        if args.write:
            for name, expected in files.items():
                (HERE / name).write_text(expected, encoding="utf-8", newline="\n")
        print(json.dumps(dict(notice=NOTICE, action="write" if args.write else "check",
                              summary=index["summary"], archive=archive if archive else "SKIPPED"),
                         ensure_ascii=False, allow_nan=False))
    except (OSError, ValueError, TypeError, KeyError, BadZipFile, ArithmeticError) as exc:
        print(f"{NOTICE}\nFAILED · {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
