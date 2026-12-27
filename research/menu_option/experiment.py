"""Generate and verify reproducible, development-only RDL-52 results."""

from __future__ import annotations

import argparse
from collections import Counter
import csv
from dataclasses import asdict
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
from statistics import fmean, median, stdev

from scipy.stats import t

from pilots.pricing.design import NOTICE
from . import audit
from .decision import SIZES, plan
from .evaluate import CONDITIONS, outcomes
from .market import SCENES, SEEDS, generate, history_ids, learn, sample_path

ROOT = Path(__file__).resolve().parent
PROTOCOL = "dab912565bcd3fdc5d6cc0715b8ef03e482729c459454e184399d34a45ce165b"
METHODS = (*audit.METHODS, "perfect")
METRICS = ("score", "m", "fee", "gross", "delay", "open", "loss_open", "loss_net",
           "missed", "gap", "path")


def protocol_check():
    raw = (ROOT / "PROTOCOL.md").read_text(encoding="utf-8")
    audit.require(sha256(raw.encode()).hexdigest() == PROTOCOL, "Protocol changed after lock")


def compact(actions):
    """Encode every integer count from zero through m in non-overlapping intervals."""
    runs = []
    for k, code in enumerate(actions):
        if runs and runs[-1][2] == code:
            runs[-1][1] = k
        else:
            runs.append([k, k, code])
    audit.require([c for start, stop, c in runs for _ in range(start, stop+1)] == actions,
                  "Invalid rule encoding")
    return runs


def seal(fold, seed, target, history, policy):
    evidence = dict(
        fold=fold, seed=seed, target_hash=target.fingerprint,
        training_hashes=[b.known.fingerprint for b in history], terms=asdict(policy.terms),
        menu_by_k={name: compact(r.menu_codes()) for name, r in policy.rules.items()},
    )
    h = sha256(json.dumps(evidence, sort_keys=True, allow_nan=False).encode()).hexdigest()
    return dict(**evidence, table_hash=h)


def sample_summary(values, interval):
    n = len(values)
    avg = fmean(values)
    sd = stdev(values)
    delta = float(t.ppf(.975, n-1)) * sd/n**.5
    wins = sum(x > 1e-8 for x in values)
    losses = sum(x < -1e-8 for x in values)
    ci = [avg - delta, avg + delta] if interval and sd > 1e-8 else None
    return dict(n=n, mean=avg, sd=sd, worst=min(values), median=median(values),
                best=max(values), wins=wins, ties=n-wins-losses, losses=losses, ci95=ci)


def paired(records, seeds, name, reference, scene, *, interval, metric="score"):
    values = []
    for i in seeds:
        scenes = SCENES if scene == "equal" else (scene,)
        diffs = [records[i, s, name][metric] - records[i, s, reference][metric] for s in scenes]
        values.append(fmean(diffs))
    return sample_summary(values, interval)


def averages(rows, keys):
    return {key: fmean(r[key] for r in rows) for key in keys}


def summarize(scores, budgets, fold):
    seeds = sorted({r["seed"] for r in scores})
    data = {(r["seed"], r["scene"], r["method"]): r for r in scores}
    audit.require(len(scores) == len(data) == len(seeds)*3*len(METHODS), "Bad score set")
    summary = {}
    for scene in (*SCENES, "equal"):
        rows = [r for r in scores if scene in ("equal", r["scene"])]
        methods = {m: averages([r for r in rows if r["method"] == m], METRICS)
                   for m in METHODS}
        comparisons = {}
        for a, b in (("option", "immediate"), ("option", "nominal"), ("option", "none"),
                     ("trial48", "blind48"), ("trial48", "screen48"), ("screen48", "blind48")):
            comparisons[a + "_minus_" + b] = paired(data, seeds, a, b, scene, interval=fold=="split")
        summary[scene] = dict(methods=methods, paired=comparisons)
    plan_cols = ("immediate", "evpi", "gross", "evsi", "delay", "fee", "net", "gain",
                 "hold_break_even")
    forecast = {str(m): averages([r for r in budgets if r["m"] == m], plan_cols)
                for m in SIZES[1:]}
    choices = Counter(str(data[s, "base", "option"]["m"]) for s in seeds)
    predicted = fmean(r["gain"] for r in budgets if r["selected"])
    return dict(seeds=seeds, choices=dict(choices), plan=forecast, forecast_gain=predicted,
                scenes=summary)


def sensitivity(label, scores, selected_sizes):
    seeds = SEEDS[18:]
    data = {(r["seed"], r["scene"], r["method"]): r for r in scores}
    spec = CONDITIONS[label]
    rows = []
    for scene in (*SCENES, "equal"):
        delta = paired(data, seeds, "option", "immediate", scene, interval=True)
        by_method = {}
        for m in ("option", "immediate", "trial48", "screen48", "blind48"):
            subset = [r for r in scores if scene in ("equal", r["scene"]) and r["method"] == m]
            by_method[m] = fmean(r["score"] for r in subset)
            if m == "option":
                risk = averages(subset, ("m", "fee", "open", "loss_open", "loss_net", "missed", "gap"))
        ci = delta["ci95"] or [None, None]
        counts = {f"n_{m}": selected_sizes.count(m) for m in SIZES}
        rows.append(dict(setting=label, scene=scene, **asdict(spec.terms),
                         actual_error=spec.actual_error, swap=spec.swap, **counts, **by_method,
                         **risk, gain=delta["mean"], lo95=ci[0], hi95=ci[1], wins=delta["wins"],
                         ties=delta["ties"], losses=delta["losses"], worst=delta["worst"]))
    return rows


def serializable(obj):
    if type(obj) is dict:
        return {k: serializable(x) for k, x in obj.items()}
    if type(obj) is list:
        return [serializable(x) for x in obj]
    if type(obj) is float:
        y = round(obj, 8)
        return 0. if y == 0 else y
    return obj


def to_csv(rows):
    out = StringIO()
    fields = [*rows[0], "notice"]
    writer = csv.DictWriter(out, fieldnames=fields, lineterminator="\n")
    writer.writeheader()
    for r in rows:
        writer.writerow(dict(**serializable(r), notice=NOTICE))
    return out.getvalue()


def to_json(obj):
    return json.dumps(serializable(obj), indent=2, ensure_ascii=False, allow_nan=False) + "\n"


def experiment():
    protocol_check()
    pool = {i: generate(i) for i in SEEDS}
    for i, batch in pool.items():
        audit.check_market(i, batch)
    schedules, scores, forecasts, changes = [], [], [], []
    results = dict(notice=NOTICE, protocol_sha256=PROTOCOL, unit="nghìn đồng / 12 tháng / 1.000 hồ sơ",
                   split={}, oof={})
    checks = dict(markets=4*len(pool), cashflows=1872*4*len(pool), priors=0,
                  policies=0, conditions=0, scores=0)
    for fold in ("split", "oof"):
        settings = tuple(CONDITIONS) if fold == "split" else ("default",)
        rows = {name: [] for name in settings}
        sizes = {name: [] for name in settings}
        for i in SEEDS[18:] if fold == "split" else SEEDS:
            target = pool[i].known
            history = tuple(pool[j] for j in history_ids(fold, i))
            prior = learn(target, history)
            audit.check_training(fold, i, pool, prior)
            checks["priors"] += 1
            # Stage 1. No target outcomes, realized pilot or path enter plan().
            frozen = {}
            for label in settings:
                terms = CONDITIONS[label].terms
                if terms not in frozen:
                    policy = plan(prior, target.nominal.values, terms)
                    audit.check_plan(prior, target.nominal.values, policy, terms)
                    frozen[terms] = policy
                    checks["policies"] += 1
            base = frozen[CONDITIONS["default"].terms]
            sealed = seal(fold, i, target, history, base)
            schedules.append(sealed)
            selected = base.rules["option"].m
            for m in SIZES:
                forecasts.append(dict(fold=fold, seed=i, selected=selected==m, **base.budget(m)))
            # Stage 2. Identical rules for all three shocks. Only realized K is observed.
            states = pool[i].outcomes
            path = sample_path(i)
            audit.check_path(i, path)
            for label in settings:
                cfg = CONDITIONS[label]
                fixed = frozen[cfg.terms]
                sizes[label].append(fixed.rules["option"].m)
                raw = list(outcomes(fixed, states, cfg, path))
                audit.check_scores(fixed, states, cfg, path, raw)
                checks["conditions"] += 1
                checks["scores"] += len(raw)
                rows[label].extend(dict(fold=fold, seed=i, **r) for r in raw)
            audit.require(sealed == seal(fold, i, target, history, base), "Plan changed after scoring")
        scores.extend(rows["default"])
        results[fold] = summarize(rows["default"], [r for r in forecasts if r["fold"] == fold], fold)
        if fold == "split":
            for label in settings:
                changes.extend(sensitivity(label, rows[label], sizes[label]))
    results["checked"] = checks
    return {
        "summary.json": to_json(results),
        "tables.json": to_json(dict(notice=NOTICE, codes="P02 menu id or -1 if no launch",
                                    ranges=["from_k", "through_k", "menu_id"], records=schedules)),
        "scores.csv": to_csv(scores), "planning.csv": to_csv(forecasts),
        "sensitivity.csv": to_csv(changes),
    }


def main():
    parser = argparse.ArgumentParser(description=NOTICE)
    task = parser.add_mutually_exclusive_group(required=True)
    task.add_argument("--write", action="store_true", help="Regenerate local evidence")
    task.add_argument("--check", action="store_true", help="Recompute and compare, without writing")
    args = parser.parse_args()
    files = experiment()
    for name, data in files.items():
        target = ROOT / name
        if args.write:
            target.write_text(data, encoding="utf-8", newline="\n")
        if target.read_text(encoding="utf-8") != data:
            raise RuntimeError(f"Evidence differs: {name}")
    summary = json.loads(files["summary.json"])
    print(NOTICE)
    print(summary["checked"])
    for fold in ("split", "oof"):
        r = summary[fold]
        print(fold, r["choices"], r["scenes"]["equal"]["paired"]["option_minus_immediate"])


if __name__ == "__main__":
    main()
