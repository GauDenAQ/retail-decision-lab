"""Pair by history. Never pool individual shocks as independent policy trials."""
from statistics import fmean, stdev

import numpy as np
from scipy.stats import t

from . import PLAN, DISCLAIMER
from .experiment import NAMES, SCENES, seeds

FIELDS = ("profit", "fee", "turnover", "cvar", "kpi", "breaches", "train_kpi",
          "train_cvar", "train_profit")


def intervals(values, keys, count=1):
    avg = fmean(values)
    sd = stdev(values)
    error = sd * t.ppf(1 - (1-PLAN["confidence"])/(2*count), len(keys)-1) / np.sqrt(len(keys))
    return dict(mean=avg, sd=sd, ci=[avg-error, avg+error], wins=sum(x > 1e-8 for x in values),
                losses=sum(x < -1e-8 for x in values), worst=min(values), best=max(values),
                worst_seed=keys[values.index(min(values))])


def summarize(phase, rows, receipts):
    if [r["seed"] for r in receipts] != list(seeds(phase)):
        raise ValueError("Missing or duplicate histories")
    if any(r["blocked"] != (r["max_fixed"] > PLAN["loss_limit"]) for r in receipts):
        raise ValueError("Inconsistent abstention")
    valid = {r["seed"]: r for r in receipts if not r["blocked"]}
    ids = list(valid)
    table = {(r["seed"], r["scene"], r["method"]): r for r in rows}
    expected = {(s, k, m) for s in ids for k in SCENES for m in NAMES}
    if len(rows) != len(expected) or set(table) != expected:
        raise ValueError("Missing / duplicate evaluations")
    for (s, k, m), r in table.items():
        score = r["profit"] - PLAN["penalty"]*r["cvar"]
        if r["test_id"] != valid[s]["tests"][k] or not np.isclose(score, r["kpi"], rtol=0, atol=1e-8):
            raise ValueError("Broken pairing or score")
        if any(r[j] != table[s, "change", m][j] for j in (*FIELDS[6:], "turnover", "fee")):
            raise ValueError("Changed decision across scenarios")
    blocked = [r["seed"] for r in receipts if r["blocked"]]
    report = dict(notice=DISCLAIMER, phase=phase, matched=len(ids), blocked=blocked,
                  decisions=len(ids)*len(NAMES), evaluations=len(rows), groups={})
    for k in SCENES:
        group = report["groups"][k] = {}
        for m in NAMES:
            cell = group[m] = {f: fmean(table[s, k, m][f] for s in ids) for f in FIELDS}
            cell["breaches_total"] = sum(table[s, k, m]["breaches"] for s in ids)
            cell["max_breaches_per_batch"] = max(table[s, k, m]["breaches"] for s in ids)
            for label, other, ref in (("minus_fixed", m, "fixed"),
                                      ("fill_minus_method", "fill", m)):
                delta = [table[s, k, other]["kpi"] - table[s, k, ref]["kpi"] for s in ids]
                simultaneous = label == "fill_minus_method" and k == PLAN["primary"]
                cell[label] = intervals(delta, ids, len(PLAN["controls"]) if simultaneous else 1)
            if m != "fixed":
                gross = cell["minus_fixed"]["mean"] + cell["fee"]
                cell["zero_fee_difference"] = gross
                cell["break_even_pct"] = (100*gross/(cell["turnover"]*PLAN["fund"])
                                          if cell["turnover"] > 1e-10 else None)
    summary = report["groups"]
    primary = summary[PLAN["primary"]]
    report["weakest_lower"] = min(primary[m]["fill_minus_method"]["ci"][0] for m in PLAN["controls"])
    report["practical_pass"] = bool(report["weakest_lower"] > PLAN["practical_margin"])
    report["risk_pass"] = all(g["fill"]["cvar"] <= g["fixed"]["cvar"] and
                              g["fill"]["breaches_total"] <= g["fixed"]["breaches_total"]
                              for g in summary.values())
    report["clipped"] = sum(table[s, "change", "fill"]["turnover"] < .08-1e-8 for s in ids)
    for m in NAMES:
        base, current = summary["stable"]["fixed"], summary["stable"][m]
        train = current["train_kpi"] - base["train_kpi"]
        stable = current["minus_fixed"]["mean"]
        net = current["profit"] - base["profit"] - current["train_profit"] + base["train_profit"]
        shift = primary[m]["minus_fixed"]["mean"] - stable
        primary[m]["accounting"] = dict(train=train, mean_loss_effect=net,
                                        tail_effect=stable-train-net, shift=shift)
    return report
