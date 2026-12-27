"""No population, outcomes or RNG here. A decision is a lottery over complete plans."""
from dataclasses import dataclass
from itertools import groupby
import numpy as np
from scipy.special import logsumexp
from scipy.stats import binom

from research.menu_option.decision import Prior, Terms, SIZES, plan

LOW = .25
TIE = 1e-9
TERMS = Terms()
OVERHEAD = np.r_[0., 10200. * (2 + (np.arange(1872) % 13 != 0))]
OVERHEAD.flags.writeable = False


def compress(actions):
    """List inclusive count ranges, with action 0 for no launch."""
    out = []
    for action, entries in groupby(enumerate(actions), key=lambda p: p[1]):
        indices = [i for i, _ in entries]
        out.append([indices[0], indices[-1], int(action)])
    return out


def single(actions, share=1.):
    return dict(share=float(share), m=len(actions)-1, probes=0, rows=[compress(actions)])


@dataclass(frozen=True)
class Point:
    weight: float  # adversary mass at q=1
    actions: tuple
    risks: tuple  # low, high

    @property
    def slope(self):
        return self.risks[1]-self.risks[0]


class Frontier:
    """Joint design and contingent choice. Generic dimensions for the exhaustive tests."""

    def __init__(self, prior: Prior, overhead, sizes=SIZES, terms=TERMS):
        h = np.asarray(overhead)
        if (h.shape != (prior.values.shape[1],) or h.dtype.kind not in 'iuf'
                or not np.isfinite(h).all() or h[0] != 0 or min(h) < 0
                or not sizes or sizes[0] != 0 or tuple(sorted(set(sizes))) != sizes
                or any(type(m) is not int or not 0 <= m <= 144 for m in sizes)
                or terms.error != 0):
            raise ValueError("Invalid overhead, sample sizes or signal")
        self.terms = terms
        self.h = h.astype(float, copy=True)
        self.sizes = sizes
        self.ceilings = [float(prior.weight @ (q*(prior.values+h)-h).max(axis=1))
                         for q in (LOW, 1.)]
        self.post = {m: self.condition(prior, m) for m in sizes}

    @staticmethod
    def condition(prior, m):
        log = binom.logpmf(np.arange(m+1)[:, None], m, prior.prob)+np.log(prior.weight)
        lp = logsumexp(log, axis=1)
        nz = np.isfinite(lp)
        mean = np.zeros((m+1, prior.values.shape[1]))
        mean[nz] = np.exp(log[nz]-lp[nz, None]) @ prior.values
        return np.exp(lp), mean

    def respond(self, mean, q):
        if type(q) not in (int, float) or not 0 <= q <= 1:
            raise ValueError("Invalid coverage")
        v = q*mean - (1-q)*self.h
        return (v >= v.max(axis=1, keepdims=True)-TIE).argmax(axis=1)

    def support(self, weight):
        if type(weight) not in (int, float) or not 0 <= weight <= 1:
            raise ValueError("Invalid endpoint weight")
        q = LOW+(1-LOW)*weight
        options = []
        for m, (prob, mean) in self.post.items():
            a = self.respond(mean, q)
            net = float(prob @ mean[np.arange(m+1), a])
            cost = float(prob @ self.h[a])
            risks = tuple(upper-self.terms.factor(m)*(t*net-(1-t)*cost)+self.terms.fee(m)
                          for t, upper in zip((LOW, 1.), self.ceilings))
            options.append(Point(weight, tuple(a.tolist()), risks))
        objective = [s.risks[0]+weight*s.slope for s in options]
        return options[next(i for i,v in enumerate(objective) if v <= min(objective)+TIE)]

    def solve(self):
        left, right = self.support(0.), self.support(1.)
        if left.slope <= 0:
            right = left
        elif right.slope >= 0:
            left = right
        else:
            for _ in range(48):
                mid = self.support((left.weight+right.weight)/2)
                if mid.slope > 0:
                    left = mid
                else:
                    right = mid
        mix = 1. if left is right else -right.slope/(left.slope-right.slope)
        pure = int(max(right.risks) < max(left.risks))
        primal = max(mix*a+(1-mix)*b for a,b in zip(left.risks, right.risks))
        dual = max(pt.risks[0]+pt.weight*pt.slope for pt in (left, right))
        if abs(primal-dual) > 1e-6:
            raise ArithmeticError("Uncertified regret frontier")
        proof = dict(weights=[left.weight, right.weight], risks=[left.risks, right.risks],
                     upper=primal, lower=dual, ceilings=self.ceilings, pure=pure)
        return [single(left.actions, mix), single(right.actions, 1-mix)], proof


def choose(prior, nominal):
    """Seal all tables before learning anything from the target market."""
    if type(prior) is not Prior or prior.values.shape != (54, 1873):
        raise ValueError("Expected only a fitted P02 development prior")
    original = plan(prior, nominal).rules
    out = {k: [single(original[k].actions)] for k in ('none','nominal','immediate','option')}
    out['fixed'] = [single((677,))]
    solver = Frontier(prior, OVERHEAD)
    for label, weight in [('mid', .5), ('floor', 0.)]:
        out[label] = [single(solver.support(weight).actions)]
    out['robust'], proof = solver.solve()
    out['pure'] = [dict(out['robust'][proof['pure']], share=1.)]
    _, posterior = solver.condition(prior, 120)
    for key, levels in [('blind120', [.625]*25), ('plugin', [j/24 for j in range(25)]),
                        ('probe', [(j+1)/26 for j in range(25)])]:
        out[key] = [dict(share=1., m=120, probes=24,
                         rows=[compress(solver.respond(posterior, q)) for q in levels])]
    return dict(plans=out, proof=proof)
