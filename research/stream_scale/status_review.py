"""Post-hoc runtime instrumentation for RDL-132. Does not modify sealed records."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from threadpoolctl import threadpool_limits

from research.stream_bound import master
from . import HERE,NOTICE,require,stream
from .journal import Journal,Meter,folder,load
from .measure import cases
from .estimate import PIN
from .pipeline import advance


def trace(case):
    name,p,pin = case["name"],case["plan"],case["sha256"]
    original = json.loads((HERE/(name+".json")).read_bytes())
    solver,lp,build = stream.model.solve,master.linprog,stream.build_block
    calls,solves,programs = [],[],[]
    class Observed:
        def __init__(self,d):
            self.d = d
        def __getitem__(self,key):
            require(type(key) is int and key==0,"unexpected latent access")
            return self.d
    def guard(start,width,seed,products):
        require(seed==p["seed"] and products==50 and width==p["block"] and
                0<=start<start+width<=p["n"],"unplanned input")
        calls.append(start)
        return Observed(build(start,width,seed,products)[0])
    def response(data,cfg):
        a = solver(data,cfg)
        solves.append((data["offset"],a["status"],a["method"]))
        return a
    def dual(*args,**kwargs):
        require(kwargs["options"]["threads"]==1,"LP threads")
        result = lp(*args,**kwargs)
        require(result.success and result.status==0,"LP failure")
        programs.append(int(result.status))
        return result
    with TemporaryDirectory(dir=HERE) as tmp:
        j = Journal(Path(tmp)/"case",p,pin,"run",Meter())
        with patch.object(stream,"build_block",guard),patch.object(stream.model,"solve",response), \
                patch.object(master,"linprog",dual),patch.object(stream.model,"evaluate",
                    side_effect=AssertionError("score accessed")):
            report = advance(j)
        require(j.head==original["head"],"replay chain differs")
    order = list(range(0,p["n"],p["block"]))
    require(calls==order*2 and len(programs)==2,"wrong pass count")
    require([a[0] for a in solves]==order+[k for k in order for _ in range(2)],"solver order")
    def status(item):
        return "/".join(item[1:])
    blocks = [dict(start=start,v0=status(solves[i]),pooled=status(solves[len(order)+2*i]),
                   free=status(solves[len(order)+2*i+1])) for i,start in enumerate(order)]
    return dict(name=name,replayed_head=j.head,blocks=blocks,lp_prefix=programs[0],lp_final=programs[1],
                final="FEASIBLE",prefix="FEASIBLE",free_prefix_ok=report["schedules"]["free"]["prefix_ok"])


def result():
    with threadpool_limits(1):
        return dict(disclaimer=NOTICE,post_hoc=True,plans_sha256=PIN,
                    cases=[trace(c) for c in cases(PIN)])


if __name__=="__main__":
    print(json.dumps(result(),ensure_ascii=False))
