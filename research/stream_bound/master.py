"""Two restricted block LPs. Their objective values never certify the full problem."""
import math
import warnings
import numpy as np
from scipy.optimize import linprog, OptimizeWarning
from scipy.sparse import coo_matrix
from . import limits, require
from .integer import prices

FACTORS = (0,.5,.75,.85,.9,.95,.975,.99,1.,1.01,1.025,1.05,1.1,1.15,1.25,1.5,2.)
UNIT = np.array([1.,1.,1.,1000.])


def columns(d,b,first,local,incumbent):
    # Each column is a whole block choice ignoring the coupling constraints.
    values = d["value"]
    result = {(0,0,0,0):0.}
    def store(ix):
        usage = tuple(np.bincount(b.ch[ix],minlength=3).tolist()+[int(b.cash[ix].sum())])
        benefit = float(values[ix].sum())
        result[usage] = max(result.get(usage,0.),benefit)
    store(np.asarray(incumbent,dtype=int))
    order = np.argsort(b.ids,kind="stable")
    if len(order):
        ids = b.ids[order]
        starts = np.flatnonzero(np.r_[True,np.diff(ids)!=0])
        groups = np.cumsum(np.r_[True,np.diff(ids)!=0])-1
        v,ch,cost = values[order],b.ch[order],b.cash[order]/1000
        offsets = np.arange(len(order))
        for point in dict.fromkeys([tuple(first),tuple(local)]):
            net = v-np.asarray(point)[ch]
            def store_max(t):
                peak = np.maximum.reduceat(t,starts)
                idx = np.minimum.reduceat(np.where(t==peak[groups],offsets,len(t)),starts)
                store(order[idx[peak>0]])
            for factor in FACTORS:
                store_max(net-factor*point[3]*cost)
            for c in range(3):
                store_max(np.where(ch==c,-np.inf,net-point[3]*cost))
    return [(list(key),v) for key,v in result.items()]


def master(groups, ends, prefix):
    count = len(groups)
    require(count==len(ends)>0 and all(a<b for a,b in zip([0]+ends,ends)),"blocks")
    bounds = np.array([limits(k) for k in ends])/UNIT
    slots = 4*count if prefix else 4
    m = sum(map(len,groups))
    I,J,X = [],[],[]
    # Sparse flow equalities. Inventory for the common-price version is just final slack.
    def add(i,j,x):
        if x:
            I.append(i)
            J.append(j)
            X.append(x)
    value = np.zeros(m+slots)
    uses = np.zeros((m,4))
    starts = []
    j = 0
    for i,group in enumerate(groups):
        starts.append(j)
        for resources,gain in group:
            value[j] = -gain
            uses[j] = resources
            add(i,j,1.)
            for k,v in enumerate(resources/UNIT):
                add(count+(4*i if prefix else 0)+k,j,v)
            j += 1
    for k in range(slots):
        add(count+k,m+k,1.)
        if k+4<slots:
            add(count+k+4,m+k,-1.)
    rhs = np.diff(bounds,axis=0,prepend=np.zeros((1,4))) if prefix else bounds[-1:]
    matrix = coo_matrix((X,(I,J)),shape=(count+slots,m+slots)).tocsc()
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore",message="Unrecognized options detected: .*threads.*",
                                category=OptimizeWarning)
        sol = linprog(value,A_eq=matrix,b_eq=np.r_[np.ones(count),rhs.ravel()],
                      method="highs-ds",options={"threads":1})
    require(sol.success,sol.message)
    candidates = np.maximum(0.,-sol.eqlin.marginals[count:].reshape(-1,4))
    candidates = np.maximum.accumulate(candidates[::-1],axis=0)[::-1]
    quantized = [prices(row) for row in candidates]
    if not prefix:
        quantized *= count
    demand = np.add.reduceat(sol.x[:m,None]*uses,starts,axis=0).cumsum(axis=0)
    slack = np.maximum(0,np.array(limits(ends[-1]))-demand[-1])
    targets = []
    for end,plan in zip(ends,demand):
        cap = limits(end if prefix else ends[-1])
        nearest = [int(math.floor(a/u+.5))*u for a,u in zip(plan+slack,(1,1,1,50))]
        targets.append([max(0,min(x,y)) for x,y in zip(nearest,cap)])
    targets[-1] = limits(ends[-1])
    require(all(all(a<=b for a,b in zip(u,v)) for u,v in zip(targets,targets[1:])),"target order")
    return quantized,targets
