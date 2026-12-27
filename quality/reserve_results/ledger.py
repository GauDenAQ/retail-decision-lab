"""Parse each ordered 15-row group and reconstruct its economic contrasts."""
import csv
from io import StringIO
from math import fsum, isfinite
from statistics import fmean

from . import ARMS, N, NOTICE, PRIMARY, SCENES, require
from .inference import describe, gates, mean_se

CAP = 165_000
EPS = 1e-7
DRAWS = 2048
FIELDS = ("event", "fallback", "plan_capital_k", "plan_el_k", "reserve_pct", "fee_k",
          "reviews_count", "increases_count",
          *(s+suffix for s in SCENES
            for suffix in ("", "_net_k", "_shortfall_k", "_el_k", "_wide")),
          "score", "wide_score", "avg_net_k", "avg_shortfall_k", "penalty0", "penalty2",
          "weight0", "weight50", "aux_correlated", "aux_double_hot", "aux_el_over",
          "aux_es95_k", "aux_lower_caps", "aux_more_use", "aux_region0", "aux_region1",
          "aux_region2", "aux_region3", "aux_shortfall_k", "aux_slack_k", "aux_total", "aux_union")
HEADER = ["index", "seed", "method", *FIELDS, "disclaimer"]
INTEGERS = {"event", "fallback", "reviews_count", "increases_count"}
RATES = [k for k in FIELDS if k.startswith("aux_") and not k.endswith("_k")]
NONNEGATIVE = [k for k in FIELDS if k.endswith("_k") and not k.endswith("_net_k")]
REGIONS = [f"aux_region{j}" for j in range(4)]


def check_row(row, method):
    require(all(map(isfinite, row.values())), "nonfinite")
    require(all(type(row[x]) is int for x in INTEGERS), "integer required")
    require(row["event"] in (0, 1) and row["fallback"] in (0, 1), "binary field")
    require(all(row[k] >= 0 for k in NONNEGATIVE), "negative amount")
    require(0 <= row["reviews_count"] <= 60 and row["increases_count"] >= 0 and
            row["increases_count"] + row["reviews_count"] <= 3000, "action counts")
    require(row["plan_capital_k"] <= CAP + EPS and row["plan_el_k"] <= 15_000 + EPS,
            "planned cap")
    require(all(0 <= row[k] <= 1 and (row[k]*DRAWS).is_integer() for k in RATES),
            "auxiliary frequency")
    parts = [row["aux_total"], *(row[k] for k in REGIONS)]
    union = row["aux_union"]
    require(max(parts) <= union <= sum(parts), "auxiliary union")
    require(all(row[k] >= union for k in ("aux_double_hot", "aux_more_use", "aux_lower_caps")),
            "stress direction")
    es, mean = row["aux_es95_k"], row["aux_shortfall_k"]
    require(mean-EPS <= es <= 20*mean+EPS and row["aux_slack_k"] <= CAP+EPS, "ES bounds")
    if union * DRAWS <= 102:
        # All but at most 102 amounts are <= 1e-7 (the event threshold).
        require(20*mean - es <= 20*EPS, "ES sparse tail")
    if method.split("_")[0] not in PRIMARY:
        require(row["fallback"] == 0, "fallback outside families")
    if method in ("saturation", "keep"):
        require(row["event"] == union == 0 and all(row[s+"_shortfall_k"] == 0 for s in SCENES),
                "safe policy")
    if method == "keep":
        require(row["plan_capital_k"] == row["plan_el_k"] == row["reviews_count"] ==
                row["increases_count"] == row["avg_net_k"] == 0 and row["aux_slack_k"] == CAP,
                "empty policy")

    # Net is already after expected loss. The reserve fee is paid once.
    h = CAP-row["plan_capital_k"]
    fee = h/50
    scores = {s: fsum((row[s+"_net_k"], -fee, -row[s+"_shortfall_k"])) for s in SCENES}
    gross = fmean(row[s+"_net_k"] for s in SCENES)
    lack = fmean(row[s+"_shortfall_k"] for s in SCENES)
    expected = dict(**scores, fee_k=fee, reserve_pct=h*100/CAP, avg_net_k=gross,
                    avg_shortfall_k=lack, score=gross-fee-lack,
                    wide_score=fmean(row[s+"_wide"] for s in SCENES),
                    penalty0=gross-fee, penalty2=gross-fee-2*lack,
                    weight0=(scores["base"]+scores["reversal"])/2,
                    weight50=(scores["base"]+scores["reversal"]+2*scores["shift"])/4)
    for k, v in expected.items():
        require(abs(row[k]-v) <= EPS, "derived field "+k)
    return scores


def check_fallback(rows):
    for name, row in rows.items():
        if row["fallback"]:
            require(all(row[k] == rows["saturation"][k] for k in FIELDS if k != "fallback"),
                    f"{name} fallback differs from saturation")


def read_panel(text, seeds):
    require(len(seeds) == N, "seed count")
    reader = csv.reader(StringIO(text, newline=""), strict=True)
    require(next(reader, []) == HEADER, "CSV schema")
    paired = []
    values = []
    sums = {m: {k: [] for k in FIELDS} for m in ARMS}
    for index, seed in enumerate(seeds, 1):
        rows, scores = {}, {}
        for method in ARMS:
            data = next(reader, [])
            label = f"CSV {index}/{method}"
            require(len(data) == len(HEADER) and data[-1] == NOTICE and
                    data[:3] == [str(index), str(seed), method], label+" order or schema")
            try:
                row = {k: (int(x) if k in INTEGERS else float(x))
                       for k, x in zip(FIELDS, data[3:-1], strict=True)}
                scores[method] = check_row(row, method)
            except (ValueError, OverflowError) as err:
                raise ValueError(f"{label} {err}") from err
            for k, v in row.items():
                sums[method][k].append(v)
            rows[method] = row
        check_fallback(rows)
        a, b = PRIMARY
        paired.append((seed, rows[a], rows[b]))
        values.append(fmean(scores[b][s]-scores[a][s] for s in SCENES))
    require(next(reader, None) is None, "extra CSV data")
    arm_means = {name: {k: fmean(v) for k, v in cols.items()} for name, cols in sums.items()}
    contrasts = {k: mean_se([b[k]-a[k] for _, a, b in paired]) for k in FIELDS}
    short = contrasts["avg_shortfall_k"]
    contrasts["avoided_shortfall_k"] = dict(mean=-short["mean"], se=short["se"])
    primary = describe(values)
    results = dict(methods=arm_means, paired=contrasts, primary=primary,
                   fallback_counts={m: sum(sums[m]["fallback"]) for m in PRIMARY},
                   gates=gates({m: sum(sums[m]["event"]) for m in PRIMARY}, primary))
    return results, paired, values
