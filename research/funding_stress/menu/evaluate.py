"""Base outcomes only. Compute the full dated score, plus an independent timing adjustment."""
import numpy as np
from scipy.special import ndtr

from .. import BUFFER, SCENES
from ..dates import levels, p, require, target
from ..settle import bridge
from .review import near
from pilots.deposits import cash


def evaluate(q, due, f, plans):
    curve, rho, starts, lag = SCENES["base"]
    require(lag==0, "Base case expected")
    total = int(q.cents.sum())/p.CENT
    need = target(total, starts)
    v = np.sqrt(.08)*f.common[:,None]+np.sqrt(.92)*f.individual
    u = ndtr(np.vstack([v,-v]))
    old = (u<f.base) | (f.base==1)
    legacy = cash.settle(q,f,plans,curve,rho)
    output = {}
    for name, choice in plans.items():
        old_score = legacy[name]
        account = np.zeros((len(u),need.shape[1]))
        matched = np.zeros((3,len(u)))
        penalty = np.zeros_like(matched)
        fixed = np.zeros(len(u))
        temp = np.zeros_like(account)
        fees = 0
        calls = 0
        for t,term in enumerate((3,6,12)):
            bp = np.zeros(len(q.group))
            for r in choice["rows"]:
                if r["months"]==term:
                    bp[q.group==r["group"]] = r["bp"]
            pick = bp>0
            if not pick.any():
                continue
            calls += int(pick.sum())
            days,d,b = q.days[pick,t], due[pick], bp[pick]
            A = q.cents[pick]/100
            I = np.minimum(.21*A,q.balance[pick]/100)
            prob = f.base[pick]-(1-f.base[pick])*np.expm1(-b*f.slope[pick]*p.FIT[t])
            new = (u[:,pick]<prob) | (prob==1)
            require(not np.any(old[:,pick] & ~new),"Renewal order")
            induced = new & ~old[:,pick]
            principal = induced*(A-I)
            stock = levels(principal,d,d+days)
            account += stock
            full = principal @ days
            matched[t] = np.minimum(stock,need[t]).sum(axis=1)
            fixed += new @ (b*A*days) + induced @ (60*I*days) + 25*full
            fees += float(b @ (A*days))/3650000
            # Independent person-day matrix using the date range of each obligation.
            dates = np.arange(need.shape[1])
            live = (dates>=d[:,None]) & (dates<(d+days)[:,None])
            daily = principal @ live
            temp += daily
            dated = np.minimum(need[t],daily).sum(axis=1)
            pooled = np.minimum(daily.sum(axis=1),need[t].sum())
            penalty[t] = (pooled-dated)*(curve[t]+25)/3650000
        near(account,temp,"Close-of-day stocks")
        near(fees+.4*calls,old_score["reserved_k"],"Commitment")
        value = ((np.array(curve)+25) @ matched-fixed)/3650000-.4*calls
        near(value.mean()+penalty.sum(axis=0).mean(),old_score["score"],"Economic identity")
        require(np.min(penalty)>=-1e-6 and old_score["violations"]==0, "Timing penalty")
        deficit = bridge(account,need.sum(axis=0),BUFFER*total)
        output[name] = dict(score_k=float(value.mean()), bucket_score_k=old_score["score"],
                            timing_k=float(penalty.sum(axis=0).mean()),contacts=calls,
                            reserved_k=old_score["reserved_k"], **deficit)
    return output

