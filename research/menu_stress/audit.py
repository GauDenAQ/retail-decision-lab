"""Check sealed decisions against monthly books. No optimization routine is called."""
from pathlib import Path
import csv
import json
import math

import numpy as np

from quality.menu.oracle import Book, BASE, CASES as STATES, GRID as CATALOG, make_future
from src.retail_lab.world import make_world
from . import NOTICE, PROTOCOL_LF, TRAIN, TEST, CASES, SCENES, METHODS, GRID

HERE = Path(__file__).resolve().parent
LEGACY = HERE.parent/'menu_option'
FEE = np.array([0]+[sum(p != 0 for p in offers)*1000*12*.85 for offers in CATALOG])
SIZES = (0, 16, 48, 144)
PROBES = ('probe','blind120','plugin')
BASELINES = ('none','nominal','immediate','option')


def require(test, label):
    if not test:
        raise ValueError(label)


def near(a,b,tol=1e-6):
    require(type(a) in (float,int) and abs(a-b) <= tol, f"Mismatch {a} vs {b}")


def unique(pairs):
    result = dict(pairs)
    require(len(result)==len(pairs), "Duplicate field")
    return result


def read(path):
    return json.loads(path.read_bytes(), object_pairs_hook=unique)


def law(m,p):
    q = np.asarray(p)
    result = np.array([float(math.comb(m,k))*(1.-q)**(m-k)*q**k for k in range(m+1)])
    require(np.max(abs(result.sum(axis=0)-1)) < 1e-11, "Count mass")
    return result


def books(i):
    require(type(i) is int and i in TRAIN+TEST,'Development only')
    x, _ = make_world(1000,i)
    hidden = make_future(i,1000)
    def sheet(b):
        entry = b.detail(676)
        p = (entry['tier1']+entry['tier2']-entry['waived'])/1000
        return np.r_[0., b.surface()], float(p)
    return sheet(Book(x,BASE)), [sheet(Book(x,STATES[s],hidden)) for s in SCENES]


def historical():
    effects, odds = [], []
    for i in TRAIN:
        (v0,p0),actual = books(i)
        for v,p in actual:
            effects.append(v-v0)
            odds.append(p*(1-p0)/(p0*(1-p)))
    return np.array(effects), np.array(odds)


def expand(record, method):
    require(type(record) is list and len(record)==1+(method=='robust'),"Wrong plan count")
    parts = []
    for rule in record:
        require(set(rule)=={'m','probes','share','rows'},'Bad plan keys')
        n,j,w = (rule[k] for k in ('m','probes','share'))
        require(type(n) is type(j) is int and ((n,j)==(120,24) if method in PROBES
                else (n in SIZES and j==0)), 'Invalid trial design')
        require(type(w) is float and 0 <= w <= 1,'Bad lottery')
        require(type(rule['rows']) is list and len(rule['rows'])==j+1,'Missing probe row')
        output = []
        for line in rule['rows']:
            expanded = []
            for first,last,action in line:
                require(all(type(x) is int for x in (first,last,action))
                        and len(expanded)==first<=last<=n and 0<=action<=1872
                        and (not expanded or expanded[-1]!=action),'Invalid count range')
                expanded.extend([action]*(last-first+1))
            require(len(expanded)==n+1,'Missing K')
            output.append(expanded)
        parts.append((w,np.array(output)))
    near(sum(w for w,_ in parts),1.,1e-12)
    return parts


def condition(pre,p):
    out = {}
    for size in (*SIZES,120):
        joint = law(size,p)/len(p)
        pk = joint.sum(axis=1)
        require(min(pk)>0, 'Prior support')
        out[size] = pk,(joint/pk[:,None]) @ pre
    return out


def counted(n, probs, cond, q, acts=None):
    margin = cond-(1.-q)*(cond+FEE)
    best = margin.max(axis=1)
    if acts is not None:
        chosen = margin[np.arange(n+1),acts]
        require(np.max(best-chosen)<1e-6,'Suboptimal action even at a rare count')
        first = np.argmax(margin>=best[:,None]-1e-9,axis=1)
        if not np.array_equal(first,acts):
            # Allow only an earlier/later cut at the numerical tie boundary.
            different = first!=acts
            gap = best-margin[np.arange(n+1),np.minimum(acts,first)]
            require(np.all(abs(gap[different]-1e-9)<4e-10),'Broken tie order')
        best = chosen
    value = float(probs @ best)
    return value if n==0 else (value*11/12-400-5*n)


def check_table(part,posts,q):
    _,rows = part
    n = rows.shape[1]-1
    prices = [counted(m,*posts[m],q) for m in SIZES]
    attained = counted(n,*posts[n],q,rows[0])
    require(max(prices)-attained<1e-6,'Dominated size')
    require(all(prices[j]<max(prices)-5e-10 for j,m in enumerate(SIZES) if m<n),
            'Dominated sample tie')
    return max(prices)


def certify(record,history,known,legacy):
    require(set(record)=={'plans','seed','proof'} and set(record['plans'])==set(METHODS),
            "Wrong policy set")
    require(type(record['seed']) is int and record['seed'] in TEST,'Unexpected target')
    policies = {k:expand(v,k) for k,v in record['plans'].items()}
    (v,p) = known
    pre = history[0]+v
    odds = history[1]*p/(1-p)
    post = condition(pre,odds/(1+odds))
    for label in BASELINES:
        ref = legacy['menu_by_k'][label]
        require(record['plans'][label][0]['rows']==[[[a,b,c+1] for a,b,c in ref]],'Legacy mismatch')
    require(policies['fixed'][0][1].tolist()==[[677]],'Fixed')
    require(policies['none'][0][1].tolist()==[[0]],'None')
    require(policies['nominal'][0][1].tolist()==[[1+int(np.round(v[1:],6).argmax())]],'Nominal')
    now = policies['immediate'][0][1]
    require(now.shape==(1,1),'Immediate')
    counted(0,*post[0],1.,now[0])
    for label,level in [('option',1.),('mid',.625),('floor',.25)]:
        check_table(policies[label][0],post,level)
    for label in PROBES:
        for j,row in enumerate(policies[label][0][1]):
            coverage = {'blind120':.625,'probe':(j+1)/26,'plugin':j/24}[label]
            counted(120,*post[120],coverage,row)

    # Independently bound every possible mixture by the weighted best pure response.
    proof = record['proof']
    require(set(proof)=={'ceilings','weights','risks','lower','upper','pure'},'Bad certificate')
    for k in ('ceilings','weights','risks'):
        require(type(proof[k]) is list and len(proof[k])==2, 'Certificate shape')
    top = [np.mean(np.max(pre-(pre+FEE)*(1-q),axis=1)) for q in (.25,1.)]
    for a,b in zip(proof['ceilings'],top):
        near(a,b)
    l,r = proof['weights']
    require(type(l) is type(r) is float and 0<=l<=r<=1 and r-l<=1e-12,'Not a bracket')
    bounds,risks = [],[]
    for i,(part,w) in enumerate(zip(policies['robust'],(l,r))):
        value = check_table(part,post,.25+.75*w)
        bounds.append((1-w)*top[0]+w*top[1]-value)
        acts = part[1][0]
        n = len(acts)-1
        risks.append([z-counted_value(post[n],q,acts) for z,q in zip(top,(.25,1.))])
        require(len(proof['risks'][i])==2,'Endpoint count')
        for x,y in zip(proof['risks'][i],risks[-1]):
            near(x,y)
    mix = policies['robust'][0][0]
    upper = float(max(mix*np.array(risks[0])+(1-mix)*np.array(risks[1])))
    near(proof['lower'],max(bounds))
    near(proof['upper'],upper)
    near(upper,max(bounds))
    pick = proof['pure']
    require(type(pick) is int and pick in (0,1) and
            max(risks[pick]) <= max(risks[1-pick])+1e-7,'Pure plan')
    expected = dict(record['plans']['robust'][pick],share=1.)
    require(record['plans']['pure']==[expected], 'Pure plan mismatch')
    return policies, abs(upper-max(bounds))


def counted_value(posterior,q,acts):
    pk,values = posterior
    selected = values[np.arange(len(acts)),acts]
    total = np.sum(pk*(q*selected-(1.-q)*FEE[acts]))
    return total if len(acts)==1 else total*11/12-400-5*(len(acts)-1)


def replay(parts,truth,case):
    """Integrate each saved cell, without aggregating by menu."""
    v,p = truth
    q = CASES[case]
    signal = q + (1-q)*.5 if case=='false_positive' else q
    cash = (v+FEE)*q - (FEE*q if case=='variable' else FEE)
    score = opened = loss = fee = 0.
    for lottery,actions in parts:
        b,n = np.array(actions.shape)-1
        weights = lottery*law(int(n),p)[None,:]*law(int(b),signal)[:,None]
        cost = 400+5*(n+b) if n+b else 0
        pay = cash[actions]*(11 if n+b else 12)/12-cost
        score += float((pay*weights).sum())
        loss += float(weights[pay<0].sum())
        opened += float(weights[actions>0].sum())
        fee += lottery*cost
    require(score<=cash.max()+1e-7,'Exceeds oracle')
    return dict(q=q,p=p,score=score,opened=opened,loss=loss,fee=fee,
                ceiling=cash.max(),gap=cash.max()-score)

def inspect_summary(summary,results):
    require(set(summary)=={'notice','unit','protocol','cases','grid_risk_by_seed','primary',
                           'mid','pure','probe','price','option_break_even'},'Summary fields')
    require(summary['notice']==NOTICE and summary['protocol']==PROTOCOL_LF
            and summary['unit']=='nghìn đồng / 1.000 hồ sơ / 12 tháng','Summary header')
    require(set(summary['cases'])==set(CASES) and set(summary['grid_risk_by_seed'])==set(METHODS),
            'Summary missing case')
    def values(c,d,key):
        return np.array([[results[i,s,c,d][key] for s in SCENES] for i in TEST]).mean(axis=1)
    for c,group in summary['cases'].items():
        require(set(group)==set(METHODS),'Missing method')
        for d,metrics in group.items():
            require(set(metrics)=={'score','opened','loss','fee','gap','ceiling'},'Metrics')
            for key,reported in metrics.items():
                near(reported,values(c,d,key).mean(),1e-9 if key in ('opened','loss') else 1e-6)
    risk = {}
    for d,row in summary['grid_risk_by_seed'].items():
        risk[d] = np.max([values(str(c),d,'gap') for c in GRID],axis=0)
        require(len(row)==12,'Missing risk value')
        for a,b in zip(row,risk[d]):
            near(a,b)
    comparisons = dict(primary=risk['option']-risk['robust'], mid=risk['mid']-risk['robust'],
                       pure=risk['pure']-risk['robust'],probe=risk['blind120']-risk['probe'],
                       price=values('1.0','robust','score')-values('1.0','option','score'))
    for key,arr in comparisons.items():
        row = summary[key]
        require(set(row)=={'mean','sd','low','high','median','worst','worst_seed',
                           'wins','ties','losses'},'Bad paired comparison')
        mu,sd = arr.mean(),arr.std(ddof=1)
        width = sd*2.200985160082949/math.sqrt(12)
        for field,expected in [('mean',mu),('sd',sd),('median',np.median(arr)),
                               ('low',mu-width),('high',mu+width),('worst',min(arr))]:
            near(row[field],expected)
        require(row['worst_seed'] in TEST and abs(arr[TEST.index(row['worst_seed'])]-min(arr))<1e-7,
                'Worst id')
        for k,v in [('wins',arr>1e-8),('ties',abs(arr)<=1e-8),('losses',arr< -1e-8)]:
            require(type(row[k]) is int and row[k]==v.sum(),'Paired sign count')
    at25 = values('0.25','option','score').mean()
    at75 = values('0.75','option','score').mean()
    near(summary['option_break_even'],.25-.5*at25/(at75-at25),1e-9)


def verify():
    # Read the manifest only for dependency names and checksums. Never invoke policy or score.
    from .sources import hashes, SOURCES
    require(read(HERE/'sources.json')==dict(notice=NOTICE,sha256_lf=hashes())
            and hashes()[SOURCES[0]]==PROTOCOL_LF,'Source mismatch')
    doc = read(HERE/'decisions.json')
    require(set(doc)=={'notice','train','protocol','records'} and doc['notice']==NOTICE
            and doc['protocol']==PROTOCOL_LF and doc['train']==list(TRAIN)
            and [z['seed'] for z in doc['records']]==list(TEST),'Records or split')
    old = {r['seed']:r for r in read(LEGACY/'tables.json')['records'] if r['fold']=='split'}
    with (LEGACY/'scores.csv').open(encoding='utf8',newline='') as f:
        baseline = {(int(r['seed']),r['scene'],r['method']):float(r['score'])
                    for r in csv.DictReader(f) if r['fold']=='split'}
    history = historical()
    residuals,results = [],{}
    for record in doc['records']:
        i = record['seed']
        known,scenes = books(i)
        plans,gap = certify(record,history,known,old[i])
        residuals.append(gap)
        for s,truth in zip(SCENES,scenes):
            for c in CASES:
                for d in METHODS:
                    result = replay(plans[d],truth,c)
                    if c=='1.0' and d in BASELINES:
                        near(baseline[i,s,d],result['score'])
                    results[i,s,c,d] = result
    seen = set()
    with (HERE/'scores.csv').open(encoding='utf8',newline='') as f:
        table = csv.DictReader(f)
        require(table.fieldnames=='seed scene case method q p score opened loss fee ceiling gap notice'.split(),
                'Columns')
        for row in table:
            k = int(row['seed']),row['scene'],row['case'],row['method']
            require(k in results and k not in seen and row['notice']==NOTICE and None not in row,'Bad row')
            seen.add(k)
            for field,value in results[k].items():
                near(float(row[field]), value, 1e-9 if field in ('q','p','loss','opened') else 1e-6)
    require(seen==set(results),'Missing scores')
    inspect_summary(read(HERE/'summary.json'),results)
    return dict(notice=NOTICE,verified=True,rows=len(seen),markets=len(TEST),
                legacy_scores=4*3*len(TEST),max_gap=float(max(residuals)))
