"""Revalue all lottery cells, compare to the ledger and aggregate by market."""
import csv
import math
import numpy as np

from . import CASES, DEV, LEVELS, STATES, NAMES, NOTICE, require
from .book import FIXED, counts
from .frontier import terms

FIELDS = "q p score opened loss fee ceiling gap".split()
PROB = ("q","p","opened","loss")


def evaluate(rules, cash, p, signal):
    result = np.zeros(4)
    for rule in rules:
        factor, fee = terms(rule.j+rule.m)
        k, j = counts(rule.m,p), counts(rule.j,signal)
        pay = factor*cash[rule.action]-fee
        def expect(a):
            return j @ (a @ k)
        result += rule.weight*np.array([expect(pay),expect(rule.action>0),expect(pay<0),fee])
    return result


def ledger(seed, markets, policies, sheets):
    for scene, market, net in zip(STATES,markets,sheets,strict=True):
        for key in CASES:
            q = .25 if key in ("variable","false_positive") else float(key)
            signal = .5+.5*q if key=="false_positive" else q
            cash = q*net if key=="variable" else q*net-(1-q)*FIXED
            peak = cash.max()
            for name in NAMES:
                r = evaluate(policies[name],cash,market.p,signal)
                require(r[0] <= peak+1e-7,"oracle")
                yield (seed,scene,key,name), dict(zip(FIELDS,(q,market.p,*r,peak,peak-r[0])))


def audit_csv(stream, values):
    reader = csv.DictReader(stream)
    require(reader.fieldnames == ["seed","scene","case","method",*FIELDS,"notice"], "CSV schema")
    seen,errors = set(),dict.fromkeys(FIELDS,0.)
    for row in reader:
        key = (int(row["seed"]),row["scene"],row["case"],row["method"])
        require(key in values and key not in seen and row["notice"]==NOTICE and None not in row,
                f"unexpected key {key}")
        seen.add(key)
        for k in FIELDS:
            a = float(row[k])
            require(math.isfinite(a) and (k=="score" or a>=0) and (k not in PROB or a<=1),
                    f"domain {key} {k}")
            err = abs(a-values[key][k])
            require(err <= (1e-10 if k in PROB else 1e-6),f"score {key} {k}")
            errors[k] = max(errors[k],float(err))
    require(seen==values.keys(),"missing row")
    return errors


def paired(v):
    avg,sd = v.mean(),v.std(ddof=1)
    half = 2.200985160082949*sd/math.sqrt(len(DEV))
    return dict(mean=float(avg),sd=float(sd),median=float(np.median(v)),low=float(avg-half),
                high=float(avg+half),worst=float(v.min()),worst_seed=DEV[int(v.argmin())],
                wins=int(sum(v>1e-8)),ties=int(sum(abs(v)<=1e-8)),losses=int(sum(v< -1e-8)))


def summary(values, protocol):
    data = np.array([[[[[values[i,s,c,k][f] for f in FIELDS[2:]]
                         for k in NAMES] for c in CASES] for s in STATES] for i in DEV])
    avg = data.mean(axis=(0,1))
    cases = {c:{k:dict(zip(FIELDS[2:],map(float,avg[j,h]))) for h,k in enumerate(NAMES)}
             for j,c in enumerate(CASES)}
    gap = data[:,:,:len(LEVELS),:,-1].mean(axis=1)
    worst = gap.max(axis=1)
    require(np.max(abs(worst[:,:9]-gap[:,[0,-1],:9].max(axis=1))) < 1e-7, "endpoints")
    risk = dict(zip(NAMES,worst.T))
    def diff(a,b):
        return paired(risk[a]-risk[b])
    def scores(c,k):
        return data[:,:,CASES.index(c),NAMES.index(k),0].mean(axis=1)
    a,b = [scores(c,"option").mean() for c in ("0.5","1.0")]
    return dict(notice=NOTICE,protocol=protocol,unit="nghìn đồng / 1.000 hồ sơ / 12 tháng",
                cases=cases,grid_risk_by_seed={k:x.tolist() for k,x in risk.items()},
                primary=diff("option","robust"),mid=diff("mid","robust"),pure=diff("pure","robust"),
                probe=diff("blind120","probe"),price=paired(scores("1.0","robust")-scores("1.0","option")),
                option_break_even=float(.5-.5*a/(b-a)))


def compare(expected, actual, path="", tol=1e-6):
    """Exact schema and discrete fields, explicit absolute tolerance for real fields."""
    if isinstance(expected,dict):
        require(type(actual) is dict and actual.keys()==expected.keys(),f"schema {path}")
        return max((compare(v,actual[k],path+"/"+k,
                            1e-10 if k in (*PROB,"option_break_even") else tol)
                    for k,v in expected.items()),default=0.)
    if isinstance(expected,list):
        require(type(actual) is list and len(actual)==len(expected),f"size {path}")
        return max((compare(a,b,path+f"/{j}",tol)
                    for j,(a,b) in enumerate(zip(expected,actual))),default=0.)
    if type(expected) is float:
        require(type(actual) in (float,int) and abs(actual-expected)<=tol,f"value {path}")
        if path.rsplit("/",1)[-1] in (*PROB,"option_break_even"):
            require(0<=actual<=1,f"domain {path}")
        if path.rsplit("/",1)[-1] in ("fee","ceiling","gap"):
            require(actual>=0,f"negative {path}")
        return abs(actual-expected)
    require(type(expected) is type(actual) and expected==actual,f"field {path}")
    return 0.
