"""Post-decision scoring, group monitoring and cash-flow reconciliation."""

from __future__ import annotations

import numpy as np

from .design import BURDEN, WATCH_INCOME
from .policy import market


def score(x, state, hidden, menus, certificate):
    m, mass = market(x, state, hidden)
    # This tag is created only in scoring, and only for aggregates.
    watch = x["income"] < WATCH_INCOME
    methods = {}
    for name, menu in menus.items():
        offers = [m.offer(r) for r in menu]
        profit, den = m.individual(offers)
        outside = m.outside / den * mass
        shares = np.array([offer.weight / den * mass for offer in offers])
        selected = shares.sum(axis=0)
        fees = np.array([offer.fee for offer in offers])
        waived = np.array([offer.waived for offer in offers])
        qualified = np.array([x["balance"] >= r["waiver"] for r in menu])
        lost = (shares * (qualified & ~waived)).sum(axis=0)
        burden = (shares * (fees > 12*BURDEN*x["income"])).sum(axis=0)
        amount = (fees * shares).sum(axis=0)
        profiles = shares.sum(axis=1).tolist()
        planned = certificate["values"][name]
        out = dict(
            status="FIXED" if name == "baseline" else "OPTIMAL_GRID",
            violations=0,
            score=float(profit @ mass),
            forecast=planned[0],
            plan_floor=min(planned),
            plan_regret=max(p-v for p,v in zip(certificate["ceilings"],planned)),
            new_customers=float(selected.sum()),
            tier1=profiles[0], tier2=profiles[1], tier3=profiles[2] if len(menu)==3 else 0.,
            legacy=float(outside[0].sum()), unbundled=float(outside[1].sum()),
            inactive=float(outside[2].sum()),
            waived=float((shares * waived).sum()),
            lost_waiver=float(lost.sum()),
            fees_k=float(amount.sum()),
            benefits_k=float((shares * np.array([o.reward for o in offers])).sum()),
            overhead_k=float(m.rollout * len(menu) * m.n),
        )
        for label, group in (("watch",watch), ("other",~watch)):
            total = float(mass[group].sum())
            heavy = float(burden[group].sum())
            chosen = float(selected[group].sum())
            out.update({
                label+"_mass":total,
                label+"_uptake_pct":100*chosen/total if total else None,
                label+"_high_fee":heavy,
                label+"_high_fee_pct":100*heavy/total if total else None,
                label+"_fees_per_profile_k":float(amount[group].sum())/total if total else None,
                label+"_lost_waiver":float(lost[group].sum()),
            })
        methods[name] = out
    return methods

