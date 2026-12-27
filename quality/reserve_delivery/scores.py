"""Derive CSV and summary solely from the published per-portfolio outcomes."""

import csv
from io import StringIO
from math import fsum, isclose, isfinite
from statistics import fmean

from quality.reserve_trial import gates

from . import ARMS, C, FAMILIES, NOTICE, VERSION, WORLDS, canonical, digest, need, parse
from .records import COUNTS, PRICES


def flatten(body, arm):
    m = body["methods"][arm]
    family, _, level = arm.partition("_")
    fallback = family in FAMILIES and body["calibration"][level or "05"][family]["selected"] == "saturation"
    base = m["worlds"]["base"]
    row = dict(event=m["event"], fallback=int(fallback), plan_capital_k=base[PRICES[0]],
               plan_el_k=base[PRICES[1]], reserve_pct=100*(C-base["plan_capital_k"])/C,
               fee_k=base["fee_k"], **{key: base[key] for key in COUNTS})
    for name in WORLDS:
        world = m["worlds"][name]
        row[name] = world["score"]
        for metric in ("net_k", "shortfall_k", "el_k"):
            row[f"{name}_{metric}"] = world[metric]
        row[name+"_wide"] = m["wide"][name]["score"]
    for field, suffix in (("score", ""), ("wide_score", "_wide"), ("avg_net_k", "_net_k"),
                          ("avg_shortfall_k", "_shortfall_k")):
        row[field] = fsum(row[w+suffix] for w in WORLDS)/3
    row["penalty0"] = row["score"] + row["avg_shortfall_k"]
    row["penalty2"] = row["score"] - row["avg_shortfall_k"]
    row["weight0"] = .5*(row["base"]+row["reversal"])
    row["weight50"] = .5*(row["weight0"]+row["shift"])
    for k, value in sorted(m["diagnostic"].items()):
        if k == "regions":
            row.update({f"aux_region{j}": count/2048 for j, count in enumerate(value)})
        else:
            row["aux_"+k] = value if k.endswith("_k") else value/2048
    need(all(isfinite(v) for v in row.values()), "Giá trị CSV vô hạn")
    return row


def ledger(body):
    return {arm: flatten(body, arm) for arm in ARMS}


def csv_data(rows, seeds):
    buf = StringIO(newline="")
    out = csv.writer(buf, lineterminator="\n")
    names = list(rows[0]["scalar"])
    out.writerow(["index", "seed", "method", *names, "disclaimer"])
    for i, (portfolio, seed) in enumerate(zip(rows, seeds, strict=True), 1):
        for arm in ARMS:
            out.writerow([i, seed, arm, *(portfolio[arm][k] for k in names), NOTICE])
    return buf.getvalue().encode("utf-8")


def aggregate(rows, manifest, tail):
    n = len(rows)
    need(n == manifest["n"], "Thiếu danh mục")
    fields = list(rows[0]["scalar"])
    means = {arm: {k: fmean(r[arm][k] for r in rows) for k in fields} for arm in ARMS}
    pairs = {}
    for k in fields:
        p = gates.paired((r["conditional"][k]-r["scalar"][k] for r in rows), inference=False)
        pairs[k] = dict(mean=p["mean"], se=p["se"])
    risk = pairs["avg_shortfall_k"]
    pairs["avoided_shortfall_k"] = dict(mean=-risk["mean"], se=risk["se"])
    contrasts = [fsum(r["conditional"][w]-r["scalar"][w] for w in WORLDS)/3 for r in rows]
    events = {arm: sum(r[arm]["event"] for r in rows) for arm in FAMILIES}
    first = gates.joint(n, events["scalar"], events["conditional"])
    primary = gates.paired(contrasts, inference=first["passes"])
    extreme = sorted(range(n), key=lambda i: (-abs(contrasts[i]), i))
    m = n//100
    primary.update(wins=sum(d > 1e-8 for d in contrasts), losses=sum(d < -1e-8 for d in contrasts),
                   trimmed_mean=fmean(contrasts[i] for i in extreme[m:]),
                   removed_positions=[i+1 for i in extreme[:m]])
    low = primary.pop("lower95")
    p = primary.pop("p")
    status = "NOT_OPENED"
    if first["passes"]:
        status = "ZERO_VARIANCE" if low is None else "PASS" if low > 0 else "FAIL"
    arms = {}
    for arm, vals in first["methods"].items():
        k = vals["events"]
        arms[arm] = dict(events=k, p=vals["p"], upper95=vals["upper95"],
                         threshold_met=k <= first["threshold"])
    result = dict(risk=dict(status="PASS" if first["passes"] else "FAIL", arms=arms),
                  economic=dict(status=status, lower95=low, p=p), passed=status == "PASS")
    return dict(version=VERSION, disclaimer=NOTICE, manifest=manifest, tail_sha256=tail,
                methods=means, paired=pairs, primary=primary, gates=result,
                fallback_counts={arm: sum(r[arm]["fallback"] for r in rows) for arm in FAMILIES},
                warning="Paired t is approximate. Secondary outcomes are descriptive only.")


def compare(actual, expected):
    if type(expected) is dict:
        need(type(actual) is dict and actual.keys() == expected.keys(), "Cấu trúc bảng kết quả")
        for key, value in expected.items():
            compare(actual[key], value)
    elif type(expected) is float:
        need(type(actual) in (int, float) and isfinite(actual) and
             isclose(actual, expected, abs_tol=1e-9, rel_tol=1e-13), "Sai thống kê")
    else:
        need(canonical(actual) == canonical(expected), "Sai giá trị kết luận, nhãn hoặc số đếm")


def verify(rows, seeds, manifest, pins, summary, scores):
    need(digest(summary) == pins.summary_sha256, "Sai dấu summary.json")
    need(scores == csv_data(rows, seeds), "CSV không trùng sổ từng phần")
    compare(parse(summary), aggregate(rows, manifest, pins.tail_sha256))
