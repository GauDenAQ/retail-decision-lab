"""Run from the repository root. All writes confined to the journey evidence folder."""
import lab  # noqa: F401

import argparse
import json

from .experiment import DEV, batch, check_lock, confirmation, lock, measure_once, OUT
from .tiny import clairvoyant
from .world import CONDITIONS, NOTICE


def main(argv=None):
    root = argparse.ArgumentParser(description=NOTICE, allow_abbrev=False)
    commands = root.add_subparsers(dest="command", required=True)
    for k in ("develop", "lock", "confirm", "verify", "tiny"):
        commands.add_parser(k)
    show = commands.add_parser("sample", allow_abbrev=False)
    show.add_argument("--phase", choices=("develop","confirm"), default="develop")
    show.add_argument("--index", type=int, default=0)
    show.add_argument("--scenario", choices=CONDITIONS, default="base")
    show.add_argument("--full", action="store_true")
    args = root.parse_args(argv)
    try:
        cmd = args.command
        if cmd == "sample":
            if args.phase == "confirm":
                check_lock()
                if not (OUT/"confirm"/"manifest.json").is_file():
                    raise ValueError("confirmation not complete")
            seeds = DEV if args.phase == "develop" else confirmation()
            if args.index not in range(len(seeds)):
                raise ValueError("index outside sample")
            result, timing = measure_once(seeds[args.index], args.scenario)
            if not args.full:
                result.pop("decisions")
                result["timing"] = timing
        elif cmd == "verify":
            result = [batch("develop", True), batch("confirm", True)]
        elif cmd == "tiny":
            result = clairvoyant()
        elif cmd == "lock":
            result = lock()
        else:
            result = batch(cmd)
        print(json.dumps(result, ensure_ascii=False, allow_nan=False))
        return 0
    except (ValueError, OSError, KeyError, TypeError, RuntimeError) as exc:
        print(json.dumps(dict(disclaimer=NOTICE,status="STOP", error=str(exc)), ensure_ascii=False))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
