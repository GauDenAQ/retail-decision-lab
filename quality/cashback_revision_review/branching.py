"""Independent path enumeration, held-out shocks revaluation and proxy certificates."""
from __future__ import annotations

from functools import lru_cache
from fractions import Fraction
from itertools import product

import numpy as np

from .cashflow import Book, HIST, LEAVES, PATHS, N, PRIOR, SCENES, EXTRA, joint

RADICES = (2,3,5,7,11,13,17,19,23,29,31,37,41)
BOUNDS = {"candidate":1_000_000,"strict":0,"loose":4_000_000,"split":None}
PREFIXES = tuple(h for h in HIST if len(h) in (0,2))
DEN = 640_000_000_000


@lru_cache(None)
def exact_digits():
    def at(n,p):
        v = Fraction()
        power = p
        while n:
            v += Fraction(n%p,power)
            power *= p
            n //= p
        return int(10_000*v)
    return np.array([[at(n,p) for n in range(1,4001)] for p in RADICES],dtype=np.int64)


def representatives(cards,points=None):
    left,right = np.hsplit(exact_digits() if points is None else points,2)
    doubled = tuple(np.concatenate([v,v]) for v in cards)
    elasticity = 700+(left[1]*3)//50
    blocks = []
    for grid in (left,right):
        noise = 800+grid[0]//25,elasticity,grid[2],grid[3:]
        blocks.append([Book(doubled,noise,z) for z in range(3)])
    return blocks


def pair_matrix(books,menu):
    # Price all even alternatives once free and once deprived of their transferable bill.
    m = len(menu)
    zero = np.zeros(2*N,dtype=np.int64)
    correction = np.empty((3,m,2*N),dtype=np.int64)
    base = np.empty((3,m),dtype=np.int64)
    pair = np.empty((3,3,m,m),dtype=np.int64)
    for j,book in enumerate(books[1]):
        for b,rule in enumerate(menu):
            free = book.post(rule,zero,False)[0]
            due = book.post(rule,zero+1,False)[0]
            base[j,b] = free.sum()
            correction[j,b] = due-free
    for i,book in enumerate(books[0]):
        for a,rule in enumerate(menu):
            value,shifted = book.post(rule,zero,True)
            pair[i,:,a,:] = value.sum()+base+correction[:,:,shifted].sum(axis=2)
    return pair


@lru_cache(None)
def mass_at(h):
    # Marginalise the entire 81 x 27 base law rather than propagate posteriors.
    t = len(h)
    weights = np.zeros((3,3,3),dtype=object)
    all_paths = joint("base")
    for col,signals in enumerate(LEAVES):
        if signals.startswith(h):
            s = int(signals[t])
            for row,z in enumerate(PATHS):
                weights[s,z[t],z[t+1]] += all_paths[row,col]
    return weights


def all_guards(pair,menu,ref):
    # Mask invalid responses before selecting the highest value for each signal.
    cap = np.array([r[2] for r in menu])
    affordable = cap[:,None]+cap[None,:]<=70000
    floor = (pair-pair[:,:,ref,ref,None,None]).min(axis=(0,1))
    trees = {k:{} for k in BOUNDS}
    limits = {k:[] for k in BOUNDS}
    for h in PREFIXES:
        payoff = np.tensordot(mass_at(h),pair.astype(object),axes=([1,2],[0,1]))
        for k,limit in BOUNDS.items():
            permitted = affordable if limit is None else affordable & (floor>=-2*limit)
            # Weighted sums can exceed int64, including the sentinel.
            values = np.where(permitted,payoff,-10**40)
            a = int(np.argmax(values.max(axis=2).sum(axis=0)))
            trees[k][h] = a
            for s,b in enumerate(values[:,a,:].argmax(axis=1)):
                assert permitted[a,b]
                trees[k][h+str(s)] = int(b)
                limits[k].append(int(floor[a,b]))
    cert = {k:dict(limit_vnd=limit,min_delta_x2_vnd=min(limits[k])) for k,limit in BOUNDS.items()}
    return trees,cert


def schedules(tree):
    return [tuple(tree[h[:i]] for i in range(4)) for h in LEAVES]


def conditionals(cards,noise,menu,trees):
    # Only cache a pair of actual actions and states when reached by some policy.
    books = [[Book(cards,v,z) for z in range(3)] for v in noise]
    zero = np.zeros(N,dtype=np.int64)
    @lru_cache(None)
    def couple(t,i,j,a,b):
        profit,pull = books[t][i].post(menu[a],zero,True)
        after,_ = books[t+1][j].post(menu[b],pull,False)
        return int(profit.sum()+after.sum())
    @lru_cache(None)
    def schedule(a,b,c,d):
        return [couple(0,i,j,a,b)+couple(2,k,l,c,d) for i,j,k,l in PATHS]
    values = {name:np.array([schedule(*h) for h in schedules(tree)],dtype=object).T
              for name,tree in trees.items()}
    weighted = {}
    for case in (*SCENES,*EXTRA):
        w = joint(case)
        weighted[case] = {name:dict(score_num=int(np.sum(net*w)),loss_num=int(w[net<0].sum()))
                          for name,net in values.items()}
    worst = {}
    for name,net in values.items():
        gaps = net-values["reference"]
        i,j = np.unravel_index(gaps.argmin(),gaps.shape)
        worst[name] = dict(minimum_vnd=int(gaps.min()),states=list(PATHS[i]),signals=LEAVES[j],
                           worst_reversal_vnd=int(gaps[joint("reversal")>0].min()))
    couple.cache_clear()
    schedule.cache_clear()
    return weighted,worst,values


@lru_cache(None)
def old_digits():
    cols=[]
    for p in RADICES:
        numbers=[]
        for n in range(1,4001):
            step,value=1.,0.
            while n:
                n,d=divmod(n,p)
                step/=p
                value+=d*step
            numbers.append(int(value*10000))
        cols.append(numbers)
    return np.array(cols,dtype=np.int64)


def unrestricted(pair,menu,observe):
    """Alternative full-budget solution. Pair rewards absorb the first-period payment.
    Store the best second block as a function of leftover money and two signals.
    """
    cost = np.array([c//5000 for _,_,c in menu])
    assert all(c%5000==0 for _,_,c in menu)
    spent = cost[:,None]+cost[None,:]
    rem = 28-spent
    cap = np.arange(29)
    bad = -(10**45)
    assert np.all(cost[:-1]<=cost[1:])
    leaves = PREFIXES[1:] if observe else ("00",)
    finals = {}
    for h in leaves:
        if observe:
            w = mass_at(h)
        else:
            w = sum(mass_at(prefix) for prefix in PREFIXES[1:]).sum(axis=0,keepdims=True)
        gain = np.tensordot(w,pair.astype(object),axes=([1,2],[0,1]))
        # For every possible opener and residual budget, take the best affordable response.
        values = np.maximum.accumulate(gain,axis=2)
        index = np.searchsorted(cost,cap[None,:]-cost[:,None],side="right")-1
        total = values.sum(axis=0)[np.arange(len(cost))[:,None],index]
        total[index<0] = bad
        finals[h] = total.max(axis=0),total.argmax(axis=0),gain
    w = mass_at("")
    price = np.tensordot(w,pair.astype(object),axes=([1,2],[0,1]))
    if not observe:
        price = price.sum(axis=0,keepdims=True)
    for s in range(len(price)):
        available = sum(v for h,(v,_,_) in finals.items() if h[0]==str(s))
        price[s] += available[np.maximum(0,rem)]
    price[:,rem<0] = bad
    a = int(price.max(axis=2).sum(axis=0).argmax())
    tree = {"":a}
    for s in "012":
        b = int(price[int(s) if observe else 0,a].argmax())
        tree[s] = b
        budget = rem[a,b]
        for t in "012":
            _,starts,v = finals[s+t if observe else "00"]
            j = int(starts[budget])
            tree[s+t] = j
            for u in "012":
                row = v[int(u) if observe else 0,j]
                tree[s+t+u] = int(np.where(spent[j]<=budget,row,bad).argmax())
    return tree

