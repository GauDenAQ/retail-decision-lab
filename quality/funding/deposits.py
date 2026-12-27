"""P03 independent arithmetic. No imports from pilots or projects."""

from __future__ import annotations

from datetime import date
from itertools import product
from math import isclose, sqrt

import numpy as np
from scipy.special import ndtr, ndtri

from retail_lab.world import make_world

TERMS = [3,6,12]
MARGINS = dict(base=([165,190,215],.08), shift=([105,130,155],.36),
               reversal=([235,165,75],.36))
FIT = np.array([1.12,1.,.82])
DEN = 365*10000
PATHS = 256


def compare(actual, expected):
    for key,value in expected.items():
        if isinstance(value,int):
            assert type(actual[key]) is int and actual[key]==value, key
        else:
            assert isclose(value,actual[key],abs_tol=1e-6,rel_tol=1e-11), (key,value,actual[key])


class DepositCheck:
    def __init__(self,seed):
        assert 4501 <= seed <= 4530
        self.seed = seed
        x,h = make_world(8000,seed)
        ids = np.where((x["deposit"]>0)&x["consent"]&(x["recent"]<2))[0]
        a,v = x["activity"][ids],x["digital"][ids]
        self.g = 4*x["segment"][ids]+2*(a>.5)+(ids%30>=15)
        self.cents = np.rint(x["deposit"][ids]*100).astype(np.int64)
        self.total = sum(int(c) for c in self.cents)
        self.amount = self.cents/100
        self.move = np.minimum(.21*self.amount,x["balance"][ids])
        self.p = np.where(a>.82,1.,.26+.40*a+.13*v)
        self.beta = .01+.021*v
        self.p_real = np.where(self.p==1.,1.,np.minimum(1.,self.p*h["demand"][ids]))
        self.b_real = self.beta*h["sensitivity"][ids]
        self.latent = h["rng"].standard_normal((128,len(ids)+1))
        # October 2026 renewals on days 1..30: no day truncation at Jan, Apr or Oct.
        for d in range(1,31):
            assert [(date(2027,m,d)-date(2026,10,d)).days for m in (1,4,10)] == [92,182,365]
        self.days = np.array([92,182,365])
        self.need = self.total * np.array([18*91,30*182,22*365])/100000
        self.caps = np.array([5*365*self.total,42*self.total,60*self.total,40*self.total],
                             dtype=np.int64)

    def _profiles(self, keys):
        term = np.zeros(12,int)
        premium = np.zeros(12,int)
        seen = set()
        for g,months,bp in keys:
            assert type(g) is int and g not in seen and g in self.g
            assert type(bp) is int and bp in (10,20,30)
            assert type(months) is int and months in TERMS
            seen.add(g)
            term[g],premium[g] = TERMS.index(months),bp
        t,b = term[self.g],premium[self.g]
        selected = np.flatnonzero(b>0)
        # All exposures in integer hundredths of a thousand and a common denominator.
        reserved = sum(int(self.cents[i])*int(self.days[t[i]])*int(b[i]) +
                       40*DEN for i in selected)
        assert reserved <= 5*365*self.total
        for j,cap in enumerate((42,60,40)):
            assert 100*sum(int(self.cents[i]) for i in selected if t[i]==j) <= cap*self.total
        return t,b,selected,reserved/(100*DEN)

    def objective(self,keys,robust):
        """Direct evaluation of the capped totals, independently constructed quadrature."""
        t,b,idx,_ = self._profiles(keys)
        weights = self.amount*self.days[t]/DEN
        moved = self.move*self.days[t]/DEN
        p1 = 1 - (1-self.p)*np.exp(-b*self.beta*FIT[t])
        p0 = self.p
        if robust:
            # Roots and normalized weights of He_5(x)=x^5-10x^3+15x.
            a,c = sqrt(5+sqrt(10)),sqrt(5-sqrt(10))
            w1,w2 = (7-2*sqrt(10))/60,(7+2*sqrt(10))/60
            nodes = np.array([-a,-c,0,c,a])[:,None]
            prob = np.array([w1,w2,8/15,w2,w1])
            p0 = ndtr((ndtri(p0)-.4*nodes)/sqrt(.84))
            p1 = ndtr((ndtri(p1)-.4*nodes)/sqrt(.84))
            curves = np.array([[165,190,215],[120,145,170],[205,170,125],[205,230,255]])
        else:
            p0,p1 = p0[None],p1[None]
            curves = np.array([[165,190,215]])
            prob = np.ones(1)
        inc = (p1-p0)*(b>0)
        flows = np.stack([inc @ ((weights-moved)*(t==j)) for j in range(3)],axis=1)
        cost = (p1 @ (weights*b) + 60*(inc @ moved) + .40*len(idx) +
                25*np.maximum(flows-self.need/DEN,0.).sum(axis=1))
        outcomes = curves @ (prob @ np.minimum(flows,self.need/DEN)) - prob @ cost
        return float(.8*np.average(outcomes,weights=[2,1,1,1]) +
                     .2*outcomes.min()) if robust else float(outcomes[0])

    def settle(self,keys,scenario,robust):
        """Compute path-by-path cash before averaging, using a dense invitation table."""
        rates,rho = MARGINS[scenario]
        t,b,idx,reserved = self._profiles(keys)
        normals = (sqrt(rho)*self.latent[:,0:1]+sqrt(1-rho)*self.latent[:,1:])
        u = ndtr(np.concatenate((normals,-normals)))
        p1 = 1-(1-self.p_real)*np.exp(-b*self.b_real*FIT[t])
        success = ((u<p1)|(p1==1))&(b>0)
        organic = ((u<self.p_real)|(self.p_real==1))&(b>0)
        changed = success & ~organic
        assert not (organic & ~success).any()
        assert not changed[:,self.p_real==1].any()
        amounts = self.amount*self.days[t]/DEN
        transfer = self.move*self.days[t]/DEN
        fee = (success * (b*amounts)).sum(axis=1)
        old = (organic * (b*amounts)).sum(axis=1)
        cost = (changed * (transfer*60)).sum(axis=1)
        calls = .40*len(idx)
        assert np.all(fee + calls <= reserved+1e-6)
        net = (self.amount-self.move)*self.days[t]
        paths = np.stack([(changed*(net*(t==j))).sum(axis=1) for j in range(3)],axis=1)
        idle = 25*np.maximum(0.,paths-self.need).sum(axis=1)/DEN
        interest = np.minimum(paths,self.need) @ rates / DEN
        net_cost = fee + calls + idle + cost
        gains = interest-net_cost
        bank = float(np.mean((changed*(self.amount-self.move)).sum(axis=1)))
        return dict(
            score=float(gains.mean()),violations=0,contacts=len(idx),groups=len(keys),
            value_k=interest.mean(),cost_k=net_cost.mean(),interest_k=fee.mean(),
            organic_interest_k=old.mean(),contact_k=calls,internal_cost_k=cost.mean(),
            surplus_cost_k=idle.mean(),reserved_k=reserved,
            product_k=(changed*self.amount).sum(axis=1).mean(),
            internal_k=(changed*self.move).sum(axis=1).mean(),bank_k=bank,
            negative_paths=int(np.sum(gains<0)),surplus_paths=int(np.sum(idle>0)),
            p10_k=float(np.quantile(gains,.1)),
            nominal_or_robust_k=self.objective(keys,robust),
            bank_3m_days_k=paths[:,0].mean(),bank_6m_days_k=paths[:,1].mean(),
            bank_12m_days_k=paths[:,2].mean())

    def verify(self,record):
        assert record["seed"]==self.seed and record["n"]==8000
        assert record["eligible"]==len(self.g) and record["paths"]==PATHS
        assert set(record["decisions"])==set(record["methods"])=={
            "baseline","balance","uniform","marginal","reference","candidate"}
        choices = {}
        for name,decision in record["decisions"].items():
            keys = [(r["group"],r["months"],r["bp"]) for r in decision["rows"]]
            choices[name] = keys
            currency = self.settle(keys,record["scenario"],name=="candidate")
            compare(record["methods"][name],currency)
            assert isclose(currency["nominal_or_robust_k"],decision["objective"],abs_tol=1e-6)
        assert not choices["baseline"]
        for name in ("reference","candidate"):
            decision = record["decisions"][name]
            upper = decision["certificate"]["upper"]
            for keys in choices.values():
                value = self.objective(keys,name=="candidate")
                assert value <= decision["objective"]+1e-5 <= upper+2e-5


    def check_price_bound(self,certificate,robust):
        """Reprice the support function on each group's 9 alternatives and omission."""
        curves = np.array([[165,190,215],[120,145,170],[205,170,125],[205,230,255]])
        mix = np.asarray(certificate["mixture"])
        assert np.all(mix>=0) and abs(mix.sum()-1)<1e-12
        if robust:
            a,c = sqrt(5+sqrt(10)),sqrt(5-sqrt(10))
            w1,w2 = (7-2*sqrt(10))/60,(7+2*sqrt(10))/60
            nodes = np.array([-a,-c,0,c,a])[:,None]
            prob = np.array([w1,w2,8/15,w2,w1])
            rates = .8*np.average(curves,axis=0,weights=[2,1,1,1])+.2*(mix @ curves)
        else:
            rates = curves[0]
            prob = np.ones(1)
        slopes = np.asarray(certificate["quota_prices"]).reshape((-1,3))
        shadow = np.asarray(certificate["resource_prices"])
        assert np.all(shadow>=0) and np.all(slopes>=0)
        assert np.max(slopes-prob[:,None]*(rates+25)) < 1e-8
        support = np.zeros(12)
        for j,b in product(range(3),(10,20,30)):
            offered = 1-(1-self.p)*np.exp(-self.beta*FIT[j]*b)
            if robust:
                before = ndtr((ndtri(self.p)-.4*nodes)/sqrt(.84))
                chosen = ndtr((ndtri(offered)-.4*nodes)/sqrt(.84))
            else:
                before,chosen = self.p[None],offered[None]
            induce = chosen-before
            costs = b*chosen*self.amount+60*induce*self.move
            price = prob*rates[j]-slopes[:,j]
            net = induce*(self.amount-self.move)
            benefit = (price @ net-prob @ costs)*self.days[j]/DEN-.40
            locked = self.cents*self.days[j]*b+40*DEN
            charge = shadow[0]*locked/self.caps[0]+shadow[1+j]*100*self.cents/self.caps[1+j]
            mark = np.bincount(self.g,weights=benefit-charge,minlength=12)
            support = np.maximum(support,mark)
        bound = support.sum() + (slopes @ self.need).sum()/DEN + shadow.sum()
        assert isclose(bound,certificate["upper"],rel_tol=1e-11,abs_tol=1e-6)

