"""Data generation, then a decision using mature outcomes, then a separate cash ledger."""
from __future__ import annotations

from dataclasses import dataclass
from math import ceil, sqrt

import numpy as np

from .design import BLOCK, HORIZON, Plan


@dataclass(frozen=True)
class World:
    effect: tuple[float, float, float]
    multiplier: float = 1.
    lag: int = 0


WORLDS = {"null": World((0., 0., 0.)), "benefit": World((.65, 1.7, 1.9)),
          "mixed": World((0., 1.7, -1.9)), "delayed": World((0., 1.7, -1.9), lag=7),
          "volatile": World((0., 0., 0.), 1.5)}


def observed(data, world, innovations):
    # A single standardized block observation, using the design SD (even if misspecified).
    means = np.asarray(world.effect) * sqrt(BLOCK/2) / np.asarray(data["sd"])
    return innovations * world.multiplier + means[None, :, None]


def advance(arm, stage, accumulated, fresh):
    """Only the new standardized block sum and previous sum enter this look."""
    k = arm.looks[stage]
    left = arm.looks[stage-1] if stage and arm.fresh else 0
    total = fresh if arm.fresh else accumulated+fresh
    z = total/sqrt(k-left)
    win = z > arm.upper[stage]
    quit_now = win | (z < arm.lower) | (stage+1 == len(arm.looks))
    return total, win, quit_now


def execute(data, plan: Plan, observations, lag):
    """Only mature blocks of still-running groups are indexed. Day d includes day d intake."""
    if (type(lag) is not int or lag < 0 or observations.ndim != 3
            or observations.shape[1:] != (3, 12) or not observations.shape[0]):
        raise ValueError("lag or block shape")
    size = len(observations)
    out = {k: np.zeros((size, 3), dtype=kind) for k, kind in
           (("release", bool), ("early", bool), ("day", int), ("examined", int),
            ("received", int), ("spent", int), ("stage", int))}
    for g, arm in enumerate(plan.arms):
        if not arm.pairs:
            continue
        active = np.arange(size)
        accum = np.zeros(size)
        left = 0
        cap = data["capacity"][g]
        for j, k in enumerate(arm.looks):
            if not len(active):
                break
            fresh = observations[active, g, left:k].sum(axis=1)
            if not np.isfinite(fresh).all():
                raise ValueError("missing mature block")
            total, wins, stop = advance(arm, j, accum[active], fresh)
            accum[active] = total
            if arm.fresh:
                paid = arm.days*(j+1)//len(arm.looks)
                day = paid + (j+1)*lag
                received = k*BLOCK
            else:
                day = ceil(k*BLOCK/cap) + lag
                paid = min(arm.days, day)
                received = min(arm.pairs, day*cap)
            if day > HORIZON:
                raise ValueError("decision after horizon")
            out["release"][active[wins], g] = True
            idx = active[stop]
            out["early"][idx, g] = k*BLOCK < arm.pairs
            out["day"][idx, g] = day
            out["examined"][idx, g] = k*BLOCK
            out["received"][idx, g] = received
            out["spent"][idx, g] = data["unit_cost"][g]*received + data["day_cost"][g]*paid
            out["stage"][idx, g] = j+1
            active = active[~stop]
            left = k
        if len(active):
            raise ArithmeticError("unfinished trial")
    if (out["spent"].sum(axis=1).max() > plan.committed
            or np.any(out["examined"] > out["received"])):
        raise ArithmeticError("commitment or label timing")
    return out


def settle(data, world, paths):
    """One observation per complete three-segment trial for every reported statistic."""
    effects = np.array(world.effect)
    positive = effects > 0
    take = paths["release"]
    traffic = np.array(data["traffic"])
    cost = paths["spent"].sum(axis=1)
    during = paths["received"] @ effects
    market = traffic*effects
    after = (take*(HORIZON-paths["day"])) @ market
    profit = during + after - cost
    oracle = HORIZON * market[positive].sum()
    trial_loss = paths["day"] @ np.maximum(market, 0.) - during
    wrong_loss = ((take != positive)*(HORIZON-paths["day"])) @ np.abs(market)
    if not np.allclose(oracle-profit, trial_loss + wrong_loss + cost, rtol=0., atol=1e-7):
        raise ArithmeticError("cash balance")
    result = dict(fwer=(take & ~positive).any(axis=1), harm=(take & (effects < 0)).any(axis=1),
                  missed=(~take & positive).any(axis=1), wrong=(take != positive).any(axis=1),
                  early=paths["early"].any(axis=1), pairs=paths["received"].sum(axis=1),
                  unused=(paths["received"]-paths["examined"]).sum(axis=1),
                  days=paths["day"].max(axis=1), spent_k=cost, during_k=during,
                  profit_k=profit, regret_k=oracle-profit, trial_loss_k=trial_loss,
                  selection_loss_k=wrong_loss)
    for g in range(3):
        result[f"release_{g}"] = take[:, g]
    if positive.any():
        result["power"] = take[:, positive].mean(axis=1)
    return result

