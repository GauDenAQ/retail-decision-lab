"""Independent monthly check of the balanced adversary, including LP dual bounds."""
from hashlib import sha256
import json
import numpy as np
from quality.menu.oracle import Book, CASES as STATES, GRID as PRODUCTS, make_future
from src.retail_lab.world import make_world
from . import NOTICE, TEST, SCENES, METHODS
from .audit import require, near, law, expand, read, HERE


def lock():
    return {file:sha256((HERE/file).read_bytes().replace(b'\r\n',b'\n')).hexdigest()
            for file in ('EXTENSION.md','adversary.py','witness.py','sources.json','decisions.json')}


def vector(proof,n,dim):
    require(set(proof)=={'whole','fractional','dual','penalty'} and
            len(proof['dual'])==dim, "Bad witness")
    y = np.zeros(n)
    for i,v in [(i,1.) for i in proof['whole']]+[tuple(pair) for pair in proof['fractional']]:
        require(type(i) is int and 0<=i<n and y[i]==0 and type(v) is float and 0<v<=1,
                "Invalid or repeated fraction")
        y[i]=v
    require(all(type(x) is float and np.isfinite(x) for x in proof['dual']+[proof['penalty']]),
            "Bad multiplier")
    return y


def dual(proof,A,v,C,boundary):
    n = len(v)
    y = vector(proof,n,len(A)+int(not boundary))
    require(np.max(abs(A@y))<1e-6,'Unbalanced selection')
    eta = proof['penalty']
    if boundary:
        require(eta<=0 and v@(1-y)-C<=1e-5 and y.mean()<1, 'Missing break-even')
        # Minimize mean exclusion with -v.y <= C - sum(v).
        reduced = 1/n+eta*v-np.array(proof['dual'])@A
        intercept = eta*(C-v.sum())
        objective = y.mean()
    else:
        require(eta==0 and abs(y.sum()-n/4)<1e-6, 'Not 25 percent')
        reduced = -v-np.array(proof['dual'][:-1])@A-proof['dual'][-1]
        intercept = n/4*proof['dual'][-1]
        objective = -v@y
    # The minimum of a linear form on a unit box is the sum of negative coefficients.
    lower = intercept+np.minimum(0.,reduced).sum()
    error = abs(float(objective-lower))
    require(error<(1e-8 if boundary else 1e-5),'Duality gap')
    return y,error


def verify_record(record,proof):
    i = record['seed']
    require(set(proof)=={'seed','limit','stress','scores','uniform_limit','selective_limit'}
            and i in TEST and proof['seed']==i and set(proof['scores'])==set(METHODS), 'Wrong record')
    x,_ = make_world(1000,i)
    seg = x['segment']
    constraints = [np.where(seg==g,1.,0.)-np.count_nonzero(seg==g)/1000 for g in range(2)]
    gains = {k:np.zeros(1000) for k in METHODS}
    costs = dict.fromkeys(METHODS,0.)
    saved = [vector(proof[name],1000,dim) for name,dim in [('limit',5),('stress',6)]]
    for y in saved:
        for g in range(3):
            require(abs((y-y.mean())[seg==g].sum())<1e-6,'Segment mix')
    for scene in SCENES:
        book = Book(x,STATES[scene],make_future(i,1000))
        take = np.array(PRODUCTS[676])
        odds = book.odds[take]
        paid = (odds*(book.payment[take]>0)).sum(axis=0)/(1+odds.sum(axis=0))
        p = np.average(paid,weights=book.mass)
        constraints.append((paid-p)*book.mass)
        for y in saved:
            active = book.mass*(1-y)
            require(abs(active.sum()-1000*(1-y.mean()))<1e-6
                    and abs(np.average(paid,weights=active)-p)<1e-9,'Changed signal')
        for label,plan in record['plans'].items():
            for frac,actions in expand(plan,label):
                j,m = actions.shape[0]-1,actions.shape[1]-1
                joint = frac/3*law(m,p)[None,:]*law(j,.75)[:,None]
                costs[label] += frac/3*(400+5*(m+j)) if m else 0
                for a in np.unique(actions):
                    if a==0:
                        continue
                    prob = joint[actions==a].sum()*(11/12 if m else 1)
                    selected = list(PRODUCTS[a-1])
                    w = book.odds[selected]
                    unit = (w*book.margin[selected]).sum(axis=0)/(1+w.sum(axis=0))
                    gains[label] += book.mass*unit*prob
                    costs[label] += 10200*sum(code!=0 for code in selected)*prob
    V,C = gains['option'],costs['option']
    y,e = dual(proof['limit'],np.array(constraints),V,C,True)
    z,gap = dual(proof['stress'],np.array(constraints),V,C,False)
    near(proof['uniform_limit'],(V.sum()-C)/V.sum(),1e-9)
    near(proof['selective_limit'],y.mean(),1e-9)
    for label in METHODS:
        near(proof['scores'][label],(gains[label]*(1-z)).sum()-costs[label],1e-5)
    return e,gap


def check():
    doc = read(HERE/'witnesses.json')
    decisions = read(HERE/'decisions.json')['records']
    require(set(doc)=={'notice','lock','records'} and doc['notice']==NOTICE and doc['lock']==lock(),
            'Extension source mismatch')
    require([r['seed'] for r in doc['records']]==[r['seed'] for r in decisions]==list(TEST),'Split')
    gaps = [verify_record(d,r) for d,r in zip(decisions,doc['records'])]
    return dict(notice=NOTICE, verified=True, programs=2*len(TEST),
                max_fraction_gap=max(a for a,b in gaps),max_money_gap=max(b for a,b in gaps))


if __name__=='__main__':
    print(json.dumps(check(),ensure_ascii=False))
