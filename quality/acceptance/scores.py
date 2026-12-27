"""Rebuild every published score pair. Compare raw Python numbers, not rounded UI text."""

from fractions import Fraction
from math import fsum, sqrt
import re

from .records import NOTICE, CORE, EXT, VALID, fields, finite, match, need, sha_string

# SciPy 1.15.3 two-sided t quantiles used in the archived 3.10.7 report, indexed by n.
CRITICAL = {5: 2.7764451051977987, 10: 2.2621571628540993}
TIE = 1e-8


def mean(values):
    return fsum(values) / len(values)


def stats(values):
    n = len(values)
    need(n in CRITICAL and all(finite(x) for x in values), "Dãy chênh lệch")
    rational = [Fraction(x) for x in values]
    center = sum(rational) / n
    variance = sum((x - center)**2 for x in rational) / (n - 1)
    # Round the variance to double first, matching CPython 3.10's two rounding steps.
    sd = sqrt(float(variance))
    avg = mean(values)
    half = CRITICAL[n] * sd / sqrt(n)
    return dict(n=n, mean=avg, sd=sd, worst=min(values), best=max(values),
                ci95=[avg - half, avg + half], wins=sum(x > TIE for x in values),
                ties=sum(abs(x) <= TIE for x in values), losses=sum(x < -TIE for x in values))


def contrasts(scores, extended=False):
    methods = list(scores[0])
    controls = [k for k in methods if k != "solve"]
    means = {k: mean([s[k] for s in scores]) for k in methods}
    paired = {k: stats([s["solve"] - s[k] for s in scores]) for k in controls}
    # P01–12 sort ties alphabetically. P13–16 use the first control in the series.
    fixed = max(controls if extended else sorted(controls), key=means.get)
    best = [max(controls, key=s.get) for s in scores]
    variable = stats([s["solve"] - s[k] for s, k in zip(scores, best)])
    outcome = ("BETTER" if all(x["wins"] == len(scores) for x in paired.values()) else
               "WORSE" if paired[fixed]["losses"] == len(scores) else
               "NO_GAIN" if paired[fixed]["ties"] == len(scores) else "MIXED")
    return means, paired, fixed, best, variable, outcome


def run_id(value, pid):
    need(type(value) is str and re.fullmatch(rf"\d{{8}}T\d{{6}}Z_holdout_{pid}_[0-9a-f]{{8}}",
                                              value, flags=re.ASCII),
         f"{pid} · mã lượt đánh giá")


def manifest(meta, model, version, seed, plan):
    p = model["project"]
    entry = "extended.py" if p in EXT else "lab.py"
    fields(meta, f"{p}/{seed} · biên nhận", project=p, seed=seed, run_id=str(seed),
           profile="standard", mode="holdout", state="VERIFIED", exit_code=0, n=model["n"],
           as_of=plan["as_of"], disclaimer=NOTICE, code_hash=version,
           command=["python", entry, "run", p, "--profile", "standard", "--seed", str(seed)])
    fields(meta["resources"], p, threads_requested=1)
    if p in CORE:
        fields(meta, p, methods=model["methods"])
    else:
        fields(meta, p, params={})
    for f in ("config", "data", "metrics", "validator", "test_report"):
        need(sha_string(meta[f + "_hash"]), f"{p}/{seed} · dấu {f}")
    need(finite(meta["cpu_s"]) and meta["cpu_s"] >= 0, f"{p}/{seed} · CPU")


def measures(label, details, methods, timing):
    match(list(details), methods, f"{label} · tập phương pháp")
    need({"generate", "write", "validate", "evaluate", *methods} <= set(timing)
         and all(finite(v) and v >= 0 for v in timing.values()), f"{label} · thời gian")
    for k, q in details.items():
        need(q["status"] in VALID and finite(q["kpi"]) and finite(q["objective"]),
             f"{label} · điểm hoặc trạng thái {k}")
        fields(q, f"{label} · {k}", runtime_s=timing[k])
    return {k: details[k]["kpi"] for k in methods}


def observation(model, review, seed, plan, r):
    p, methods = model["project"], model["methods"]
    label = f"{p}/{seed}"
    fields(r, label, violations=0)
    if p in EXT:
        meta = r["meta"]
        manifest(meta, model, review["version"], seed, plan)
        details, timing = r["methods"], meta["timing_s"]
        hashes, input_hash = meta["decisions"], meta["data_hash"]
        wall, peak = meta["wall_s"], meta["resources"]["process_peak_MiB"]
        fields(r, label, project=p, title=model["title"], unit=model["unit"],
               kpi=model["kpi"], disclaimer=NOTICE)
    else:
        details, timing = r["details"], r["timing"]
        hashes, input_hash = r["decision_hashes"], r["input_hash"]
        wall, peak = r["wall_s"], r["peak_MiB"]
        fields(r, label, seed=seed, gap=details["solve"]["gap"], status=details["solve"]["status"])
    scores = measures(label, details, methods, timing)
    if p in CORE:
        fields(r, label, scores=scores)
    else:
        fields(r, label, delta=scores["solve"] - scores["baseline"])
    need(all(finite(v) and v > 0 for v in [wall, peak]), f"{label} · giây, RAM")
    match(list(hashes), methods, f"{label} · dấu quyết định")
    need(all(sha_string(v) for v in [input_hash, *hashes.values()]), f"{label} · dấu lưu trữ")
    return scores, wall, details["solve"]["status"]


def study(model, review, plan, group, comparison):
    p = model["project"]
    seeds = plan["holdout_seeds"][:10 if p in CORE[:4] else 5]
    evidence = f"reports/extended/{p}.json" if p in EXT else "reports/evaluation.json"
    fields(group, p, project=p, params={}, state="VERIFIED", code_hash=review["version"],
           seeds=seeds, profile="standard", disclaimer=NOTICE)
    run_id(group["evidence"], p)
    need(len(group["runs"]) == len(seeds), f"{p} · số lượt")
    if p in CORE:
        fields(group, p, title=model["title"], n=model["n"], kpi=model["kpi"],
               unit=model["unit"], mode="holdout")
    trials = [observation(model, review, s, plan, r) for s, r in zip(seeds, group["runs"])]
    scores = [x[0] for x in trials]
    means, paired, key, best, variable, outcome = contrasts(scores, p in EXT)
    if p in CORE:
        match(group["mean"], means, f"{p} · trung bình")
    match(list(group["paired"]), list(paired), f"{p} · thứ tự đối chứng")
    for k, spec in paired.items():
        fields(group["paired"][k], f"{p} · các cặp với {k}", **spec)
        match(group["paired"][k], spec, f"{p} · các trường của {k}")
    fields(comparison, f"docs/catalog.json · {p}", pid=p, title=model["title"], kpi=model["kpi"],
           unit=model["unit"], n=model["n"], scores=scores, seeds=seeds, mean=means, paired=paired)
    d = paired[key]
    row = dict(project=p, problem=model["title"], assumptions="D", n=model["n"],
               seeds=" ".join(map(str, seeds)), pairs=len(seeds), kpi=model["kpi"], unit=model["unit"],
               baseline=means["baseline"], solve=means["solve"], delta_baseline=paired["baseline"]["mean"],
               comparator=key, comparator_mean=means[key], delta=d["mean"],
               delta_pct=100 * d["mean"] / means[key] if means[key] > 0 else "",
               sd=d["sd"], worst=d["worst"], best=d["best"], lower=d["ci95"][0], upper=d["ci95"][1],
               wins=d["wins"], ties=d["ties"], losses=d["losses"], violations=0,
               wall_mean_s=mean([x[1] for x in trials]), solver=" ".join(sorted({x[2] for x in trials})),
               technical="PASS", validation="INDEPENDENT_PASS", outcome=outcome,
               version=review["version"], run=group["evidence"], review=review["review"],
               evidence=evidence, notice=NOTICE)
    per_seed = [dict(seed=seed, comparator=chosen, scores=s,
                     delta_vs_baseline=s["solve"] - s["baseline"],
                     delta_vs_fixed=s["solve"] - s[key], delta_vs_best_each=s["solve"] - s[chosen])
                for seed, s, chosen in zip(seeds, scores, best)]
    result = dict(project=p, title=model["title"], kpi=model["kpi"], unit=model["unit"],
                  profile="standard", n=model["n"], pairs=len(seeds), version=review["version"],
                  evidence=evidence, review=review["review"], original=group["evidence"],
                  checks=review["passed"], attachments=review["attached"], comparator_fixed=key,
                  mean_scores=means, delta_vs_baseline=paired["baseline"], delta_vs_fixed=d,
                  delta_vs_best_each=variable, outcome=outcome, runs=per_seed)
    return row, result
