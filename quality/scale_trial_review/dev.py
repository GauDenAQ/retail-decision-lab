"""Development only. Never pass a seed file or open an unpublished trial."""
from pathlib import Path
from tempfile import TemporaryDirectory
from . import HERE,DEV,STAGES,NOTICE,need
from .common import tag,verify_pin,registration,same
from .ledger import verify
from research.scale_trial import registration as reg,runner

COMMIT=tag("development demonstration")[:40]
REVIEWS=[tag(["local check",k]) for k in STAGES]


def build(root,last):
    p=reg.build(tag(DEV),True)
    pin=tag(p)
    registration(p,pin,True)
    with runner.exclusive(root):
        for pos,stage in enumerate(STAGES):
            session=runner.Batch(root,p,pin,session.head if pos else None)
            session.approve(stage,COMMIT,REVIEWS[pos])
            if pos==0:
                session.batch(steps=3)
                session=runner.Batch(root,p,pin,session.head)
                need(session.state.mode=="PAUSED","pause")
            session.batch()
            session.certify()
            if stage==last:
                return p,pin,session.head,COMMIT,REVIEWS[:pos+1],last
    raise ValueError("stage")


def rehearsal(last):
    verify_pin()
    with TemporaryDirectory(prefix="rdl-review-") as tmp:
        folder=Path(tmp).resolve()
        args=build(folder,last)
        summary=verify(folder,*args,dry=True)
    # Check common numerical results against development evidence of previous versions.
    import json
    from ..stream_scale_review import HERE as previous
    small=json.loads((previous.parent/"stream_bound_review/results.json").read_bytes())["cases"]
    large=json.loads((previous/"results.json").read_bytes())["cases"]
    for row in summary["cases"]:
        prior=next(x for x in small+large if x["n"]==row["n"] and x["seed"]==DEV[row["index"]])
        for k in ("prefix","final"):
            same(row[k],{f:prior[k][f] for f in row[k]},"prior interval")
        need(row["edges"]==prior["edges"],"prior edges")
        if row["n"]==1000:
            need(row["g0"]==prior["gap_v0"] and row["g1"]==row["g0"]-prior["nested_reduction"]
                 -prior["gain_pooled"],"small result")
        else:
            need(all(row[k]==prior["criterion"][k] for k in ("g0","g1")),"large result")
    return summary
