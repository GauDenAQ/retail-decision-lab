"""Offline CLI. The only writes are exclusive creations under this package."""
import argparse
import json
import sys

from threadpoolctl import threadpool_limits

from . import NOTICE
from . import experiment as exp
from . import journey,merchant


def example():
    old = journey.old.run(6101,"base",n=9,caps=(0,3))
    new = journey.run(6101,"base",n=9,caps=(0,3))
    before,after,removed = merchant.compare(5801)
    exp.require(not merchant.audit(after),"audit")
    def effect(r):
        branch = r["worlds"]["stable"]["methods"]
        return {k:branch[k]["score"] for k in ("reference","candidate")}
    return dict(journey=dict(seed=6101,n=9,caps=[0,3],
                             outside=[r["methods"]["candidate"]["reallocated"] for r in (old,new)],
                             later=new["decisions"]["candidate"]["later"]),
                merchant=dict(seed=5801,stable_k=[effect(r) for r in (before,after)],**removed))


def main(args=None):
    cli = argparse.ArgumentParser(allow_abbrev=False,description=NOTICE)
    sub = cli.add_subparsers(dest="action",required=True)
    for k in ("example","freeze"):
        sub.add_parser(k)
    for k in ("save","verify"):
        sub.add_parser(k).add_argument("phase",choices=exp.PHASES)
    opt = cli.parse_args(args)
    result = dict(disclaimer=NOTICE,status=exp.LABEL)
    try:
        with threadpool_limits(limits=1):
            if opt.action=="example":
                result.update(example())
            elif opt.action=="freeze":
                exp.write_once(exp.LOCK,exp.sources())
                result["lock_sha256_lf"] = exp.verify_lock()
            else:
                target = exp.HERE/(opt.phase+".json")
                if opt.action=="save":
                    exp.require(not target.exists(),"evidence already exists")
                    if opt.phase=="reused":
                        exp.require(exp.read(exp.HERE/"development.json")["lock_sha256_lf"]==exp.verify_lock(),
                                    "run development first")
                data = exp.panel(opt.phase)
                if opt.action=="save":
                    exp.write_once(target,data)
                else:
                    exp.same(exp.read(target),data)
                row = data["merchant"]["summary"]["equal"]
                result.update(phase=opt.phase,journey=data["journey"]["after"],
                              merchant={k:row[k] for k in ("old_gap","new_gap","change_in_gap")},
                              evidence_sha256_lf=exp.sha(target),action=opt.action)
        print(json.dumps(result,ensure_ascii=False,allow_nan=False))
        return 0
    except (OSError,ValueError,KeyError,IndexError,TypeError,RuntimeError,ArithmeticError) as exc:
        result["error"] = type(exc).__name__ if isinstance(exc,OSError) else str(exc)
        print(json.dumps(result,ensure_ascii=False))
        return 1


if __name__=="__main__":
    if hasattr(sys.stdout,"reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())

