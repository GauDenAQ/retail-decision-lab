"""Reproduce only the prespecified development study, never the confirmation set."""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
from pathlib import Path
import time

import lab  # noqa: F401 - establishes import paths and one numerical thread
import numpy as np
from scipy.special import expit
from scipy.stats import t

from . import api, cohort, learner, metrics
from .audit import compare

HERE = Path(__file__).resolve().parent
OUTPUT = HERE / "development.json"
SEEDS = range(3101, 3131)
COSTS = (2, 5, 10, 20)


def fingerprint() -> str:
    root = HERE.parents[1]
    paths = [
        HERE / f
        for f in (
            "__init__.py",
            "api.py",
            "cohort.py",
            "learner.py",
            "metrics.py",
            "audit.py",
            "development.py",
            "PROTOCOL.md",
        )
    ]
    paths.extend(root / "projects" / "P10" / f for f in ("model.py", "learning.py"))
    paths.append(root / "src" / "retail_lab" / "world.py")
    h = hashlib.sha256()
    for path in paths:
        h.update(path.relative_to(root).as_posix().encode())
        h.update(path.read_text(encoding="utf8").encode())
    return h.hexdigest()


def ablate(data):
    h = data.history
    tr, va = learner.windows(h)
    x, a, y = (h[k][tr | va] for k in ("x", "arm", "y"))
    target = cohort.features(data.profiles)
    oof, _ = learner.cross_fit(x, a, y)
    pseudo = learner.aipw(oof, a, y)
    full = np.vstack([learner.fit_logit(x[a == j], y[a == j], 8) for j in range(3)])
    early = np.vstack(
        [
            learner.fit_logit(h["x"][tr & (h["arm"] == j)], h["y"][tr & (h["arm"] == j)], 8)
            for j in range(3)
        ]
    )
    dr_linear = learner.project(learner.basis(x, quadratic=False), pseudo)
    poly = learner.basis(x)
    projected = learner.project(poly, oof)
    direct = np.vstack(
        [learner.fit_projection(poly[a == j], y[a == j], scale=1 / 3) for j in range(3)]
    )
    models = {
        "early_fixed_posthoc": expit(target @ early.T),
        "legacy_basis_all": expit(target @ full.T),
        "dr_linear": expit(target[:, :6] @ dr_linear.T),
        "no_residual": expit(learner.basis(target) @ projected.T),
        "direct_quadratic": expit(learner.basis(target) @ direct.T),
    }
    return {
        k: (learner.by_value(data.profiles, prob, cohort.COST, cohort.FUND), prob)
        for k, prob in models.items()
    }


def coverage(data):
    earlier = data.history["x"][:, 1:6]
    now = cohort.features(data.profiles)[cohort.eligible(data.profiles), 1:6]
    outside = (now < earlier.min(axis=0)) | (now > earlier.max(axis=0))
    return dict(
        eligible=len(now),
        outside=int(outside.any(axis=1).sum()),
        outside_feature=outside.sum(axis=0).tolist(),
        smallest_arm=int(np.bincount(data.history["arm"]).min()),
    )


def paired(values):
    x = np.asarray(values, dtype=float)
    mean = float(x.mean())
    sd = float(x.std(ddof=1))
    width = t.ppf(0.975, len(x) - 1) * sd / np.sqrt(len(x))
    return dict(
        n=len(x),
        mean=mean,
        sd=sd,
        median=float(np.median(x)),
        p10=float(np.quantile(x, 0.1)),
        worst=float(x.min()),
        best=float(x.max()),
        wins=int((x > 1e-8).sum()),
        ties=int((np.abs(x) <= 1e-8).sum()),
        losses=int((x < -1e-8).sum()),
        ci95=[float(mean - width), float(mean + width)] if sd > 0 else None,
    )


def record(seed, scenario):
    # Audit the actual JSON object, with no access to in-memory arrays from run().
    r = json.loads(json.dumps(api.run(seed, scenario), allow_nan=False))
    issues = api.audit(r)
    if issues:
        raise ValueError((seed, scenario, issues))
    return r


def paired_noise(p, plans, forecast, truth):
    """Post hoc. Conditional on this simulated population and fitted policies.

    Actions where both policies agree cancel exactly, including no contact.
    An ordinary IPW estimate corresponds to a zero control variate.
    """
    actions = []
    for name in ("candidate", "reference"):
        acts = np.zeros(len(forecast), dtype=int)
        idx, arm = metrics.indices(plans[name])
        acts[idx] = arm
        actions.append(acts)
    left, right = actions
    rows = np.flatnonzero(left != right)
    c, r = left[rows], right[rows]
    margin = cohort.gains(p)[rows]

    def variance(fitted):
        delta = truth - fitted
        second = truth * (1 - truth) + delta**2
        mean = delta[rows, c] - delta[rows, r]
        raw_second = 3 * (second[rows, c] + second[rows, r])
        return float(margin**2 @ (raw_second - mean**2))

    return dict(
        disagree=len(rows), aipw_var=variance(forecast), ipw_var=variance(np.zeros_like(forecast))
    )


def day(seed):
    data, hidden = cohort.generate(seed)
    old_hash = data.digest()
    fits = learner.estimate(data)
    alternatives = ablate(data)
    plans = {cost: learner.plan(data.profiles, fits, cost) for cost in COSTS}
    cases = {}
    for scenario in ("base", "shift"):
        r = record(seed, scenario)
        if r["input_hash"] != old_hash or r["decisions"] != plans[cohort.COST]:
            raise ValueError(f"Different inputs or decisions {seed}")
        if r["proof"] != fits.proof:
            raise ValueError(f"Training evidence mismatch {seed}")
        f = cohort.reveal(data.profiles, copy.deepcopy(hidden), scenario)
        losses = {}
        for cost, methods in plans.items():
            losses[str(cost)] = {}
            for key, rows in methods.items():
                pred = fits.candidate if key == "candidate" else fits.old
                scores = metrics.costs_and_effects(data.profiles, rows, pred, f, cost)
                if scores["cost_k"] > cohort.FUND:
                    raise ValueError("Alternative exceeds budget")
                losses[str(cost)][key] = scores
        variants = {
            name: metrics.costs_and_effects(data.profiles, rows, prob, f)
            for name, (rows, prob) in alternatives.items()
        }
        cases[scenario] = {
            "methods": r["methods"],
            "paired_ope": r["paired_ope"],
            "noise": paired_noise(data.profiles, plans[cohort.COST], fits.old, f.probabilities),
            "fees": losses,
            "ablation": variants,
        }
    return dict(seed=seed, coverage=coverage(data), input_hash=old_hash, **cases)


def mean_fields(entries, names):
    return {k: float(np.mean([e[k] for e in entries])) for k in names}


def ratio(numerator, denominator):
    return numerator / denominator if denominator else None


def summarize_groups(entries):
    result = {}
    for name, levels in entries[0]["groups"].items():
        result[name] = []
        for j in range(len(levels)):
            counts = {
                k: sum(e["groups"][name][j][k] for e in entries)
                for k in ("eligible", "treated", "harmful")
            }
            counts["reach"] = ratio(counts["treated"], counts["eligible"])
            counts["harm_among_treated"] = ratio(counts["harmful"], counts["treated"])
            result[name].append(counts)
    return result


def summarize_effect_bins(entries):
    result = []
    for arm in (1, 2):
        for index in range(4):
            rows = [
                row
                for e in entries
                for row in e["uplift_bins"]
                if row["arm"] == arm and row["bin"] == index
            ]
            n = sum(row["n"] for row in rows)
            if n:
                weighted = {
                    k: sum(row["n"] * row[k] for row in rows) / n
                    for k in ("truth", "forecast", "aipw")
                }
                result.append(dict(arm=arm, bin=index, n=n, **weighted))
    return result


def summarize_ope(estimators, known):
    values = np.array(known)
    estimates = np.array([e["estimate"] for e in estimators])
    lo, hi = np.array([e["approx95"] for e in estimators]).T
    return dict(
        mean=float(estimates.mean()),
        mean_error=float((estimates - values).mean()),
        rmse=float(np.sqrt(np.mean((estimates - values) ** 2))),
        mean_se_proxy=float(np.mean([e["se_proxy"] for e in estimators])),
        includes_target=int(((lo <= values) & (values <= hi)).sum()),
        excludes_zero=int(((hi < 0) | (lo > 0)).sum()),
        opposite_sign=int((estimates * values < 0).sum()),
    )


def summarize(cases):
    names = (
        "score",
        "forecast",
        "treated",
        "eligible",
        "cost_k",
        "harmful",
        "unnecessary",
        "unprofitable",
        "expected_sustained_gain",
        "incremental_realized",
        "uplift_rmse",
        "brier",
        "ece",
    )
    methods = {}
    for key in cohort.METHODS:
        rows = [c["methods"][key] for c in cases]
        methods[key] = {
            **mean_fields(rows, names),
            "groups": summarize_groups(rows),
            "effects": summarize_effect_bins(rows),
            "ope": summarize_ope([r["ope"] for r in rows], [r["score"] for r in rows]),
            "negative_days": sum(r["score"] < 0 for r in rows),
            "by_arm": {
                str(a): mean_fields(
                    [r["calibration_by_arm"][str(a)] for r in rows], ("n", "brier", "ece")
                )
                for a in range(3)
            },
        }
    alternatives = {
        name: mean_fields(
            [c["ablation"][name] for c in cases], ("score", "treated", "harmful", "forecast")
        )
        for name in cases[0]["ablation"]
    }
    fees = {
        str(cost): {
            k: mean_fields(
                [c["fees"][str(cost)][k] for c in cases],
                ("score", "treated", "cost_k", "harmful", "unprofitable"),
            )
            for k in cohort.METHODS
        }
        for cost in COSTS
    }

    def diffs(name, key="score"):
        return np.array(
            [
                c["methods"]["candidate"][key]
                - (c["methods"][name] if name in cohort.METHODS else c["ablation"][name])[key]
                for c in cases
            ]
        )

    change = diffs("reference")
    result = {
        "methods": methods,
        "fees": fees,
        "ablation": alternatives,
        "candidate_minus": {
            name: paired(diffs(name)) for name in ("baseline", "reference", *alternatives)
        },
        "paired_ope": summarize_ope([c["paired_ope"] for c in cases], change),
        "brier_improved_score_worse": int(((diffs("reference", "brier") < 0) & (change < 0)).sum()),
        "score_improved_brier_worse": int(((diffs("reference", "brier") > 0) & (change > 0)).sum()),
        "mean_effect_errors": {
            key: paired(diffs("reference", key))
            for key in ("brier", "ece", "uplift_rmse", "harmful", "unprofitable")
        },
    }
    chain = [
        "reference",
        "early_fixed_posthoc",
        "legacy_basis_all",
        "direct_quadratic",
        "candidate",
    ]
    result["posthoc"] = {
        "component_deltas": {
            f"{right}_minus_{left}": paired(diffs(left) - diffs(right))
            for left, right in zip(chain, chain[1:])
        },
        "observed_paired_ope": paired([c["paired_ope"]["estimate"] for c in cases]),
        "mean_disagreements": float(np.mean([c["noise"]["disagree"] for c in cases])),
        "rms_conditional_sd": {
            k: float(np.sqrt(np.mean([c["noise"][k + "_var"] for c in cases])))
            for k in ("aipw", "ipw")
        },
    }
    return result


def run_development():
    results = [day(seed) for seed in SEEDS]
    days = []
    for r in results:
        for scenario in ("base", "shift"):
            entries = r[scenario]["methods"]
            days.append(
                dict(
                    seed=r["seed"],
                    scenario=scenario,
                    score={name: entries[name]["score"] for name in cohort.METHODS},
                    delta_brier=entries["candidate"]["brier"] - entries["reference"]["brier"],
                    delta_ope=r[scenario]["paired_ope"]["estimate"],
                    harmful=entries["candidate"]["harmful"],
                )
            )
    cov = [r["coverage"] for r in results]
    return {
        "notice": cohort.NOTICE,
        "unit": cohort.UNIT,
        "code": fingerprint(),
        "population": cohort.N,
        "seed_hashes": [r["input_hash"] for r in results],
        "support": {
            "eligible": sum(c["eligible"] for c in cov),
            "outside": sum(c["outside"] for c in cov),
            "outside_feature": np.sum([c["outside_feature"] for c in cov], axis=0).tolist(),
            "smallest_arm": min(c["smallest_arm"] for c in cov),
        },
        "base": summarize([r["base"] for r in results]),
        "shift": summarize([r["shift"] for r in results]),
        "days": days,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", action="store_true", help="Only for an unreleased new study")
    args = parser.parse_args()
    if args.record and OUTPUT.exists():
        raise FileExistsError("Development evidence already exists")
    start = time.perf_counter()
    report = run_development()
    if args.record:
        with OUTPUT.open("x", encoding="utf8") as f:
            json.dump(report, f, allow_nan=False, ensure_ascii=False, indent=2)
            f.write("\n")
    compare(json.loads(OUTPUT.read_text(encoding="utf8")), report)
    print(cohort.NOTICE)
    print(
        f"{len(SEEDS)} paired seeds. Replayed both scenarios in {time.perf_counter() - start:.3f}s."
    )
    for label in ("base", "shift"):
        print(label, report[label]["candidate_minus"]["reference"])


if __name__ == "__main__":
    main()
