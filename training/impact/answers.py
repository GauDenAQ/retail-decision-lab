"""Worked examples for the learner, including deliberate mistakes. No imports from grader."""

from math import fsum, sqrt
from statistics import mean, stdev

from .data import blank

MODES = ("correct", "flat", "omit_fee", "reverse", "rows_as_lots", "skip_design")


def diagnostic(row, design):
    if row["arm"] not in (0, 1, 2):
        return "arm"
    if not 90 <= row["observed"] <= 95:
        return "date"
    if row["y"] not in [0, 1]:
        return "label"
    if not all(0 <= v <= 100 for v in row["q_pct"]):
        return "forecast"
    return "ok" if row["e_pct"] == design[row["group"]] else "design"


def one_policy(rows, policy, fees, flat, omit_fee):
    ipw, aipw = [], []
    for row in rows:
        action = row[policy]
        arm = row["arm"]
        e = 1 / 3 if flat else row["e_pct"][arm] / 100
        y, m = row["y"], row["margin_k"]
        z = [v / 100 for v in row["q_pct"]]
        z[arm] += (y - z[arm]) / e
        h = [0., 0., 0.]
        h[arm] = y / e
        cost = 0 if omit_fee else fees[action]
        # Absolute policy totals. Their common no-contact baseline cancels
        # in R minus T. Avoid subtracting that noisy term twice.
        ipw.append(m * h[action] - cost)
        aipw.append(m * z[action] - cost)
    return fsum(ipw), fsum(aipw)


def solve(case, mode="correct"):
    if mode not in MODES:
        raise ValueError("Unknown example")
    out = blank(case)
    out["checks"] = [diagnostic(r, case["design_pct"]) for r in case["probes"]]
    if mode == "skip_design":
        out["checks"] = ["ok" if x == "design" else x for x in out["checks"]]
    fees = case["fees_k"]
    for lot, answer in zip(case["lots"], out["lots"], strict=True):
        rows = lot["rows"]
        answer["changed"] = len([r for r in rows if r["R"] != r["T"]])
        values = {}
        for k in ("R", "T"):
            values[k] = one_policy(rows, k, fees, mode == "flat", mode == "omit_fee")
            answer["cost_" + k + "_k"] = sum(fees[r[k]] for r in rows)
        left, right = ("T", "R") if mode == "reverse" else ("R", "T")
        for j, field in enumerate(("ipw_k", "aipw_k")):
            answer[field] = values[left][j] - values[right][j]
    sample = [v["aipw_k"] for v in out["lots"]]
    n = sum(len(lot["rows"]) for lot in case["lots"]) if mode == "rows_as_lots" else len(sample)
    se = stdev(sample) / sqrt(n)
    center = mean(sample)
    half = case["t975"] * se
    result = "unclear" if abs(center) <= half else ("R" if center > 0 else "T")
    out["summary"].update(mean_ipw_k=mean(v["ipw_k"] for v in out["lots"]),
                          mean_aipw_k=center, se_k=se, low_k=center-half,
                          high_k=center+half, verdict=result)
    return out
