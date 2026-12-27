"""Reconstruct policy actions from public prices, without calling any numerical optimizer."""
import math
import numpy as np
from . import S,need
from .common import same,tag,hexid


def quantize(p):
    need(type(p) is list and len(p)==4 and all(type(x) is float and math.isfinite(x)
         and 0<=x<=lim for x,lim in zip(p,(1e6,1e6,1e6,1e4))),"price domain")
    return [-((-x.as_integer_ratio()[0]*u)//x.as_integer_ratio()[1])
            for x,u in zip(p,(10**9,)*3+(S,))]


def lowers(values):
    # Python integer product before any division, including negative values.
    for value in values.tolist():
        x,y=value.as_integer_ratio()
        yield x*10**9//y


class Table:
    def __init__(self,d):
        self.d=d
        self.n=d["n"]
        self.person=d["id"]
        self.ch=d["channel"].astype(np.int64)
        self.val=d["value"]
        self.cost=d["cost"]
        self.cash=np.rint(self.cost*1000).astype(np.int64)
        need(np.all(self.cash>0) and np.all(self.cash<=10**6) and np.all(self.cash%50==0)
             and np.array_equal(self.cash/1000,self.cost) and np.all(abs(self.val)<=10000),"unit")
        self.lo=np.fromiter(lowers(self.val),dtype=np.int64)
        self.hi=-np.fromiter(lowers(-self.val),dtype=np.int64)
        self.order=np.argsort(self.person,kind="stable")
        ids=self.person[self.order]
        self.start=np.r_[0,1+np.flatnonzero(ids[1:]!=ids[:-1])] if len(ids) else np.array([],dtype=int)

    def usage(self,picks):
        return [int(np.count_nonzero(self.ch[picks]==c)) for c in range(3)]+[int(self.cash[picks].sum())]

    def residual(self,p):
        need(type(p) is list and len(p)==4 and all(type(x) is int and 0<=x<=u
             for x,u in zip(p,[10**15]*3+[10**10])),"dual range")
        candidate=self.hi-np.asarray(p)[self.ch]-self.cash*p[3]
        best=np.maximum.reduceat(candidate[self.order],self.start)
        return int(np.maximum(0,best).sum())

    def legacy(self,price):
        z=self.val-np.array(price)[self.ch]-price[-1]*self.cost
        return math.fsum(np.maximum(0,np.maximum.reduceat(z[self.order],self.start)))

    def lattice(self,base,raw,v0):
        grid=(0,.5,.75,.85,.9,.95,.975,.99,1.,1.01,1.025,1.05,1.1,1.15,1.25,1.5,2.)
        choices={(0,0,0,0):0.}
        def add(rows):
            key=tuple(self.usage(rows))
            choices[key]=max(choices.get(key,0.),float(self.val[rows].sum()))
        add(v0)
        # Dense per-client positions with a -inf sentinel for missing slots.
        sizes=np.bincount(self.person,minlength=self.n)
        slots=np.full((self.n,int(max(sizes))+1),len(self.val),dtype=int)
        col=np.arange(len(self.val))-np.repeat(sizes.cumsum()-sizes,sizes)
        slots[self.person[self.order],col]=self.order
        who=np.arange(self.n)
        def add_net(scores):
            padded=np.r_[scores,-np.inf]
            best=slots[who,np.argmax(padded[slots],axis=1)]
            add(best[padded[best]>0])
        for point in ([base] if raw==base else [base,raw]):
            net=self.val-np.asarray(point)[self.ch]
            for f in grid:
                add_net(net-f*point[3]*self.cost)
            for c in range(3):
                add_net(np.where(self.ch!=c,net-point[3]*self.cost,-np.inf))
        return [[list(k),v] for k,v in choices.items()]

    def packed(self,ix,scores,available):
        # Source-compatible floating budget for the *ordering heuristic* only.
        resources=available[:3].copy()
        cash=available[-1]/1000
        paid=cash
        active=bytearray(self.n)
        picks=[]
        order=ix[np.argsort(-scores,kind="stable")]
        for j,i,c,cost in zip(order.tolist(),self.person[order].tolist(),self.ch[order].tolist(),
                              self.cost[order].tolist()):
            if resources[c] and not active[i] and cash>=cost:
                picks.append(j)
                active[i]=1
                resources[c]-=1
                cash-=cost
        amt=math.fsum(self.cost[picks])
        while amt>paid+2*math.ulp(paid):
            amt-=float(self.cost[picks.pop()])
        return picks

    def response(self,available,diag):
        need(min(available)>=0 and hexid(diag["response_sha256"]),"solver digest")
        p=diag["raw_prices"]
        quantize(p)
        ok=(self.val>0)&(self.cash<=available[3])&(np.array(available[:3])[self.ch]>0)
        ix=np.flatnonzero(ok)
        n=len(ix)
        code,nit=diag["search_code"],diag["iterations"]
        need(type(nit) is int and 0<=nit<=25,"iterations")
        if n:
            need(type(code) is int and code in (0,1,2),"search code")
            idx=np.lexsort((ix,self.d["day"][ix],self.d["product"][ix],self.ch[ix],-self.val[ix],self.person[ix]))
            ix=ix[idx]
            regular=self.val[ix]
            reduced=regular-np.asarray(p)[self.ch[ix]]-p[-1]*self.cost[ix]
            raw=max((self.packed(ix,r,available) for r in (reduced,regular)),key=lambda picks:math.fsum(self.val[picks]))
            start=np.r_[0,1+np.flatnonzero(np.diff(self.person[ix]))]
            maximum=np.maximum(0,np.maximum.reduceat(reduced,start)).sum()
            bound=float(np.dot(p[:3],available[:3])+(available[3]/1000)*p[3]+maximum)
            status,method="FEASIBLE","dual_repair"
            extra=dict(prices=p,iterations=nit)
        else:
            need(code is None and nit==0,"empty search")
            same(p,[0.]*4,"empty price")
            status,method="OPTIMAL","empty"
            raw,bound,extra=[],0.,{}
        value=math.fsum(self.val[raw])
        bound=max(bound,value)
        response=dict(status=status,method=method,variables=n,eligible_positive=n,
                      objective=value,bound=bound,gap=(bound-value)/max(abs(value),1e-9),
                      rows=[dict(id=int(self.person[j]),channel=int(self.ch[j]),offer=j) for j in raw],**extra)
        same(diag,dict(status=status,method=method,variables=n,eligible_positive=n,iterations=nit,search_code=code,
                       raw_prices=p,response_sha256=tag(response)),"reconstructed raw response")
        return sorted(raw)

    def polish(self,initial,point,available):
        # Group by person and (channel,cost). A strictly larger value replaces the earlier row.
        reduced=self.lo-np.array(point)[self.ch]-point[3]*self.cash
        best={}
        for j in np.flatnonzero(self.lo>0).tolist():
            i=int(self.person[j])
            key=(int(self.ch[j]),int(self.cash[j]))
            group=best.setdefault(i,{})
            if key not in group or self.lo[j]>self.lo[group[key]]:
                group[key]=j
        initial_by_person={int(self.person[j]):j for j in initial}
        priority=[]
        for i,opts in best.items():
            order=sorted(opts.values(),key=lambda j:(-int(reduced[j]),j))
            first=int(reduced[order[0]])
            margin=abs(first)-(max(0,int(reduced[order[1]])) if len(order)>1 else 0)
            match=(order[0] if first>0 else None)==initial_by_person.get(i)
            priority.append((match,margin,i,order))
        fringe=sorted(priority)[:32]
        unlocked={i for _,_,i,_ in fringe}
        fixed=[j for i,j in initial_by_person.items() if i not in unlocked]
        budget=(available[3]-self.usage(fixed)[-1])//50
        cap=min(budget,sum(max(int(self.cash[j]) for j in rows)//50 for _,_,_,rows in fringe))
        need(0<=cap<=640000,"residual cash")
        scores=np.zeros(cap+1,dtype=np.int64)
        trail=[]
        for _,_,_,group in fringe:
            # A zero row permits skipping. Prefer skip and then earliest local option on ties.
            stack=[scores]
            ids=[-1]
            for j in group:
                cost=int(self.cash[j])//50
                if cost<=cap:
                    stack.append(np.r_[np.full(cost,-1,dtype=np.int64),scores[:cap+1-cost]+self.lo[j]])
                    ids.append(j)
            index=np.argmax(stack,axis=0)
            trail.append(np.asarray(ids)[index])
            scores=np.max(stack,axis=0)
        out=fixed.copy()
        for stage in reversed(trail):
            j=int(stage[cap])
            if j>=0:
                out.append(j)
                cap-=int(self.cash[j])//50
        if any(x>y for x,y in zip(self.usage(out),available)) or self.lo[out].sum()<=self.lo[initial].sum():
            return initial
        return sorted(out)
