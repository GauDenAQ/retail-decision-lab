"""Compile the same finite price ambiguity for total-days and dated matching."""
from dataclasses import dataclass
import numpy as np
from scipy.special import ndtr, ndtri, roots_hermitenorm

from . import GROUPS, HORIZON, PREMIUM, STARTS
from .dates import COUNT, Limits, MEMBERS, levels, p, require, target

ROBUST = (1-p.ROBUST) * (np.array(p.MASS) @ np.array(p.CURVES)) + p.ROBUST*np.array(p.CURVES)


def match(stock, need):
    """Arrays ending in the day dimension. Return the aggregate and exact-day matches."""
    return (np.minimum(stock.sum(axis=-1), need.sum()),
            np.minimum(stock, need).sum(axis=-1))


def nodes(prob, x):
    prob = np.array(prob)
    z = ndtri(prob)[None,:]
    cond = ndtr((z-np.sqrt(p.RHO)*x[:,None])/np.sqrt(1-p.RHO))
    return np.vstack([cond,prob])


@dataclass(frozen=True)
class Objective:
    limits: Limits
    # Per-term tables indexed by 12-bit group subset and then curve.
    pooled: np.ndarray
    dated: np.ndarray
    nominal: np.ndarray

    def values(self, masks):
        self.limits.audit(masks)
        ids = (np.arange(3), np.array(masks))
        return dict(bucket=float(np.min(self.pooled[ids].sum(axis=0))),
                    dated=float(np.min(self.dated[ids].sum(axis=0))),
                    nominal=float(self.nominal[ids].sum()))


def build(q, due):
    """No realized response, future clearing delay or latent economic state enters here."""
    limits = Limits.create(q)
    need = target(int(q.cents.sum())/p.CENT, STARTS)
    z, w = roots_hermitenorm(5)
    w /= w.sum()
    r0 = nodes(q.p0, z)
    amount = q.cents / p.CENT
    internal = np.minimum(q.balance/p.CENT, p.TRANSFER*amount)
    external = amount-internal
    pooled, dated = np.zeros((2,3,COUNT,4))
    nominal = np.zeros((3,COUNT))
    members = MEMBERS.astype(float)
    for t, fit in enumerate(p.FIT):
        r1 = nodes(q.p0-(1-q.p0)*np.expm1(-q.elasticity*fit*PREMIUM),z)
        delta = np.maximum(0.,r1-r0)
        end = due + q.days[:,t]
        costs = ((delta*internal*p.CHEAP_BP + r1*amount*PREMIUM)*q.days[:,t]/p.DEN
                 + p.CALL_CENTS/p.CENT)
        exposure = np.zeros((GROUPS,len(r1),HORIZON))
        fixed = np.zeros((GROUPS,len(r1)))
        for g in range(GROUPS):
            use = q.group==g
            exposure[g] = levels(delta[:,use]*external[use],due[use],end[use])
            fixed[g] = costs[:,use].sum(axis=1)
        # Each term's full horizon and each cash need are valued on the same clock.
        for j in range(len(r1)):
            stock = members @ np.ascontiguousarray(exposure[:,j])
            total = stock.sum(axis=1)
            a, b = match(stock, need[t])
            require(np.all(b<=a+1.e-4),"Dated match exceeds aggregate")
            fixed_cost = members @ fixed[:,j] + total*p.IDLE_BP/p.DEN
            if j < 5:
                price = (ROBUST[:,t]+p.IDLE_BP)/p.DEN
                pooled[t] += w[j]*(a[:,None]*price-fixed_cost[:,None])
                dated[t] += w[j]*(b[:,None]*price-fixed_cost[:,None])
            else:
                nominal[t] = b*(p.CURVES[0][t]+p.IDLE_BP)/p.DEN-fixed_cost
    require(np.isfinite(pooled).all() and np.isfinite(dated).all() and np.isfinite(nominal).all(),
            "Invalid objective coefficients")
    require(np.all(dated <= pooled + 1e-7), "Calendar cannot produce a larger match")
    return Objective(limits,pooled,dated,nominal)

