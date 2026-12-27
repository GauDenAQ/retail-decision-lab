"""Validate policy inputs and raw solver responses before recording any decisions."""
from hashlib import sha256
import math
import numpy as np

from research.stream_bound.packing import CONFIG
from . import stream,require
from .journal import canonical


def fingerprint(d):
    # All observable keys, array shapes/types/contents and scalars, including eligibility controls.
    h = sha256()
    for name,v in sorted(d.items()):
        if isinstance(v,np.ndarray):
            require(not v.dtype.hasobject,"object array")
            h.update(canonical([name,v.dtype.str,list(v.shape),v.nbytes]))
            h.update(np.ascontiguousarray(v).view(np.uint8))
        else:
            h.update(canonical([name,v]))
    return h.hexdigest()


def eligibility(d,b):
    require(d["contact_limit"]==2 and d["period"]==30 and list(d["days"])==[2,29]
            and np.all(d["consent"][b.ids]) and np.all(d["recent"][b.ids]<2)
            and np.isin(d["day"],d["days"]).all() and d["products"]==50,"eligibility changed")


def solve(d,b,available):
    require(len(available)==4 and min(available)>=0,"allowance")
    local = dict(d,capacities=available[:3],budget=available[3]/1000)
    answer = stream.model.solve(local,CONFIG)
    pair = (answer["status"],answer["method"])
    require(pair in {("OPTIMAL","empty"),("FEASIBLE","dual_repair")},"unexpected solver status")
    require((pair[0]=="OPTIMAL")== (not answer["rows"] and answer["variables"]==0),"empty solution")
    require(not stream.audit.check(local,answer,{}),"invalid solver answer")
    stream._audit_tiers(d,answer["rows"])
    ix = sorted(r["offer"] for r in answer["rows"])
    require(all(x<=y for x,y in zip(b.use(ix),available)),"overcommitment")
    require(answer["objective"]==math.fsum(float(d["value"][j]) for j in ix),"local objective")
    return ix,answer.get("prices",[0.]*4),answer["objective"]


def unique_options(parser,argv):
    names = [item.split("=",1)[0] for item in argv if item.startswith("--")]
    if len(names)!=len(set(names)):
        parser.error("duplicate option")
