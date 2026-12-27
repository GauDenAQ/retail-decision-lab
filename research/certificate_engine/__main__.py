"""Generate or recheck a single offline schedule certificate."""

from __future__ import annotations

from argparse import ArgumentParser
from dataclasses import fields
import json
from pathlib import Path
import sys

from . import DISCLAIMER
from .limits import Limits
from .verify import canonical, verify


def _unique(entries):
    obj = {}
    for key, value in entries:
        if key in obj:
            raise ValueError("Duplicate JSON key")
        obj[key] = value
    return obj


def _reject(_):
    raise ValueError("Use integers, never floats, NaN or Infinity")


def _integer(text):
    if len(text) > 32:
        raise ValueError("Oversized integer")
    return int(text)


def read(path, mib):
    with path.open("rb") as src:
        raw = src.read((mib << 20) + 1)
    if len(raw) > mib << 20:
        raise ValueError("Oversized JSON file")
    return json.loads(raw.decode("utf-8-sig"), object_pairs_hook=_unique,
                      parse_float=_reject, parse_constant=_reject, parse_int=_integer)


def main(argv=None):
    parser = ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    create = actions.add_parser("prove", help="Write a new claim after checking it")
    inspect = actions.add_parser("verify", help="Replay the integer proof, no optimizer")
    for cli in (create, inspect):
        cli.add_argument("--problem", type=Path, required=True)
        cli.add_argument("--schedule", type=Path, required=True)
    create.add_argument("--out", type=Path, required=True, help="New file, never overwritten")
    for f in fields(Limits):
        create.add_argument("--" + f.name.replace("_", "-"), type=int, default=f.default,
                            help="Lower this cap, default %(default)s")
    inspect.add_argument("--certificate", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        p, x = read(args.problem, 32), read(args.schedule, 3)
        stats = {}
        if args.action == "prove":
            from .solver import prove
            limits = Limits(**{f.name: getattr(args, f.name) for f in fields(Limits)})
            record = prove(p, x, limits=limits, stats=stats)
        else:
            record = read(args.certificate, 16)
        report = verify(p, x, record)
        if args.action == "prove":
            data = canonical(record)
            if len(data) + 1 > 16 << 20:
                raise ValueError("Oversized certificate")
            with args.out.open("xb") as dst:
                dst.write(data + b"\n")
        print(json.dumps(dict(disclaimer=DISCLAIMER, verified=True, method=record["proof"]["method"],
                              summary=report, search=stats), ensure_ascii=False, allow_nan=False))
        return 0
    except FileExistsError:
        print("Output already exists. Choose a new file.", file=sys.stderr)
    except (OSError, ValueError, TypeError, RecursionError, OverflowError) as exc:
        print("Invalid input or unverifiable claim:", type(exc).__name__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
