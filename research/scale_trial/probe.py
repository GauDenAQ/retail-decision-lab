"""Exercise the five RDL-139 injections in new isolated development ledgers."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from . import HERE,require,stream,digest
from . import registration as reg, strict
from .runner import Batch


def challenge():
    p = reg.build(digest(reg.DEV),True)
    pin = digest(p)
    expected = {"pooled_empty":(6,"false status or variable count"),
                "lost_columns":(2,"lost incumbent column"),
                "no_prices":(1,"missing or invalid price diagnostics"),
                "negative_count":(1,"false status or variable count"),
                "lp_conflict":(5,"LP status conflict")}
    report = {}
    for name,(step,reason) in expected.items():
        solve,columns,lp = stream.model.solve,strict.columns,strict.linprog
        calls = []
        def response(*args):
            raw = solve(*args)
            calls.append(1)
            if name=="pooled_empty" and len(calls)==5:
                return dict(rows=[],status="OPTIMAL",method="empty",variables=0,objective=0.,
                            bound=0.,eligible_positive=0,gap=0.)
            if len(calls)==1:
                if name=="no_prices":
                    del raw["prices"]
                if name=="negative_count":
                    raw["variables"]=-1
            return raw
        def grid(*args):
            if name=="lost_columns" and len(calls)==2:
                return [([0,0,0,0],0.)]
            return columns(*args)
        def program(*args,**kwargs):
            sol = lp(*args,**kwargs)
            if name=="lp_conflict":
                sol.success,sol.status = True,1
            return sol
        with TemporaryDirectory(dir=HERE) as tmp:
            b = Batch(Path(tmp),p,pin)
            b.approve("100k",digest("development")[:40],digest("review"))
            with (patch.object(stream.model,"solve",response),patch.object(strict,"columns",grid),
                  patch.object(strict,"linprog",program)):
                try:
                    b.batch(limit=1)
                except ValueError as exc:
                    require(str(exc)==reason,"unexpected fault reason")
                else:
                    raise ValueError("negative control passed")
            b = Batch(Path(tmp),p,pin,b.head)
            require(b.state.mode=="FAILED" and not b.state.runs["100k"] and
                    len(list(b.case(0).glob("*.json.gz")))==step,"fault not blocked before commitment")
            report[name] = dict(reason=reason,blocked=True,committed_steps=step,mode=b.state.mode)
    return report
