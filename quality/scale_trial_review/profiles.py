"""Separate Cartesian enumeration and valuation, from public profile fields alone."""
from hashlib import sha256
import numpy as np
from retail_lab.world import make_world
from . import cap, need
from .common import encoded


def fingerprint(d):
    h=sha256()
    for k in sorted(d):
        v=d[k]
        if type(v) is np.ndarray:
            h.update(encoded((k,v.dtype.str,v.shape,v.size*v.itemsize)))
            h.update(v.tobytes(order="C"))
        else:
            h.update(encoded((k,v)))
    return h.hexdigest()


def rebuild(start,width,seed,*,published=False):
    need(type(seed) is int and (2**62<=seed<2**63 if published else seed in (17,42,59))
         and 0<=start<start+width<=(10_000_000 if published else 50_000)
         and width in (12,250,1000,10000),"restricted profiles")
    cohorts=[]
    for group in range(start//1000,(start+width-1)//1000+1):
        state=np.random.SeedSequence([seed,group,303]).generate_state(1,dtype=np.uint64)
        cohorts.append(make_world(1000,int(state[0]))[0])
    def field(k):
        return np.concatenate([c[k] for c in cohorts])[start%1000:start%1000+width]
    digital,act,spend,balance,income,risk,consent,recent=map(field,
        "digital activity spend balance income risk consent recent".split())
    good=consent & (recent<=1)
    family_ok=np.stack([digital>.3,act<.68,spend>=4000,balance>=8000,act>.4,income>13000])
    channel_ok=np.stack([act>.12,np.ones_like(good),digital>=.35])
    allowed=(family_ok[:,None,:] & channel_ok[None,:,:] & good)
    family,ch,slot,i=np.nonzero(np.repeat(allowed[:,:,None,:],2,axis=2))
    days=np.array([2,29])
    day=days[slot]
    fit=np.stack([digital,1-act,np.tanh(spend/12000),np.tanh(balance/40000),
                  act*digital,np.tanh(income/22000)*(1-risk)])[family,i]
    natural=np.clip(.014+.13*act[i]+.11*fit,.001,.95)
    lift=.018+.071*fit-.027*act[i]-.018*recent[i]
    multiplier=np.stack([1.2-.35*digital,np.full_like(act,.67),.94*digital])[ch,i]
    response=np.clip(natural+lift*(1-.60*abs(day/29-digital[i]))*multiplier,0.,1.)
    basis=spend[i]-np.where(family==2,4000.,0.)
    variants=np.array([9,9,8,8,8,8])
    tier=np.floor(basis/(6200+basis)*variants[family]).astype(int)
    product=family+tier*6
    positions=np.array([((k//6)+.5)/variants[k%6] for k in range(50)])
    margin=np.resize([135.,210.,235.,320.,155.,285.],50)*(.8+.4*positions)
    gift=np.round(np.resize([5.,8.,12.,15.,6.,9.],50)*(.70+.60*positions)*20)/20
    fees=np.array([5.,.9,.15])
    gross=(response-natural)*margin[product]
    cost=(np.rint(gift[product]*1000)+np.array([5000,900,150])[ch])/1000
    value=gross-fees[ch]-response*gift[product]-np.maximum(gross,0)*(risk[i]+.12)
    return dict(id=i.astype(np.int64),channel=ch.astype(np.int8),product=product.astype(np.int16),
                day=day.astype(np.int16),base=natural,response=response,value=value,cost=cost,
                source="simulation",eligible=np.ones(len(i),bool),capacities=list(cap(width)[:3]),
                budget=2.5*width,consent=consent,recent=recent,contact_limit=2,risk=risk,
                fees=fees,margin=margin,gift=gift,shift_share=.12,days=days,n=width,period=30,
                excluded_consent=int(sum(~consent)),excluded_frequency=int(sum(consent & ~good)),
                offset=start,products=50,spend=spend,population_rule="fixed_cohorts_v1")
