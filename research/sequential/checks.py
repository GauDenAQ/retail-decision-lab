"""Independent Gaussian path integration and scalar replay. No design, policy or simulator import."""
from __future__ import annotations

from functools import lru_cache
from itertools import product
from math import ceil, erf, exp, isclose, pi, prod, sqrt
from statistics import NormalDist

import numpy as np
from scipy.integrate import quad
from scipy.special import ndtr, roots_legendre


def require(condition, label):
    if not condition:
        raise ValueError(label)


def tail(x):
    return .5*(1-erf(x/sqrt(2)))


def crossing(prev, current, corr):
    """Integrate over the PREVIOUS standardized score up to its boundary."""
    if prev is None:
        return tail(current)
    residual = sqrt(1-corr*corr)
    def integrand(z):
        return exp(-z*z/2)*ndtr((corr*z-current)/residual)/sqrt(2*pi)
    result, error = quad(integrand, -np.inf, prev, epsabs=2e-14, epsrel=2e-13)
    require(error < 1e-10, "unstable crossing integral")
    return result


def check_grid(grid, thresholds):
    require(0 < len(grid) == len(thresholds) <= 4, "number of looks")
    used = []
    prev, boundary = 0, None
    for k, z in zip(grid, thresholds):
        require(k > prev and z > 0, "look order")
        allowance = ((k/grid[-1])**2 - (prev/grid[-1])**2)/60
        mass = crossing(boundary, z, sqrt(prev/k))
        require(0 < mass <= allowance+1e-12, "excess alpha")
        used.append((mass, allowance))
        prev, boundary = k, z
    return used


def fixed_oracle(data, budget):
    """Direct exhaustive comparison via an integer common denominator for V1 integer SDs."""
    best = None
    for sizes in product(range(20, 241, 20), repeat=3):
        if any(n > c*28 for n, c in zip(sizes, data["capacity"])):
            continue
        price = 0
        for g, n in enumerate(sizes):
            price += n*data["unit_cost"][g] + ceil(n/data["capacity"][g])*data["day_cost"][g]
        if price > budget:
            continue
        # All denominators divide 20*lcm(1,...,12).
        approx = sum((554400//sizes[g])*(data["traffic"][g]*data["sd"][g])**2
                     for g in range(3))
        candidate = (approx, price, sizes)
        if best is None or candidate < best:
            best = candidate
    return best[2] if best else (0, 0, 0)


def check_plan(data, name, plan, budget=950):
    require(len(plan.arms) == 3, "group count")
    price = 0
    for g, arm in enumerate(plan.arms):
        grid = arm.looks
        require(arm.fresh == name.startswith("v1_"), "test reuse")
        if not arm.pairs:
            require((arm.days, grid, arm.upper, arm.lower) == (0, (), (), 0.), "skipped")
            continue
        require(0 < arm.pairs <= 240 and arm.pairs % 20 == 0 and len(grid) == len(arm.upper),
                "size or boundary count")
        blocks = arm.pairs//20
        cap = data["capacity"][g]
        batches = len(grid) if arm.fresh else 1
        duration = batches*((arm.pairs//batches+cap-1)//cap)
        require(arm.days == duration <= 28, "days")
        price += arm.days*data["day_cost"][g]+arm.pairs*data["unit_cost"][g]
        looks = len(grid) if arm.fresh else 1 if name == "fixed" else min(4, blocks)
        require(grid == tuple((blocks*j+looks-1)//looks for j in range(1, looks+1)), "grid")
        if arm.fresh:
            require(looks in (1, 2) and blocks % looks == 0, "fresh tests")
            require(arm.lower == -arm.upper[0], "harm cutoff")
        else:
            require(arm.lower == -1.5, "futility")
        if name in ("adjacent", "guard"):
            check_grid(grid, tuple(x/(1.5 if name == "guard" else 1) for x in arm.upper))
        else:
            prior = 0
            for k, z in zip(grid, arm.upper):
                p = (k*k-prior*prior)/(60*blocks**2) if name == "bonf" else 1/(60*batches)
                require(abs(tail(z)-p) < 1e-12, "wrong fixed boundary")
                prior = k
    require(type(plan.committed) is int and price == plan.committed <= budget, "commitment")
    return price


def scalar(data, plan, observations, lag):
    """Replay a single path from observations without calling the policy."""
    paths = []
    for g, arm in enumerate(plan.arms):
        out = dict(release=False, early=False, day=0, spent=0, stage=0, received=0, examined=0)
        count = len(arm.looks)
        for step, (b, upper) in enumerate(zip(arm.looks, arm.upper), 1):
            start = arm.looks[step-2] if step > 1 and arm.fresh else 0
            z = sum(float(v) for v in observations[g][start:b])/sqrt(b-start)
            if step == count or z > upper or z < arm.lower:
                if arm.fresh:
                    intake_days = step*(arm.days//count)
                    day = intake_days+lag*step
                    n = arm.pairs*step//count
                else:
                    cap = data["capacity"][g]
                    day = (b*20+cap-1)//cap + lag
                    n = min(cap*day, arm.pairs)
                    intake_days = (n+cap-1)//cap
                out = dict(release=z > upper, early=step < count, day=day, examined=b*20,
                           received=n, spent=intake_days*data["day_cost"][g]+n*data["unit_cost"][g],
                           stage=step)
                break
        paths.append(out)
    return paths


def check_sample(data, plan, world, observations, path, stats, index):
    expected = scalar(data, plan, observations[index], world.lag)
    for group, row in enumerate(expected):
        for key, val in row.items():
            actual = path[key][index, group].item()
            require(type(actual) is type(val) and actual == val, "replay "+key)
    cash = 0.
    bad = miss = harm = wins = positives = 0
    for arm, delta, traffic in zip(expected, world.effect, data["traffic"]):
        market_days = (90-arm["day"]) if arm["release"] else 0
        cash += delta*(arm["received"]+market_days*traffic) - arm["spent"]
        bad += arm["release"] and delta <= 0
        miss += not arm["release"] and delta > 0
        harm += arm["release"] and delta < 0
        wins += arm["release"] and delta > 0
        positives += delta > 0
    require(isclose(float(stats["profit_k"][index]), cash, abs_tol=1e-7), "profit")
    for k, n in (("wrong", bad+miss), ("harm", harm), ("fwer", bad), ("missed", miss)):
        require(bool(stats[k][index]) == bool(n), k)
    if positives:
        require(stats["power"][index] == wins/positives, "power")
    else:
        require("power" not in stats, "no positives")


@lru_cache(maxsize=8)
def points(n):
    return roots_legendre(n)


@lru_cache(maxsize=8192)
def integrate_arm(arm, effect, sd, scale, order):
    """Return (mass reaching, mass winning, mass stopping) by stage.
    Propagate the density of centered unit-noise Z restricted to the continuation band.
    """
    x, w = points(order)
    states = []
    previous, nodes, mass = 0, np.array([0.]), np.array([1.])
    for j, (k, upper) in enumerate(zip(arm.looks, arm.upper)):
        rho = 0. if arm.fresh else sqrt(previous/k)
        step_sd = sqrt(1-rho*rho)
        count = (k-previous if arm.fresh else k)*20
        shift = effect*sqrt(count/2)/sd
        lo, hi = (arm.lower-shift)/scale, (upper-shift)/scale
        reached = float(mass.sum())
        win = float(mass @ ndtr((rho*nodes-hi)/step_sd))
        harm = float(mass @ ndtr((lo-rho*nodes)/step_sd))
        if j == len(arm.looks)-1:
            states.append((reached, win, reached))
            break
        states.append((reached, win, win+harm))
        grid = lo+(x+1)*(hi-lo)/2
        z = (grid[:, None]-rho*nodes[None, :])/step_sd
        mass = (np.exp(-.5*z*z) @ mass) * (hi-lo)*w/(2*sqrt(2*pi)*step_sd)
        require(abs(mass.sum()+win+harm-reached) < 2e-10, "integration mass")
        nodes, previous = grid, k
    if states:
        require(abs(sum(v[2] for v in states)-1) < 5e-10, "lost mass")
    return tuple(states)


def expectation(data, plan, world, order=48):
    """Deterministic oracle under independent strata, conditional on the planning table."""
    cash = expense = pairs = used = during = 0.
    release, early, end_times = [], [], []
    for g, arm in enumerate(plan.arms):
        delta = world.effect[g]
        stages = integrate_arm(arm, delta, data["sd"][g], world.multiplier, order)
        release.append(sum(s[1] for s in stages))
        early.append(sum(s[2] for s in stages[:-1]))
        stops = []
        for j, (_, win, end) in enumerate(stages, 1):
            tested = arm.looks[j-1]*20
            cap = data["capacity"][g]
            if arm.fresh:
                paid = arm.days*j//len(stages)
                day = paid+world.lag*j
                seen = tested
            else:
                day = ceil(tested/cap)+world.lag
                seen = min(arm.pairs, cap*day)
                paid = ceil(seen/cap)
            stops.append((day, end))
            expense += end*(paid*data["day_cost"][g]+seen*data["unit_cost"][g])
            pairs += end*seen
            used += end*tested
            during += end*seen*delta
            cash += win*delta*(90-day)*data["traffic"][g]
        end_times.append(stops or [(0, 1.)])
    days = sum(max(t[0] for t in combination)*prod(t[1] for t in combination)
               for combination in product(*end_times))
    labels = list(zip(release, world.effect))
    good = [r for r, d in labels if d > 0]
    fwer = 1-prod(1-r for r, d in labels if d <= 0)
    miss = 1-prod(good)
    value = cash+during-expense
    ceiling = 90*sum(a*max(0., d) for a, d in zip(data["traffic"], world.effect))
    result = dict(fwer=fwer, harm=1-prod(1-r for r, d in labels if d < 0), missed=miss,
                  wrong=1-(1-fwer)*(1-miss), early=1-prod(1-r for r in early), pairs=pairs,
                  unused=pairs-used, spent_k=expense, days=days, during_k=during,
                  profit_k=value, regret_k=ceiling-value)
    result.update({f"release_{g}": r for g, r in enumerate(release)})
    if good:
        result["power"] = sum(good)/len(good)
    return result

