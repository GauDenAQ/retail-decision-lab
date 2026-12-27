"""Reproduce RDL-132 and new fault classes. All temporary writes are private to the review."""
import argparse
from contextlib import redirect_stderr,redirect_stdout
from io import StringIO
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

from . import HERE,NOTICE,need
from .records import lock,hash_of,identity
from .review import criterion
from research.stream_bound import master
from research.stream_scale import __main__ as cli, journal, pipeline, check, stream

KEY=(17,1000,250)


def make(path,mode="run",head=None):
    p=identity(KEY)
    return journal.Journal(path,p,hash_of(p),mode,journal.Meter(),head)


def repeat_flags():
    # All spellings, including duplicate flags with equal values, before any file access.
    args={"n":"1000","block":"250","seed":"17","seconds":"180","memory-mib":"512","disk-mib":"16",
          "name":"review","plan-sha256":hash_of(identity(KEY)),"max-new":"1","head":"0"*64}
    count=0
    modes=dict(plan=list(args)[:6],run=list(args)[:9],check=["name","plan-sha256","head"],
               resume=["name","plan-sha256","head","max-new"])
    for action,keys in modes.items():
        for key in keys:
            for first,last in ((True,True),(False,False),(True,False),(False,True)):
                def flag(k,equals,v):
                    return [f"--{k}={v}"] if equals else [f"--{k}",v]
                argv=["scale",action]
                for k in keys:
                    argv.extend(flag(k,first,args[k]))
                argv.extend(flag(key,last,"59" if key=="seed" else args[key]))
                with patch.object(sys,"argv",argv),redirect_stderr(StringIO()) as err,redirect_stdout(StringIO()), \
                     patch.object(cli,"execute",side_effect=AssertionError("execution")) as execute:
                    try:
                        cli.main()
                    except SystemExit as exc:
                        need(exc.code==2 and "duplicate option" in err.getvalue(),"flag")
                    else:
                        raise AssertionError("duplicate flag")
                    need(not execute.called,"late flag rejection")
                    count+=1
    return count


def old_issues(home):
    j=make(home/"base")
    pipeline.advance(j,6)
    idx=j.get(1)["picks"][0]
    need(idx==786,"row")
    seen={}
    observed=pipeline.observed
    for field in ("consent","recent","days","value","risk","eligible","shape","dtype"):
        def drift(*args):
            d=observed(*args)
            i=int(d["id"][idx])
            need(i==61 and d["offset"]==0,"profile")
            if field in ("consent","recent","risk"):
                d[field][i]={"consent":False,"recent":3,"risk":.5}[field]
            elif field=="days":
                d["days"]=[]
            elif field=="shape":
                d["day"]=d["day"][:,None]
            elif field=="dtype":
                d["product"]=d["product"].astype("int32")
            else:
                d[field][idx]=False if field=="eligible" else d[field][idx]+1
            return d
        with patch.object(pipeline,"observed",drift):
            try:
                pipeline.advance(j,1)
            except ValueError as exc:
                need("observations differ" in str(exc),"wrong rejection")
                seen[field]=True
            else:
                raise AssertionError(field)
            need(len(j.heads)==6,"drift written")
    pipeline.advance(j,4)
    real=pipeline.finish(j)
    real["v0_float_k"]["objective"]+=9e-8
    j.append(real)
    try:
        check.verify(make(j.root,"check",j.head))
    except ValueError as exc:
        need("objective" in str(exc),"float objective")
        seen["float_9e_8"]=True
    else:
        raise AssertionError("objective drift")
    seen["duplicate_options"]=repeat_flags()
    return seen


def inject(home,mode):
    j=make(home/mode)
    solve=stream.model.solve
    lp=master.linprog
    observed={}
    def response(*args):
        raw=solve(*args)
        observed.update(variables=raw["variables"],picks=len(raw["rows"]))
        if mode=="infeasible":
            raw["status"]="INFEASIBLE"
        elif mode=="no_prices":
            del raw["prices"]
        elif mode=="negative_count":
            raw["variables"]=-1
        elif mode=="pooled_empty":
            raw=dict(rows=[],status="OPTIMAL",method="empty",variables=0,objective=0.,
                     bound=0.,eligible_positive=0,gap=0.)
        return raw
    def program(*args,**kwargs):
        result=lp(*args,**kwargs)
        result.status=1
        result.success=mode!="lp_stopped"
        if not result.success:
            result.message="simulated iteration limit"
        return result
    # Inject exactly once, before publishing the relevant step. No existing hash is changed.
    try:
        if mode in ("infeasible","no_prices","negative_count","pooled_empty"):
            pipeline.advance(j,6 if mode=="pooled_empty" else 1)
            with patch.object(stream.model,"solve",once(response,solve)):
                pipeline.advance(j,1)
        elif mode in ("lp_conflict","lp_stopped"):
            pipeline.advance(j,5)
            with patch.object(master,"linprog",program):
                pipeline.advance(j,1)
        elif mode=="lost_columns":
            pipeline.advance(j,2)
            with patch.object(pipeline,"columns",return_value=[([0]*4,0.)]):
                pipeline.advance(j,1)
            need(len(j.get(2)["picks"])>0,"nonempty incumbent")
        elif mode!="clean":
            raise AssertionError(mode)
        if j.heads:
            j=make(j.root,"resume",j.head)
            check.verify(j,partial=True)
        result=pipeline.advance(j)
        verified=check.verify(make(j.root,"check",j.head))
    except ValueError as exc:
        return dict(blocked=True,reason=str(exc),**observed)
    need(result==verified,"verification")
    return dict(blocked=False,check_passed=True,**observed,**criterion(result))


def once(first,subsequent):
    seq=iter([first])
    def call(*args):
        return next(seq,subsequent)(*args)
    return call


def probes():
    lock()
    with TemporaryDirectory(dir=HERE) as root:
        home=Path(root)
        old=old_issues(home)
        cases={name:inject(home,name) for name in ("clean","infeasible","lp_stopped","pooled_empty",
                                                  "no_prices","negative_count","lp_conflict","lost_columns")}
    need(not cases["clean"]["blocked"] and cases["clean"]["meets"],"clean control")
    lock()
    return dict(disclaimer=NOTICE,case=list(KEY),old=old,tests=cases,
                pass_gate=all(c["blocked"] for k,c in cases.items() if k!="clean"))


if __name__=="__main__":
    ap=argparse.ArgumentParser(allow_abbrev=False)
    ap.add_argument("--gate",action="store_true")
    args=ap.parse_args()
    out=probes()
    print(json.dumps(out,ensure_ascii=False,indent=2))
    raise SystemExit(int(args.gate and not out["pass_gate"]))
