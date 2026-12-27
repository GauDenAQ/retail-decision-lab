"""Observed actions scored against latent demand only after committing every action."""

from math import ceil

import numpy as np

from projects.P13 import model
from pilots.refill.spec import digest
from . import ADAPTIVE, REVISION_K, TARGET


def score(data, method, triples, requests, opening):
    rows = [dict(id=i,day=d,target=q) for i,d,q in triples]
    base = model.replay(data, {"rows":rows}, requests)
    card = {k:base[k] for k in (
        "trips","empty_trips","transport_k","holding_k","shortage_cost_k",
        "terminal_cost_k","terminal_shortfall_bundles","demand_bundles",
        "delivered_bundles","final_bundles","shortage_bundles","machine_days_short",
        "idle_bundle_days","fill_rate")}
    targets = model._book(data,rows)
    stock = np.array(data["initial"])
    have, sold = np.zeros_like(requests), np.zeros_like(requests)
    for d in range(requests.shape[1]):
        have[:,d] = np.maximum(stock,targets[:,d])
        sold[:,d] = np.minimum(have[:,d],requests[:,d])
        stock = have[:,d]-sold[:,d]
    bad = requests > sold
    demand = requests.sum(axis=1)
    served = sold.sum(axis=1)
    valid = demand > 0
    ratio = np.sort(served[valid]/demand[valid])
    weak = int((10*served < 9*demand).sum())
    positive = len(ratio)
    bottom = ceil(positive/10)
    fee = 3*REVISION_K if method in ADAPTIVE else 0
    no_penalty = base["transport_k"]+base["holding_k"]+fee
    need = int(demand.sum())
    done = int(served.sum())
    gap = max(0,TARGET*need-100*done)
    if done + card["shortage_bundles"] != need or bad.sum() != base["machine_days_short"]:
        raise ArithmeticError("Inconsistent local and aggregate records")
    # A bit at position t records actual unsatisfied demand on day t; depletion alone is insufficient.
    bits = bad @ (1 << np.arange(requests.shape[1]))
    local = dict(demand=demand.tolist(), served=served.tolist(), short_days_mask=bits.tolist())
    card.update(score=float(base["kpi"]), violations=0, status="FEASIBLE",
                initial_hash=opening, decision_hash=digest(triples),
                revision_k=fee, direct_k=no_penalty,
                operating_k=no_penalty+base["shortage_cost_k"],
                full_k=fee-base["kpi"], served_bundles=done, gap_bundles=(gap+99)//100,
                miss_pp=gap/need if need else 0., met=(gap==0), machines_with_demand=positive,
                below90=weak, low_and_met=(gap==0 and 10*weak>positive),
                machines_short3=int((bad.sum(axis=1)>=3).sum()),
                worst_decile=float(ratio[:bottom].mean()) if positive else None,
                worst_machine=float(ratio[0]) if positive else None,
                depleted_days=int((have==sold).sum()),zero_supply_days=int((have==0).sum()),
                short_by_day=bad.sum(axis=0).tolist(), lost_by_day=(requests-sold).sum(axis=0).tolist())
    return card,local
