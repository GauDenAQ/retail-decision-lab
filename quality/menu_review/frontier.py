"""Independent market-level planning audit by enumerating envelope changes."""
from dataclasses import dataclass

import numpy as np

from . import NAMES, require
from .book import FIXED, counts

SIZES = (0,16,48,144)
PAIR = ("blind120", "plugin", "probe")
TOL = 1e-6


def terms(n):
    return (11/12, 400+5*n) if n else (1.,0)


@dataclass
class Rule:
    weight: float
    action: np.ndarray
    @property
    def m(self):
        return self.action.shape[1]-1
    @property
    def j(self):
        return self.action.shape[0]-1


def decode(name, plans):
    require(type(plans) is list and len(plans) == 1+int(name=="robust"), "plan count")
    result = []
    for obj in plans:
        require(set(obj) == {"m","probes","share","rows"}, "plan fields")
        m,j,w = obj["m"],obj["probes"],obj["share"]
        require(type(m) is type(j) is int and type(w) is float and 0 <= w <= 1, "design")
        require((m,j) == (120,24) if name in PAIR else m in SIZES and not j, "signal budget")
        require(type(obj["rows"]) is list and len(obj["rows"]) == j+1, "probe count")
        table = np.full((j+1,m+1),-1,dtype=int)
        for idx, runs in enumerate(obj["rows"]):
            start, prev = 0, -1
            for lo,hi,code in runs:
                require(all(type(a) is int for a in (lo,hi,code))
                        and lo == start <= hi <= m and 0 <= code <= 1872 and prev != code, "K range")
                table[idx,lo:hi+1] = code
                start, prev = hi+1, code
            require(start == m+1, "K incomplete")
        result.append(Rule(w,table))
    require(abs(sum(plan.weight for plan in result)-1) < 1e-13, "mixture probability")
    return result


def condition(v, p, m):
    cells = np.column_stack([counts(m,z) for z in p])
    pk = cells.mean(axis=1)
    require(pk.min() > 0, "empty posterior")
    return pk, (cells/cells.sum(axis=1)[:,None]) @ v


def endpoint_pair(pk, profit, cost, actions, factor, fee, oracle):
    gross = pk @ (profit[np.arange(len(pk)),actions]+cost[actions])
    expense = pk @ cost[actions]
    return oracle - factor*(np.array([.25,1.])*gross-expense) + fee


def exposed(pk, profit, cost, factor, fee, oracle):
    # Within equal overhead only the maximum gross margin can matter (q>0).
    h = np.unique(cost)
    reduced = np.column_stack([profit[:,cost==x].max(axis=1) for x in h])
    rates = reduced+h
    critical = [.25,1.]
    for a in range(len(h)):
        for b in range(a):
            diff = rates[:,a]-rates[:,b]
            roots = (h[a]-h[b])/diff[diff != 0]
            critical.extend(roots[(roots > .25) & (roots < 1)])
    edges = np.unique(critical)
    points = []
    for q in (edges[1:]+edges[:-1])/2:
        choice = np.argmax(q*rates-h, axis=1)
        points.append(endpoint_pair(pk,reduced,h,choice,factor,fee,oracle))
    return np.array(points)


def minimax(points):
    """Minimum of max(x,y) along vertices and segments meeting the diagonal."""
    pure = float(points.max(axis=1).min())
    slopes = points[:,1]-points[:,0]
    a, b = points[slopes>0], points[slopes<0]
    if not len(a) or not len(b):
        return pure
    da = (a[:,1]-a[:,0])[:,None]
    db = b[:,0]-b[:,1]
    return min(pure, float(((da*b[:,0] + db*a[:,0,None])/(da+db)).min()))


def action_check(values, level, chosen, tie=False):
    surface = values*level-FIXED*(1-level)
    peak = surface.max(axis=1)
    selected = surface[np.arange(len(chosen)), chosen]
    require(np.max(peak-selected) <= (2e-9 if tie else 1e-8), "wrong conditional action")
    target = (surface >= peak[:,None] - 1e-9).argmax(axis=1)
    mismatch = chosen != target
    if mismatch.any():
        earlier = np.minimum(chosen,target)
        gap = peak - surface[np.arange(len(chosen)), earlier]
        require(np.max(abs(gap[mismatch]-1e-9)) < 5e-10, "invalid tie")
    return int(mismatch.sum())


def inspect(record, nominal, hist, *, diagnose=None):
    require(set(record) == {"seed","plans","proof"} and set(record["plans"]) == set(NAMES), "policy names")
    policies = {k:decode(k, v) for k,v in record["plans"].items()}
    val = nominal.values()
    v = hist[0] + val
    odds = hist[1]*nominal.p/(1-nominal.p)
    p = odds/(1+odds)
    oracle = np.array([np.max(q*(v+FIXED)-FIXED,axis=1).mean() for q in (.25,1.)])
    post = {m:condition(v,p,m) for m in (*SIZES,120)}
    pts = np.vstack([exposed(*post[m],FIXED,*terms(m),oracle) for m in SIZES])
    optimum = minimax(pts)
    proof = record["proof"]
    require(set(proof) == {"weights","ceilings","risks","lower","upper","pure"}, "proof fields")
    require(len(proof["weights"]) == 2 and all(type(w) is float for w in proof["weights"])
            and 0 <= proof["weights"][0] <= proof["weights"][1] <= 1
            and proof["weights"][1]-proof["weights"][0] < 1e-12, "weights")
    def check(a,b):
        require(np.shape(a) == np.shape(b) and np.max(abs(np.asarray(a)-b)) < TOL, "frontier certificate")
    check(proof["ceilings"], oracle)
    check(proof["upper"], optimum)
    check(proof["lower"], optimum)
    check(proof["lower"],max((pts@np.array([1-w,w])).min() for w in proof["weights"]))
    def first(name):
        return policies[name][0].action
    for name, code in (("none",0),("fixed",677),("nominal",1+np.argmax(np.round(val[1:],6)))):
        require(first(name).tolist() == [[code]], "wrong immediate menu")
    require(first("immediate").shape == (1,1), "immediate size")
    ties = action_check(post[0][1],1.,first("immediate")[0])
    for k in PAIR:
        for j,line in enumerate(first(k)):
            q = {"plugin": j/24, "probe": (j+1)/26, "blind120": .625}[k]
            ties += action_check(post[120][1], q, line)
    def assess(plan, w, robust=False):
        nonlocal ties
        pk, means = post[plan.m]
        action = plan.action[0]
        z = np.array([1-w,w])
        ties += action_check(means,.25+.75*w,action,robust)
        risk = endpoint_pair(pk,means,FIXED,action,*terms(plan.m),oracle)
        require(risk@z - (pts@z).min() < TOL, "wrong plan size")
        return risk
    for name,w in (("option",1.),("floor",0.),("mid",.5)):
        assess(policies[name][0],w)
    lottery = policies["robust"]
    risks = np.array([assess(a,w,True) for a,w in zip(lottery,proof["weights"])])
    check(proof["risks"],risks)
    # All sealed development solutions mix two distinct plans at an interior crossing.
    left,right = risks[:,1]-risks[:,0]
    require(left>0>right and abs(lottery[0].weight+right/(left-right)) < 1e-9, "lottery")
    achieved = max(np.array([a.weight for a in lottery])@risks)
    check(achieved,optimum)
    j = proof["pure"]
    require(type(j) is int and j in (0,1) and np.array_equal(first("pure"),lottery[j].action)
            and max(risks[j]) <= max(risks[1-j])+1e-8, "wrong pure policy")
    if diagnose is not None:
        diagnose(v,p,post[lottery[0].m][1],lottery,proof["weights"],ties)
    return policies, dict(cells=sum(r.action.size for group in policies.values() for r in group),
                          edge_ties=ties, optimum=optimum, gap=float(abs(achieved-optimum)))
