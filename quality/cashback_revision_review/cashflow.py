"""Third implementation of P06: common population only. No RDL56, RDL72 or RDL79 imports."""
from __future__ import annotations

from collections import Counter
from functools import lru_cache
from itertools import product
from math import prod

import lab  # noqa: F401
import numpy as np

from retail_lab.world import make_world

N = 1000
PRIOR = (5,3,2)
SEEDS = range(5101,5131)
SCENES = ("base","shift","reversal","iid")
EXTRA = ("accurate","uninformative","reversal_exact")
HIST = tuple("".join(h) for i in range(4) for h in product("012",repeat=i))
LEAVES = HIST[-27:]
PATHS = tuple(product(range(3),repeat=4))
FUND = 140_000_000
FLAT = (0,25,35000)
ONE = (1000000,25,35000)
OFF = (0,0,0)
UNIT = "VND / 4 kỳ và quyết toán"
NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"


def dataset(seed):
    w,h = make_world(N,seed)
    # Round public covariates before splitting the wallet.
    spend = np.rint(w["spend"]*1000).astype("int64")
    base = np.rint((.10+.42*w["activity"])*spend).astype("int64")
    interest = np.rint(350+950*w["digital"]).astype("int64")
    public = dict(base=base.tolist(),id=list(range(N)),interest=interest.tolist(),
                  wallet=(spend-base).tolist(),refund_bp=250,margin_bp=180,pull=90,
                  thresholds=[0,1000000,2000000,3000000,5000000,8000000],
                  rates=[25,50,100,150,200],caps=[15000,25000,35000,60000],
                  flat=dict(threshold=0,rate_bp=100,cap=35000),budget=35000000)
    random = h["rng"]
    u = random.random(8)
    demand = np.rint(h["demand"]*1000).astype("int64")
    taste = np.rint(h["sensitivity"]*1000).astype("int64")
    rolls = []
    for _ in range(4):
        specific = random.integers(800,1201,N)
        draws = random.integers(0,10000,(11,N))
        rolls.append((demand*specific//1000,taste,draws[0],draws[1:]))
    return public, (base,spend-base,interest), u, rolls


def v1_winners(cards):
    # Reprice the full one-statement grid separately for the flat and unrestricted optimum.
    base,wallet,taste = cards
    menu = set(product((0,1_000_000,2_000_000,3_000_000,5_000_000,8_000_000),
                       (25,50,100,150,200),(15000,25000,35000)))
    menu.update((0,100,c*1000) for c in range(1,36))
    scores = {OFF:0}
    for t,b,c in menu:
        r = np.minimum(b,c*10000//np.maximum(base,t))
        a = np.minimum(900,taste*r//(r+100))
        transfer = wallet*a//1000
        if t:
            transfer = transfer*np.minimum(1000,(base+wallet//2)*1000//t)//1000
        gross = base+np.minimum(transfer,np.maximum(0,max(t,-(-c*10000//b))-base))
        net = gross-gross//40
        gap = np.maximum(t-net,0)
        can = (transfer>0)&(gap*100<=9*t)&(gap<=wallet)
        shifted = np.where(can,gap,0)
        increment = np.where((net+shifted)>=t,net-(base-base//40),0)
        amount = base-base//40+increment+shifted
        cost = np.where(amount>=t,np.minimum(c,b*amount//10000),0)
        scores[t,b,c] = int((increment*9//500-cost).sum())
    def key(x):
        return -scores[x],x[2],x[0],x[1]
    return min((x for x in scores if x[0]==0),key=key),min(scores,key=key)


def expected_menu(cards):
    flat,best = v1_winners(cards)
    assert flat==best==FLAT
    entries = {OFF,flat,best,(0,100,35000),(3000000,50,25000),(0,25,25000),(0,25,60000),
               (0,50,25000),(0,50,35000)}
    entries.update(product((0,1000000,3000000,5000000,8000000),(25,50),(15000,35000)))
    entries.discard((0,50,15000))
    return sorted(entries,key=lambda x:(x[2],x[0],x[1]))


def trans(sc,i,j):
    if sc=="shift":
        return 100*int(j==2)
    if sc in ("reversal","reversal_exact"):
        return 100*int(j==int(i==0))
    if sc=="iid":
        return 10*PRIOR[j]
    return 70*int(i==j)+3*PRIOR[j]


def channel(sc,i,s):
    if sc in ("accurate","reversal_exact"):
        return 40*int(i==s)
    if sc=="uninformative":
        return 4*PRIOR[s]
    return 30*int(i==s)+PRIOR[s]


def draw(u,sc):
    def sample(r,weights):
        return next(i for i in range(3) if r*sum(weights)<sum(weights[:i+1]))
    state = [sample(u[0],PRIOR)]
    for t in range(1,4):
        state.append(sample(u[t],[trans(sc,state[-1],j) for j in range(3)]))
    out = [sample(u[t+4],[channel(sc,state[t],s) for s in range(3)]) for t in range(4)]
    return tuple(state),out


@lru_cache(None)
def joint(sc):
    # Sum over all common state paths and all observable signal prefixes.
    w = []
    for path in PATHS:
        m = PRIOR[path[0]]*prod(trans(sc,i,j) for i,j in zip(path,path[1:]))
        w.append([m*prod(channel(sc,i,int(s)) for i,s in zip(path,h)) for h in LEAVES])
    a = np.array(w,dtype=object)
    assert a.sum()==640_000_000_000
    return a


class Book:
    """Date-specific ticket-level implementation, cancellations do not affect orders."""
    def __init__(self,cards,noise,z):
        base,wallet,taste = cards
        spend,elasticity,self.rounding,random = noise
        self.bill = np.minimum(150000,base//10)
        growth = spend*(10+z)
        self.base = (base-self.bill)*growth//10000
        self.ticket = wallet*growth//80000
        self.rate = taste*elasticity*(26,5,10)[z]//20000
        self.early = random < (150,200,400)[z]
        self.refund = random < (250,500,3400)[z]
        amounts = np.array([2*self.base//5,self.base-2*self.base//5])
        self.ordinary = amounts*(~self.refund[:2])
        self.canceled = amounts*(self.refund[:2]&~self.early[:2])
        self.base_first = (self.ordinary+self.canceled).sum(axis=0)
        self.base_last = self.ordinary.sum(axis=0)

    def orders(self,term,debt,allow):
        t,r,c = term
        initial = self.base+self.bill*(1-debt)
        if not r:
            return np.zeros_like(initial),np.zeros_like(initial,dtype=bool)
        intensity = np.minimum(r,10000*c//np.maximum(1,np.maximum(t,initial)))
        a = np.minimum(900,intensity*self.rate//(100+intensity))
        l = 1000 if not t else np.minimum(1000,1000*(initial+4*self.ticket)//t)
        target = (8*a*l+100*self.rounding)//1_000_000
        # kth ticket is considered only while k-1 tickets still fall short of the goal.
        goal = max(t,-(-10000*c//r))
        k = np.arange(8)[:,None]
        ordered = ((k<target)&(initial+k*self.ticket<goal)&(self.ticket>0)).sum(axis=0)
        missing = t-initial-ordered*self.ticket
        pull = (ordered>0)&(missing>0)&(missing<=self.bill)&(100*missing<=9*t)&allow
        return ordered*((missing<=0)|pull),pull

    def post(self,term,debt,allow,details=False):
        t,r,c = term
        ordered,pull = self.orders(term,debt,allow)
        bought = np.arange(8)[:,None] < ordered
        early = (bought&self.early[2:]).sum(axis=0)
        kept = (bought&~self.refund[2:]).sum(axis=0)
        late = ordered-early-kept
        brought = self.bill*pull
        prepaid = self.bill*debt
        recurring = self.bill+brought-prepaid
        added = self.ticket*kept
        final = self.base_last+added+recurring
        interim = self.base_first+(ordered-early)*self.ticket+recurring
        def reward(v):
            return np.minimum(c,(v*r)//10000)*(v>=t)
        first,due = reward(interim),reward(final)
        reverse = first-due
        writeoff = (reverse+4)//5
        margin = added*9//500
        cost = 600*(c>0)+120*ordered+200*(reverse>0)
        profits = margin-due-writeoff-cost
        if not details:
            return profits,pull
        natural = self.base_last+self.bill
        n0 = (self.ordinary>0).sum(axis=0)+(self.bill>0)
        n1 = (self.ordinary>0).sum(axis=0)+(self.bill>0)*(1-debt)+pull+kept
        assert np.array_equal(final-natural,added+brought-prepaid)
        assert (reverse>=0).all() and (first<=c).all()
        def subtotal(x):
            return int(x.sum())
        row = dict(actual_vnd=subtotal(final),actual_count=subtotal(n1),
                   ordinary_kept_vnd=subtotal(natural),ordinary_count=subtotal(n0),
                   moved_in_vnd=subtotal(prepaid),moved_out_vnd=subtotal(brought),
                   moved_in_count=int(np.count_nonzero(debt)),moved_out_count=subtotal(pull),
                   charged_vnd=subtotal(ordered*self.ticket),charged_count=subtotal(ordered),
                   transfer_vnd=subtotal(added),transfer_count=subtotal(kept),
                   late_refund_vnd=subtotal(interim-final),
                   late_refund_count=subtotal(late)+int(np.count_nonzero(self.canceled)),
                   switched_early_count=subtotal(early),switched_late_count=subtotal(late),
                   committed_vnd=c*len(final),paid_vnd=subtotal(first),due_vnd=subtotal(due),
                   recovered_vnd=subtotal(reverse-writeoff),written_off_vnd=subtotal(writeoff),
                   reversal_vnd=subtotal(reverse),margin_vnd=subtotal(margin),operations_vnd=subtotal(cost),
                   at_cap=subtotal(first==c) if c else 0,adjusted_count=subtotal(reverse>0),
                   profit_vnd=subtotal(profits),
                   interim_profit_vnd=subtotal((ordered-early)*self.ticket*9//500-first-120*ordered-600*(c>0)))
        margin_lost = (ordered-early)*self.ticket*9//500-margin
        correction = subtotal(reverse-writeoff-margin_lost-200*(reverse>0))
        assert row["interim_profit_vnd"]+correction==row["profit_vnd"]
        return row,pull,correction


def timeline(books,terms):
    debt = np.zeros(N,dtype=np.int64)
    booked,flows,refunds,totals = [],[0]*5,[0],Counter()
    for t,(book,term) in enumerate(zip(books,terms,strict=True)):
        row,debt,adjust = book.post(term,debt,t in (0,2),True)
        booked.append(row)
        totals.update(row)
        flows[t] += row["interim_profit_vnd"]
        flows[t+1] += adjust
        refunds.append(row["recovered_vnd"])
    assert not debt.any() and totals["committed_vnd"]<=FUND
    assert totals["actual_vnd"]-totals["ordinary_kept_vnd"]==totals["transfer_vnd"]
    assert totals["actual_count"]-totals["ordinary_count"]==totals["transfer_count"]
    assert sum(flows)==totals["profit_vnd"]
    totals.update(score=sum(flows),active_cycles=sum(1 for t in terms if t[2]),
                  violations=0,budget_slack_vnd=FUND-totals["committed_vnd"],
                  paid_after_recovery_vnd=totals["due_vnd"]+totals["written_off_vnd"])
    return booked,flows,refunds,dict(totals)

