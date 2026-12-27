"""Run one period, replay a local record, or reproduce the study from scratch."""

import argparse
import json
from pathlib import Path

from . import NOTICE, SCENES
from . import api


def main():
    parser = argparse.ArgumentParser(description=NOTICE)
    commands = parser.add_subparsers(dest="command",required=True)
    example = commands.add_parser("run",help="Generate and audit one period")
    example.add_argument("--seed",type=int,required=True)
    example.add_argument("--scenario",choices=SCENES,required=True)
    example.add_argument("--out",type=Path,help="Write a new JSON, never overwrite")
    verify = commands.add_parser("audit",help="Audit all service and stock ledgers")
    verify.add_argument("path",type=Path)
    commands.add_parser("lock",help="Freeze after the development cohort and tests, once only")
    study = commands.add_parser("study",help="Reproduce a complete phase")
    study.add_argument("--phase",choices=("development","evaluation"),required=True)
    output = study.add_mutually_exclusive_group(required=True)
    output.add_argument("--write",action="store_true")
    output.add_argument("--check",action="store_true")
    args = parser.parse_args()
    print(NOTICE)
    if args.command=="run":
        if api.group(args.seed)=="evaluation":
            from .study import register
            register()
        result = api.run(args.seed,args.scenario)
        if args.out:
            with args.out.open("x",encoding="utf-8",newline="\n") as f:
                json.dump(result,f,ensure_ascii=False,allow_nan=False,separators=(",",":"))
                f.write("\n")
        print(args.seed,args.scenario,result["unit"])
        print("policy        operating_k  fill_rate  gap_bundles  machines_below90  shortage_days")
        for method,v in result["methods"].items():
            rate = "n/a" if v["fill_rate"] is None else f'{v["fill_rate"]:.4%}'
            print(f'{method:13} {v["operating_k"]:11} {rate:10} {v["gap_bundles"]:11}'
                  f' {v["below90"]:17} {v["machine_days_short"]:14}')
        print(result["bounds"])
    elif args.command=="audit":
        messages = api.audit(json.loads(args.path.read_text(encoding="utf-8")))
        print(messages)
        return int(bool(messages))
    else:
        from .study import LOCK,register,sha,batch,dump
        if args.command=="lock":
            print(register(write=True),sha(LOCK))
        else:
            print(dump(batch(args.phase,args.write)))
    return 0


if __name__=="__main__":
    raise SystemExit(main())

