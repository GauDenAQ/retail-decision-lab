"""Measure claims directly from archived observations. No import of the report generator."""

from __future__ import annotations

from collections import defaultdict
import csv
from fractions import Fraction as F
from functools import lru_cache
from hashlib import sha256
from itertools import product
import json
from math import comb, isclose, isfinite, sqrt
from pathlib import Path
from statistics import mean, stdev

from scipy.stats import t


ROOT = Path(__file__).resolve().parents[2]
NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
FEES = (0, 25, 100, 250, 500)
CASES = ("base", "lag", "late", "stress", "reversal")
DEMAND = ("shift", "base", "reversal")
METHODS = ("periodic", "baseline", "reference", "simple", "candidate", "state",
           "premium", "shield", "reserve")
GRID = ("0.25", "0.5", "0.625", "0.75", "1.0")


def require(ok, where):
    if not ok:
        raise ValueError(where)


def close(actual, expected, where, tol=2e-7):
    require(not isinstance(actual, bool) and isfinite(actual)
            and isclose(actual, expected, abs_tol=tol, rel_tol=0),
            f"{where} · {actual!r} khác {expected!r}")


def match(actual, expected, where):
    """Require each checked field, preserving ordered arrays and exact categorical values."""
    if isinstance(expected, dict):
        require(isinstance(actual, dict) and expected.keys() <= actual.keys(), where)
        for key, item in expected.items():
            match(actual[key], item, where + "." + str(key))
    elif isinstance(expected, list):
        require(isinstance(actual, list) and len(actual) == len(expected), where)
        for i, (x, y) in enumerate(zip(actual, expected, strict=True)):
            match(x, y, f"{where}[{i}]")
    elif isinstance(expected, float):
        close(actual, expected, where)
    else:
        require(type(actual) is type(expected) and actual == expected, f"{where} · cần {expected}")


def no_duplicate(items):
    result = dict(items)
    require(len(result) == len(items), "Trùng trường JSON")
    return result


def parse(s):
    return json.loads(s, object_pairs_hook=no_duplicate)


def lf_hash(path):
    return sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def load(root, path):
    return parse((root / path).read_text(encoding="utf-8-sig"))


def stream(root, name):
    with (root / name).open(encoding="utf-8-sig", newline="") as fp:
        for row in csv.DictReader(fp):
            require(row["notice"] == NOTICE, name)
            yield row


def add(store, key, value):
    require(key not in store, f"Khóa lặp {key}")
    store[key] = value


@lru_cache(None)
def critical(n):
    return float(t.ppf(0.975, n - 1))


def stats(differences, tol=1e-7):
    x = list(differences)
    n, mu, sd = len(x), mean(x), stdev(x)
    radius = sd * critical(n) / sqrt(n)
    return dict(n=n, mean_k=float(mu), sd_k=sd, ci95_k=[mu - radius, mu + radius],
                positive=sum(d > tol for d in x), zero=sum(abs(d) <= tol for d in x),
                negative=sum(d < -tol for d in x))


def menu(root, evidence):
    seeds = range(4619, 4631)
    methods = ("none", "fixed", "nominal", "immediate", "option", "floor", "mid",
               "pure", "robust", "blind120", "plugin", "probe")
    tiers = (*GRID, "0.1", "variable", "false_positive")
    all_keys = set(product(seeds, methods, tiers, DEMAND))
    outcomes = defaultdict(dict)
    for r in stream(root, "research/menu_stress/scores.csv"):
        seed, rule, tier = int(r["seed"]), r["method"], r["case"]
        key = seed, rule, tier, r["scene"]
        require(key in all_keys, f"P02 · khóa {key}")
        all_keys.remove(key)
        if rule in {"option", "robust", "pure"}:
            require(float(r["fee"]) == 400 + 5 * 144, "P02 · phí hỏi thử")
        gain = float(r["score"])
        gap = float(r["ceiling"]) - gain
        close(gap, float(r["gap"]), "P02 · khoảng hụt")
        if tier in GRID:
            require(float(r["q"]) == float(tier), "P02 · sai độ phủ")
            outcomes[seed, rule, tier][r["scene"]] = (gain, gap)
    require(not all_keys, "P02 · thiếu cặp")

    def average(i, m, q, index=0):
        return mean(point[index] for point in outcomes[i, m, q].values())

    risk = {m: [max(average(i, m, q, 1) for q in GRID) for i in seeds] for m in methods}
    # A different estimand: taking one common worst coverage across all seeds.
    pooled = {m: max(mean(average(i, m, q, 1) for i in seeds) for q in GRID)
              for m in ("option", "robust")}
    evidence["pooled"] = pooled["option"] - pooled["robust"]
    summary = {"phase": "reused_development", "training_n": 18,
               "unit": "nghìn đồng / 1.000 hồ sơ / 12 tháng", "grid_q": list(map(float, GRID)),
               "grid_worst_regret_k": {m: mean(v) for m, v in risk.items()}}
    for key, left, right in [("primary", "option", "robust"), ("pure", "pure", "robust"),
                             ("mid", "mid", "robust"), ("probe", "blind120", "probe")]:
        summary[key] = stats((x-y for x, y in zip(risk[left], risk[right])), tol=1e-8)
    summary["price"] = stats((average(i, "robust", "1.0") - average(i, "option", "1.0")
                              for i in seeds), tol=1e-8)
    evidence["coverage"] = [mean(average(i, "robust", q) for i in seeds) for q in GRID]
    summary["robust_profit_at_25_k"] = evidence["coverage"][0]
    # Selective non-response examples are separate LP witnesses, not survey observations.
    review = load(root, "quality/menu_review/evidence.json")
    rows = {}
    for entry in review["details"]:
        require(entry["lp"]["seed"] == entry["seed"], "P02 · mã ví dụ")
        add(rows, entry["seed"], entry["lp"])
    require(set(rows) == set(seeds), "P02 · thiếu ví dụ")
    linear = 0.4 * average(4620, "option", "0.25") + 0.6 * average(4620, "option", "1.0")
    witness = rows[4620]
    close(linear, witness["regular70"], "P02 · nội suy 70%")
    summary["posthoc_4620"] = {
        "regular70_k": linear, "thin70_k": witness["thin70"], "strict70_k": witness["strict70"],
        "delta75_low_k": witness["delta_low"], "delta75_high_k": witness["delta_high"],
    }
    evidence["rank"] = [rows[4629][k] for k in ("delta_low", "delta_high")]
    return summary


def fee_limits(intercepts, slopes):
    # Invert the paired t interval by solving the quadratic from the centered residuals.
    n = len(slopes)
    a, b = mean(intercepts), mean(slopes)
    h = critical(n) ** 2 / (n * (n - 1))
    qa = b * b - h * sum((v - b) ** 2 for v in slopes)
    qb = 2 * (a*b - h * sum((x-a)*(y-b) for x, y in zip(intercepts, slopes)))
    qc = a * a - h * sum((v - a) ** 2 for v in intercepts)
    disc = sqrt(qb * qb - 4 * qa * qc)
    roots = sorted(x for x in ((-qb-disc)/(2*qa), (-qb+disc)/(2*qa)) if x >= 0)
    return roots if len(roots) == 2 else [roots[0], None]


def funding(root, evidence):
    prefix = "research/funding_stress/"
    seeds = range(4501, 4531)
    rules = ("keep", "nominal", "uniform", "bucket", "dated")
    db = {}
    for r in stream(root, prefix + "development.csv"):
        i, scene, rule = int(r["seed"]), r["scenario"], r["method"]
        d = {k: float(v) for k, v in r.items() if k.endswith("_k")}
        d["contacts"] = int(r["contacts"])
        close(d["gross_k"] - d["idle_k"] - d["contact_k"] - d["bonus_k"]
              - d["internal_cost_k"], d["score_k"], "P03 · cộng sổ")
        close(d["contact_k"], d["contacts"] * 0.4, "P03 · số lượt mời")
        add(db, (i, scene, rule), d)
    require(set(db) == set(product(seeds, CASES, rules)), "P03 · cặp hạt")
    fixed = {}
    for scene in CASES:
        levels = {m: mean(db[i, scene, m]["score_k"] for i in seeds) for m in rules}
        values = {i: db[i, scene, "dated"]["score_k"] - db[i, scene, "bucket"]["score_k"]
                  for i in seeds}
        fixed[scene] = dict(scores_k=levels, effect=stats(values.values()),
                            negative_dated=sum(db[i, scene, "dated"]["score_k"] < 0 for i in seeds),
                            min_effect_k=min(values.values()), worst_seed=min(values, key=values.get))
    bridge = load(root, prefix + "bridge/development.json")
    for key, path in [("fixed", "development.jsonl"), ("full", "menu/development.jsonl")]:
        require(lf_hash(root / prefix / path) == bridge["inputs_sha256_lf"][key],
                "P03 · tệp quyết định " + key)
    with (root / prefix / "development.jsonl").open(encoding="utf8") as file:
        logs = list(map(parse, file))
    require([r["seed"] for r in logs] == list(seeds), "P03 · hạt quyết định")
    ex = fixed["base"]["worst_seed"]
    chosen = logs[ex - seeds.start]["decisions"]
    evidence["forecast"] = (chosen["dated"]["forecast_k"]["dated"]
                            - chosen["bucket"]["forecast_k"]["dated"])
    a, b = db[ex, "base", "dated"], db[ex, "base", "bucket"]
    require(a["contacts"] == b["contacts"] == 872, "P03 · đối chiếu 4512")
    evidence["book"] = [a["gross_k"] - b["gross_k"],
                        *(b[k] - a[k] for k in ("idle_k", "internal_cost_k", "bonus_k")),
                        a["score_k"] - b["score_k"]]
    close(sum(evidence["book"][:-1]), evidence["book"][-1], "P03 · sổ 4512")
    scenarios = {}
    require([r["seed"] for r in bridge["rows"]] == list(seeds), "P03 · thiếu hạt phụ phí")
    for policy, suffix in (("fixed", "20"), ("full", "")):
        def difference(row, key, suffix_=suffix):
            methods = row["methods"]
            return methods["dated" + suffix_][key] - methods["bucket" + suffix_][key]

        base = [difference(r, "score_k") for r in bridge["rows"]]
        exposure = [difference(r, "shortage_k_days") for r in bridge["rows"]]
        slopes = [-v / 3_650_000 for v in exposure]
        if policy == "fixed":
            for i, effect in zip(seeds, base):
                close(effect, db[i, "base", "dated"]["score_k"] - db[i, "base", "bucket"]["score_k"],
                      "P03 · dựng lại lịch 20 điểm")
        prices = (*FEES, 157.67, 237.14, 237.15)
        sampled = {str(p): stats(x + p*y for x, y in zip(base, slopes)) for p in prices}
        if policy == "full":
            evidence["rounded"] = {k: sampled[k] for k in ("157.67", "237.14", "237.15")}
            evidence["seed4501"] = [base[0], exposure[0]/1_000_000, base[0]+250*slopes[0]]
        scenarios[policy] = dict(
            break_even_bp=-mean(base)/mean(slopes), slope_k_per_bp=mean(slopes),
            extra_peak_k=mean(difference(r, "gap_k") for r in bridge["rows"]),
            posthoc_fieller_bp=fee_limits(base, slopes),
            effect_by_bp={str(k): sampled[str(k)] for k in FEES},
        )
    return dict(phase="reused_development", unit="nghìn đồng trên toàn kỳ", fixed_20bp=fixed,
                posthoc_base=scenarios, primary=fixed["base"]["effect"])


def binomial_tail(misses):
    # Exact probability that a Bin(150, 1/10) variable is at most misses.
    return F(sum(comb(150, j) * 9 ** (150-j) for j in range(misses + 1)), 10**150)


def service(root, evidence):
    prefix = "research/service_level/"
    cohort = load(root, prefix + "cohort.json")
    dev, test = set(cohort["development"]), set(cohort["evaluation"])
    require(len(dev) == 32 and len(test) == 150 and dev.isdisjoint(test), "P13 · mẫu độc lập")
    require(load(root, prefix + "LOCK.json")["selected"] == "premium", "P13 · chọn trước")
    cutoff = F(1, 20 * len(METHODS) * len(DEMAND))
    misses = next(k for k in range(151) if binomial_tail(k) > cutoff) - 1
    evidence["binomial"] = [float(binomial_tail(j)) for j in (misses, misses+1)] + [float(cutoff)]
    prefix_rows = {}
    for r in stream(root, prefix + "evaluation_prefix.csv"):
        add(prefix_rows, (r["scene"], int(r["seed"])), r)
    require(set(prefix_rows) == set(product(DEMAND, test)), "P13 · thiếu cận")
    obs = {}
    for r in stream(root, prefix + "evaluation.csv"):
        scene, seed, method = r["scene"], int(r["seed"]), r["method"]
        d = {k: int(r[k]) for k in (
            "demand_bundles", "served_bundles", "shortage_bundles", "empty_trips", "trips",
            "transport_k", "holding_k", "idle_bundle_days", "shortage_cost_k", "revision_k",
            "terminal_cost_k", "terminal_shortfall_bundles", "operating_k", "full_k",
            "machines_short3", "machine_days_short", "below90",
        )}
        total, served, lost = (d[k + "_bundles"] for k in ("demand", "served", "shortage"))
        require(served + lost == total == int(prefix_rows[scene, seed]["demand"]) and total > 0,
                "P13 · sai cầu")
        rate = F(served, total)
        require(str(rate >= F(98, 100)) == r["met"], "P13 · đạt ngưỡng")
        close(float(r["fill_rate"]), float(rate), "P13 · tỷ lệ", 1e-14)
        require(0 <= d["empty_trips"] <= d["trips"] <= 604, "P13 · chuyến")
        revision = 0 if method in ("periodic", "baseline", "reference") else 300
        holding, transport, terminal = d["idle_bundle_days"], 25*d["trips"], d["terminal_shortfall_bundles"]*12
        operating = revision + holding + transport + 12*lost
        match(d, dict(operating_k=operating, full_k=operating+terminal, terminal_cost_k=terminal,
                      shortage_cost_k=12*lost, holding_k=holding, transport_k=transport,
                      revision_k=revision), "P13 · chi phí")
        add(obs, (scene, seed, method), d | {"ratio": rate})
    require(set(obs) == set(product(DEMAND, test, METHODS)), "P13 · thiếu lịch")
    daily = {}
    for r in stream(root, prefix + "evaluation_days.csv"):
        require(int(r["trials"]) == 150, "P13 · mẫu ngày")
        add(daily, (r["scene"], r["method"], int(r["day"])), int(r["total_lost_bundles"]))
    require(set(daily) == set(product(DEMAND, METHODS, range(14))), "P13 · thiếu ngày")
    by_scene = {}
    for scene in DEMAND:
        def delta(k):
            return [obs[scene, seed, "premium"][k] - obs[scene, seed, "simple"][k] for seed in test]

        methods = {}
        for m in METHODS:
            records = [obs[scene, seed, m] for seed in test]
            rates = sorted(r["ratio"] for r in records)
            met = sum(rate >= F(49, 50) for rate in rates)
            require(sum(daily[scene, m, i] for i in range(14)) ==
                    sum(row["shortage_bundles"] for row in records), "P13 · tổng từng ngày")
            methods[m] = dict(
                operating_k=float(mean(r["operating_k"] for r in records)),
                full_k=float(mean(r["full_k"] for r in records)),
                mean_fill=float(mean(rates)), met=met, eligible=(len(test)-met <= misses),
                through=str(rates[misses]), any_below90=sum(r["below90"] > 0 for r in records),
                any_short3=sum(r["machines_short3"] > 0 for r in records),
            )
        ranked = sorted(methods, key=lambda m: (methods[m]["operating_k"], m))
        frontier = []
        eligible = [m for m in ranked if methods[m]["eligible"]]
        for m in ranked:
            limit = methods[m]["through"]
            if not frontier or F(limit) > F(frontier[-1]["through"]):
                frontier.append(dict(method=m, through=limit))
        bounds = [prefix_rows[scene, seed] for seed in test]
        impossible = {k: sum(int(r[k])*50 > int(r["demand"]) for r in bounds)
                      for k in ("min_lost_free", "min_lost_fixed4", "locked4_lost")}
        by_scene[scene] = dict(
            methods=methods, eligible_count=len(eligible), cheapest_at_98=next(iter(eligible), None),
            premium_minus_simple=stats(delta("operating_k")), impossible=impossible,
            posthoc_frontier=frontier,
        )
        if scene == "shift":
            evidence["components"] = [mean(delta(k)) for k in (
                "transport_k", "holding_k", "shortage_cost_k", "revision_k", "operating_k"
            )]
            evidence["full_delta"] = mean(delta("full_k"))
            # Selection on the realized outcome changes the estimand. Keep it separate.
            subset = [seed for seed in test if min(obs[scene, seed, m]["ratio"]
                                                  for m in ("premium", "simple")) >= F(49, 50)]
            evidence["both_pass"] = (
                len(subset),
                mean(obs[scene, i, "premium"]["operating_k"] - obs[scene, i, "simple"]["operating_k"]
                     for i in subset),
            )
            def total(m, key):
                return sum(obs[scene, seed, m][key] for seed in test)

            evidence["pooled_simple"] = total("simple", "served_bundles") / total("simple", "demand_bundles")
            evidence["both_machine_indicators"] = sum(
                all(obs[scene, i, "premium"][k] > 0 for k in ("below90", "machines_short3"))
                for i in test)
    worst = min(test, key=lambda i: obs["shift", i, "premium"]["ratio"])
    row = obs["shift", worst, "premium"].copy()
    row.update(seed=worst, scene="shift", method="premium", met=True, fill_rate=float(row.pop("ratio")))
    evidence["daily"] = [daily["reversal", "premium", i] / 150 for i in range(14)]
    return dict(
        unit="nghìn đồng / 180 máy / 14 ngày", phase="locked_simulation_evaluation",
        training_n=len(dev), max_misses=misses, scenes=by_scene, worst_shift_premium=row,
        mean_lost_days_7_to_9_reversal_premium=sum(evidence["daily"][7:10]),
        primary=by_scene["shift"]["premium_minus_simple"],
    )


def measure(root=ROOT):
    digests = load(root, "quality/stress_release/sha256_lf.json")
    require(len(digests) == 30, "Phạm vi nguồn")
    for name, expected in digests.items():
        path = (root / name).resolve()
        require(path.is_relative_to(root.resolve()) and lf_hash(path) == expected, name)
    facts = {}
    computed = {k: fn(root, facts) for k, fn in [("P02", menu), ("P03", funding), ("P13", service)]}
    summary = load(root, "quality/stress_release/summary.json")
    match(summary, dict(notice=NOTICE, schema=1, studies=computed), "summary")
    return computed, facts
