"""Inspect one registered development trial. Print only the stages actually reached."""
from __future__ import annotations

import argparse
import json
from math import ceil, fsum, sqrt

from .checks import check_plan, check_sample, require
from .design import NAMES, NOTICE, plans
from .experiment import REPS, SEEDS, draws, table
from .trial import WORLDS, execute, observed, settle


def demo(seed=5201, scenario="mixed", method="adjacent", index=0):
    if (type(seed) is not int or seed not in SEEDS or type(index) is not int or not 0 <= index < REPS
            or method not in NAMES or scenario not in WORLDS):
        raise ValueError("development request")
    data = table(seed)
    plan = plans(data)[method]
    check_plan(data, method, plan)
    world = WORLDS[scenario]
    obs = observed(data, world, draws(seed, index+1)[index:])
    path = execute(data, plan, obs, world.lag)
    stats = settle(data, world, path)
    check_sample(data, plan, world, obs, path, stats, 0)
    groups = []
    for g, arm in enumerate(plan.arms):
        row = {k: a[0, g].item() for k, a in path.items()}
        steps = []
        for j in range(row["stage"]):
            last = arm.looks[j]
            first = arm.looks[j-1] if j and arm.fresh else 0
            z = fsum(obs[0, g, first:last])/sqrt(last-first)
            day = ((arm.days//len(arm.looks)+world.lag)*(j+1) if arm.fresh
                   else ceil(20*last/data["capacity"][g])+world.lag)
            result = ("win" if z > arm.upper[j] else "stop" if z < arm.lower else
                      "end" if j+1 == len(arm.looks) else "continue")
            require((result != "continue") == (j+1 == row["stage"]), "decision stage")
            steps.append(dict(day=day, pairs_in_z=20*(last-first), z=z, upper=arm.upper[j],
                              lower=arm.lower, action=result))
        if steps:
            require(row["release"] == (steps[-1]["action"] == "win"), "release")
        groups.append(dict(segment=g, planned_pairs=arm.pairs, steps=steps, **row))
    return dict(disclaimer=NOTICE, seed=seed, scenario=scenario, method=method, index=index,
                committed_k=plan.committed, groups=groups, effect_after_scoring=world.effect,
                metrics={k: v[0].item() for k, v in stats.items()},
                unit="nghìn đồng / 90 ngày", checked_against_scalar_path=True)


def main():
    parser = argparse.ArgumentParser(description=NOTICE, allow_abbrev=False)
    parser.add_argument("--seed", type=int, default=5201)
    parser.add_argument("--scenario", choices=WORLDS, default="mixed")
    parser.add_argument("--method", choices=NAMES, default="adjacent")
    parser.add_argument("--index", type=int, default=0)
    args = parser.parse_args()
    if args.seed not in SEEDS or not 0 <= args.index < REPS:
        parser.error("seed 5201..5230, index 0..9999")
    print(json.dumps(demo(**vars(args)), allow_nan=False, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

