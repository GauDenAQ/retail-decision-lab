"""Exact integer oracle for tiny observed populations. Exponential state growth is possible."""
from fractions import Fraction

from . import SEEDS,NOTICE,limits,require,SCALE
from .trial import observed,minus,add,dot
from .integer import Block,prices
from .packing import solve
from .master import columns,master


def optimum(chunks,caps):
    # Lift all exact binary fractions to one integer denominator.
    require(0<sum(d["n"] for d in chunks)<=30,"tiny only")
    denominator = max((float(v).as_integer_ratio()[1] for d in chunks for v in d["value"]),default=1)
    states = {(0,0,0,0):0}
    for d,lim in zip(chunks,caps,strict=True):
        options = [[] for _ in range(d["n"])]
        for i,ch,cost,v in zip(d["id"],d["channel"],d["cost"],d["value"],strict=True):
            if v>0:
                num,den = float(v).as_integer_ratio()
                options[int(i)].append((int(ch),round(float(cost)*1000),num*1000*(denominator//den)))
        for group in options:
            # Read only the old frontier for this customer, leave silence available.
            nxt = states.copy()
            for channel,cost,value in group:
                for key,old in states.items():
                    if key[channel]>=lim[channel] or key[-1]+cost>lim[-1]:
                        continue
                    arr = list(key)
                    arr[channel] += 1
                    arr[-1] += cost
                    new = tuple(arr)
                    if old+value>nxt.get(new,0):
                        nxt[new] = old+value
            states = nxt
    return Fraction(max(states.values()),denominator)


def experiment(seed):
    require(seed in SEEDS,"development")
    ends = [12,24]
    chunks = [observed(t-12,12,seed) for t in ends]
    blocks = [Block.load(d) for d in chunks]
    groups = []
    used = [0]*4
    lower = 0
    first = None
    for d,b,t in zip(chunks,blocks,ends):
        ix,raw,_ = solve(d,b,minus(limits(t),used))
        if first is None:
            first = raw
        groups.append(columns(d,b,first,raw,ix))
        lower += b.score(ix)
        used = add(used,b.use(ix))
    caps = [limits(t) for t in ends]
    def upper(points):
        total = 0
        for end,b,point in zip(ends,blocks,points):
            total += b.terms(point)+dot(point,minus(limits(end),limits(end-12)))
        return -(-total//SCALE)
    v0 = upper([prices(first)]*2)
    common = upper(master(groups,ends,False)[0])
    nested = upper(master(groups,ends,True)[0])
    p = optimum(chunks,caps)
    f = optimum(chunks,[caps[-1]]*2)
    require(Fraction(lower,SCALE)<=p<=f<=min(v0,common) and p<=nested,"tiny bracket")
    return dict(seed=seed,prefix_ratio=str(p),final_ratio=str(f),lower_vnd=lower//SCALE,
                v0=v0,shared=common,nested=nested)


if __name__=="__main__":
    import json
    print(json.dumps(dict(disclaimer=NOTICE,n=24,block=12,cases=[experiment(s) for s in SEEDS]),
                     ensure_ascii=False))
