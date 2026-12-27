"""Command-line replay and automated controls for the synthetic support study."""

from argparse import ArgumentParser
import json
from pathlib import Path

from . import NOTICE
from .trial import audit, identify, run


def main():
    parser = ArgumentParser(description=NOTICE)
    commands = parser.add_subparsers(dest="cmd", required=True)
    demo = commands.add_parser("run", help="Generate and independently audit one assigned seed")
    demo.add_argument("--seed", type=int, required=True)
    demo.add_argument("--out", type=Path, help="Save the full auditable record in a new JSON file")
    checker = commands.add_parser("audit", help="Independently check the entire record")
    checker.add_argument("path", type=Path)
    commands.add_parser("freeze", help="Create LOCK.json once after development tests")
    batch = commands.add_parser("study", help="Run the registered cohort from scratch")
    batch.add_argument("--phase", choices=("development","evaluation"), required=True)
    mode = batch.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true", help="Create missing study files, refuse differences")
    mode.add_argument("--check", action="store_true", help="Verify exact replay of all deterministic files")
    opt = parser.parse_args()
    print(NOTICE)
    if opt.cmd == "run":
        if identify(opt.seed) == "evaluation":
            from .experiment import freeze
            freeze()
        log = {}
        record = run(opt.seed, log)
        if opt.out:
            with opt.out.open("x", encoding="utf-8", newline="\n") as f:
                json.dump(record, f, ensure_ascii=False, allow_nan=False, indent=2)
                f.write("\n")
        print(record["unit"], record["seed"], record["phase"], record["actions_hash"])
        for name, scene in record["worlds"].items():
            print(name, {m: round(v["score"], 3) for m,v in scene["methods"].items()})
        print(log)
    elif opt.cmd == "audit":
        errors = audit(json.loads(opt.path.read_text(encoding="utf-8")))
        print(json.dumps(dict(errors=errors), ensure_ascii=False))
        return int(bool(errors))
    else:
        from .experiment import freeze, study
        if opt.cmd == "freeze":
            print(freeze(write=True))
        else:
            print(json.dumps(study(opt.phase, opt.write), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
