"""Same columns and packing as RDL-134, with solver/data contracts checked at the source."""
import math
import sys
import time
import warnings
import numpy as np
from scipy.optimize import linprog, OptimizeWarning, minimize
from scipy.sparse import coo_matrix

from research.stream_bound import limits
from research.stream_bound.master import columns,UNIT
from research.stream_bound.packing import CONFIG,polish
from research.stream_bound.integer import prices,valid,Block
from research.stream_bound.trial import observed,minus,add,dot,book,new
from research.stream_scale.guard import fingerprint,eligibility
from . import require,stream,same,digest


def traced(local):
    """Observe the actual SciPy return without changing the old solver or its globals."""
    prior = sys.getprofile()
    seen = []
    def profile(frame,event,arg):
        if event=="return" and frame.f_code is minimize.__code__ and arg is not None:
            seen.append(arg)
        if prior is not None:
            prior(frame,event,arg)
    sys.setprofile(profile)
    try:
        return stream.model.solve(local,CONFIG),seen
    finally:
        sys.setprofile(prior)


def count(d,b,available):
    return int(np.count_nonzero((d["value"]>0)&(b.cash<=available[3])&
                                (np.array(available)[b.ch]>0)))


def status(n):
    return dict(status="FEASIBLE" if n else "OPTIMAL",
                method="dual_repair" if n else "empty",variables=n)


def solve(d,b,available):
    require(len(available)==4 and min(available)>=0,"allowance")
    n = count(d,b,available)
    local = dict(d,capacities=available[:3],budget=available[3]/1000)
    ans,trace = traced(local)
    require(all(same(ans.get(k),v) for k,v in status(n).items())
            and same(ans.get("eligible_positive"),n),"false status or variable count")
    require(not stream.audit.check(local,ans,{}),"raw answer")
    stream._audit_tiers(d,ans["rows"])
    ix = sorted(r["offer"] for r in ans["rows"])
    require(bool(ix)==bool(n) and all(x<=y for x,y in zip(b.use(ix),available)),"false empty or infeasible")
    v = math.fsum(float(d["value"][j]) for j in ix)
    require(same(v,ans["objective"]),"local objective")
    if n:
        raw = ans.get("prices")
        require(type(raw) is list and len(raw)==4 and all(type(x) is float and math.isfinite(x)
                and x>=0 for x in raw)
                and valid(prices(raw)) and type(ans.get("iterations")) is int
                and 0<=ans["iterations"]<=CONFIG["dual_steps"],"missing or invalid price diagnostics")
        ok = (d["value"]>0)&(b.cash<=available[3])&(np.array(available)[b.ch]>0)
        best = np.zeros(b.n)
        np.maximum.at(best,b.ids[ok],d["value"][ok]-np.array(raw)[b.ch[ok]]-raw[-1]*d["cost"][ok])
        bound = best.sum()+math.fsum(x*y for x,y in zip(raw,available[:3]+[available[3]/1000]))
        require(abs(ans["bound"]-bound)<=1e-7 and v<=bound+1e-7,"local price mismatch")
        require(len(trace)==1 and type(trace[0].status) is int and trace[0].status in (0,1,2)
                and bool(trace[0].success)==(trace[0].status==0)
                and raw==trace[0].x.tolist() and trace[0].nit==ans["iterations"],
                "unobserved or inconsistent local price search")
    else:
        require(ans["bound"]==0 and ans.get("prices") is None and not trace,"empty diagnostics")
        raw = [0.]*4
    diagnostic = dict(**status(n),eligible_positive=n,raw_prices=raw,response_sha256=digest(ans),
                      iterations=ans.get("iterations",0),search_code=int(trace[0].status) if trace else None)
    return ix,raw,v,diagnostic


def incumbent(group,b,ix,value):
    used = b.use(ix)
    require(any(u==used and benefit>=value-1e-7 for u,benefit in group),"lost incumbent column")


def check_columns(d,b,base,local,ix,group):
    # Reconstruct independently by customer scatter, including the case of suppressed channels.
    from research.stream_bound.master import FACTORS
    options = {(0,0,0,0):0.}
    def put(a):
        u = tuple(np.bincount(b.ch[a],minlength=3).tolist()+[int(b.cash[a].sum())])
        options[u] = max(options.get(u,0.),float(d["value"][a].sum()))
    put(np.asarray(ix,dtype=int))
    def best(net):
        peak = np.zeros(b.n)
        np.maximum.at(peak,b.ids,net)
        chosen = np.full(b.n,len(net),dtype=int)
        pos = np.flatnonzero((net>0)&(net==peak[b.ids]))
        np.minimum.at(chosen,b.ids[pos],pos)
        put(chosen[chosen<len(net)])
    for price in dict.fromkeys([tuple(base),tuple(local)]):
        net = d["value"]-np.asarray(price)[b.ch]
        for k in FACTORS:
            best(net-k*price[-1]*d["cost"])
        for c in range(3):
            best(np.where(b.ch==c,-np.inf,net-price[3]*d["cost"]))
    require(same(group,[(list(u),v) for u,v in options.items()]),"column lattice incomplete")


def first(j,i):
    width = j.p["block"]
    start = (i-1)*width
    d = observed(start,width,j.p["seed"])
    b = Block.load(d)
    eligibility(d,b)
    before = fingerprint(d)
    used = j.get(i-1)["used"] if i>1 else [0]*4
    ix,raw,value,diagnostics = solve(d,b,minus(limits(start+width),used))
    base = j.get(1)["raw"] if i>1 else raw
    group = columns(d,b,base,raw,ix)
    incumbent(group,b,ix,value)
    check_columns(d,b,base,raw,ix,group)
    require(fingerprint(d)==before,"first pass changed inputs")
    return dict(start=start,size=width,edges=len(b.ids),fingerprint=before,
                used=add(used,b.use(ix)),picks=ix,raw=raw,objective_k=value,columns=group,
                solver=diagnostics)


def second(j,t):
    i = t-j.count-1
    old = j.get(i)
    setting = j.get(j.count+1)["settings"][i-1]
    start,width = old["start"],old["size"]
    end = start+width
    d = observed(start,width,j.p["seed"])
    require(fingerprint(d)==old["fingerprint"],"inputs changed between passes")
    b = Block.load(d)
    eligibility(d,b)
    if i==1:
        schedules = {k:new() for k in ("v0","pooled","free")}
        sums = dict.fromkeys(("v0","shared","nested"),0)
    else:
        prev = j.get(t-1)
        schedules,sums = prev["schedules"],prev["total_ticks"]
    terms,diagnostics,picks = {},{},{}
    for k,p in setting["prices"].items():
        terms[k] = b.terms(p)
        sums[k] += terms[k]+dot(p,minus(limits(end),limits(start)))
        require(type(sums[k]) is int and sums[k]>=0,"overflow")
    for k in ("v0","pooled","free"):
        target = setting["targets"][k]
        if k=="v0":
            ix = old["picks"]
        else:
            available = minus(target,schedules[k]["used"])
            ix,raw,_,diagnostics[k] = solve(d,b,available)
            ix = polish(b,ix,prices(raw),available)
            picks[k] = ix
        book(schedules[k],b,ix,target,end)
    require(fingerprint(d)==old["fingerprint"] and schedules["v0"]["used"]==old["used"],"ledger drift")
    return dict(start=start,size=width,edges=len(b.ids),picks=picks,terms=terms,solver=diagnostics,
                total_ticks=sums,schedules=schedules,old_terms_k=stream._dual_terms(d,j.get(1)["raw"]))


def verify_lp(groups,ends,proof,prefix):
    """Feasibility and dual gap over the restricted columns only. Not a bound on full offers."""
    require(set(proof)=={"code","prices","mix","variables","iterations","response_sha256"}
            and same(proof["code"],0) and same(proof["variables"],sum(map(len,groups))+
            (4*len(groups) if prefix else 4)) and type(proof["iterations"]) is int
            and proof["iterations"]>=0 and len(proof["response_sha256"])==64,"LP code")
    pp = np.array(proof["prices"],dtype=float)
    require(pp.shape==(len(groups),4) and np.isfinite(pp).all() and np.min(pp)>=0
            and (np.diff(pp,axis=0)<=0).all() and (prefix or (pp==pp[0]).all()),"LP prices")
    cumulative = np.zeros(4)
    primal = dual = 0.
    demands = []
    prev = np.zeros(4)
    for group,q,p,end in zip(groups,proof["mix"],pp,ends,strict=True):
        resources = np.array([g[0] for g in group],dtype=float)
        gain = np.array([g[1] for g in group])
        w = np.array(q,dtype=float)
        require(w.shape==(len(group),) and np.min(w)>=-1e-7 and abs(w.sum()-1)<1e-7,"LP mix")
        active = np.multiply(w[:,None],resources)
        demands.append(active)
        cumulative += active.sum(axis=0)
        if prefix or end==ends[-1]:
            require(np.max((cumulative-limits(end))/UNIT)<=1e-6,"LP feasibility")
        primal += float(w@gain)
        bound = np.array(limits(end))/UNIT
        dual += float((gain-(resources/UNIT)@p).max()+p@(bound-prev))
        prev = bound
    require(abs(primal-dual)<1e-6+1e-9*abs(primal),"restricted LP gap")
    starts = np.cumsum([0]+[len(g) for g in groups[:-1]])
    demand = np.add.reduceat(np.vstack(demands),starts,axis=0).cumsum(axis=0)
    slack = np.maximum(0,np.array(limits(ends[-1]))-demand[-1])
    targets = []
    for end,plan in zip(ends,demand):
        cap = limits(end if prefix else ends[-1])
        nearest = [int(math.floor(a/u+.5))*u for a,u in zip(plan+slack,(1,1,1,50))]
        targets.append([max(0,min(x,y)) for x,y in zip(nearest,cap)])
    targets[-1] = limits(ends[-1])
    return [prices(row) for row in pp],targets


def master(groups,ends,prefix):
    # Keep RDL-126's column and constraint ordering for identical tie-breaking.
    count = len(groups)
    bounds = np.array([limits(k) for k in ends])/UNIT
    slots = 4*count if prefix else 4
    m = sum(map(len,groups))
    I,J,X = [],[],[]
    def add_entry(i,j,x):
        if x:
            I.append(i)
            J.append(j)
            X.append(x)
    value = np.zeros(m+slots)
    j = 0
    for i,group in enumerate(groups):
        for resources,gain in group:
            value[j] = -gain
            add_entry(i,j,1.)
            for k,v in enumerate(resources/UNIT):
                add_entry(count+(4*i if prefix else 0)+k,j,v)
            j += 1
    for k in range(slots):
        add_entry(count+k,m+k,1.)
        if k+4<slots:
            add_entry(count+k+4,m+k,-1.)
    rhs = np.diff(bounds,axis=0,prepend=np.zeros((1,4))) if prefix else bounds[-1:]
    matrix = coo_matrix((X,(I,J)),shape=(count+slots,m+slots)).tocsc()
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore",message="Unrecognized options detected: .*threads.*",
                                category=OptimizeWarning)
        sol = linprog(value,A_eq=matrix,b_eq=np.r_[np.ones(count),rhs.ravel()],
                      method="highs-ds",options={"threads":1})
    require(sol.success is True and type(sol.status) is int and sol.status==0
            and sol.x.shape==(m+slots,) and np.isfinite(sol.x).all()
            and np.isfinite(sol.eqlin.marginals).all(),"LP status conflict")
    require(min(sol.x)>=-1e-7 and np.max(np.abs(matrix@sol.x-np.r_[np.ones(count),rhs.ravel()]))<=1e-6,
            "LP residual")
    pp = np.maximum(0.,-sol.eqlin.marginals[count:].reshape(-1,4))
    pp = np.maximum.accumulate(pp[::-1],axis=0)[::-1]
    if not prefix:
        pp = np.repeat(pp,count,axis=0)
    cuts = np.cumsum([len(g) for g in groups[:-1]])
    proof = dict(code=0,prices=pp.tolist(),mix=[a.tolist() for a in np.split(sol.x[:m],cuts)],
                 variables=m+slots,iterations=int(sol.nit),
                 response_sha256=digest(dict(code=sol.status,x=sol.x.tolist(),
                                            marginals=sol.eqlin.marginals.tolist())))
    return proof


def reconstruct(groups,ends,first_price,proof):
    require(set(proof)=={"P","F"},"LP proof names")
    nested,pooled = verify_lp(groups,ends,proof["P"],True)
    shared,free = verify_lp(groups,ends,proof["F"],False)
    require(all(valid(x) for x in [first_price,*nested,*shared]),"price overflow")
    return [dict(prices=dict(v0=first_price,nested=nested[i],shared=shared[i]),
                 targets=dict(v0=limits(end),pooled=pooled[i],free=free[i]))
            for i,end in enumerate(ends)]


def pricing(j):
    groups = [j.get(i)["columns"] for i in range(1,j.count+1)]
    ends = [i*j.p["block"] for i in range(1,j.count+1)]
    start = time.perf_counter()
    proof = dict(P=master(groups,ends,True),F=master(groups,ends,False))
    j.meter.lp = time.perf_counter()-start
    return dict(settings=reconstruct(groups,ends,prices(j.get(1)["raw"]),proof),proof=proof)
