"""Instrument the author's original nine runs separately from the mathematical proof."""
from collections import Counter
from hashlib import sha256
import json
from unittest.mock import patch

from . import AUTHOR, NOTICE, need
from .review import CASES, pinned, read, same, stream


def trace():
    pinned()
    from research.stream_bound import master, trial
    original = stream.build_block
    solve,lp = stream.model.solve,master.linprog
    status,prices = Counter(),Counter()
    calls=[]

    class OnlyObserved:
        def __init__(self,data):
            self.value=data

        def __getitem__(self,key):
            need(type(key) is int and key==0,"hidden data access")
            return self.value

    def build(start,size,seed,products):
        need((seed in (17,42,59) and size in (250,1000) and products==50 and
              0<=start<start+size<=10000),"scope")
        data=original(start,size,seed,products)[0]
        h=sha256()
        for key in sorted(data):
            value=data[key]
            h.update(key.encode())
            if hasattr(value,"tobytes"):
                h.update(str((value.shape,value.dtype.str)).encode())
                h.update(value.tobytes())
            else:
                h.update(repr(value).encode())
        calls.append((start,size,seed,products,h.hexdigest()))
        return OnlyObserved(data)

    def allocation(d,cfg):
        need(cfg==dict(milp_edges=0,seconds=25.,dual_steps=25),"v0 config")
        ans=solve(d,cfg)
        status[ans["status"],ans["method"]]+=1
        return ans

    def pricing(*args,**kwargs):
        need(kwargs["options"]["threads"]==1,"threads")
        sol=lp(*args,**kwargs)
        prices[sol.status,sol.success]+=1
        return sol

    archive=(AUTHOR/"development.jsonl").read_text(encoding="utf8").splitlines()
    with patch.object(stream,"build_block",build),patch.object(stream.model,"solve",allocation), \
            patch.object(master,"linprog",pricing),patch.object(stream.model,"evaluate",
            side_effect=AssertionError("scoring forbidden")):
        for key,line in zip(CASES,archive,strict=True):
            seed,n,block=key
            old=len(calls)
            same(trial.run(*key),read(line),"regenerated record")
            seen=calls[old:]
            need([r[:4] for r in seen]==[(t,block,seed,50) for t in range(0,n,block)]*2,"passes")
            need(seen[:n//block]==seen[n//block:],"data mismatch")
    pinned()
    need(status=={("FEASIBLE","dual_repair"):171},"unexpected local status")
    need(prices=={(0,True):18},"unexpected LP status")
    return dict(disclaimer=NOTICE,identical_records=9,reads=len(calls),dual_repair_feasible=171,
                restricted_lp_success=18)


if __name__=="__main__":
    print(json.dumps(trace(),ensure_ascii=False))
