"""In-process one-shot RDL-139 challenges and recovery on disposable development copies."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from . import HERE,NOTICE,DEV,need
from .common import tag,verify_pin,read
from .dev import COMMIT,REVIEWS
from research.scale_trial import registration as reg,runner,strict,stream


def begin(root):
    p=reg.build(tag(DEV),True)
    b=runner.Batch(root,p,tag(p))
    b.approve("100k",COMMIT,REVIEWS[0])
    return b


def negative(mode,root):
    b=begin(root)
    # Insert a legitimate pause immediately before the attacked step.
    steps={"pooled_empty":6,"no_prices":1,"negative_count":1,"lp_conflict":5,"lost_columns":2,
           "miss_grid":2,"stopped_lp":5,"infeasible":1,"drift":6,"search_code":1}
    stop=steps[mode]
    b.batch(steps=stop)
    b=runner.Batch(root,b.p,b.pin,b.head)
    old=stream.model.solve
    lp=strict.linprog
    grid=strict.columns
    source=strict.observed
    trace=strict.traced
    did=[]
    def fake_solver(*args):
        r=old(*args)
        if not did:
            if mode=="pooled_empty":
                need(r["variables"]==2566 and len(r["rows"])==68,"changed witness")
                r=dict(rows=[],status="OPTIMAL",method="empty",variables=0,objective=0.,bound=0.,
                       eligible_positive=0,gap=0.)
            if mode=="infeasible":
                r["status"]="INFEASIBLE"
            if mode=="negative_count":
                r["variables"]=-1
            if mode=="no_prices":
                del r["prices"]
        return r
    def fake_program(*args,**kw):
        sol=lp(*args,**kw)
        if mode in ("lp_conflict","stopped_lp") and not did:
            sol.status=1
            sol.success=mode=="lp_conflict"
        return sol
    def fake_grid(*args):
        group=grid(*args)
        if mode=="lost_columns" and not did:
            return group[:1]
        if mode=="miss_grid" and not did:
            return group[:-1]
        return group
    def fake_source(*args):
        data=source(*args)
        if mode=="drift" and not did:
            data["consent"][61]=False
        return data
    def fake_trace(*args):
        ans,seen=trace(*args)
        if mode=="search_code" and not did:
            seen[0].status=3
        return ans,seen
    real=runner.execute
    def during(j,limit):
        # Only affect new computation, never the prefix recheck before resuming.
        with patch.object(stream.model,"solve",fake_solver),patch.object(strict,"linprog",fake_program), \
             patch.object(strict,"columns",fake_grid),patch.object(strict,"observed",fake_source), \
             patch.object(strict,"traced",fake_trace):
            try:
                return real(j,1)
            finally:
                did.append(True)
    error=""
    with patch.object(runner,"execute",during):
        try:
            b.batch(limit=1)
        except ValueError as exc:
            error=str(exc)
    need(did==[True],"injection path")
    post=runner.Batch(root,b.p,b.pin,b.head)
    n=len(list(b.case(0).glob("*.json.gz")))
    frozen=False
    if post.state.mode=="FAILED":
        try:
            post.batch(limit=1)
        except ValueError:
            frozen=True
    return dict(blocked=bool(error and frozen and n==stop and not post.state.runs["100k"]),
                state=post.state.mode,reason=error,steps=n)


def rollback(root):
    b=begin(root)
    b.batch(steps=3)
    b.append("OPEN",dict(attempt=2,checkpoint=b.state.anchor))
    case=b.case(0)
    for i in (1,2):
        for ext in (".anchor",".json.gz"):
            (case/f"{i:06d}{ext}").unlink()
    reduced=read(case/"000000.json.gz",True)["sha256"]
    after=runner.Batch(root,b.p,b.pin,b.head)
    after.recover(reduced)
    return dict(blocked=after.state.mode=="FAILED",state=after.state.mode,
                reason=(after.state.failed or {}).get("error"))


def challenge():
    verify_pin()
    out={}
    for name in ("pooled_empty","lost_columns","no_prices","negative_count","lp_conflict",
                 "miss_grid","stopped_lp","infeasible","drift","search_code","rollback"):
        with TemporaryDirectory(prefix="rdl-review-") as tmp:
            root=Path(tmp).resolve()
            out[name]=rollback(root) if name=="rollback" else negative(name,root)
    verify_pin()
    return dict(disclaimer=NOTICE,verified=all(r["blocked"] for r in out.values()),cases=out)
