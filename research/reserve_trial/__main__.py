"""Local, fixed-protocol CLI. No input format for real-world profiles."""
import argparse
import json
from pathlib import Path
import sys

from . import NOTICE, require
from . import batch, seal


class Parser(argparse.ArgumentParser):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, allow_abbrev=False, **kwargs)

    def error(self, message):
        raise ValueError(message)


def parser():
    cli = Parser(description=NOTICE)
    commands = cli.add_subparsers(dest="command", required=True)
    freeze = commands.add_parser("freeze")
    freeze.add_argument("--plan-sha256", required=True)
    dry = commands.add_parser("dry-run")
    trial = commands.add_parser("run")
    verify = commands.add_parser("verify").add_subparsers(dest="target", required=True)
    lock = verify.add_parser("freeze")
    lock.add_argument("--lock-sha256")
    lock.add_argument("--plan-sha256")
    dry_check, trial_check = verify.add_parser("dry"), verify.add_parser("trial")
    for p in (dry, trial, dry_check, trial_check):
        p.add_argument("--out", type=Path, required=True)
        p.add_argument("--tail-sha256")
    for p in (dry, dry_check):
        p.add_argument("--count", type=int, default=10)
    for p in (trial, trial_check):
        p.add_argument("--lock-sha256", required=True)
        p.add_argument("--plan", type=Path, required=True)
    for p in (dry, trial):
        p.add_argument("--batch", type=int, default=25)
    for p in (dry_check, trial_check):
        p.add_argument("--replay", action="store_true")
    return cli


def dispatch(argv):
    flags = [x.partition("=")[0] for x in argv if x.startswith("--")]
    require(len(set(flags)) == len(flags), "repeated flag")
    args = parser().parse_args(argv)
    if args.command == "freeze":
        return seal.freeze(args.plan_sha256)
    if args.command == "verify" and args.target == "freeze":
        result = seal.verify_freeze(args.lock_sha256)
        require(args.plan_sha256 is None or result["plan_sha256"] == args.plan_sha256,
                "unexpected commitment")
        return result
    require(args.tail_sha256 is None or seal.valid_hash(args.tail_sha256), "invalid tail SHA-256")
    seeds, manifest = (batch.dry_manifest(args.count) if hasattr(args, "count")
                       else batch.trial_manifest(args.plan, args.lock_sha256))
    if args.command == "verify":
        return batch.inspect(args.out, seeds, manifest, args.replay, args.tail_sha256)
    return batch.run(args.out, seeds, manifest, args.batch, args.tail_sha256)


def main(argv=None):
    try:
        out = dict(disclaimer=NOTICE, **dispatch(sys.argv[1:] if argv is None else argv))
    except Exception as exc:
        detail = str(exc) if isinstance(exc, (ValueError, ArithmeticError)) else type(exc).__name__
        print(json.dumps(dict(disclaimer=NOTICE, error=detail), ensure_ascii=False))
        return 1
    print(json.dumps(out, ensure_ascii=False, allow_nan=False))
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf8")
    raise SystemExit(main())
