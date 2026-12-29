"""Training precedes scoring. Verify each plan independently after JSON round-trip."""
from copy import deepcopy
import json
import time

import numpy as np

from . import PLAN
from .policy import decisions
from projects.P08 import audit, model
from research.p08_followup.run import checked_score
from retail_lab.engine import config, dump, digest
from retail_lab.world import make_world

NAMES = (*PLAN["controls"], PLAN["candidate"])
SCENES = (*PLAN["common"], "long_shock")


def seeds(phase):
    lo, hi = PLAN[("development" if phase == "smoke" else phase) + "_inclusive"]
    return range(lo, lo + 3 if phase == "smoke" else hi + 1)


def historical(seed):
    cfg = config(model, "standard")
    for key in ("alpha", "penalty", "fund", "loss_limit", "min_short", "cell_max",
                "region_max", "product_max", "fee", "train_corr", "n"):
        alias = {"n": "train_n", "train_corr": "train_common", "fee": "fee_pct"}.get(key, key)
        if cfg[key] != PLAN[alias]:
            raise ValueError(f"P08 default drift: {key}")
    world, truth = make_world(cfg["n"], seed)
    data = model.generate(world, cfg)
    for key in ("correlation", "train_corr"):
        del data["settings"][key]
    return data, truth["rng"]


def scenarios(rng, keys):
    matrices = {name: model.shocks(deepcopy(rng), PLAN["test_n"], rho, keys)
                for name, rho in PLAN["common"].items()}
    altered = matrices["change"].copy()
    altered[:, np.array(keys)[:, 1] == 1] *= PLAN["long_loss_multiplier_on_change"]
    return {**matrices, "long_shock": altered}


def checked(data, plain, name, w):
    plan = json.loads(dump(model.result(data, w, name)))
    problems = audit.check(plain, plan, data["settings"])
    if problems:
        raise ValueError(f"{name} failed audit: {problems}")
    train = checked_score(data, plan, data["loss"], training=True)
    return plan, train


def trial(seed):
    start = time.perf_counter()
    data, rng = historical(seed)
    raw = dump(data)
    cap = data["settings"]["loss_limit"]
    max_fixed = float((data["loss"] @ data["old"]).max())
    if max_fixed > cap:
        return [], dict(seed=seed, blocked=True, max_fixed=max_fixed, train_id=digest(raw)), None
    ready = time.perf_counter()
    weights = decisions(data)
    fitted = time.perf_counter()
    if raw != dump(data) or set(weights) != set(NAMES):
        raise ValueError("Mutated history or missing method")
    plain = json.loads(raw)
    plans = {name: checked(data, plain, name, weights[name]) for name in NAMES}
    audited = time.perf_counter()
    matrices = scenarios(rng, data["keys"])
    rows = []
    tests = {key: digest(dump(value)) for key, value in matrices.items()}
    for name in NAMES:
        plan, train = plans[name]
        moved = np.abs(weights[name] - data["old"]).sum()/2
        for scene, matrix in matrices.items():
            outcome = checked_score(data, plan, matrix)
            rows.append(dict(seed=seed, scene=scene, method=name, turnover=float(moved),
                             train_kpi=train["kpi"], train_profit=train["profit"],
                             train_cvar=train["cvar"], test_id=tests[scene], **outcome))
    receipt = dict(seed=seed, blocked=False, max_fixed=max_fixed, train_id=digest(raw),
                   weights={name: weights[name].tolist() for name in NAMES}, tests=tests)
    timing = np.diff([start, ready, fitted, audited, time.perf_counter()])
    return rows, receipt, timing
