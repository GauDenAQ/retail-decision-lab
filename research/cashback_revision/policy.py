"""Public information only. Guard each two-cycle promise against all regime pairs."""

from functools import lru_cache
from itertools import product

import lab
import numpy as np

from research.cashback_cycles.ledger import prepare, transact
from research.cashback_cycles.policy import design
from research.cashback_cycles.spec import N, Noise

LIMITS = (("candidate", 1_000_000), ("strict", 0), ("loose", 4_000_000), ("split", None))
PRIOR = (5, 3, 2)
BLOCKS = ("", *("".join(p) for p in product("012", repeat=2)))


def inverse(k, radix):
    if type(k) is not int or k < 1 or type(radix) is not int or radix < 2:
        raise ValueError("invalid digit index")
    num, den = 0, 1
    while k:
        k, digit = divmod(k, radix)
        num, den = num*radix+digit, den*radix
    return 10000*num//den


@lru_cache(None)
def points(offset):
    # No writable arrays cross the cache boundary.
    primes = (2,3,5,7,11,13,17,19,23,29,31,37,41)
    return tuple(tuple(inverse(i, p) for i in range(1+offset, 1+offset+2*N)) for p in primes)


def table(d, rules):
    profiles = {k:np.tile(d[k], 2) for k in ("base", "interest", "wallet")}
    p, q = (np.array(points(x), dtype=np.int64) for x in (0, 2*N))
    taste = 700 + p[1]*600//10000
    first, second = [Noise(800+u[0]//25, taste, u[2], u[3:]) for u in (p,q)]
    m = len(rules)
    opening = np.empty((3,m), dtype=np.int64)
    move = np.empty((3*m,2*N), dtype=np.int64)
    close = np.empty_like(move)
    delta = np.empty_like(move)
    no = np.zeros(2*N, bool)
    for z in range(3):
        before, after = prepare(profiles,z,first), prepare(profiles,z,second)
        for j, rule in enumerate(rules):
            i = m*z+j
            gain, move[i] = transact(before,rule,no,True)
            opening[z,j] = gain.sum()
            close[i], _ = transact(after,rule,no,False)
            delta[i] = transact(after,rule,~no,False)[0] - close[i]
    closing = (move @ delta.T + close.sum(axis=1)).reshape(3,m,3,m)
    # axes are previous regime, next regime, first action, second action.
    return (opening[:,:,None,None]+closing).transpose(0,2,1,3)


def advance(j, k):
    return (70 if j == k else 0) + 3*PRIOR[k]


def emit(j, s):
    return (30 if j == s else 0) + PRIOR[s]


def weight(h):
    # Integer numerator of (prefix, initial state, new signal, next state)
    # with common denominator 10 * 4000**(len(h)+1).
    p = PRIOR
    for s in h:
        p = [sum(p[i]*emit(i,int(s))*advance(i,j) for i in range(3)) for j in range(3)]
    return np.array([[[p[i]*emit(i,s)*advance(i,j) for i in range(3) for j in range(3)]
                      for s in range(3)]], dtype=object)[0]


def choose(rules, ref, rewards, limit):
    m = len(rules)
    values = rewards.reshape(9,m,m)
    floor = (values - values[:,ref,ref,None,None]).min(axis=0)
    caps = np.array([a[2] for a in rules], dtype=np.int64)
    valid = caps[:,None]+caps <= 70000
    if limit is not None:
        valid &= floor >= -2*limit
    viable = np.flatnonzero(valid.any(axis=1)).tolist()
    if not viable:
        raise ValueError("no admissible block")
    # Shortlist affordable responses before path-weight multiplication.
    aa, bb = np.nonzero(valid)
    pairs = values[:,aa,bb].astype(object)
    rows = {a:np.flatnonzero(aa == a) for a in viable}
    tree, margins = {}, []
    for h in BLOCKS:
        by_signal = weight(h) @ pairs
        best = None
        for a, idx in rows.items():
            choice = idx[by_signal[:,idx].argmax(axis=1)]
            expected = sum(by_signal[s,i] for s,i in enumerate(choice))
            if best is None or expected > best:
                best = expected
                tree[h] = a
                for s, i in enumerate(choice):
                    tree[h+str(s)] = int(bb[i])
        margins.extend(int(floor[tree[h],tree[h+s]]) for s in "012")
    return tree, min(margins)


def plan(d):
    anchors, rules, original = design(d)
    trees = {k:original[k] for k in ("none","baseline","reference","simple")}
    trees["legacy"] = original["candidate"]
    values = table(d, rules)
    ref = rules.index(anchors["reference"])
    cert = {}
    for key, limit in LIMITS:
        trees[key], floor = choose(rules, ref, values, limit)
        cert[key] = dict(limit_vnd=limit, min_delta_x2_vnd=floor)
    return rules, trees, cert
