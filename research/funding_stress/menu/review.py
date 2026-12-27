"""Other derivations of prices, response curves, candidate coverage and dated settlement."""
import itertools
import math

import numpy as np
from scipy.special import ndtr, ndtri

from ..dates import require


def near(a, b, label, atol=1e-6):
    require(np.isfinite(a).all() and np.allclose(a,b,rtol=0,atol=atol), label)


def coefficients(q, due, pooled, daily):
    """Rebuild every column of the two models via dense calendar indicators."""
    total = int(q.cents.sum())
    labels = tuple(itertools.product(sorted(set(q.group.tolist())), (3,6,12), (10,20,30)))
    h, weight = np.polynomial.hermite.hermgauss(5)
    weight /= np.sqrt(np.pi)
    curves = np.array([[165,190,215],[120,145,170],[205,170,125],[205,230,255]],float)
    prices = .8 * (np.array([.4,.2,.2,.2]) @ curves) + .2 * curves + 25
    caps = total*np.array([5*365,42,60,40])
    for m in (pooled,daily):
        require(m.labels == labels and np.array_equal(caps,m.caps), "Menu and caps")

    def renew(prob):
        return ndtr((ndtri(prob)[None,:]-math.sqrt(.32)*h[:,None])/math.sqrt(.84))

    rw = np.empty((4,5,3))
    size = len(labels)
    cap = np.zeros((4,size),np.int64)
    cost = np.zeros(size)
    mass = np.zeros((5,3,size))
    left = 0
    for t, term in enumerate((3,6,12)):
        amount = (.018,.030,.022)[t] * total/100
        dates = (1,12,24)[t]+np.arange((91,182,365)[t])
        length = q.days[:,t]
        live = (due[:,None] <= dates) & (dates < (due+length)[:,None])
        change = np.any(live[:,1:] != live[:,:-1], axis=0)
        edges = np.r_[0, np.flatnonzero(change)+1, len(dates)]
        right = left + 5*(len(edges)-1)
        rw[:,:,t] = prices[:,t,None] * amount * len(dates) * weight / 3650000
        dz = weight[:,None] * np.diff(edges)
        near(daily.W[:,left:right], prices[:,t,None]*amount*dz.ravel()/3650000, "Price")
        for j, (group, maturity, bp) in enumerate(labels):
            if maturity != term:
                near(daily.X[left:right, j], 0., "Cross-term exposure")
                continue
            pick = q.group == group
            cents = q.cents[pick]
            days = length[pick]
            cap[0,j] = int(cents @ days)*bp + 40*3650000*len(cents)
            cap[t+1,j] = 100*int(cents.sum())
            p0 = q.p0[pick]
            p1 = 1-(1-p0)*np.exp(-q.elasticity[pick]*bp*(1.12,1.,.82)[t])
            after = renew(p1)
            induced = after-renew(p0)
            inside = np.minimum(q.balance[pick],.21*cents)/100
            outside = cents/100 - inside
            retail = induced * outside
            flow = retail @ live[pick]
            total_days = retail @ days
            mass[:,t,j] = total_days/(len(dates)*amount)
            fees = 25*total_days + 60*(induced @ (inside*days)) + bp*(after @ (cents*days/100))
            cost[j] = weight @ fees / 3650000 + len(cents)*.4
            near(daily.X[left:right, j], flow[:,edges[:-1]].ravel()/amount, "Daily exposure", 1e-10)
        left = right
    require(left == len(daily.X), "Missing daily states")
    for m in (pooled,daily):
        require(np.array_equal(m.use,cap), "Incorrect resource matrix")
        near(m.price,cost,"Fixed price")
    near(pooled.W,rw.reshape(4,-1),"Pooled price")
    near(pooled.X,mass.reshape(15,-1),"Pooled exposure",1e-10)


def split_check(m, rows, expected, witness):
    """Independent Cartesian-product audit. No LP, branch search or inherited solver."""
    submitted = m.columns(rows)
    near(m.score(submitted),expected,"Submitted forecast")
    # Multipliers need not be those from an optimal relaxation.
    def vec(key, n, limit):
        x = np.asarray(witness[key],float)
        require(x.shape==(n,) and np.all((x>=0) & (x<=limit)), "Multiplier")
        return x

    mix = vec("mix",4,1)
    require(abs(1-mix.sum()) < 1e-10, "Mixture")
    value = m.W.T @ (mix/mix.sum())
    ratio = vec("fraction",len(value),1)
    resource = vec("charges",4,1e7)
    net = m.X.T @ (ratio * value) - m.use.T @ (resource/m.caps) - m.price
    net = np.append(net, 0.)
    # Each group contains its explicit empty option at index -1.
    menus = [[-1] for _ in range(12)]
    for j, (g, _, _) in enumerate(m.labels):
        menus[g].append(j)
    peaks = [net[js].max() for js in menus]
    upper = float(sum(peaks) + value @ (1-ratio) + resource.sum())
    room = upper - expected + 1e-5
    require(room >= 0, "Upper below incumbent")
    feasible = [[j for j in menu if peak-net[j] <= room] for menu,peak in zip(menus,peaks)]
    charges = np.vstack((m.use.T,np.zeros(4,np.int64)))

    def half(indices):
        options = [feasible[i] for i in indices]
        n = math.prod(map(len,options))
        require(0 < n <= 1_000_000, "Half-domain size")
        grid = np.empty((n,6),np.int16)
        k = np.arange(n)
        for i, choices in enumerate(options):
            k,r = np.divmod(k,len(choices))
            grid[:,i] = np.asarray(choices)[r]
        reduced = sum(peaks[i] for i in indices) - net[grid].sum(axis=1)
        ok = reduced <= room
        grid,reduced = grid[ok],reduced[ok]
        used = sum(charges[grid[:,i]] for i in range(6))
        ok = (used<=m.caps).all(axis=1)
        return grid[ok],reduced[ok],used[ok]

    a,loss_a,use_a = half(range(0,12,2))
    b,loss_b,use_b = half(range(1,12,2))
    require(0<len(a)*len(b)<=60_000_000,"Unverified pair budget")
    count = 0
    found = False
    for k in range(0,len(a),max(1,100_000//len(b))):
        block = loss_a[k:k+max(1,100_000//len(b))]
        i,j = np.where(block[:,None]+loss_b <= room)
        i = i+k
        ok = (use_a[i]+use_b[j] <= m.caps).all(axis=1)
        ids = np.hstack((a[i[ok]],b[j[ok]]))
        count += len(ids)
        for start in range(0,len(ids),256):
            ix = ids[start:start+256]
            activity = np.zeros((len(ix),len(m.price)+1))
            activity[np.arange(len(ix))[:,None], ix] = 1
            x = activity[:,:-1].T
            y = m.W @ np.minimum(1.,m.X @ x)
            gain = np.min(y,axis=0) - m.price @ x
            require(np.all(gain <= expected+1e-5), "Better feasible menu")
            found |= bool(np.any(np.abs(gain-expected) <= 1e-5))
    require(found, "Incumbent not found in audit")
    return count,upper

