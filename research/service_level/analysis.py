"""Service gates, paired costs and descriptive policy frontiers, after replay only."""

from fractions import Fraction
from statistics import mean, stdev

import numpy as np
from scipy.stats import beta, binom, t

from . import ADAPTIVE, METHODS, NOTICE, OPTIONS, SCENES, TARGET

DELTA = .05/(len(METHODS)*len(SCENES))


def rate(item):
    """For compliance only: an empty period has no unmet request."""
    d = item["demand_bundles"]
    return Fraction(item["served_bundles"],d) if d else Fraction(1)


def tolerance_index(n):
    """Largest admissible number of periods falling strictly below a service threshold."""
    if type(n) is not int or n < 1:
        raise ValueError("Invalid number of trials")
    return int(np.count_nonzero(binom.cdf(np.arange(n),n,.10)<=DELTA))-1


def lower(passed,n):
    return float(beta.ppf(DELTA,passed,n-passed+1)) if passed else 0.


def select(samples):
    """Fixed before validation. Training is restricted to the registered development periods."""
    from .api import seeds
    rows = {m:samples["shift"][m] for m in OPTIONS}
    if any(tuple(row["seed"] for row in group)!=seeds("development") for group in rows.values()):
        raise ValueError("Only the development cohort can select a new policy")
    ranking = []
    for order,(method,series) in enumerate(rows.items()):
        fails = sum(not v["met"] for v in series)
        cost = mean(v["operating_k"] for v in series)
        margin = mean(v["miss_pp"] for v in series)
        if 20*fails<=len(series):
            index = (0,cost,order)
        else:
            index = (1,fails,margin,cost,order)
        ranking.append((index,method))
    return min(ranking)[1]


def metrics(group):
    n = len(group)
    k = tolerance_index(n)
    failures = [x for x in group if not x["met"]]
    values = [r["fill_rate"] for r in group if r["fill_rate"] is not None]
    stock = sum(v["demand_bundles"] for v in group)
    cutoff = sorted(map(rate,group))[k] if k>=0 else None
    passed = n-len(failures)
    fields = ("trips","empty_trips","served_bundles","operating_k","full_k","direct_k",
              "transport_k","holding_k","shortage_cost_k","terminal_cost_k","revision_k","score",
              "shortage_bundles","gap_bundles","terminal_shortfall_bundles","miss_pp",
              "machine_days_short","depleted_days","zero_supply_days","below90",
              "machines_with_demand","machines_short3","worst_decile","worst_machine",
              "demand_bundles","delivered_bundles","final_bundles","idle_bundle_days")
    report = {}
    for key in fields:
        observed = [g[key] for g in group if g[key] is not None]
        report[key] = mean(observed) if observed else None
    low = sum(g["low_and_met"] for g in group)
    return dict(n=n, means=report, failures=n-passed, pass_frequency=passed/n,
                failure_frequency=len(failures)/n, acceptance=(None if k<0 else n-passed<=k),
                confidence_lower=lower(passed,n), threshold=float(cutoff) if cutoff is not None else None,
                threshold_fraction=str(cutoff) if cutoff is not None else None,
                average_fill=mean(values) if values else None,
                pooled_fill=sum(g["served_bundles"] for g in group)/stock if stock else None,
                p10_fill=float(np.quantile(values,.1)) if values else None,
                minimum_fill=min(values) if values else None,
                conditional_miss_pp=mean(g["miss_pp"] for g in failures) if failures else None,
                hidden_local_count=low, hidden_local_frequency=low/n,
                hidden_local_conditional=low/passed if passed else None,
                worst_seed=min(group,key=rate)["seed"])


def paired(a,b,column):
    ids = [i["seed"] for i in a]
    if len(set(ids))!=len(ids) or ids != [i["seed"] for i in b] or len(a)<2:
        raise ValueError("Expected distinct, paired observations")
    diff = [x[column]-y[column] for x,y in zip(a,b)]
    n = len(diff)
    center,sd = mean(diff),stdev(diff)
    radius = float(t.ppf(.975,n-1)*sd/n**.5)
    return dict(mean=center, sd=sd, ci95=[center-radius,center+radius],
                median=float(np.median(diff)), p10=float(np.quantile(diff,.10)),
                wins=sum(v>0 for v in diff),losses=sum(v<0 for v in diff),ties=diff.count(0),
                minimum=min(diff),maximum=max(diff),worst_seed=ids[diff.index(min(diff))],
                best_seed=ids[diff.index(max(diff))])


def frontier(stats, cost="operating_k"):
    """All changes in the cheapest admissible policy as the service target rises."""
    remaining = {m:Fraction(v["threshold_fraction"]) for m,v in stats.items()}
    bands = []
    while remaining:
        best = min(remaining,key=lambda m:(stats[m]["means"][cost],METHODS.index(m)))
        end = remaining[best]
        bands.append(dict(method=best,through=float(end),exact=str(end),
                          cost_k=stats[best]["means"][cost]))
        remaining = {m:level for m,level in remaining.items() if level>end}
    return bands


def fee_sensitivity(stats, cost="operating_k"):
    """Within each fee class the cheapest schedule is independent of the fee."""
    possible = [m for m,v in stats.items() if v["acceptance"]]
    low = [m for m in possible if m not in ADAPTIVE]
    high = [m for m in possible if m in ADAPTIVE]
    cheapest = lambda keys: min(keys,key=lambda m:stats[m]["means"][cost]) if keys else None
    fixed, adaptive = cheapest(low),cheapest(high)
    fee = None
    if fixed and adaptive:
        fee = (stats[fixed]["means"][cost] - stats[adaptive]["means"][cost]+300.)/3
    return dict(fixed=fixed, adaptive=adaptive, tie_per_revision_k=fee,
                changes_in_0_to_2000=(fee is not None and 0<=fee<=2000))


def limits(rows):
    n = len(rows)
    out = {}
    for key in ("min_lost_free","min_lost_fixed4","locked4_lost"):
        rates = [1-r[key]/r["demand"] if r["demand"] else 1. for r in rows]
        count = sum(100*r[key]>(100-TARGET)*r["demand"] for r in rows)
        out[key] = dict(average_fill=mean(rates), mean_lost=mean(r[key] for r in rows),
                        impossible=count,probability=count/n)
    return out


def summarize(phase,records,upper,chosen):
    sample = len(records["shift"]["simple"])
    k = tolerance_index(sample)
    scenes = {}
    for scene in SCENES:
        items = records[scene]
        stats = {m:metrics(v) for m,v in items.items()}
        diff = {m:{key:paired(group,items[chosen],key) for key in ("operating_k","full_k","direct_k")}
                for m,group in items.items() if m!=chosen}
        detail = dict(methods=stats,paired_other_cost_minus_selected=diff,limits=limits(upper[scene]))
        if k>=0:
            detail["frontiers"] = {cost:frontier(stats,cost) for cost in ("operating_k","full_k","direct_k")}
            detail["fees"] = {cost:fee_sensitivity(stats,cost) for cost in ("operating_k","full_k")}
        scenes[scene] = detail
    outcome = "development_only"
    if phase=="evaluation":
        a = scenes["shift"]["methods"][chosen]["acceptance"]
        b = scenes["shift"]["methods"]["simple"]["acceptance"]
        lo,hi = scenes["shift"]["paired_other_cost_minus_selected"]["simple"]["operating_k"]["ci95"]
        if a and b:
            outcome = "selected_cheaper" if lo>0 else "simple_cheaper" if hi<0 else "cost_inconclusive"
        else:
            outcome = "only_selected_meets" if a else "only_simple_meets" if b else "neither_meets"
        if any((v["confidence_lower"]>=.90)!=v["acceptance"]
               for scene in scenes.values() for v in scene["methods"].values()):
            raise ArithmeticError("Tolerance rank and binomial lower limit disagree")
    return dict(notice=NOTICE,phase=phase,unit="nghìn đồng / 180 máy / 14 ngày",seeds=sample,
                selected=chosen,target_pct=TARGET,required_probability=.90,adjusted_tail=DELTA,
                maximum_misses=k if k>=0 else None,outcome=outcome,scenes=scenes)

