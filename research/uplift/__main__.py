"""Run development, inspect a decision or verify an optional locked cohort."""

import argparse
import json
import os
from pathlib import Path


def main():
    for name in (
        "OMP_NUM_THREADS",
        "OPENBLAS_NUM_THREADS",
        "MKL_NUM_THREADS",
        "NUMEXPR_NUM_THREADS",
    ):
        os.environ[name] = "1"
    from . import NOTICE
    from .api import audit, canonical, run, parse_record
    from .explain import explain, frontier
    from .study import _new, batch, freeze, verify_freeze

    parser = argparse.ArgumentParser(description=NOTICE)
    commands = parser.add_subparsers(dest="command", required=True)
    one = commands.add_parser("run", help="Run all three environments for a development seed")
    one.add_argument("--seed", type=int, required=True)
    one.add_argument("--out", type=Path)
    why = commands.add_parser("explain", help="Show R-policy trade-offs without future labels")
    why.add_argument("--seed", type=int, required=True)
    budgets = commands.add_parser("frontier", help="Development-only exploratory budget sweep")
    budgets.add_argument("--seed", type=int, required=True)
    check = commands.add_parser("audit", help="Replay one complete development record")
    check.add_argument("file", type=Path)
    lock = commands.add_parser("freeze", help="Register a digest only, no access to the plan")
    lock.add_argument("--plan-sha256", required=True)
    commands.add_parser("check-freeze")
    study = commands.add_parser("study")
    study.add_argument("--phase", choices=("development", "confirmation"), required=True)
    study.add_argument("--plan", type=Path)
    output = study.add_mutually_exclusive_group(required=True)
    output.add_argument("--write", action="store_true")
    output.add_argument("--check", action="store_true")
    args = parser.parse_args()
    print(NOTICE)
    if args.command == "run":
        record = run(args.seed)
        if args.out:
            _new(args.out, canonical(record) + "\n")
        print(record["unit"], "·", args.seed)
        print("scene   method  online  assist      fee      forecast       latent       AIPW  harm")
        for scene, row in record["environments"].items():
            for name, q in row["methods"].items():
                print(
                    f"{scene:7} {name:6} {q['online']:7} {q['assisted']:7} {q['cost_k']:8}"
                    f" {q['forecast_k']:13.2f} {q['score_k']:12.2f} {q['aipw_k']:10.2f}"
                    f" {q['harmed']:5}"
                )
    elif args.command == "explain":
        print(json.dumps(explain(args.seed), ensure_ascii=False, indent=2))
    elif args.command == "frontier":
        print(
            "method   budget   spent   day1    day7    forecast       future       shock       null"
        )
        for q in frontier(args.seed)["results"]:
            s = q["score_k"]
            print(
                f"{q['method']:6} {q['budget_k']:8} {q['cost_k']:7} {q['online']:6}"
                f" {q['assisted']:7} {q['forecast_vnd'] / 1000:11.3f} {s['future']:12.2f}"
                f" {s['shock']:11.2f} {s['null']:10.2f}"
            )
    elif args.command == "audit":
        audit(parse_record(args.file.read_text(encoding="utf-8")))
        print("OK")
    elif args.command == "freeze":
        print("FREEZE.json SHA-256 (LF)", freeze(args.plan_sha256))
    elif args.command == "check-freeze":
        print("Committed plan SHA-256", verify_freeze())
    else:
        print(json.dumps(batch(args.phase, args.plan, args.write), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
