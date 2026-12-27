"""Independent regional-capital replay. No pilot ledger, pricing or solver imports."""

from itertools import permutations

import numpy as np

from retail_lab.world import make_world
from .deposits import compare


def distance(y, low, width):
    """Try every order of spending one unit across four clipped regional increments."""
    need = np.maximum(y-low,0.)
    best = float(need.sum())
    for order in permutations(range(4)):
        left, used = 1.,0.
        for i in order:
            if width[i]>0:
                take = min(need[i]/width[i],left)
                left -= take
                used += take*width[i]
        best = min(best,float(need.sum()-used))
    return max(0.,best)


class ReserveCheck:
    C = 165_000.
    R = 51_150.

    def __init__(self,seed):
        assert 4201<=seed<=4230
        self.seed = seed
        x,self.hidden = make_world(3000,seed)
        old,inc,spend,risk = [x[k] for k in ("limit","income","spend","risk")]
        eligible = (old>0)&(inc-spend>=2200)&(risk<=.066)
        options = np.array([.20,.55,0.])
        room = np.minimum(2.6*inc-old,1.5*(inc-spend))
        increments = np.floor(old[:,None]*options/100)*100
        feasible = (increments>0)&(increments<=room[:,None])
        feasible[:,2] = True
        ids,choice = np.nonzero(eligible[:,None]&feasible)
        self.ids = ids
        self.review = choice==2
        self.region = x["region"][ids]
        self.matrix = np.eye(4)[self.region].T
        bump = options[choice]
        self.change = increments[ids,choice]
        self.info = 6+270*risk[ids]+5*(1-x["activity"][ids])
        self.u = np.minimum(.96,.17+.59*x["activity"][ids]+.1*bump)
        self.draw = self.change*(.27+.37*spend[ids]/inc[ids])
        self.p = risk[ids]*(1+.9*bump)
        self.lgd = .46+.07*bump
        self.nom,self.loss,self.gain = self.risk_cash(self.u)
        self.low = self.risk_cash(1.16*self.u)[0]
        self.high = self.risk_cash(1.32*self.u)[0]
        self.states = []
        for u in (.84,.94,1.04,1.14,1.24):
            trio = np.minimum(1.,np.outer([.6,1.,1.4],u*self.u))
            self.states.append(self.risk_cash(np.array([.2,.6,.2]) @ trio)[0])

    def risk_cash(self,u,actual=False):
        debt = np.minimum(u,1.)*self.draw
        exposure = debt+.31*(self.change-debt)
        capital = .12*exposure
        default = self.hidden["default"][self.ids] if actual else 1.
        info = self.hidden["sensitivity"][self.ids] if actual else 1.
        losses = np.minimum(1.,self.p*default)*self.lgd*exposure
        annual = np.where(self.review,self.info*info-12.,.083*debt-.1*capital-9.-losses)
        return capital,losses,annual

    def shortage(self,regional):
        return max(float(regional.sum()-self.C),float(np.maximum(0.,regional-self.R).sum()))

    def details(self,indices,method,scenario):
        assert indices==sorted(indices)
        assert all(type(k) is int and 0<=k<len(self.ids) for k in indices)
        j = np.asarray(indices,dtype=int)
        assert np.unique(self.ids[j]).size==len(j)
        group = self.matrix[:,j]
        by_region = group @ self.nom[j]
        cap = float(by_region.sum())
        loss = float(self.loss[j].sum())
        n_review = int(self.review[j].sum())
        share = {"reference":.95,"fixed_10":.90}.get(method,1.)
        assert n_review<=60 and loss<=15_000+1e-7
        assert cap<=share*self.C+1e-7 and by_region.max()<=share*self.R+1e-7
        low,high = group @ self.low[j],group @ self.high[j]
        width = high-low
        vertices = np.array([low,*(low+np.eye(4)*width)])
        worst = max(map(self.shortage,vertices))
        if method=="candidate":
            assert worst<=1e-7
        shock = dict(base=0,shift=1,reversal=-1)[scenario]
        hot = int(self.hidden["u"][0]*4)
        multiplier = 1+shock*np.where(self.region==hot,.45,.20)
        K,E,G = self.risk_cash(self.u*self.hidden["demand"][self.ids]*multiplier,True)
        realized = group @ K[j]
        shortage = self.shortage(realized)
        dist = distance(realized,low,width)
        assert shortage<=worst+dist+1e-7
        fee = .02*max(0.,self.C-cap)
        plan = float(self.gain[j].sum())
        expected = np.array([self.shortage(group@state[j]) for state in self.states])
        weighted = np.dot(expected,[.06,.24,.40,.24,.06])
        net = float(G[j].sum())

        return dict(
            score=net-fee-shortage,violations=0,net_k=net,fee_k=fee,penalty_k=shortage,
            shortfall_k=shortage,excess_k=max(0.,realized.sum()-self.C),
            region_excess_k=np.maximum(realized-self.R,0.).sum(),
            over_count=int(realized.sum()>self.C+1e-7),
            regions_over_count=int(np.sum(realized>self.R+1e-7)),
            el_excess_k=max(0.,E[j].sum()-15000),capital_k=realized.sum(),el_k=E[j].sum(),
            headroom_k=max(0.,self.C-cap),reserve_pct=100*max(0.,self.C-cap)/self.C,
            reviews_count=n_review,increases_count=len(j)-n_review,
            plan_capital_k=cap,plan_el_k=loss,plan_region_max_k=by_region.max(),
            plan_net_k=plan,scenario_value_k=plan-fee-weighted,plan_value_k=plan-fee,
            robust_total_k=vertices.sum(axis=1).max(),robust_peak_k=vertices.max(),
            worst_shortfall_k=worst,distance_k=dist,outside_count=int(dist>1e-7),
            region_peak_k=realized.max())

    def check_bound(self,cert,value):
        # Sum support per identity including omission, no LP solve.
        prices = np.array(cert["prices"])
        assert prices.shape==(10,) and np.isfinite(prices).all() and (prices>=0).all()
        cap = np.array([self.C]*4+[self.R]*4+[15000,60])
        states = self.low + self.matrix*(self.high-self.low)
        cost = prices @ np.vstack([states,self.matrix*self.high,self.loss,self.review])
        rent = self.gain+.02*self.nom-cost
        maximum = np.zeros(3000)
        np.maximum.at(maximum,self.ids,rent)
        ub = float(prices @ cap - .02*self.C + maximum.sum())
        assert abs(ub-cert["upper_k"])<1e-6
        assert value<=ub+1e-7
        return ub-value

    def verify(self,record):
        assert record["seed"]==self.seed and record["n"]==3000
        assert set(record["decisions"])==set(record["methods"])=={
            "baseline","reference","candidate","fixed_10","scenario_v2"}
        for name,indices in record["decisions"].items():
            result = record["methods"][name]
            assert result["status"]=="FEASIBLE"
            compare(result,self.details(indices,name,record["scenario"]))
        return self.check_bound(record["certificate"],record["methods"]["candidate"]["plan_value_k"])

