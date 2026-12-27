"""Exact binomial gate and independent tabular reconstruction. No fitted models or SciPy."""

from __future__ import annotations

import math
from decimal import Decimal, localcontext
from fractions import Fraction
from functools import lru_cache
from statistics import fmean

from .common import COST, FIXED, METHODS, NEW, NOTICE, SCENES, inputs, locked, read, require, same

ALPHA = Fraction(1, 20 * 27)


def probability(n, failures):
    """Left-tail null probability at success probability 9/10, exactly rational."""
    count = sum(math.comb(n, j) * 9 ** (n - j) for j in range(failures + 1))
    return Fraction(count, 10**n)


@lru_cache
def allowed(n):
    return next(k - 1 for k in range(n + 1) if probability(n, k) > ALPHA)


@lru_cache
def confidence(n, passed):
    """Invert the upper-tail binomial test with decimal arithmetic, including endpoints."""
    if not passed:
        return 0.0
    with localcontext() as ctx:
        ctx.prec = 42
        left, right = Decimal(0), Decimal(1)
        for _ in range(64):
            p = (left + right) / 2
            mass = p**n
            tail = mass
            for k in range(n, passed, -1):
                mass = mass * k * (1 - p) / ((n - k + 1) * p)
                tail += mass
            if tail * ALPHA.denominator > ALPHA.numerator:
                right = p
            else:
                left = p
        return float((left + right) / 2)


@lru_cache
def critical(df):
    """Student-t two-sided 95%, by integrating cos(theta)^(df-1), t=sqrt(df)*tan(theta)."""
    from math import sin, cos, tan, pi

    def integral(x):
        n = df - 1
        total = sin(x) if n % 2 else x
        for k in range(2 + (n % 2), n + 1, 2):
            total = ((k - 1) * total + sin(x) * cos(x) ** (k - 1)) / k
        return total

    lo, hi = 0, pi / 2
    target = 0.95 * integral(hi)
    for _ in range(60):
        mid = (lo + hi) / 2
        if integral(mid) < target:
            lo = mid
        else:
            hi = mid
    return math.sqrt(df) * tan((lo + hi) / 2)


def quantile10(sample, decile):
    v = sorted(sample)
    k, r = divmod(decile * (len(v) - 1), 10)
    return (v[k] * (10 - r) + v[min(k + 1, len(v) - 1)] * r) / 10


def ratio(item):
    if item["demand_bundles"] == 0:
        return Fraction(1)
    return Fraction(item["served_bundles"], item["demand_bundles"])


def trial(row, pref):
    d = pref["demand"]
    missing = row["shortage_bundles"]
    served = d - missing
    n = row["machines_with_demand"]
    low = row["below90"]
    require(
        0 <= row["empty_trips"] <= row["trips"] <= 604
        and 0 <= missing <= d
        and 0 <= low <= n <= 180,
        "physical range",
    )
    require(0 <= row["machine_days_short"] <= row["depleted_days"] <= 2520, "machine-day range")
    late = row["machines_short3"]
    require(0 <= late <= n and late * 3 <= row["machine_days_short"] <= missing, "late machines")
    move = 25 * row["trips"]
    idle = row["idle_bundle_days"]
    end = 12 * row["terminal_shortfall_bundles"]
    revision = 0 if row["method"] in FIXED else 300
    total = move + idle + 12 * missing
    met = 50 * missing <= d
    expected = dict(
        transport_k=move,
        holding_k=idle,
        terminal_cost_k=end,
        shortage_cost_k=12 * missing,
        revision_k=revision,
        direct_k=move + idle + revision,
        full_k=total + end + revision,
        operating_k=total + revision,
        score=float(-total - end),
        met=met,
        low_and_met=met and low * 10 > n,
        served_bundles=served,
        demand_bundles=d,
        gap_bundles=max(0, missing - d // 50),
        fill_rate=served / d if d else None,
        miss_pp=max(0.0, (100 * missing - 2 * d) / d) if d else 0.0,
    )
    same({k: row[k] for k in expected}, expected, "score")
    bound = pref["min_lost_free"] if row["method"] in FIXED[:2] else pref["min_lost_fixed4"]
    require(0 <= bound <= missing, "published plan exceeds upper limit")


def pick(data):
    def key(name):
        series = data[name]
        failures = sum(ratio(x) < Fraction(49, 50) for x in series)
        price = sum(r["operating_k"] for r in series)
        if failures * 20 <= len(series):
            return 0, price
        gap = sum(max(0, Fraction(49, 50) - ratio(x)) for x in series)
        return 1, failures, gap, price

    return min(NEW, key=key)


def paired(series, reference, metric):
    refs = {r["seed"]: r[metric] for r in reference}
    require(len(refs) == len(reference) == len(series) == len({r["seed"] for r in series}), "pairs")
    delta = [r[metric] - refs[r["seed"]] for r in series]
    n, total = len(series), sum(delta)
    variance = Fraction(n * sum(x * x for x in delta) - total * total, n * (n - 1))
    half = critical(n - 1) * math.sqrt(variance / n)
    center = total / n
    return dict(
        mean=center,
        sd=math.sqrt(variance),
        ci95=[center - half, center + half],
        median=quantile10(delta, 5),
        p10=quantile10(delta, 1),
        wins=sum(x > 0 for x in delta),
        losses=sum(x < 0 for x in delta),
        ties=delta.count(0),
        minimum=min(delta),
        maximum=max(delta),
        worst_seed=series[delta.index(min(delta))]["seed"],
        best_seed=series[delta.index(max(delta))]["seed"],
    )


def metrics(rows):
    skip = {
        "seed",
        "scene",
        "method",
        "decision_hash",
        "factor4",
        "factor7",
        "factor10",
        "met",
        "fill_rate",
        "low_and_met",
    }
    means = {}
    for name in rows[0].keys() - skip:
        values = [r[name] for r in rows if r[name] is not None]
        means[name] = fmean(values) if values else None
    valid = [float(ratio(x)) for x in rows if x["demand_bundles"]]
    rates = sorted(ratio(x) for x in rows)
    misses = [float(98 - 100 * r) for r in rates if r < Fraction(49, 50)]
    n, k, fail = len(rows), allowed(len(rows)), len(misses)
    passed = n - fail
    low = confidence(n, passed)
    cutoff = rates[k] if k >= 0 else None
    eligible = cutoff >= Fraction(49, 50) if cutoff is not None else None
    if k >= 0:
        require((low >= 0.9) == eligible == (fail <= k), "coverage threshold")
    hidden = sum(r["low_and_met"] for r in rows)
    total = sum(r["demand_bundles"] for r in rows)
    done = sum(r["served_bundles"] for r in rows)
    return dict(
        n=n,
        means=means,
        failures=fail,
        pass_frequency=passed / n,
        failure_frequency=fail / n,
        acceptance=eligible,
        confidence_lower=low,
        threshold=float(cutoff) if k >= 0 else None,
        threshold_fraction=str(cutoff) if k >= 0 else None,
        average_fill=fmean(valid) if valid else None,
        pooled_fill=done / total if total else None,
        p10_fill=quantile10(valid, 1) if valid else None,
        minimum_fill=min(valid) if valid else None,
        conditional_miss_pp=fmean(misses) if misses else None,
        hidden_local_count=hidden,
        hidden_local_frequency=hidden / n,
        hidden_local_conditional=hidden / passed if passed else None,
        worst_seed=min(rows, key=ratio)["seed"],
    )


def intervals(summary, key):
    levels = {m: Fraction(row["threshold_fraction"]) for m, row in summary.items()}
    bands = []
    for q in sorted(set(levels.values())):
        best = min((m for m in METHODS if levels[m] >= q), key=lambda m: summary[m]["means"][key])
        if bands and bands[-1]["method"] == best:
            bands.pop()
        bands.append(
            dict(method=best, cost_k=summary[best]["means"][key], through=float(q), exact=str(q))
        )
    return bands


def fees(summary, key):
    eligible = sorted(
        (m for m in METHODS if summary[m]["acceptance"]), key=lambda m: summary[m]["means"][key]
    )
    old = next((m for m in eligible if m in FIXED), None)
    adaptive = next((m for m in eligible if m not in FIXED), None)
    cross = None
    if old and adaptive:
        cross = 100 + (summary[old]["means"][key] - summary[adaptive]["means"][key]) / 3
    return dict(
        fixed=old,
        adaptive=adaptive,
        tie_per_revision_k=cross,
        changes_in_0_to_2000=cross is not None and 0 <= cross <= 2000,
    )


def physical(rows):
    record = {}
    for item in ("min_lost_free", "min_lost_fixed4", "locked4_lost"):
        misses = sum(50 * x[item] > x["demand"] for x in rows)
        levels = [(r["demand"] - r[item]) / r["demand"] if r["demand"] else 1.0 for r in rows]
        record[item] = dict(
            impossible=misses,
            probability=misses / len(rows),
            mean_lost=fmean(r[item] for r in rows),
            average_fill=fmean(levels),
        )
    return record


def joint_checks(rows, prefix, days, ids):
    for seed in ids:
        fixed = ("input_hash", "remaining", "locked4_lost")
        compare = [prefix[seed, s] for s in SCENES]
        for k in fixed:
            group = compare[::2] if k == "locked4_lost" else compare
            require(len({r[k] for r in group}) == 1, f"prefix {k}")
        for r in compare:
            require(
                0 <= r["remaining"] <= 604
                and 0
                <= max(r["locked4_lost"], r["min_lost_free"])
                <= r["min_lost_fixed4"]
                <= r["demand"],
                "upper bounds",
            )
        initial = set()
        for m in METHODS:
            cases = [rows[seed, s, m] for s in SCENES]
            for r in cases:
                trial(r, prefix[seed, r["scene"]])
                initial.add(r["served_bundles"] + r["final_bundles"] - r["delivered_bundles"])
                for f in ("factor4", "factor7", "factor10"):
                    require(
                        0.2 <= r[f] <= 2 and (m not in FIXED + ("state",) or r[f] == 1),
                        "factor range",
                    )
            if m in FIXED:
                require(len({r["decision_hash"] for r in cases}) == 1, "fixed decision")
            for f in ("factor4", "factor7"):
                same(cases[0][f], cases[2][f], "early information")
        require(len(initial) == 1, "stock balance")
    for m in METHODS:
        for day in range(10):
            early = ["total_visits"]
            if day < 7:
                early += ["total_short_machines", "total_lost_bundles"]
            for k in early:
                same(days["shift", m, day][k], days["reversal", m, day][k], "early day")
        for s in SCENES:
            daily = [days[s, m, t] for t in range(14)]
            require(all(r["trials"] == len(ids) for r in daily), "day count")
            for src, dest in {
                "machine_days_short": "total_short_machines",
                "trips": "total_visits",
                "shortage_bundles": "total_lost_bundles",
            }.items():
                same(sum(r[dest] for r in daily), sum(rows[i, s, m][src] for i in ids), "day sum")


def summarize(phase, ids, selected):
    rows, prefix, days = inputs(phase, ids)
    joint_checks(rows, prefix, days, ids)
    grouped = {s: {m: [rows[i, s, m] for i in ids] for m in METHODS} for s in SCENES}
    if phase == "development":
        selected = pick(grouped["shift"])
    n = len(ids)
    limit = allowed(n)
    scenes = {}
    for scenario, series in grouped.items():
        stats = {m: metrics(rr) for m, rr in series.items()}
        estimates = {
            m: {col: paired(rr, series[selected], col) for col in COST}
            for m, rr in series.items()
            if m != selected
        }
        scene = dict(
            methods=stats,
            paired_other_cost_minus_selected=estimates,
            limits=physical([prefix[i, scenario] for i in ids]),
        )
        if limit >= 0:
            scene.update(
                frontiers={key: intervals(stats, key) for key in COST},
                fees={key: fees(stats, key) for key in COST[:2]},
            )
        scenes[scenario] = scene
    outcome = "development_only"
    if phase == "evaluation":
        same(selected, "premium", "development winner")
        decisions = scenes["shift"]["methods"]
        require(
            decisions[selected]["acceptance"] and not decisions["simple"]["acceptance"],
            "unexpected comparison",
        )
        outcome = "only_selected_meets"
    result = dict(
        notice=NOTICE,
        phase=phase,
        unit="nghìn đồng / 180 máy / 14 ngày",
        seeds=n,
        selected=selected,
        target_pct=98,
        required_probability=0.9,
        adjusted_tail=float(ALPHA),
        maximum_misses=limit if limit >= 0 else None,
        outcome=outcome,
        scenes=scenes,
    )
    same(read(phase + ".json"), result, phase)
    return result


def run():
    ids = locked()
    chosen = summarize("development", ids["development"], None)["selected"]
    return summarize("evaluation", ids["evaluation"], chosen)


if __name__ == "__main__":
    doc = run()
    print(NOTICE)
    print("Dòng lịch đã kiểm", (32 + 150) * 27)
    print(
        "P(X ≤ 4), P(X ≤ 5), ngưỡng",
        float(probability(150, 4)),
        float(probability(150, 5)),
        float(ALPHA),
    )
    print("Mức được chọn", doc["selected"], doc["outcome"])
    for name, batch in doc["scenes"].items():
        print(
            name,
            "số lịch đạt",
            sum(r["acceptance"] for r in batch["methods"].values()),
            "số kỳ không thể đạt 98% khi khóa 4 ngày",
            batch["limits"]["min_lost_fixed4"]["impossible"],
        )
    primary = doc["scenes"]["shift"]
    print(
        "Chênh lệch chi phí simple trừ premium",
        primary["paired_other_cost_minus_selected"]["simple"]["operating_k"],
    )
    print("Các trần", [(x["method"], x["exact"]) for x in primary["frontiers"]["operating_k"]])
