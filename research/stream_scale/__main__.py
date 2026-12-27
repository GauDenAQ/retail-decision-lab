"""Local, single-threaded CLI. Only pre-authorized development cases."""
import argparse
import json
import re
import sys
from .guard import unique_options
from threadpoolctl import threadpool_limits
from . import HERE,DEV,NOTICE,require
from .journal import Journal,Meter,plan,digest,folder,canonical,store,load
from .pipeline import advance
from .check import verify


def parser():
    root = argparse.ArgumentParser(description=NOTICE,allow_abbrev=False)
    sub = root.add_subparsers(dest="action",required=True)
    for name in ("freeze","plan","run","resume","check"):
        p = sub.add_parser(name,allow_abbrev=False)
        if name in ("plan","run"):
            p.add_argument("--n",type=int,required=True)
            p.add_argument("--seed",type=int,required=True)
            p.add_argument("--block",type=int,default=10000)
            p.add_argument("--seconds",type=int,default=180)
            p.add_argument("--memory-mib",type=int,default=512)
            p.add_argument("--disk-mib",type=int,default=16)
        if name in ("run","resume","check"):
            p.add_argument("--name",required=True)
            p.add_argument("--plan-sha256",required=True)
        if name in ("resume","check"):
            p.add_argument("--head")
        if name in ("run","resume"):
            p.add_argument("--max-new",type=int)
    return root


def freeze():
    cases = []
    for n,b,s in DEV:
        p = plan(n,b,s)
        cases.append(dict(name=f"dev_{n}_{s}",plan=p,sha256=digest(p)))
    payload = dict(disclaimer=NOTICE,cases=cases)
    store(HERE/"plans.json",canonical(payload))
    return dict(plans_sha256=digest(payload),count=len(cases))


def execute(a,meter):
    if a.action=="freeze":
        return freeze()
    if a.action in ("plan","run"):
        p = plan(a.n,a.block,a.seed,a.seconds,a.memory_mib,a.disk_mib)
        if a.action=="plan":
            return dict(plan=p,plan_sha256=digest(p))
    else:
        p = load(folder(a.name)/"000000.json.gz")["data"]
    require(re.fullmatch("[0-9a-f]{64}",a.plan_sha256),"plan SHA-256")
    if hasattr(a,"max_new") and a.max_new is not None:
        require(a.max_new>=1,"max-new")
    j = Journal(folder(a.name),p,a.plan_sha256,a.action,meter,getattr(a,"head",None))
    before = len(j.heads)
    if a.action=="check":
        result = verify(j)
    else:
        if a.action=="resume":
            verify(j,partial=True)
        result = advance(j,a.max_new)
    meter.guard(p,j.size)
    return dict(name=a.name,plan_sha256=j.pin,head=j.head,steps=len(j.heads),new_steps=len(j.heads)-before,
                bytes=j.size,complete=j.complete,checked=a.action=="check",result=result)


def main():
    cli = parser()
    unique_options(cli,sys.argv[1:])
    args = cli.parse_args()
    out = dict(disclaimer=NOTICE,action=args.action,ok=False)
    meter = Meter()
    try:
        with threadpool_limits(limits=1):
            out.update(execute(args,meter))
        out["ok"] = True
    except Exception as exc:
        out["error"] = f"{type(exc).__name__} {exc}"
    print(json.dumps(dict(**out,**meter.report()),allow_nan=False,ensure_ascii=False))
    return int(not out["ok"])


if __name__=="__main__":
    raise SystemExit(main())
