"""Post-hoc check of the five-point measurement grid, using Bernstein bounds."""
import numpy as np

from . import LEVELS, STATES, require
from .book import counts, FIXED
from .frontier import terms, PAIR


def split(coeff, u=.5):
    left,right = [coeff[0]],[coeff[-1]]
    while len(coeff)>1:
        coeff = (1-u)*coeff[:-1]+u*coeff[1:]
        left.append(coeff[0])
        right.append(coeff[-1])
    return np.array(left),np.array(right[::-1])


def maximize(oracle, coeff, tol=1e-6):
    """On each interval the convex ceiling lies below its chord."""
    best,arg = -np.inf,None
    todo = [(.25,1.,split(coeff,.25)[1])]
    while todo:
        a,b,v = todo.pop()
        bound = np.linspace(oracle(a),oracle(b),len(v))-v
        for q,r in [(a,bound[0]),(b,bound[-1])]:
            if r>best:
                best,arg = r,q
        if bound.max() > best+tol:
            require(b-a>1e-13,"subdivision stalled")
            mid = (a+b)/2
            l,r = split(v)
            todo.extend([(a,mid,l),(mid,b,r)])
    return float(best),arg


def payoff(rule, m, net):
    # Convert (intercept_j + q*slope_j)*B_j^24 to degree 25.
    factor,fee = terms(rule.j+rule.m)
    pk = counts(rule.m,m.p)
    fixed = FIXED[rule.action]
    intercept = -fee-factor*(fixed@pk)
    slope = factor*((net[rule.action]+fixed)@pk)
    t = np.arange(rule.j+2)/(rule.j+1)
    return np.r_[intercept,0.]*(1-t)+np.r_[0.,intercept+slope]*t


def inspect(seed, markets, policies, sheets, rows):
    h = np.unique(FIXED)
    gross = np.array([[v[FIXED==c].max()+c for c in h] for v in sheets])
    def oracle(q):
        return (q*gross-h).max(axis=1).mean()
    pairs = {}
    for name in PAIR:
        coeff = np.mean([payoff(policies[name][0],m,v) for m,v in zip(markets,sheets)],axis=0)
        vals = []
        for label in LEVELS:
            q = float(label)
            estimate = oracle(q)-counts(25,q)@coeff
            truth = np.mean([rows[seed,s,label,name]["gap"] for s in STATES])
            require(abs(estimate-truth)<1e-6,"grid vs polynomial")
            vals.append(truth)
        peak,q = maximize(oracle,coeff)
        require(peak>=max(vals)-1.1e-6,"bad lower bound")
        pairs[name] = dict(peak=peak,coverage=q,extra=float(peak-max(vals)))
    return pairs
