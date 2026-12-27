"""Generate a feasible local incumbent and polish a bounded customer subset."""
import numpy as np

from projects.P01 import model
from . import require

CONFIG = dict(milp_edges=0,seconds=25.,dual_steps=25)


def solve(d,b,available):
    require(len(available)==4 and min(available)>=0,"negative allowance")
    problem = dict(d,capacities=available[:3],budget=available[3]/1000)
    raw = model.solve(problem,CONFIG)
    picks = sorted(row["offer"] for row in raw["rows"])
    require(all(x<=y for x,y in zip(b.use(picks),available)),"original overcommitment")
    return picks,raw.get("prices",[0.]*4),raw["objective"]


def fringe(b,initial,point):
    # Margin against the best alternative (including silence), priority to forced deviations.
    # At most one day per customer / channel / cash combination can matter.
    good = np.flatnonzero(b.low>0)
    if not len(good):
        return []
    idx = good[np.lexsort((good,-b.low[good],b.cash[good],b.ch[good],b.ids[good]))]
    keep = np.r_[True,(np.diff(b.ids[idx])!=0)|(np.diff(b.ch[idx])!=0)|(np.diff(b.cash[idx])!=0)]
    idx = idx[keep]
    r = b.low[idx]-np.array(point,dtype=np.int64)[b.ch[idx]]-point[3]*b.cash[idx]
    seq = np.lexsort((idx,-r,b.ids[idx]))
    idx, r = idx[seq], r[seq]
    starts = np.flatnonzero(np.r_[True,np.diff(b.ids[idx])!=0])
    lengths = np.diff(np.r_[starts,len(idx)])
    runner = np.r_[r,0][starts+1]
    margin = np.abs(r[starts])-np.where((lengths>1)&(runner>0),runner,0)
    incumbent = np.full(b.n,-1)
    arr = np.asarray(initial,dtype=int)
    incumbent[b.ids[arr]] = arr
    best = np.where(r[starts]>0,idx[starts],-1)
    missed = best!=incumbent[b.ids[idx[starts]]]
    chosen = np.lexsort((starts,margin,~missed))[:32]
    return [idx[starts[t]:starts[t]+lengths[t]] for t in chosen]


def polish(b,initial,point,available):
    groups = fringe(b,initial,point)
    if not groups:
        return initial
    active = {int(b.ids[g[0]]) for g in groups}
    locked = [j for j in initial if b.ids[j] not in active]
    budget = available[3]-b.use(locked)[3]
    require(budget>=0 and budget%50==0,"cash units")
    k = min(budget//50,sum(int(max(b.cash[g]))//50 for g in groups))
    dp = np.zeros(k+1,dtype=np.int64)
    trace = np.full((len(groups),k+1),-1,dtype=np.int32)
    for i,g in enumerate(groups):
        nxt = dp.copy()
        for j in g:
            amount = int(b.cash[j])//50
            if amount>k:
                continue
            candidate = dp[:k+1-amount]+b.low[j]
            better = candidate>nxt[amount:]
            trace[i,amount:][better] = j
            np.maximum(nxt[amount:],candidate,out=nxt[amount:])
        dp = nxt
    picks = list(locked)
    for row in trace[::-1]:
        j = int(row[k])
        if j>=0:
            picks.append(j)
            k -= int(b.cash[j])//50
    require(b.score(picks)==b.score(locked)+int(dp[-1]),"DP traceback")
    if any(x>y for x,y in zip(b.use(picks),available)):
        return initial
    return sorted(picks) if b.score(picks)>b.score(initial) else initial
