"""Exploratory comparisons conditional minus scalar. Never feed back into the gates."""
from collections import Counter
from math import fsum
from statistics import fmean, median

from . import N, TIE, require
from .inference import mean_se


def summarize(pairs, values):
    require(len(pairs) == len(values) == N, "diagnostic size")
    deltas = [{k: new[k]-old[k] for k in old} for _, old, new in pairs]
    events = Counter(f"{old['event']}{new['event']}" for _, old, new in pairs)
    joint = {k: events[k] for k in ("00", "01", "10", "11")}
    es = [r["aux_es95_k"] for r in deltas]
    cost = fmean(es)
    require(cost > 0, "different direction of tail contrast")
    ratio = fmean(values)/cost
    def profile(price):
        net = [d-price*e for d, e in zip(values, es, strict=True)]
        return dict(price=price, **mean_se(net), median=median(net),
                    wins=sum(v > TIE for v in net), losses=sum(v < -TIE for v in net),
                    ties=sum(abs(v) <= TIE for v in net))
    require(abs(profile(ratio)["mean"]) < 1e-8, "break-even price")
    counts = Counter()
    exceptions = []
    for i, (row, (seed, old, new), v) in enumerate(zip(deltas, pairs, values, strict=True), 1):
        require(old["fallback"] == 0, "unexpected scalar fallback in this panel")
        freq = row["aux_union"] > 0
        short = row["aux_shortfall_k"] > TIE
        tail = row["aux_es95_k"] > TIE
        counts["higher_es"] += tail
        counts["higher_frequency"] += freq
        if v > TIE:
            counts["wins"] += 1
            counts["wins_higher_frequency"] += freq
            counts["wins_higher_es"] += tail
            counts["wins_higher_shortfall"] += short
            counts["wins_higher_frequency_and_shortfall"] += freq and short
            counts["wins_higher_economic_shortfall"] += row["avg_shortfall_k"] > TIE
        if max(old["avg_shortfall_k"], new["avg_shortfall_k"]) > TIE:
            exceptions.append(dict(position=i, seed=seed, delta=v,
                                   shift_delta=row["shift"], shift_lack_delta=row["shift_shortfall_k"],
                                   avg_lack_delta=row["avg_shortfall_k"], net_delta=row["avg_net_k"],
                                   fee_delta=row["fee_k"], es_delta=row["aux_es95_k"]))
    groups = {}
    for label, flag in (("retained", 0), ("fallback", 1)):
        ids = [i for i, (_, _, new) in enumerate(pairs) if new["fallback"] == flag]
        require(ids, "missing subgroup")
        delta = [values[i] for i in ids]
        components = {k: fmean(deltas[i][k] for i in ids)
                      for k in ("avg_net_k", "fee_k", "avg_shortfall_k", "aux_union", "aux_es95_k")}
        require(abs(components["avg_net_k"] - components["fee_k"] -
                    components["avg_shortfall_k"] - fmean(delta)) < 1e-8, "subgroup accounting")
        groups[label] = dict(n=len(ids), wins=sum(x > TIE for x in delta),
                             mean=fmean(delta), contribution=fsum(delta)/N,
                             delta_components=components)
    require(abs(fsum(r["contribution"] for r in groups.values())-fmean(values)) < 1e-8,
            "total contribution")
    return dict(event_scalar_conditional=joint, tradeoffs=dict(counts),
                conditional_groups=groups, economic_shortfalls=exceptions,
                es_break_even=ratio, es_price_sensitivity=[
                    profile(x) for x in (0., .1, .2, .25, .3, .4, .5, 1.)])
