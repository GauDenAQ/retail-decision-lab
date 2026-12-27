"""Independent integer cash flows grouped by original renewal date."""
import numpy as np
from scipy.sparse import csr_matrix
from scipy.special import ndtri
from .inputs import D, FIT, L, LABELS, MONTHS, Q, SCENES, Z, check


def stock(mass, days, delay, term):
    # Cumulative principal by original due date. A cohort is live iff t-D < d <= t-delay.
    prefix = np.pad(mass.cumsum(axis=1),((0,0),(1,0)))
    return prefix[:,(days-delay).clip(0,30)]-prefix[:,(days-term).clip(0,30)]


def liquidity(need, funds, widths, reserve):
    check(np.isfinite(reserve) and reserve>=0 and np.isfinite(funds).all()
          and np.isfinite(need).all() and (need>=0).all() and (widths>0).all()
          and funds.ndim==2 and funds.shape[1:]==need.shape==widths.shape
          and np.all(funds[:,-1]==0) and need[-1]==0,"invalid principal ledger")
    raw = np.maximum(need-funds,0)
    missing = np.maximum(raw-reserve,0)
    peak = missing.max(axis=1)
    area = missing @ widths
    duration = (missing>1e-6) @ widths
    check(np.all(area>=peak-1e-6) and np.all(area<=duration*peak+.001),"principal-days")
    # Quantile integral via the excess over the 90th percentile.
    q = np.partition(peak,len(peak)*9//10)[len(peak)*9//10]
    tail = q + 10*np.maximum(peak-q,0).mean()
    return dict(bridge_k=raw.max(axis=1).mean(),gap_k=peak.mean(),days_short=duration.mean(),
                breach_rate=(peak>1e-6).mean(),tail90_k=tail), area.mean()


def observations(p,truth):
    i = p.ids
    base = np.where(p.p==1,1,np.minimum(1.,p.p*truth["demand"][i]))
    slope = p.e*truth["sensitivity"][i]
    v = truth["rng"].standard_normal((128,len(i)+1))
    for rho in (.08,.36):
        u = np.sqrt(rho)*v[:,0:1] + np.sqrt(1-rho)*v[:,1:]
        u = np.concatenate((u,-u))
        yield rho, (base,slope,u,u<ndtri(base))


def settle(p,ids,state,scene):
    curve,_,starts,lag = SCENES[scene]
    base,slope,u,old = state
    # One interval for each constant level of supply and demand. Include closing day.
    edges = np.unique(np.r_[0,p.d+lag,(p.d[:,None]+D).ravel(),
                            starts,np.add(starts,L),397,398])
    days,width = edges[:-1],np.diff(edges)
    n = len(u)
    gross,idle,locked,bonus,organic,internal_fee,product,internal,pooled = np.zeros((9,n))
    total = np.zeros((n,len(days)),np.int64)
    reset = np.zeros_like(total)
    demand = np.zeros(len(days))
    contacts = 0
    rate = np.zeros((3,12),np.int64)
    for j in ids:
        g,m,b = LABELS[j]
        rate[MONTHS.index(m),g] = b
    for t,term in enumerate(D):
        amount = p.P*Q[t]
        at = starts[t]
        need = amount*((days>=at)&(days<at+L[t]))
        demand += need
        i = np.flatnonzero(rate[t,p.g])
        if not len(i):
            continue
        contacts += len(i)
        bp = rate[t,p.g[i]]
        prob = 1-(1-base[i])*np.exp(-bp*FIT[t]*slope[i])
        was = old[:,i]
        now = u[:,i] < ndtri(prob)
        check(np.all(~was|now),"monotone response")
        induced = now ^ was
        by_day = csr_matrix((np.ones(len(i),np.int64),(p.d[i]-1,np.arange(len(i)))),(30,len(i)))
        mass = (by_day @ (induced*p.E4[i]).T).T
        active = stock(mass,days,lag,term)
        principal = mass.sum(axis=1)
        check(np.array_equal(active @ width,principal*(term-lag)), "daily conservation")
        total += active
        if scene=="base" and t!=1:
            background = (by_day @ (was*p.A[i]*100).T).T
            reset += stock(background,days,0,term)-stock(background,days,0,D[1])
        full = principal*term/10000
        covered = np.minimum(active/10000,need) @ width
        cap = np.minimum(full,amount*L[t])
        check(np.all(covered<=cap+1e-4),"calendar vs pool")
        gross += covered*curve[t]/Z
        idle += (full-covered)*25/Z
        locked += principal*lag*25/(10000*Z)
        pooled += (cap*(curve[t]+25)-25*full)/Z
        bonus += (now @ (p.A[i]*bp))*term/(100*Z)
        organic += (was @ (p.A[i]*bp))*term/(100*Z)
        product += (induced @ p.A[i])/100
        inside = (induced @ p.I4[i])/10000
        internal += inside
        internal_fee += inside*(60*term)/Z
    contact = contacts*40/100
    reserve = int(p.use[ids,0].sum())/(100*Z)
    costs = contact+bonus+internal_fee
    score = gross-idle-costs
    legacy = pooled-costs
    check(np.all(bonus+contact<=reserve+1e-7) and np.all(organic<=bonus+1e-7)
          and np.all(idle>=locked-1e-7) and np.all(legacy>=score-1e-7),
          "cash restrictions")
    check(np.allclose((product-internal)*lag*25/Z,locked,atol=1e-7,rtol=0),"net basis")
    risk,area = liquidity(demand,total/10000,width,.02*p.P)
    alt = liquidity(demand,(total+reset)/10000,width,.02*p.P)[0] if scene=="base" else None
    result = dict(gross_k=gross.mean(), idle_k=idle.mean(), locked_within_idle_k=locked.mean(),
                  bonus_k=bonus.mean(),organic_in_bonus_k=organic.mean(),contact_k=contact,
                  internal_cost_k=internal_fee.mean(),product_k=product.mean(),
                  internal_k=internal.mean(),net_bank_k=(product-internal).mean(),
                  contacts=contacts,reserved_k=reserve,score_k=score.mean(),
                  p10_k=np.quantile(score,.1),loss_rate=(score< -1e-6).mean(),
                  bucket_score_k=legacy.mean(),timing_k=(legacy-score).mean(),**risk)
    return result,alt,area,score
