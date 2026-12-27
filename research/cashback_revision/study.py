"""Paired development diagnostics and an exhaustive fixed-profile stress test."""

from functools import lru_cache
from math import sqrt
from statistics import mean, median, stdev

import lab
import numpy as np

from quality.cashback_review.belief import (DEN, LEAVES, STATES, conditional, follow,
                                            mass, schedule)
from quality.cashback_review.cash import tickets
from quality.cashback_review.review import equal
from research.cashback_cycles.ledger import prepare, transact
from research.cashback_cycles.spec import CASES, DISCLAIMER, Noise, Rule, UNIT
from .audit import BOUNDS, METHODS

SEEDS = range(5101,5131)
CASES_EXTRA = (*CASES,"uninformative","accurate","reversal_exact")


def original_match(r, old):
    for field in ("seed","scenario","input_hash","menu","budget_vnd","signals"):
        equal(r[field],old[field],"source."+field)
    for k in ("none","baseline","reference","simple","legacy"):
        for field in ("methods","policies","decisions","statements","recoveries"):
            equal(r[field][k],old[field]["candidate" if k=="legacy" else k],"source."+field+"."+k)


def stress(records, params):
    fingerprint, rules, _, _, u, cards, noise = params
    trees = records["base"]["policies"]
    for case in CASES:
        equal(records[case]["policies"], trees, case+".lookahead")
        equal(records[case]["input_hash"],fingerprint,"source input")
    # Independent matrix ledger on the full conditional distribution.
    packed = [[tickets(cards,q,z) for z in range(3)] for q in noise]
    integrated = conditional(packed,rules,trees)
    # RDL-56 settlement using the same shocks, separately reconstruct all schedules.
    data = dict(zip(("base","wallet","interest"),cards))
    tapes = [[prepare(data,z,Noise(*q)) for z in range(3)] for q in noise]

    @lru_cache(None)
    def paired(t,z,y,a,b):
        left, advance = transact(tapes[t][z],Rule(*rules[a]),np.zeros(len(cards[0]),bool),True)
        right, _ = transact(tapes[t+1][y],Rule(*rules[b]),advance,False)
        return int(left.sum()+right.sum())

    @lru_cache(None)
    def column(a,b,c,d):
        return np.array([paired(0,z,y,a,b)+paired(2,x,w,c,d) for z,y,x,w in STATES],
                        dtype=np.int64)

    def all_scores(k):
        return np.column_stack([column(*schedule(trees[k],h)) for h in LEAVES])
    base = all_scores("reference")
    extremes = {}
    for k in METHODS:
        scores = all_scores(k)
        for case in CASES_EXTRA:
            weight = mass(case)
            # Use arbitrary precision before multiplying by cash amounts.
            weighted = int((scores.astype(object)*weight.astype(object)).sum())
            losses = int(weight[scores<0].sum())
            equal(integrated[case][k], dict(score_num=weighted,loss_num=losses), k+"."+case)
        for case in CASES:
            z,s = follow(u,case)
            col = LEAVES.index("".join(map(str,s[:3])))
            equal(int(scores[STATES.index(tuple(z)),col]),records[case]["methods"][k]["score"],
                  "realised score")
        gap = scores-base
        i,j = np.unravel_index(gap.argmin(),gap.shape)
        extremes[k] = dict(minimum_vnd=int(gap[i,j]),states=list(STATES[i]),signals=LEAVES[j],
                           worst_reversal_vnd=int(gap[mass("reversal")>0].min()))
    paired.cache_clear()
    column.cache_clear()
    return integrated, extremes


def entry(records, params):
    integrals, extremes = stress(records,params)
    r = records["base"]
    return dict(seed=r["seed"],input_hash=r["input_hash"],safeguards=r["safeguards"],
                cases={c:{k:record["methods"][k]["score"] for k in METHODS}
                       for c,record in records.items()},
                exposure={c:{k:record["methods"][k]["committed_vnd"] for k in METHODS}
                          for c,record in records.items()},
                conditional=integrals, extremes=extremes)


def distribution(v):
    low = sorted(v)
    mu, sd = mean(v), stdev(v)
    half = 2.045229642132703*sd/sqrt(len(v))
    return dict(mean=mu, sd=sd, median=median(v), p10=(low[2]+9*low[3])/10,
                ci95=[mu-half,mu+half] if sd else None, tail3=mean(low[:3]),
                minimum=low[0], maximum=low[-1], worst_seed=5101+v.index(low[0]),
                best_seed=5101+v.index(low[-1]), wins=sum(x>0 for x in v),
                ties=v.count(0), losses=sum(x<0 for x in v))


def summary(rows):
    equal([r["seed"] for r in rows],list(SEEDS),"development seeds")
    result = dict(disclaimer=DISCLAIMER,unit=UNIT,seeds=len(SEEDS), n=1000,
                  records=120, ledgers=1080, denominator=DEN, scenarios={},integrated={},stress={})
    for case in CASES:
        columns = {k:[r["cases"][case][k] for r in rows] for k in METHODS}
        methods, comparisons = {}, {}
        for k,v in columns.items():
            diff = [x-y for x,y in zip(v,columns["reference"])]
            methods[k] = dict(absolute=distribution(v),versus_flat=distribution(diff),
                              worse_than_flat_by_over_5m=sum(x < -5000000 for x in diff),
                              mean_committed_vnd=mean(r["exposure"][case][k] for r in rows))
            if BOUNDS.get(k) is not None:
                methods[k]["outside_proxy_limit"] = sum(x < -2*BOUNDS[k] for x in diff)
            if k != "candidate":
                comparisons[k] = distribution([x-y for x,y in zip(columns["candidate"],v)])
        result["scenarios"][case] = dict(methods=methods, candidate_minus=comparisons)
    for case in CASES_EXTRA:
        totals = [r["conditional"][case] for r in rows]
        result["integrated"][case] = {
            k:dict(profit_vnd=sum(row[k]["score_num"] for row in totals)/(DEN*30),
                   loss_probability=sum(row[k]["loss_num"] for row in totals)/(DEN*30),
                   versus_flat=distribution([(row[k]["score_num"]-row["reference"]["score_num"])/DEN
                                             for row in totals])) for k in METHODS}
    for k in METHODS:
        values = [r["extremes"][k]["minimum_vnd"] for r in rows]
        result["stress"][k] = dict(worst_over_all_paths=min(values),
                                    seed=5101+values.index(min(values)),
                                    worst_over_reversal=min(r["extremes"][k]["worst_reversal_vnd"]
                                                            for r in rows))
        if BOUNDS.get(k) is not None:
            result["stress"][k]["profiles_outside_proxy_limit"] = sum(x < -2*BOUNDS[k] for x in values)
    methods = result["scenarios"]["reversal"]["methods"]
    result["tail3_improvement_vnd"] = (methods["candidate"]["versus_flat"]["tail3"]
                                       - methods["legacy"]["versus_flat"]["tail3"])
    return result
