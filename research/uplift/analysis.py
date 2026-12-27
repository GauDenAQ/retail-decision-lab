"""Paired comparisons across independent seeds. Environments remain separate."""

import csv
from io import StringIO

import numpy as np
from scipy.stats import t

from . import DEVELOPMENT, METHODS, NOTICE, SCENES, UNIT
from .learn import GRID
from .moments import aggregate

EPS = 1e-8


def describe(values):
    x = np.asarray(values, dtype=float)
    if x.ndim != 1 or len(x) < 2 or not np.isfinite(x).all():
        raise ValueError("Need a finite independent sample")
    mean = float(x.mean())
    sd = float(np.std(x, ddof=1))
    radius = float(t.ppf(0.975, len(x) - 1) * sd / np.sqrt(len(x)))
    return dict(
        n=len(x),
        mean=mean,
        sd=sd,
        low=mean - radius,
        high=mean + radius,
        p10=float(np.quantile(x, 0.1)),
        median=float(np.median(x)),
        minimum=float(x.min()),
        maximum=float(x.max()),
        wins=int(np.sum(x > EPS)),
        ties=int(np.sum(np.abs(x) <= EPS)),
        losses=int(np.sum(x < -EPS)),
    )


def _mean(rows):
    return {
        k: float(np.mean([r[k] for r in rows]))
        for k in rows[0]
        if isinstance(rows[0][k], (float, int)) and all(q[k] is not None for q in rows)
    }


def by_method(rows):
    result = dict(
        mean=_mean(rows),
        score=describe([r["score_k"] for r in rows]),
        strata=[_mean([r["strata"][g] for r in rows]) for g in range(3)],
    )
    for field in ("forecast_k", "realized_k", "direct_k", "ipw_k", "aipw_k"):
        error = np.array([r[field] - r["score_k"] for r in rows])
        result[f"{field}_error"] = dict(
            bias=float(error.mean()),
            rmse=float(np.sqrt(np.mean(error**2))),
            average_abs=float(np.abs(error).mean()),
        )
    return result


def compare(groups, method, against):
    a, b = groups[method], groups[against]
    if len(a) != len(b):
        raise ValueError("Unpaired")
    fields = (
        "score_k",
        "forecast_k",
        "aipw_k",
        "ipw_k",
        "realized_k",
        "cost_k",
        "contacts",
        "harmed",
        "expected_durable",
    )
    delta = {k: np.array([x[k] - y[k] for x, y in zip(a, b)]) for k in fields}
    summary = {k: describe(v) for k, v in delta.items()}
    norm = float(np.mean([r["score_k"] for r in b]))
    summary["relative_to_positive_mean"] = summary["score_k"]["mean"] / norm if norm > EPS else None
    for k in ("aipw_k", "ipw_k"):
        summary[f"{k}_rmse_vs_latent"] = float(np.sqrt(np.mean((delta[k] - delta["score_k"]) ** 2)))
    return summary


def summarize(records, phase, seeds):
    if (
        phase not in ("development", "confirmation")
        or not all(type(seed) is int and 0 < seed < 2**32 for seed in seeds)
        or not all(type(q["seed"]) is int for q in records)
        or [q["seed"] for q in records] != list(seeds)
        or len(set(seeds)) != len(seeds)
    ):
        raise ValueError("Unmatched cohort")
    if phase == "development":
        if not set(seeds) <= set(DEVELOPMENT):
            raise ValueError("Expected development seeds")
    elif len(seeds) != 100 or set(seeds).intersection(DEVELOPMENT):
        raise ValueError("Confirmation requires a separate cohort of 100 seeds")
    data = {}
    for scene in SCENES:
        rows = [r["environments"][scene] for r in records]
        groups = {m: [r["methods"][m] for r in rows] for m in METHODS}
        data[scene] = dict(
            moment_check=aggregate(rows),
            ideal=describe([r["truth_bound_k"] for r in rows]),
            methods={name: by_method(group) for name, group in groups.items()},
            calibration={
                model: _mean([r["calibration"][model] for r in rows])
                for model in ("constant", "T", "R")
            },
            contrasts={
                a + "_minus_" + b: compare(groups, a, b)
                for a, b in (("R", "T"), ("T", "ratio"), ("T", "risk"), ("R", "risk"))
            },
        )
    primary = data["future"]["contrasts"]["R_minus_T"]["score_k"]
    outcome = "exploration"
    if phase == "confirmation":
        outcome = (
            "positive"
            if primary["low"] > 0
            else ("negative" if primary["high"] < 0 else "uncertain")
        )
    logs = ("train_log", "validation_log", "test_log")
    overlap = {}
    for key in logs:
        source = [
            (r["environments"]["future"]["log"] if key == "test_log" else r["inputs"][key])
            for r in records
        ]
        overlap[key] = dict(
            mean_n=float(np.mean([d["n"] for d in source])),
            mean_fee_k=float(np.mean([d["fee_k"] for d in source])),
            smallest_cell=int(np.min([d["counts"] for d in source])),
            min_probability=min(d["min_probability"] for d in source),
            min_ess=np.min([d["ess"] for d in source], axis=0).tolist(),
        )
    choices = {
        method: {
            str(lam): sum(q["fit"]["selected"][method] == lam for q in records) for lam in grid
        }
        for method, grid in GRID.items()
    }
    return dict(
        notice=NOTICE,
        phase=phase,
        n=len(seeds),
        unit=UNIT,
        contrast="future R minus T, score_k",
        primary=primary,
        outcome=outcome,
        overlap=overlap,
        choices=choices,
        environments=data,
    )


def tabular(records):
    """One row per seed × environment × policy. Costs separate from randomized logs."""
    buffer = StringIO()
    writer = None
    for record in records:
        for scene in SCENES:
            result = record["environments"][scene]
            for method in METHODS:
                row = dict(
                    seed=record["seed"],
                    environment=scene,
                    method=method,
                    frozen_sha256=record["frozen_sha256"],
                    budget_k=record["inputs"]["budget_k"],
                    log_fee_k=result["log"]["fee_k"],
                    truth_bound_k=result["truth_bound_k"],
                )
                row.update(
                    {k: v for k, v in sorted(result["methods"][method].items()) if k != "strata"}
                )
                row.update(notice=NOTICE)
                if writer is None:
                    writer = csv.DictWriter(buffer, fieldnames=tuple(row), lineterminator="\n")
                    writer.writeheader()
                writer.writerow(row)
    return buffer.getvalue()
