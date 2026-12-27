"""Synthetic P11 check from the common base population and ordered RNG contract only.
No merchant imports. Price, allocate and reconstruct accounts independently.
"""
from hashlib import sha256
from types import SimpleNamespace
import numpy as np
from scipy.signal import lfilter

from .shared import choose
from src.retail_lab.world import make_world

DAYS = np.arange(1,91)
LENGTH = np.array([0,15,30,45,15,30,45])
COST = np.array([0,1,2,3,2,4,6])


def season(region, t):
    r = region[:,None]
    return 1+.16*np.sin(np.pi*(t+3*r)/15)+.09*np.cos(2*np.pi*(t+r)/7)+.12*(t%30<4)


def amounts(rng, calendar, size, typ, scale):
    n,m = calendar.shape
    daily = rng.lognormal(-.11**2/2,.11,m)
    individual = rng.lognormal(-.21**2/2,.21,(n,m))
    base = size[:,None]*calendar*daily*individual
    sale, inside, loop = rng.random((3,n,m))
    return (base*np.where(typ,.10,.72)[:,None]*(sale<.82),
            base*np.where(typ,.90,.32)[:,None]*(inside<.78),
            base*np.where(typ,1.8,.35)[:,None]*(loop<np.where(typ,.65,.12)[:,None])*scale)


def rounded(values):
    return 50*np.floor(values/50+.5).astype(np.int64)


def inputs(seed):
    x,t = make_world(640,seed)
    p = SimpleNamespace(**{k:x[k][::2].copy() for k in
                           ("region","segment","activity","digital","consent","recent")})
    size = (x["income"][::2]*5+x["spend"][::2]*3)/30
    rng = x["rng"]
    typ = rng.random(320)<.28
    p0 = .07+.40*p.digital+.15*p.activity
    p.on = rng.random((320,91))<p0[:,None]
    calendar = season(p.region,np.arange(-90,1))
    sale, internal, cycle = (rounded(z*p.on) for z in amounts(rng,calendar,size,typ,1.))
    def tag(a):
        return ((a//50)*16+rng.integers(0,16,a.shape))*(a>0)
    paid = tag(sale[:,1:])
    back = tag(cycle[:,:-1])
    noise = .3*size[:,None]*rng.lognormal(-.08,.4,paid.shape)
    out = tag(rounded(noise*(rng.random(paid.shape)<.60)))
    alias = rng.random(paid.shape)<.06
    out[alias] = paid[alias]
    p.internal = internal[:,1:]
    p.credit = np.stack([np.minimum(paid,back),np.maximum(paid,back)],axis=-1)
    coverage = .45+.20*p.digital
    covered = rng.random(paid.shape)<coverage[:,None]
    p.debit = np.stack([np.minimum(out,back),np.maximum(out,back)],axis=-1)*covered[...,None]
    p.covered, p.coverage = covered, coverage
    # Compare public input before adding any diagnostic labels.
    h = sha256()
    for k,v in vars(p).items():
        h.update(f"{k}:{v.shape}:{v.dtype.str}".encode())
        h.update(v.tobytes())
    return p,h.hexdigest(),(size,typ,t), (paid,back)


def future(p,hidden):
    size,typ,t = hidden
    rng = t["rng"]
    gross = amounts(rng,season(p.region,DAYS),size,typ,t["sensitivity"][::2,None])
    sale, inside, loop = map(rounded,gross)
    loop[:,-1]=0
    rank = rng.random((320,90))
    return sale, inside, loop, rank, t["demand"][::2]


def link(p):
    # Try both bijections (including zero placeholders) and keep the largest matched sum.
    money = p.credit//16*50
    money1 = (money*(p.credit==p.debit)).sum(axis=2)
    money2 = (money*(p.credit==p.debit[:,:,::-1])).sum(axis=2)
    return money.sum(axis=2), np.maximum(money1,money2)


def prices(p):
    ext, matched = link(p)
    hist = p.on*season(p.region,np.arange(-90,1))
    last, first = hist[:,1:], hist[:,:-1]
    total, linked = ext.sum(1),matched.sum(1)
    expanded = np.minimum(linked/p.coverage,total)
    packages = dict(gross=(total+p.internal.sum(1),0,1), bank=(total,0,1),
                    reference=(total-linked,linked,1),
                    covered=((ext*p.covered).sum(1)-linked,linked,p.covered),
                    candidate=(total-expanded,expanded,1))
    sale, gap = np.zeros((2,320,7))
    response = uplift(p,np.ones(320),"stable")*season(p.region,DAYS)[:,None,:]
    balance = np.zeros((320,7))
    for i in range(90):
        amount = response[:,:,i]
        balance = balance*(.66+.05*p.segment[:,None])+amount
        sale += amount*15/10000+balance*4/36500
        if i<89:
            gap += amount*4/36500
    def per(a,s):
        scale = s.sum(axis=1,keepdims=True)
        return np.asarray(a).reshape(-1,1)/np.where(scale>0,scale,np.inf)
    return {k:per(earned,last*mask)*sale-per(trip,first*mask)*gap-15*COST
            for k,(earned,trip,mask) in packages.items()}


def uplift(p,demand,sc):
    intensity = np.where(np.arange(7)<4, .17+.16*p.digital[:,None],
                         .19+.28*p.activity[:,None]+.12*p.segment[:,None])
    room = .93-.4*p.digital-.15*p.activity
    effect = room[:,None]*(-np.expm1(-intensity*demand[:,None]*LENGTH/15))
    decay = np.exp(-np.maximum(DAYS-LENGTH[:,None],0)/(9 if sc=="cycling" else 18))
    floor = (.22+.115*p.segment[:,None]+.07*(np.arange(7)>=4))*(.5 if sc=="cycling" else 1.)
    return effect[:,:,None]*(decay+floor[:,:,None]*(1-decay))


def optimize(eligible,value,cap=192):
    groups = [(int(i),[(a,(int(COST[a]),),v) for a,v in enumerate(value[i]) if a and v>1e-9])
              for i in np.flatnonzero(eligible)]
    best,total = choose(groups,(cap,),real=True)
    return [best.get(i,0) for i in range(len(eligible))],total


def plan(p):
    eligible = p.consent & (p.recent<2)
    ids = np.flatnonzero(eligible)
    values = prices(p)
    uniform = np.zeros(320,dtype=int)
    uniform[ids[:192]]=1
    plans = dict(none=[0]*320,uniform=uniform.tolist())
    for k,price in values.items():
        plans[k] = optimize(eligible,price)[0]
    plans["greedy"] = [0]*320
    left = 192
    for neg,i,a in sorted((-values["candidate"][i,a]/COST[a],i,a) for i in ids for a in range(1,7)):
        if neg < -1e-9 and plans["greedy"][i]==0 and COST[a]<=left:
            plans["greedy"][i]=a
            left -= COST[a]
    return plans


def histories(p,tape,sc):
    sale, inside, loop, rank, demand = tape
    if sc=="switch":
        sale,loop = sale+loop,np.zeros_like(loop)
    if sc=="cycling":
        sale = ((4*sale+125)//250)*50
        loop = ((17*loop+250)//500)*50
    # Support can only change activation on days when it covers the gap to the public rank.
    gap = rank - (.07+.4*p.digital+.15*p.activity)[:,None]
    active = gap[:,None,:]<uplift(p,demand,sc)
    delta = active.astype(np.int8)-active[:,:1]
    assert delta.min()==0 and not loop[:,-1].any()
    buys = sale[:,None,:]*delta
    # Independent linear filter of genuine receipts only, grouped by retention.
    stock = np.zeros_like(buys,dtype=float)
    for group in range(3):
        where = p.segment==group
        stock[where] = lfilter([1.],[1.,-(66+5*group)/100],buys[where],axis=-1)
    net = stock-loop[:,None,:]*delta
    gross = (buys.sum(2)*15/10000+net.sum(2)*4/36500)-15*COST
    ceiling,best = optimize(p.consent & (p.recent<2),gross)
    return (sale,inside,loop,active,delta,net),ceiling,best


def account(p,history,choice,best):
    sale, inside, cycle, active,delta,net = history
    assert len(choice)==320 and all(type(a) is int and a in range(7) for a in choice)
    ix = np.arange(320)
    codes = np.array(choice)
    on = codes>0
    assert (p.consent[on] & (p.recent[on]<2)).all()
    k = np.bincount(codes,minlength=7)
    charge = int(15*(k@COST))
    assert charge<=2880
    extra = delta[ix,codes]
    paid = sale*extra
    inside = inside*extra
    gap = cycle*extra
    returned = np.zeros_like(gap)
    returned[:,1:] = gap[:,:89]
    credit = paid+inside+returned
    debit = gap+inside
    closing = net[ix,codes]
    released = np.zeros_like(closing)
    released[:,1:] = (closing[:,:-1]+gap[:,:-1])*(34-5*p.segment[:,None])/100
    # Per household and day, including idle days with a return or an opening sweep.
    assert np.max(abs((credit-debit-released).cumsum(1)-closing))<1e-6
    assert np.all(returned.sum(1)==gap.sum(1))
    later = DAYS>LENGTH[codes,None]
    gain = closing*4/36500+paid*15/10000
    profit = gain.sum()-charge
    assert profit <= best+1e-6
    buyday = paid>0
    natural = on & (((sale>0) & active[:,0]).sum(1)>=3)
    counted = on & (((sale>0) & active[ix,codes]).sum(1)>=3)
    total = credit.sum(1)
    false = (total>0) & (5*(inside+returned).sum(1)>=4*total)
    score = dict(score=float(profit), spend=charge,selected=int(on.sum()),
                 misdirected=int(false.sum()), no_extra=int((on&(total==0)).sum()),
                 active=int((buyday.sum(1)>=3).sum()),retained=int((buyday[:,60:].sum(1)>=3).sum()),
                 observed=int(counted.sum()), natural=int(natural.sum()),
                 newly_active=int(counted.sum()-natural.sum()),gross=float(total.sum()),
                 sales=float(paid.sum()),internal=float(inside.sum()),returned=float(returned.sum()),
                 mean_balance=float(closing.sum()/90), final_balance=float(closing[:,-1].sum()),
                 after_gain=float(gain[later].sum()), service_gain=float(paid.sum()*15/10000),
                 funding_gain=float(closing.sum()*4/36500), regret=float(best-profit))
    daily = dict(sales=paid,internal=inside,returns=returned,withdrawals=gap,credits=credit,
                 debits=debit,released=released,balance=closing,sale_days=buyday,
                 sale_days_post=buyday&later,gain=gain, post_gain=gain*later)
    return score,{k:v.sum(axis=0) for k,v in daily.items()}


def check_days(submitted,expected):
    assert submitted.keys()==expected.keys()
    for k,v in expected.items():
        a = submitted[k]
        assert len(a)==90 and all(type(s) in (int,float) for s in a)
        if k not in ("released","balance","gain","post_gain"):
            assert np.array_equal(a,v), k
        else:
            assert np.max(np.abs(a-v))<=1e-6,k

