"""Date arithmetic, validation and decision-time resources. All amounts are synthetic."""
from dataclasses import dataclass
from hashlib import sha256

import numpy as np
import lab  # project entry point, local src/ and single numerical thread
from pilots.deposits import population as p
from retail_lab.world import make_world

from . import GROUPS, HORIZON, PREMIUM, SEEDS

COUNT = 1 << GROUPS
BITS = np.arange(GROUPS)
MASKS = np.arange(COUNT)
MEMBERS = ((MASKS[:, None] >> BITS) & 1).astype(np.int64)
MEMBERS.flags.writeable = False


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def prepare(seed):
    """Use only the development population. Separate the hidden object at the driver."""
    require(type(seed) is int and seed in SEEDS, "Development seeds 4501..4530 only")
    world, truth = make_world(8000, seed)
    ids, q = p.prepare(world)
    due = ids % 30 + 1
    require(np.array_equal((due > 15), q.group % 2), "Maturity half")
    require(p.N == 8000 and p.DRAWS == 256 and p.DEN == 3650000, "Pilot constants")
    require(q.cents.sum() < 10**13, "Out of integer range for this synthetic benchmark")
    due.flags.writeable = False
    return ids, q, due, truth


def signature(ids, q, due):
    h = sha256(p.inputs_hash(ids, q).encode())
    h.update(np.asarray(due, dtype="<i8").tobytes())
    return h.hexdigest()


def levels(mass, start, end):
    """Time axis is 0..397. A unit arriving at s leaves before the balance at e."""
    mass = np.asarray(mass, dtype=float)
    start, end = np.asarray(start), np.asarray(end)
    require(mass.ndim == 2 and start.shape == end.shape == (mass.shape[1],), "Ledger shape")
    require(start.dtype.kind in "iu" and end.dtype.kind in "iu"
            and np.all((0 < start) & (start < end) & (end < HORIZON)), "Half-open dates")
    require(np.isfinite(mass).all() and np.all(mass >= 0), "Principal")
    jumps = np.empty((len(mass), HORIZON))
    for i, amounts in enumerate(mass):
        jumps[i] = (np.bincount(start, amounts, minlength=HORIZON)
                    - np.bincount(end, amounts, minlength=HORIZON))
    balance = np.cumsum(jumps, axis=1)
    require(np.max(abs(balance[:,-1]), initial=0) < 1.e-6 and
            np.min(balance,initial=0.) > -1.e-6, "Principal conservation")
    balance[np.abs(balance)<1.e-7] = 0.
    require(np.allclose(balance.sum(axis=1), mass @ (end-start),
                        atol=1e-4,rtol=1e-11), "Principal-day identity")
    return balance


def target(total, starts):
    require(type(starts) is tuple and len(starts)==3 and
            all(type(t) is int and 1<=t<=31 for t in starts), "Need dates")
    result = np.zeros((3,HORIZON))
    for t, s in enumerate(starts):
        result[t,s:s+p.STANDARD_DAYS[t]] = total*p.QUOTA[t]
    return result


@dataclass(frozen=True)
class Limits:
    principal100: np.ndarray
    reserve: np.ndarray
    upper: np.ndarray
    active: int

    @classmethod
    def create(cls, q):
        principal = np.zeros(GROUPS, dtype=np.int64)
        fee = np.zeros((3,GROUPS), dtype=np.int64)
        for g in BITS:
            use = q.group == g
            principal[g] = q.cents[use].sum()
            fee[:,g] = PREMIUM*(q.cents[use] @ q.days[use]) + use.sum()*p.CALL_CENTS*p.DEN
        enabled = int(sum(1<<g for g in BITS if principal[g]))
        return cls(100*(MEMBERS @ principal), fee @ MEMBERS.T, q.limits.copy(), enabled)

    def audit(self, masks):
        require(type(masks) in (tuple,list) and len(masks)==3, "Three term masks required")
        seen = reserve = 0
        for j,m in enumerate(masks):
            require(type(m) is int and 0 <= m < COUNT and m & self.active == m, "Invalid mask")
            require(not m & seen, "Group receives two offers")
            require(self.principal100[m] <= self.upper[j+1], "Principal cap")
            reserve += int(self.reserve[j,m])
            seen |= m
        require(reserve <= int(self.upper[0]), "Premium budget")
        return reserve


def rows(masks):
    return [dict(group=g, months=p.TERMS[t], bp=PREMIUM)
            for g in range(GROUPS) for t in range(3) if masks[t] & (1<<g)]

