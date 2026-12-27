"""Public interface. The allocation step never sees a seed, a scenario label or test data."""

import numpy as np

from projects.P08 import model

from . import factors, inputs, optimize
from .validator import audit

__all__ = ["run", "audit"]


def allocate(data):
    fixed = optimize.baseline(data)
    reference = optimize.reference(data)
    regimes = factors.regimes(data)
    candidate = optimize.candidate(data, regimes, fixed["weights"])
    return dict(baseline=fixed, reference=reference, candidate=candidate), regimes


def measure(data, decisions, regimes, test):
    c = data["settings"]
    fixed = np.asarray(decisions["baseline"]["weights"])
    benchmark = [model.performance(data, fixed, L)["kpi"] for L in regimes]
    methods = {}
    for name, decision in decisions.items():
        w = np.asarray(decision["weights"])
        if abs(float(w.sum()) - 1) > 1e-8 or w.min() < -1e-8 or not model.fits(data, w):
            raise RuntimeError(f"invalid weights for {name}")
        forecast = model.performance(data, w, data["loss"])
        actual = model.performance(data, w, test)
        fitted = [
            model.performance(data, w, L)["kpi"] - b
            for L, b in zip(regimes, benchmark, strict=True)
        ]
        losses = test @ w
        methods[name] = dict(
            violations=0,
            score=actual["kpi"],
            profit=actual["profit"],
            cvar=actual["cvar"],
            penalty=actual["cvar"] * c["penalty"],
            fee=actual["fee"],
            turnover=actual["turnover"],
            mean_loss=float(losses.mean() * c["fund"]),
            max_loss=float(losses.max() * c["fund"]),
            breaches=int((losses > c["loss_limit"]).sum()),
            historical_score=forecast["kpi"],
            fitted_min_gain=min(fitted),
        )
    return methods


def run(seed: int, scenario: str) -> dict:
    inputs.validate(seed, scenario)
    data = inputs.training(seed)
    initial = inputs.fingerprint(data)
    decisions, regimes = allocate(data)
    if initial != inputs.fingerprint(data):
        raise RuntimeError("training inputs modified")
    test = inputs.future(seed, scenario, data["keys"])
    metrics = measure(data, decisions, regimes, test)
    history = data["loss"] @ data["old"]
    return dict(
        seed=seed,
        scenario=scenario,
        n=inputs.TRAIN_N,
        test_n=inputs.SCORE_N,
        unit=inputs.UNIT,
        explanation=inputs.EXPLANATION,
        input_hash=initial,
        outcome_hash=inputs.fingerprint(test),
        decisions_hash=inputs.fingerprint(decisions),
        raw_equal_breaches=int((history > data["settings"]["loss_limit"] + 1e-10).sum()),
        repaired=decisions["baseline"]["policy"] == "l1_repair",
        methods=metrics,
        decisions=decisions,
    )
