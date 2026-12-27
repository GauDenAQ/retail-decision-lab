"""Run, inspect and reproduce the research workbench without a network service."""

from pathlib import Path
import argparse
import json
import sys

import lab  # noqa: F401
from retail_lab import DISCLAIMER
from workbench.registry import STUDIES, SCENARIOS, identity, load_plan, ROOT


def parser():
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list")
    run = sub.add_parser("run")
    run.add_argument("study", choices=STUDIES)
    run.add_argument("--seed", type=int, default=42)
    run.add_argument("--scenario", choices=SCENARIOS, default="base")
    for name in ("audit", "legacy"):
        read = sub.add_parser(name)
        read.add_argument("folder", type=Path)
    group = sub.add_parser("confirm")
    group.add_argument("study", choices=[*STUDIES, "all"])
    group.add_argument("--plan", type=Path, default=ROOT / "evidence" / "confirmation-plan.json")
    group.add_argument("--frozen", type=Path, default=ROOT / "evidence" / "freeze.json")
    group.add_argument("--out", type=Path, required=True)
    server = sub.add_parser("serve")
    server.add_argument("--port", default=8766, type=int)
    server.add_argument("--no-browser", action="store_true")
    server.add_argument("--start", default="studio", choices=("home", "studio", "scheduling"))
    return ap


def main(argv=None):
    args = parser().parse_args(argv)
    print(DISCLAIMER, flush=True)
    if args.cmd == "list":
        for name, (pid, title) in STUDIES.items():
            print(f"{pid:9} {name:15} {title}")
        return 0
    if args.cmd == "legacy":
        from studies.verification.certify import verify_folder

        print(json.dumps(verify_folder(args.folder), ensure_ascii=False))
        return 0
    if args.cmd == "serve":
        from schedule_web.server import serve

        return serve(args.port, not args.no_browser, start=args.start)
    from workbench.runner import one, replay, read, batch

    if args.cmd == "confirm":
        plan = load_plan(args.plan)
        frozen = read(args.frozen)
        for name in STUDIES if args.study == "all" else [args.study]:
            if identity(name) != frozen[name]:
                raise ValueError("Source does not match freeze for " + name)
            print(batch(name, plan[name], args.out, frozen[name]))
        return 0
    if args.cmd == "run":
        result = one(args.study, args.seed, args.scenario)
        rec = result["record"]
        print("runs/" + result["run_id"])
    else:
        rec, _ = replay(args.folder)
        print("VERIFIED")
    scores = {k: round(m["score"], 5) for k, m in rec["methods"].items()}
    print(rec["unit"], json.dumps(scores))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (KeyError, TypeError, ValueError, OSError, RuntimeError, ArithmeticError) as exc:
        print("ERROR", str(exc)[:300], file=sys.stderr)
        raise SystemExit(1)
