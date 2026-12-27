"""Independent ledger review. Read committed evidence only, never invoke the optimizer."""
from __future__ import annotations

import json
import math
from math import fsum

from .evidence import (COMMIT, PROJECTS, NOTICE, AS_OF, ANCHORS,
                      series, load_case, same, require, integer, finite)
from .economics import p01, p07, p13, close
from . import mix

SCORERS = {"P01": p01, "P07": p07, "P13": p13}


def mean(v):
    x = list(v)
    return fsum(x) / len(x)


def t95(n):
    """Integrate Student by x=sqrt(df)*tan(theta), leaving cos(theta)**(df-1)."""
    require(integer(n, 2, 100), "t sample size")
    def integral(m, theta):
        if m == 0:
            return theta
        if m == 1:
            return math.sin(theta)
        return (math.sin(theta) * math.cos(theta)**(m - 1) + (m - 1) * integral(m - 2, theta)) / m
    lo, hi = 0.0, math.pi / 2
    target = 0.95 * integral(n - 2, hi)
    for _ in range(60):
        x = (lo + hi) / 2
        if integral(n - 2, x) < target:
            lo = x
        else:
            hi = x
    return math.sqrt(n - 1) * math.tan((lo + hi) / 2)


def paired(d):
    n = len(d)
    require(n >= 2 and all(map(finite, d)), "paired inputs")
    avg = mean(d)
    sd = math.sqrt(fsum((x - avg)**2 for x in d) / (n - 1))
    width = t95(n) * sd / math.sqrt(n)
    return dict(n=n, mean=avg, sd=sd, worst=min(d), best=max(d), ci95=[avg - width, avg + width],
                wins=sum(x > 1e-8 for x in d), ties=sum(abs(x) <= 1e-8 for x in d),
                losses=sum(x < -1e-8 for x in d))


def assert_metrics(calculated, extra, saved):
    require(set(calculated) <= set(saved), "metric coverage")
    same(set(saved) - set(calculated), {"bound", "gap", "runtime_s", "status"}, "method fields")
    errors = {}
    for k, v in calculated.items():
        answer = saved[k]
        if isinstance(v, float):
            tol = 1e-12 if k in ("late_pct", "peak_load_pct", "fill_rate", "forecast_mae", "constant_mae") else 1e-8
            errors[k] = close(v, answer, k, tol)
        else:
            same(v, answer, k)
            errors[k] = 0.0
    same(extra["native_order_k"], saved["kpi"], "original summation KPI")
    return errors


def inspect_case(p, r, j, root, partitions):
    case = load_case(root, p, r, j)
    checks, proof = SCORERS[p](case)
    same(set(checks), set(r["methods"]), "method coverage")
    rec = {}
    for method, (metrics, extra) in checks.items():
        saved = case["ledger"]["methods"][method]
        errors = assert_metrics(metrics, extra, saved)
        rec[method] = dict(**metrics, **extra, published_k=saved["kpi"],
                         status=saved["status"], reported_bound_k=saved["bound"], reported_gap=saved["gap"],
                         discrepancies={k: v for k, v in errors.items() if v != 0}, metric_count=len(errors))
    if p == "P01":
        partitions.append(mix.analyze(case, rec))
    delta = {k: rec["solve"]["kpi"] - rec[k]["kpi"] for k in rec if k != "solve"}
    for k, v in delta.items():
        close(v, rec["solve"]["published_k"] - rec[k]["published_k"], "paired case")
    return dict(seed=case["seed"], input_sha256=case["input_sha256"],
                decision_sha256=case["decision_sha256"], ledger_sha256=case["ledger_sha256"],
                proof=proof, methods=rec, paired_delta_k=delta)


def summary(p, r, rows):
    """Recalculate all means, both comparators, every paired quantity and CSV field in scope."""
    entry = r["entry"]
    spec = r["spec"]
    n = len(rows)
    require(n == len(r["spec"]["runs"]), "partial cohort")
    same([row["seed"] for row in rows], r["spec"]["seeds"], "seed cohort")
    refs = r["methods"][:-1]
    means = {k: mean(row["methods"][k]["kpi"] for row in rows) for k in r["methods"]}
    deltas = {k: paired([row["paired_delta_k"][k] for row in rows]) for k in refs}
    best = max(refs, key=means.get)
    same(best, PROJECTS[p][4], "strong comparator")
    primary = deltas[best]
    if all(record["wins"] == n for record in deltas.values()):
        label = "BETTER"
    elif primary["losses"] == n:
        label = "WORSE"
    elif primary["ties"] == n:
        label = "NO_GAIN"
    else:
        label = "MIXED"
    statuses = {row["methods"]["solve"]["status"] for row in rows}
    same(len(statuses), 1, "homogeneous solve status")
    values = dict(pairs=n, baseline=means["baseline"], solve=means["solve"],
                comparator_mean=means[best], delta_baseline=deltas["baseline"]["mean"],
                delta=primary["mean"], delta_pct=100 * primary["mean"] / means[best] if means[best] > 0 else None,
                sd=primary["sd"], worst=primary["worst"], best=primary["best"], wins=primary["wins"],
                ties=primary["ties"], losses=primary["losses"], violations=0,
                lower=primary["ci95"][0], upper=primary["ci95"][1],
                wall_mean_s=mean(row["wall_s"] for row in entry["runs"]))
    diff = []
    ci_diff = []
    implied_t_diff = []
    for k, v in means.items():
        diff.append(close(v, entry["means"][k], "index mean"))
        if p != "P13":
            diff.append(close(v, spec["mean"][k], "archived mean"))
    same(set(spec["paired"]), set(refs), "paired comparator names")
    for k, record in deltas.items():
        saved = spec["paired"][k]
        require(set(saved) == set(record), "paired fields")
        for field, v in record.items():
            if field == "ci95":
                ci = saved[field]
                require(isinstance(ci, list) and len(ci) == 2 and ci[0] < ci[1], "interval")
                for a, b in zip(v, ci, strict=True):
                    # Compare the implied dimensionless t quantile, independently of currency units.
                    implied = abs(b - saved["mean"]) * math.sqrt(n) / saved["sd"]
                    implied_t_diff.append(close(implied, t95(n), "critical t", 2e-10))
                    ci_diff.append(close(a, b, "CI", 2e-10 * record["sd"] / math.sqrt(n) + 2e-9))
            elif field in ("n", "wins", "losses", "ties"):
                same(v, saved[field], "paired " + field)
            else:
                diff.append(close(v, saved[field], "paired " + field))
    same(entry["ci95"], spec["paired"][best]["ci95"], "index interval")
    for field, v in values.items():
        if field in ("lower", "upper"):
            continue
        if field in ("pairs", "wins", "ties", "losses", "violations") or v is None:
            same(v, entry[field], "index " + field)
        else:
            diff.append(close(v, entry[field], "index " + field))
    same(label, entry["outcome"], "index outcome")
    status = next(iter(statuses))
    same(status, entry["solver"], "index status")
    table_values = dict(entry, lower=entry["ci95"][0], upper=entry["ci95"][1])
    for idx, table in enumerate(r["tables"]):
        missing = {"pairs", "best", "delta_baseline"} if idx == 1 and p == "P13" else set()
        same(set(values) - table.keys(), missing, "CSV coverage")
        for k in values.keys() - missing:
            anchor = table_values[k]
            if anchor is None:
                require(table[k] == "", "percent must be omitted")
            else:
                same(float(table[k]), float(anchor), "CSV crosswalk " + k)
        same(table["solver"], status, "CSV status")
        same(table["outcome"], label, "CSV outcome")
        same(table["kpi"], entry["kpi"], "KPI label")
    metrics = [m for x in rows for m in x["methods"].values()]
    return dict(pairs=n, published_status=status, unit=entry["unit"], n=entry["n"], n_unit=entry["n_unit"],
                comparator=best, means_k=means, paired_k=deltas, outcome=label, delta_pct=values["delta_pct"],
                t95=t95(n), ledger_fields=sum(m["metric_count"] for m in metrics),
                max_kpi_error_k=max(abs(m["kpi"] - m["published_k"]) for m in metrics),
                max_aggregates_error=max(diff), max_student_endpoint_error_k=max(ci_diff),
                max_critical_t_error=max(implied_t_diff), matched_in_original_order=len(metrics),
                csv_count=len(r["tables"]), violations=0)


def reading(p, rows):
    """Descriptive comparisons of the same stored actions after scoring. No policy selection."""
    other = PROJECTS[p][4]
    methods = [x["methods"] for x in rows]
    def total(method, field):
        return sum(m[method][field] for m in methods)
    def shifts(key, ref=other):
        return [m["solve"][key] - m[ref][key] for m in methods]
    def split(fields):
        return {k: mean(shifts(k)) for k in fields}
    if p == "P01":
        count = {}
        for m in ("solve", "greedy", "baseline"):
            a, b = total(m, "harmful"), total(m, "contacts")
            count[m] = dict(contacts=b, changed_for_worse=a, affected_pct=100 * a / b,
                          negative_net_contacts=total(m, "negative_net_contacts"))
        proof = [x["proof"]["dual"] for x in rows]
        bounds = {}
        for key in ("binary", "exact_vnd"):
            bounds[key] = dict(below_dual_count=sum(q[key]["reported_below_dual"] for q in proof),
                             max_excess_k=max(q[key]["excess_over_reported_k"] for q in proof),
                             max_optimality_gap_k=max(q[key]["optimality_gap_at_most_k"] for q in proof))
        return dict(counts=count, offer_count=sum(q["offers"] for q in proof),
                    cases_with_more_decreased_responses=sum(x > 0 for x in shifts("harmful")),
                    average_delta=split(["contacts", "gross_k", "fees_k", "expected_gifts_k", "loss_k", "shift_k"]),
                    forecast_bounds=bounds)
    if p == "P07":
        gross = shifts("gross_k")
        fewer = -sum(shifts("switches"))
        require(fewer > 0, "aggregate switches")
        return dict(average_delta=split(["gross_k", "switch_cost_k", "switches", "served", "queued",
                                       "late_count", "served_after_due"]),
                    gross_delta_k=gross, served_delta=shifts("served"),
                    served_after_due_delta=shifts("served_after_due"), late_count_delta=shifts("late_count"),
                    cases_with_lower_gross=sum(x < 0 for x in gross), avoided_switches=fewer,
                    break_even_fixed_plans_k_per_switch=-fsum(gross) / fewer)
    op = shifts("operating_cost_k")
    delta = split(["transport_k", "holding_k", "shortage_cost_k", "terminal_cost_k", "operating_cost_k",
                 "empty_trips", "shortage_bundles", "terminal_shortfall_bundles"])
    return dict(average_delta=delta, added_operating_costs_k=op,
                average_fee_to_break_even_ex_terminal_k_per_bundle=-delta["holding_k"] / delta["shortage_bundles"],
                fill_rate_delta_pp=[100 * x for x in shifts("fill_rate")],
                fill_rate_delta_vs_baseline_pp=[100 * x for x in shifts("fill_rate", "baseline")],
                cases_with_lower_operating_cost=sum(x < 0 for x in op),
                empty_trips={k: total(k, "empty_trips") for k in methods[0]})


def evaluate(records, root):
    projects = {}
    partitions = []
    for p, r in records.items():
        series(root, p, r)
        rows = [inspect_case(p, r, j, root, partitions) for j in range(len(r["spec"]["seeds"]))]
        projects[p] = dict(run=PROJECTS[p][0], source_sha256=r["spec"]["code_hash"],
                         config_sha256=r["config_sha"], summary=summary(p, r, rows),
                         descriptive_only=reading(p, rows), cases=rows)
    require(len(projects) == 3, "project count")
    result = dict(notice=NOTICE, source_commit=COMMIT, cutoff=AS_OF, evidence_sha256=ANCHORS,
                profile="standard", pairs=sum(len(x["cases"]) for x in projects.values()),
                total_published_pairs=100, schedules=sum(x["summary"]["matched_in_original_order"]
                                                       for x in projects.values()),
                ledger_fields=sum(x["summary"]["ledger_fields"] for x in projects.values()), projects=projects)
    return result, mix.report(partitions)


def encode(result):
    return (json.dumps(result, ensure_ascii=False, allow_nan=False, sort_keys=True, indent=2) + "\n").encode()
