"""Read-only synthetic design probe. Returns aggregate results, never recommendations."""
import argparse
from hashlib import sha256
import json
from math import floor
from pathlib import Path
from statistics import fmean, stdev

import numpy as np
from scipy.stats import t
from threadpoolctl import threadpool_limits

from pilots.reserves import api, verify
from pilots.reserves.contract import CASES, N, NOTICE
from studies.capital import api as old
from .design import CAL, EVAL, IDS, TOL, choose, cutoff, loss_matrix, solve_grid

DEV = range(4201, 4231)
FILE = Path(__file__).with_name("development.json")


def tail(values, fraction=.05):
    arr = np.sort(values)[::-1]
    size = len(arr)*fraction
    k = floor(size)
    return float((arr[:k].sum() + (size-k)*arr[k])/size)


def shocks(seed, role, *, envelope=False):
    if type(seed) is not int or seed not in DEV or role not in (1, 2):
        raise ValueError("development only")
    m = CAL if role == 1 else EVAL
    rng = np.random.default_rng(np.random.SeedSequence([seed, 100, role]))
    common = rng.standard_normal((m, 1))
    raw = rng.normal(-.27**2/2, .27, (m, N))
    hot = rng.integers(0, 4, m)
    drift = np.maximum(.095*common, .15*common) if envelope else .095*common
    return np.clip(np.exp(raw + drift), .3, 2.), hot, (
        np.clip(np.exp(raw + .15*common), .3, 2.) if role == 2 else None)


def diagnose(data, js, demand, hot, wider):
    losses = loss_matrix(data, js, demand)
    taken = losses[np.arange(len(hot)), hot]
    worst = losses.max(axis=1)
    return dict(union=int((worst > TOL).sum()), one=int((taken > TOL).sum()),
                wider=int((loss_matrix(data, js, wider).max(axis=1) > TOL).sum()),
                mean_shortfall=float(worst.mean()), es95=tail(worst))


def probe(seed, *, followup=False):
    if type(seed) is not int or seed not in DEV:
        raise ValueError("development only")
    public, hidden = old.make_world(N, seed)
    data = old.model.generate(public, {})
    nominal, _, legacy, status, _ = api.plan(data)
    if set(status.values()) != {"FEASIBLE"}:
        raise RuntimeError("legacy planner failure")
    fallback, paths = solve_grid(data)
    selected, trace = choose(data, fallback, paths, shocks(seed, 1)[0])
    prior = score_plans(seed, public, hidden, data, nominal, {**legacy, **selected}, trace)
    if not followup:
        return prior
    selected, trace = choose(data, fallback, paths, shocks(seed, 1, envelope=True)[0])
    extra = score_plans(seed, public, hidden, data, nominal, selected, trace)
    cap = shocks(seed, 2, envelope=True)[0]
    for key, js in selected.items():
        loss = loss_matrix(data, sorted(js), cap)
        extra["methods"][key]["risk"]["envelope"] = int((loss.max(axis=1) > TOL).sum())
    return prior, extra


def score_plans(seed, public, hidden, data, nominal, plans, trace):
    choices = {k: sorted(v) for k, v in plans.items()}
    simulation = shocks(seed, 2)
    rows = {}
    for name, js in choices.items():
        diag = diagnose(data, js, *simulation)
        rows[name] = dict(plan_hash=sha256(json.dumps(js).encode()).hexdigest(), risk=diag, worlds={})
    for scene in CASES:
        truth = api.stressed(public, hidden, scene)
        _, independent, stress = verify.ledger(seed, scene)
        for name, js in choices.items():
            row = old.evaluate(data, truth, "base", nominal, js, "FEASIBLE")
            other = verify.compute(name, js, independent, stress)
            keys = ("score", "net_k", "fee_k", "shortfall_k", "reserve_pct", "el_excess_k",
                    "over_count", "regions_over_count", "increases_count", "reviews_count")
            for key in keys:
                if not abs(row[key]-other[key]) <= TOL:
                    raise ArithmeticError((name, scene, key))
            rows[name]["worlds"][scene] = {key: row[key] for key in keys}
    return dict(seed=seed, paths=trace, methods=rows)


def contrast(values):
    mean, sd = fmean(values), stdev(values)
    half = float(t.ppf(.975, len(values)-1))*sd/len(values)**.5
    return dict(mean=mean, sd=sd, ci95=[mean-half, mean+half] if sd else None,
                wins=sum(x > 1e-8 for x in values), losses=sum(x < -1e-8 for x in values),
                lo=min(values), hi=max(values))


def summarize(rows):
    result, scores = {}, {}
    for name in rows[0]["methods"]:
        arms = [r["methods"][name] for r in rows]
        scores[name] = [fmean(x["score"] for x in a["worlds"].values()) for a in arms]
        risk = {k: fmean(a["risk"][k] for a in arms)/(EVAL if k in ("union","one","wider","envelope") else 1)
                for k in arms[0]["risk"]}
        risk["max_union"] = max(a["risk"]["union"] for a in arms)/EVAL
        risk["above_5pct_estimate"] = sum(a["risk"]["union"] > .05*EVAL for a in arms)
        scenes = {}
        for sc in CASES:
            w = [a["worlds"][sc] for a in arms]
            scenes[sc] = {field: fmean(z[field] for z in w) for field in w[0]}
            scenes[sc].update(el_over=sum(z["el_excess_k"] > TOL for z in w),
                              any_over=sum(z["shortfall_k"] > TOL for z in w))
        result[name] = dict(risk=risk, scenes=scenes, score=fmean(scores[name]))
    changes = {k: contrast([a-b for a,b in zip(scores["conditional"],v)])
               for k,v in scores.items() if k != "conditional"}
    for k in IDS:
        result[k]["fallback"] = sum(r["paths"][k]["selected"] == "saturation" for r in rows)
    return dict(methods=result, conditional_minus=changes)


def measure():
    with threadpool_limits(limits=1):
        rows = [probe(seed) for seed in DEV]
    return dict(disclaimer=NOTICE, purpose="development only", calibration=CAL, cutoff=cutoff(CAL),
                evaluation=EVAL, summary=summarize(rows), rows=rows)


def main():
    parser = argparse.ArgumentParser(description=NOTICE)
    parser.add_argument("--save", action="store_true", help="exclusive creation of development.json")
    args = parser.parse_args()
    data = measure()
    if args.save:
        with FILE.open("x", encoding="utf8", newline="\n") as f:
            f.write(json.dumps(data, ensure_ascii=False, sort_keys=True, allow_nan=False,
                               separators=(",", ":")) + "\n")
    else:
        if json.loads(FILE.read_text(encoding="utf8")) != data:
            raise ValueError("development replay mismatch")
    print(json.dumps(dict(disclaimer=NOTICE, cutoff=data["cutoff"],
                          contrast=data["summary"]["conditional_minus"]["scalar"]), ensure_ascii=False))


if __name__ == "__main__":
    main()
