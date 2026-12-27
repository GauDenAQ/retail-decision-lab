"""Post-hoc only. Find balanced missing mass AFTER the original choices were sealed."""
import json
from pathlib import Path
import warnings
import numpy as np
from scipy.optimize import OptimizeWarning, linprog

from pilots.pricing.design import population, reveal, SHOCKS
from pilots.pricing.policy import market, rows
from . import NOTICE, TEST, SCENES, METHODS
from .audit import expand, read
from .experiment import masses
from .policy import TERMS

HERE = Path(__file__).resolve().parent


def coefficients(record):
    seed = record['seed']
    if seed not in TEST:
        raise ValueError("Outside development split")
    x, state = population(seed)
    hidden = reveal(state)
    seg = x['segment']
    # Two equalities suffice for three segment means (the deviations sum to zero).
    A = [(seg==g)-(seg==g).mean() for g in (0,1)]
    V = dict.fromkeys(METHODS,0.)
    cost = dict.fromkeys(METHODS,0.)
    for name in SCENES:
        m, b = market(x,SHOCKS[name],hidden)
        offers = [m.offer(z) for z in rows(676)]
        individual = (sum(o.weight*(o.fee>0) for o in offers)
                      /(m.z0+sum(o.weight for o in offers)))
        p = b@individual/1000
        A.append(b*(individual-p))
        menu = {}
        for key,components in record['plans'].items():
            expand(components,key)
            # The fixed-coverage attack is the only one where J appears.
            for part in components:
                scale = part['share']/3
                n = part['m']+part['probes']
                cost[key] += scale*TERMS.fee(n)
                dist = masses(part, p, .75)
                for a in np.flatnonzero(dist[1:])+1:
                    if a not in menu:
                        options = [m.offer(z) for z in rows(int(a)-1)]
                        adj, _ = m.individual(options)
                        overhead = len(options)*m.rollout
                        menu[a] = b*(adj+overhead),1000*overhead
                    factor = scale*TERMS.factor(n)*dist[a]
                    payout, h = menu[a]
                    V[key] = V[key]+factor*payout
                    cost[key] += factor*h
    return np.array(A), {k:np.broadcast_to(v,(1000,)) for k,v in V.items()},cost


def attack(A,v,constant,boundary):
    n = len(v)
    scores = [None,None]
    if boundary:
        c = np.full(n,1/n)
        scores = [-v[None,:], [constant-v.sum()]]
        b = np.zeros(len(A))
    else:
        c = -v
        A = np.vstack((A,np.ones(n)))
        b = np.r_[np.zeros(len(A)-1),n*.25]
    with warnings.catch_warnings():
        # SciPy explicitly forwards this backend option to HiGHS.
        warnings.filterwarnings('ignore',message=r'Unrecognized options detected: .*threads.*',
                                category=OptimizeWarning)
        ans = linprog(c, *scores, A_eq=A, b_eq=b, bounds=(0,1), method="highs-ds",
                      options={'threads':1,'primal_feasibility_tolerance':1e-9,
                               'dual_feasibility_tolerance':1e-9})
    if not ans.success:
        raise ValueError(ans.message)
    y = np.clip(ans.x,0.,1.)
    cert = dict(whole=np.flatnonzero(y==1).tolist(),
                fractional=[[int(i),y[i]] for i in np.flatnonzero((y>0)&(y<1))],
                dual=ans.eqlin.marginals.tolist(), penalty=float(ans.ineqlin.marginals[0]) if boundary else 0.)
    return y,cert


def find(record):
    A,V,C = coefficients(record)
    v,c = V['option'],C['option']
    y,limit = attack(A,v,c,True)
    z,stress = attack(A,v,c,False)
    return dict(seed=record['seed'], limit=limit, stress=stress,
                uniform_limit=float(1-c/v.sum()), selective_limit=float(y.mean()),
                scores={k:float(V[k]@(1-z)-C[k]) for k in METHODS})


def main():
    from .witness import lock,check
    path = HERE/'witnesses.json'
    if path.exists():
        raise FileExistsError("Use python -m research.menu_stress.witness")
    decisions = read(HERE/'decisions.json')['records']
    if [r['seed'] for r in decisions] != list(TEST):
        raise ValueError("Missing decision")
    proof = dict(notice=NOTICE,lock=lock(),records=[find(d) for d in decisions])
    with path.open('x',encoding='utf8',newline='\n') as f:
        json.dump(proof,f,ensure_ascii=False,allow_nan=False,separators=(',',':'))
        f.write('\n')
    print(json.dumps(check(),ensure_ascii=False))


if __name__=='__main__':
    main()
