"""Recompute the paired comparisons from each seed, with no calls to solve()."""

from __future__ import annotations

from collections import Counter
from hashlib import sha256
import math
import re
import statistics

from .checks import (
    CORE, EXTENDED, IDS, MAIN, NOTICE, PLAN, REPEAT, ROOT, SCALAR, SCORES, SEEDS,
    VALID, command, engine, fields, fingerprint, hashes, match, models, number,
    read, reports, require, smoke, source_hashes,
)
from scipy.special import stdtrit

from .notes import notes
from .archive import ARCHIVE


def paired(values):
    """Two-sided t interval using the inverse Student CDF and sample standard deviation."""
    n = len(values)
    require(n >= 2, "pairs")
    mean = math.fsum(values) / n
    sd = statistics.stdev(values)
    half = float(stdtrit(n - 1, .975)) * sd / math.sqrt(n)
    return dict(n=n, mean=mean, sd=sd, worst=min(values), best=max(values),
                ci95=[mean - half, mean + half], wins=sum(v > 1e-8 for v in values),
                ties=sum(abs(v) <= 1e-8 for v in values), losses=sum(v < -1e-8 for v in values))


def comparison(runs):
    methods = sorted(runs[0]["scores"])
    mean = {k: statistics.fmean(r["scores"][k] for r in runs) for k in methods}
    paired_all = {
        k: paired([r["scores"]["solve"] - r["scores"][k] for r in runs])
        for k in methods if k != "solve"
    }
    best = max(paired_all, key=mean.get)
    primary = paired_all[best]
    if all(d["wins"] == len(runs) for d in paired_all.values()):
        outcome = "BETTER"
    elif primary["losses"] == len(runs):
        outcome = "WORSE"
    elif primary["ties"] == len(runs):
        outcome = "NO_GAIN"
    else:
        outcome = "MIXED"
    return mean, paired_all, best, outcome


def _digest(data):
    return sha256(engine.dump(data)).hexdigest()


def observation(pid, seed, row, cfg, code_hash, methods, labels):
    name = f"{pid}.{seed}"
    fields(row, name, violations=0)
    if pid < "P13":
        details = row["details"]
        inputs = row["input_hash"]
        decisions = row["decision_hashes"]
        timing = row["timing"]
        wall = row["wall_s"]
        fields(row, name, seed=seed, status=details["solve"]["status"], gap=details["solve"]["gap"],
               scores={k: v["kpi"] for k, v in details.items()})
    else:
        meta, details = row["meta"], row["methods"]
        inputs, decisions = meta["data_hash"], meta["decisions"]
        timing, wall = meta["timing_s"], meta["wall_s"]
        fields(row, name, project=pid, disclaimer=NOTICE,
               delta=details["solve"]["kpi"] - details["baseline"]["kpi"], **labels)
        fields(meta, name, project=pid, seed=seed, code_hash=code_hash, n=cfg["n"], params={},
               profile="standard", state="VERIFIED", exit_code=0, mode="holdout", disclaimer=NOTICE,
               as_of=engine.AS_OF.isoformat(), command=command(pid, seed), run_id=str(seed),
               config_hash=_digest(cfg), metrics_hash=_digest({k: v for k, v in row.items() if k != "meta"}),
               validator_hash=_digest(dict(issues={k: [] for k in details}, violations=0)),
               test_report_hash=_digest(dict(passed=True, checks=[
                   "provenance", "feasibility", "forecast", "finite KPI"])))
    require(details.keys() == set(methods), name)
    hashes(decisions, methods, name)
    hashes({"input": inputs}, ["input"], name)
    scores = {}
    for method, card in details.items():
        key = f"{name}.{method}"
        scores[method] = number(card["kpi"], key)
        number(card["objective"], key)
        require(card["status"] in VALID and number(timing[method], key) >= 0, key)
        match(card["runtime_s"], timing[method], key)
    require(number(wall, name) > 0, name)
    result = dict(seed=seed, scores=scores, status=details["solve"]["status"], violations=0,
                  input_hash=inputs, decision_hashes=decisions, wall_s=wall)
    if pid == "P04":
        result["excess_capital"] = number(details["solve"]["excess_capital"], name)
        require(result["excess_capital"] >= 0, name)
    return result


def _check_csv(row, expected, pid):
    for key, value in expected.items():
        name = f"{pid}.csv.{key}"
        if value is None:
            require(row[key] == "", name)
        elif type(value) is float:
            match(float(row[key]), value, name)
        else:
            match(row[key], str(value), name)


def project(pid, row, group):
    core = pid < "P13"
    model, _ = models(pid)
    cfg = engine.config(model, "standard")
    methods = {"baseline", "solve", *getattr(model, "EXTRA", {})}
    signatures = source_hashes(pid)
    version = signatures["code_hash"]
    seeds = SEEDS[:10 if pid <= "P04" else 5]
    evidence = CORE if core else f"reports/extended/{pid}.json"
    reviews = "reports/reviews" if core else "reports/extended/reviews"
    review = f"{reviews}/{pid}/review.json"
    labels = dict(title=model.TITLE, kpi=model.KPI, unit=model.UNIT)
    fields(group, pid, project=pid, code_hash=version, seeds=seeds, params={}, state="VERIFIED",
           profile="standard", disclaimer=NOTICE)
    if core:
        fields(group, pid, mode="holdout", n=cfg["n"], **labels)
    run_id = group["evidence"]
    require(re.fullmatch(r"\d{8}T\d{6}Z_holdout_" + pid + r"_[a-f0-9]{8}", run_id), pid)
    require(len(group["runs"]) == len(seeds), pid)
    runs = [observation(pid, seed, trial, cfg, version, methods, labels)
            for seed, trial in zip(seeds, group["runs"], strict=True)]
    require(len({r["input_hash"] for r in runs}) == len(seeds), f"{pid}.input_hash")
    mean, contrasts, best, outcome = comparison(runs)
    if core:
        match(group["mean"], mean, f"{pid}.means")
    match(group["paired"], contrasts, f"{pid}.paired")
    for r in runs:
        r["delta"] = r["scores"]["solve"] - r["scores"][best]
        r["delta_baseline"] = r["scores"]["solve"] - r["scores"]["baseline"]
    d = contrasts[best]
    lo, hi = d["ci95"]
    expected = dict(project=pid, problem=model.TITLE, assumptions="D", kpi=model.KPI, unit=model.UNIT,
                    n=cfg["n"], seeds=" ".join(map(str, seeds)), pairs=len(seeds),
                    baseline=mean["baseline"], solve=mean["solve"], delta_baseline=contrasts["baseline"]["mean"],
                    comparator=best, comparator_mean=mean[best], delta=d["mean"],
                    delta_pct=100 * d["mean"] / mean[best] if mean[best] > 0 else None,
                    sd=d["sd"], worst=d["worst"], best=d["best"], lower=lo, upper=hi,
                    wins=d["wins"], ties=d["ties"], losses=d["losses"],
                    wall_mean_s=statistics.fmean(r["wall_s"] for r in runs), violations=0,
                    solver=" ".join(sorted({r["status"] for r in runs})), technical="PASS",
                    validation="INDEPENDENT_PASS", outcome=outcome, version=version, run=run_id,
                    review=review, evidence=evidence, notice=NOTICE)
    _check_csv(row, expected, pid)
    require(row["business"].strip() and row["method"].strip(), pid)
    sample = smoke(pid, review, methods, signatures)
    # Keep recorded values after validation, avoiding last-bit differences across scipy builds.
    for key in ("baseline", "solve", "delta_baseline", "delta", "sd", "worst", "best",
                "comparator_mean", "delta_pct", "wall_mean_s"):
        expected[key] = float(row[key]) if row[key] else None
    for key in ("problem", "lower", "upper", "notice", "seeds"):
        del expected[key]
    unit_n, warning, source = notes(pid, runs)
    code = f"projects/{pid}/model.py"
    readme = f"projects/{pid}/README.md"
    for path in (code, readme, source, review, evidence):
        require((ROOT / path).is_file(), path)
    return dict(**expected, title=model.TITLE, n_unit=unit_n, method=row["method"], seeds=seeds,
                ci95=[float(row["lower"]), float(row["upper"])], code=code, readme=readme,
                command=" ".join(command(pid, seeds[0])), sample=sample, level="S+R" if pid in SCALAR else "S",
                warning=warning, warning_path=source, means=group["mean"] if core else mean,
                paired=group["paired"], runs=runs)


def reconcile(projects, document):
    """Join by project, seed and policy, never by row position or by seed alone."""
    fields(document, SCORES, notice=NOTICE)
    wanted = {(p["project"], r["seed"], k): v for p in projects if p["project"] in SCALAR
              for r in p["runs"] for k, v in r["scores"].items()}
    expected = len(wanted)
    for entry in document["checks"]:
        key = (entry["project"], entry["seed"], entry["policy"])
        require(type(key[1]) is int and key in wanted, f"{SCORES}.{key}")
        kpi = wanted.pop(key)
        actual = number(entry["recomputed"], key)
        require(entry["reported"] == kpi and entry["error"] == abs(actual - kpi)
                and entry["error"] <= 1e-7, f"{SCORES}.{key}")
        for field in ("terms", "decisions"):
            require(type(entry[field]) is int and entry[field] >= 0, f"{SCORES}.{key}.{field}")
        if key[0] != "P03":
            require(entry["terms"] == entry["decisions"], key)
    require(not wanted, SCORES)
    return expected


def repeats(projects, document):
    pairs = sum(p["pairs"] for p in projects)
    decisions = sum(len(r["scores"]) for p in projects for r in p["runs"])
    fields(document, REPEAT, disclaimer=NOTICE, scenarios=pairs, decisions=decisions,
           differences=[], max_absolute_difference=0)
    require(len(document["projects"]) == len(projects), REPEAT)
    for p, record in zip(projects, document["projects"], strict=True):
        pid = p["project"]
        fields(record, REPEAT, project=pid, code_hash=p["version"], scenarios=p["pairs"],
               decisions=sum(len(r["scores"]) for r in p["runs"]), original=p["run"])
        require(record["repeated"] != p["run"] and
                re.fullmatch(r"\d{8}T\d{6}Z_holdout_" + pid + r"_[a-f0-9]{8}", record["repeated"]),
                f"{pid}.repeated")
    return pairs, decisions


def build():
    rows = reports()
    data = read(CORE)
    plan = read(PLAN)
    fields(plan, PLAN, holdout_seeds=SEEDS, core=10, ordinary=5, as_of=engine.AS_OF.isoformat())
    require(not set(plan["seeds"]).intersection(SEEDS), PLAN)
    fields(data, CORE, plan=plan, state="VERIFIED", notice=NOTICE)
    require(set(IDS[:12]) == data["projects"].keys() == data["freeze"].keys(), CORE)
    projects = []
    for pid, row in rows.items():
        if pid < "P13":
            group = data["projects"][pid]
            fields(group, pid, code_hash=data["freeze"][pid])
        else:
            group = read(f"reports/extended/{pid}.json")
        projects.append(project(pid, row, group))
    pairs, decisions = repeats(projects, read(REPEAT))
    scalar = reconcile(projects, read(SCORES))
    held = sum(r["violations"] for p in projects for r in p["runs"])
    sources = {CORE, EXTENDED, MAIN, PLAN, REPEAT, SCORES,
               *(p["review"] for p in projects), *(p["evidence"] for p in projects)}
    summary = dict(projects=len(projects), pairs=pairs, decisions=decisions, violations=held,
                   positive=sum(p["delta"] > 1e-8 for p in projects),
                   zero=sum(abs(p["delta"]) <= 1e-8 for p in projects),
                   negative=sum(p["delta"] < -1e-8 for p in projects),
                   outcomes=dict(Counter(p["outcome"] for p in projects)),
                   scalar_checks=scalar,
                   sample_decisions=sum(p["sample"]["decisions"] for p in projects),
                   sample_tests=sum(p["sample"]["tests"] for p in projects))
    return dict(notice=NOTICE, scope="P01–P16 · standard · ngoại kiểm gốc",
                summary=summary, archive=ARCHIVE, sources_sha256_lf={s: fingerprint(s) for s in sorted(sources)},
                projects=projects)
