"""Experimental repair after a native LP. No change to the trial or to bound checks."""

import json
from math import fsum

import numpy as np
from threadpoolctl import threadpool_limits

from quality.reserve_portability import compare
from research.reserve_trial import generator, solver
from . import CASES, NOTICE, require
from .probe import clip, probe_pair


def separate(obj):
    """Fixed multiplication and addition order. No dot or fused multiply-add."""
    total = np.zeros_like(obj.gain)
    product = np.empty_like(total)
    for row, p in zip(obj.A, obj.prices, strict=True):
        np.multiply(row, p, out=product)
        np.add(total, product, out=total)
    return np.subtract(obj.gain, total)


def projected(obj, margin):
    """Equalize true LP ties in the order key only."""
    scores = margin.copy()
    for customer in sorted(set(obj.ids[obj.fraction])):
        positions = np.flatnonzero((obj.ids == customer) & (obj.x > 1e-8))
        mass = fsum(obj.x[positions])
        require(0 < mass <= 1 + 1e-8, "LP group")
        value = 0.0 if mass < 1 - 1e-8 else fsum(scores[positions]) / len(positions)
        require(
            max(abs(scores[positions] - value)) <= 1e-8, "unsupported price uncertainty"
        )
        scores[positions] = value
    return scores


def alternative(obj, data, item, margin):
    picks, branch = obj.repair(margin)
    value = solver.check_picks(data, picks)
    row = dict(item, picks=picks, plan_value_k=value)
    # Actual native matrix and original (unprojected) certificate remain binding.
    solver.Resources(data).check(row, item["key"], obj.A)
    return dict(
        added=sorted(set(picks) - set(item["picks"])),
        dropped=sorted(set(item["picks"]) - set(picks)),
        branch=branch,
        delta_k=round(value - item["plan_value_k"], 8),
    )


def compare_order(seed):
    require(type(seed) is int and seed in CASES, "development diagnostic only")
    saved = compare.archived()[seed]["body"]
    data, tag = generator.prepare(seed)
    compare.check_inputs(seed, tag, saved["input_hash"])
    output = {}
    for item in saved["plans"]:
        k = item["key"]
        if k not in CASES[seed]:
            continue
        obj, native, _ = clip(data, k, seed)
        require(native.prices == item["prices"], "native price drift")
        split = separate(obj)
        tied = projected(obj, split)
        schedule = alternative(obj, data, item, split)
        revised = alternative(obj, data, item, tied)
        modes = ["separate", "fuse_first", "fuse_second", "exact"]
        raw_changed = []
        tied_changed = []
        for mode in modes:
            m = split.copy()
            for j in obj.fraction:
                m[j] = obj.gain[j] - probe_pair(obj.prices, obj.A[:, j])[mode]
            if mode == "separate":
                require(np.array_equal(m, split), "fixed operation order")
            if alternative(obj, data, item, m) != schedule:
                raw_changed.append(mode)
            if alternative(obj, data, item, projected(obj, m)) != revised:
                tied_changed.append(mode)
        output[k] = dict(
            separate=schedule,
            projected=revised,
            raw_changed=raw_changed,
            projected_changed=tied_changed,
        )
    return output


def study():
    with threadpool_limits(limits=1):
        return dict(
            notice=NOTICE,
            development={str(seed): compare_order(seed) for seed in CASES},
        )


if __name__ == "__main__":
    print(json.dumps(study(), ensure_ascii=False, allow_nan=False, indent=2))
