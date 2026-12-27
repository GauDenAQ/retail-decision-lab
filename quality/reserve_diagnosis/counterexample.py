"""Hold the 4209 planning model fixed, exchange one dot-product rounding, recheck cash."""

from math import fsum, isclose, ulp
import json
import numpy as np
from threadpoolctl import threadpool_limits

from quality.reserve_portability import compare
from research.reserve_trial import EPS, calibration, generator, record, solver
from . import NOTICE, require
from .probe import clip, probe_pair

SEED = 4209
KEY = "d=0.27"
PAIR = (1393, 1394)


def prices_paid(obj, j, mode):
    return probe_pair(obj.prices, obj.A[:, j])[mode]


def switch(obj, data, original):
    require(obj.fraction == [26, *PAIR], "fractional basis")
    raw = obj.margins.copy()
    for j in obj.fraction:
        raw[j] = obj.gain[j] - prices_paid(obj, j, "separate")
    before = obj.repair(raw)
    require(before == (original["picks"], 2), "original schedule")
    j = PAIR[1]
    first = prices_paid(obj, j, "separate")
    second = prices_paid(obj, j, "exact")
    require(
        second
        == prices_paid(obj, j, "fuse_first")
        == prices_paid(obj, j, "fuse_second")
        and first - second == ulp(first),
        "one rounding unit",
    )
    alternative = raw.copy()
    alternative[j] = obj.gain[j] - second
    require(
        np.count_nonzero(raw != alternative) == 1
        and raw[PAIR[0]] > raw[j]
        and alternative[PAIR[0]] < alternative[j],
        "order inversion",
    )
    new, idx = obj.repair(alternative)
    require(idx == 2, "same completion branch")
    revised = dict(original, picks=new, plan_value_k=solver.check_picks(data, new))
    checker = solver.Resources(data)
    for plan in (original, revised):
        checker.check(plan, KEY)
    info = dict(
        first_cost=first,
        second_cost=second,
        ulp=ulp(first),
        first_margin=raw[list(PAIR)].tolist(),
        second_margin=alternative[list(PAIR)].tolist(),
        earlier=sorted(set(original["picks"]) - set(new)),
        later=sorted(set(new) - set(original["picks"])),
        first_value_k=original["plan_value_k"],
        second_value_k=revised["plan_value_k"],
    )
    require(
        info["earlier"] == [26, 1393, 3265] and info["later"] == [1394], "offer swap"
    )
    return revised, info


def shortfalls(data, js, draws):
    """Unclipped worst excess over 4 hot-region choices and all regional or total caps."""
    net = []
    for j in js:
        o = data["offers"][j]
        if o["action"] != "review":
            i = o["id"]
            net.append(
                (
                    i,
                    o["region"],
                    o["u"],
                    o["q"],
                    0.12 * (o["limit"] - data["profiles"][i]["old"]),
                )
            )

    def maximum(d):
        base = [[] for _ in range(4)]
        peaked = [[] for _ in range(4)]
        for i, r, u, q, amount in net:
            z = float(d[i]) * u
            base[r].append(amount * (0.31 + 0.69 * q * min(1.0, 1.2 * z)))
            peaked[r].append(amount * (0.31 + 0.69 * q * min(1.0, 1.45 * z)))
        cold = list(map(fsum, base))
        hot = list(map(fsum, peaked))
        result = []
        for pos in range(4):
            region = cold.copy()
            region[pos] = hot[pos]
            result.append(
                max(
                    fsum(region) - data["capital_cap"], max(region) - data["region_cap"]
                )
            )
        return max(result)

    return [maximum(d) for d in draws]


def simulate():
    saved = compare.archived()[SEED]["body"]
    data, tag = generator.prepare(SEED)
    compare.check_inputs(SEED, tag, saved["input_hash"])
    original = next(plan for plan in saved["plans"] if plan["key"] == KEY)
    obj, result, _ = clip(data, KEY, SEED)
    require(original["prices"] == result.prices, "LP prices differ")
    rival, info = switch(obj, data, original)
    plans = [rival if plan["key"] == KEY else plan for plan in saved["plans"]]
    demand = generator.draws(SEED, "calibration").demand
    schedule, picks = calibration.calibrate(data, plans, demand)
    require(
        [k for k in picks if picks[k] != saved["selected"][k]] == ["conditional"],
        "changed another method",
    )
    expected = saved["calibration"]["05"]["conditional"]
    outcome = schedule["05"]["conditional"]
    require(
        expected["counts"] == [28, 33, 34, 36, 45]
        and outcome["counts"] == [28, 33, 34, 37, 45]
        and expected["selected"] == outcome["selected"] == KEY
        and outcome["cutoff"] == 37,
        "calibration",
    )

    own = [shortfalls(data, s["picks"], demand) for s in (original, rival)]
    require(
        [sum(x > EPS for x in values) for values in own] == [36, 37],
        "independent counts",
    )
    changed = [
        (i, a, b)
        for i, (a, b) in enumerate(zip(*own, strict=True))
        if (a > EPS) != (b > EPS)
    ]
    del demand
    old = saved["methods"]["conditional"]
    new = record.score_after_commitment(SEED, data, {**saved["selected"], **picks})[
        "conditional"
    ]
    delta = {
        world: new["worlds"][world]["score"] - old["worlds"][world]["score"]
        for world in record.SCENES
    }
    require(
        new["event"] == old["event"] == 0
        and isclose(delta["reversal"], 59.10574181017, rel_tol=0, abs_tol=1e-8),
        "cash drift",
    )
    return dict(
        notice=NOTICE,
        seed=SEED,
        key=KEY,
        order=info,
        saved=expected,
        alternate=outcome,
        calibration_excess_k=changed,
        score_delta_k=delta,
        events=[old["event"], new["event"]],
    )


if __name__ == "__main__":
    with threadpool_limits(limits=1):
        print(json.dumps(simulate(), ensure_ascii=False, allow_nan=False, indent=2))
