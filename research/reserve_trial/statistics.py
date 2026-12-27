"""Predeclared gates. All Monte Carlo summaries are clustered by portfolio."""
import csv
from io import StringIO
from math import comb, isfinite, sqrt
from statistics import fmean, median, stdev

import numpy as np
from scipy.stats import beta, binom, t

from . import (VERSION, NOTICE, FAMILIES, SIZE, AUX, C, ARMS, SCENES, require)


def describe(v):
    n = len(v)
    require(n > 1 and all(isfinite(x) for x in v), "nonfinite contrast")
    sd = stdev(v)
    trim = n//100
    ranked = sorted(range(n), key=lambda i: (-abs(v[i]), i))
    return dict(n=n, mean=fmean(v), sd=sd, se=sd/sqrt(n), median=median(v),
                p10=float(np.quantile(v, .1, method="linear")),
                wins=sum(x > 1e-8 for x in v), losses=sum(x < -1e-8 for x in v),
                ties=sum(abs(x) <= 1e-8 for x in v), trimmed_mean=fmean(v[i] for i in ranked[trim:]),
                removed_positions=[i+1 for i in ranked[:trim]])


def gates(events, delta, mode):
    require(mode in ("trial", "dry") and set(events) == set(FAMILIES)
            and all(len(v) == len(delta) and all(type(x) is int and x in (0, 1) for x in v)
                    for v in events.values()), "invalid binary samples")
    if mode == "dry":
        return {"risk": {"status": "DISABLED"}, "economic": {"status": "DISABLED"}}
    require(len(delta) == SIZE, "incomplete panel")
    risk = {}
    for key, v in events.items():
        k = sum(v)
        exact = 20*sum(comb(SIZE, j)*19**(SIZE-j) for j in range(k+1)) <= 20**SIZE
        require(exact == (k <= 38), "unexpected binomial cutoff")
        risk[key] = dict(events=k, p=float(binom.cdf(k, SIZE, .05)),
                         upper95=float(beta.ppf(.95, k+1, SIZE-k)) if k < SIZE else 1.,
                         threshold_met=exact)
    opened = all(x["threshold_met"] for x in risk.values())
    money = dict(status="NOT_OPENED", lower95=None, p=None)
    if opened:
        summary = describe(delta)
        if summary["se"] > 0:
            low = summary["mean"]-float(t.ppf(.95, SIZE-1))*summary["se"]
            money = dict(status="PASS" if low > 0 else "FAIL", lower95=low,
                         p=float(t.sf(summary["mean"]/summary["se"], SIZE-1)))
        else:
            money["status"] = "ZERO_VARIANCE"
    return dict(risk=dict(status="PASS" if opened else "FAIL", arms=risk), economic=money,
                passed=opened and money["status"] == "PASS")


def reduce_body(body):
    """Small row per method. Keep raw plans and worlds exclusively in the compressed files."""
    rows = {}
    for key in ARMS:
        method = body["methods"][key]
        worlds = method["worlds"]
        w = worlds["base"]
        first, _, suffix = key.partition("_")
        trace = body["calibration"][suffix or "05"][first] if first in FAMILIES else None
        result = dict(event=method["event"], fallback=int(trace["selected"] == "saturation")
                      if trace else 0, plan_capital_k=w["plan_capital_k"], plan_el_k=w["plan_el_k"],
                      reserve_pct=100*(C-w["plan_capital_k"])/C, fee_k=w["fee_k"],
                      reviews_count=w["reviews_count"], increases_count=w["increases_count"])
        for sc in SCENES:
            result[sc] = worlds[sc]["score"]
            result[sc+"_net_k"] = worlds[sc]["net_k"]
            result[sc+"_shortfall_k"] = worlds[sc]["shortfall_k"]
            result[sc+"_el_k"] = worlds[sc]["el_k"]
            result[sc+"_wide"] = method["wide"][sc]["score"]
        result["score"] = fmean(result[k] for k in SCENES)
        result["wide_score"] = fmean(result[k+"_wide"] for k in SCENES)
        result["avg_net_k"] = fmean(result[k+"_net_k"] for k in SCENES)
        result["avg_shortfall_k"] = fmean(result[k+"_shortfall_k"] for k in SCENES)
        result["penalty0"] = result["score"] + result["avg_shortfall_k"]
        result["penalty2"] = result["score"] - result["avg_shortfall_k"]
        result["weight0"] = .5*(result["base"]+result["reversal"])
        result["weight50"] = .5*(result["weight0"]+result["shift"])
        for k, v in sorted(method["diagnostic"].items()):
            if k == "regions":
                result.update({f"aux_region{i}": z/AUX for i, z in enumerate(v)})
            else:
                result["aux_"+k] = v if k.endswith("_k") else v/AUX
        require(all(isfinite(v) for v in result.values()), "invalid summary data")
        rows[key] = result
    return (body["index"], body["seed"], rows)


def paired(rows):
    result = {}
    for key in rows[0][2]["scalar"]:
        delta = [r["conditional"][key]-r["scalar"][key] for _, _, r in rows]
        stats = describe(delta)
        result[key] = dict(mean=stats["mean"], se=stats["se"])
    result["avoided_shortfall_k"] = dict(mean=-result["avg_shortfall_k"]["mean"],
                                          se=result["avg_shortfall_k"]["se"])
    return result


def outputs(rows, manifest, tail):
    n = manifest["n"]
    require(len(rows) == n and [i for i, _, _ in rows] == list(range(1, n+1))
            and len({s for _, s, _ in rows}) == n, "panel mismatch")
    fields = list(rows[0][2]["scalar"])
    avg = {arm: {k: fmean(r[arm][k] for _, _, r in rows) for k in fields} for arm in ARMS}
    events = {key: [r[key]["event"] for _, _, r in rows] for key in FAMILIES}
    delta = [fmean(r["conditional"][sc]-r["scalar"][sc] for sc in SCENES)
             for _, _, r in rows]
    report = dict(version=VERSION, disclaimer=NOTICE, manifest=manifest,
                  tail_sha256=tail, gates=gates(events, delta, manifest["mode"]),
                  primary=describe(delta), methods=avg, paired=paired(rows),
                  fallback_counts={k: sum(r[k]["fallback"] for _, _, r in rows)
                                   for k in FAMILIES},
                  warning="Paired t is approximate. Secondary outcomes are descriptive only.")
    buf = StringIO(newline="")
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(["index", "seed", "method", *fields, "disclaimer"])
    for index, seed, methods in rows:
        for name, arm in methods.items():
            writer.writerow([index, seed, name, *[arm[k] for k in fields], NOTICE])
    return report, buf.getvalue().encode("utf8")
