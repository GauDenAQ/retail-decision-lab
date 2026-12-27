"""Try proving the submitted schedule first, then optionally search for a better one."""

from argparse import ArgumentParser
import json
from pathlib import Path
import sys

from .. import DISCLAIMER
from ..__main__ import read
from ..limits import Limits
from ..verify import canonical
from .quick import prove, verify


def main(argv=None):
    cli = ArgumentParser(description=__doc__)
    actions = cli.add_subparsers(dest="action", required=True)
    create = actions.add_parser("prove")
    inspect = actions.add_parser("verify")
    for action in (create, inspect):
        action.add_argument("--problem", type=Path, required=True)
        action.add_argument("--schedule", type=Path, required=True)
    create.add_argument("--out", type=Path, required=True)
    create.add_argument("--seconds", type=int, default=30, help="Soft fallback budget 0..30 seconds")
    inspect.add_argument("--certificate", type=Path, required=True)
    args = cli.parse_args(argv)
    stats = {}
    try:
        p, x = read(args.problem, 32), read(args.schedule, 3)
        if args.action == "prove":
            r = prove(p, x, limits=Limits(seconds=args.seconds), stats=stats)
        else:
            r = read(args.certificate, 16)
        summary = verify(p, x, r)
        if args.action == "prove":
            with args.out.open("xb") as dst:
                dst.write(canonical(r) + b"\n")
        print(json.dumps(dict(disclaimer=DISCLAIMER, verified=True, method=r["proof"]["method"],
                              summary=summary, search=stats), ensure_ascii=False))
        return 0
    except (ValueError, OSError, TypeError, OverflowError, RecursionError) as exc:
        print("Invalid inputs, unsupported claim or unavailable file:", type(exc).__name__, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
