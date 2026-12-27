"""Audit the packed projection and tree logic against uncompressed enumeration."""

from copy import deepcopy
from itertools import product
from random import Random

import pytest

from research.portfolio_components import cases
from research.portfolio_solver.cases import remote
from .kernels import dynamic, envelope, halves, obstruction
from .limits import Limits, Meter, SCALE
from .reduction import Action, System, _lift, slot_bound
from .solver import prove
from .verify import verify


def random_model(rng, d):
    caps = tuple(rng.randrange(0, 8) for _ in range(d))
    options, groups, owner = [], [], []
    for i in range(rng.randint(1, 5)):
        n = rng.randint(1, 4)
        groups.append(tuple(range(len(options), len(options) + n)))
        for _ in range(n):
            amounts = [rng.randrange(6) for _ in caps]
            usage = tuple((k, v) for k, v in enumerate(amounts) if v > 0)
            options.append(Action(None, rng.randint(-12, 40), usage))
            owner.append(i)
    return System(caps, tuple(groups), options, owner, (), rng.randint(-20, 20))


def brute(m, axes):
    best = None
    for assignment in product(*m.groups):
        used = [0] * len(m.caps)
        score = m.constant
        for j in assignment:
            a = m.options[j]
            score += a.value
            for k, amount in a.use:
                used[k] += amount
        if all(used[k] <= m.caps[k] for k in axes):
            best = score if best is None else max(score, best)
    return best


def test_mixed_radices_loss_and_prefix_minima():
    rng = Random(600_041)
    for i in range(1200):
        d = 1 + i % 4
        m = random_model(rng, d)
        exact = brute(m, range(d))
        result = dynamic(m, Meter(replay=True))
        assert (None if result is None else result[0]) == exact
        if d == 1:
            by_split = halves(m, Meter(replay=True))
            assert (None if by_split is None else by_split[0]) == exact
        prices = [rng.choice([0, 1, SCALE - 1, SCALE, 5 * SCALE + 37]) for _ in m.caps]
        prices[i % d] = rng.randint(1, SCALE * 5)
        axes = [a for a, q in enumerate(prices) if q]
        opt = brute(m, axes)
        bound = envelope(m, m.groups, prices)
        if opt is not None:
            assert bound // SCALE >= opt
        for t in (rng.randint(-20, 40), opt if opt is not None else -10,
                  opt + 1 if opt is not None else 0):
            assert obstruction(m, m.groups, prices, bound, t, Meter(replay=True)) == (
                opt is None or opt < t
            )


def test_all_worker_knapsacks():
    for minutes in range(61):
        for mask in range(1, 8):
            skills = [k for k in range(3) if (mask >> k) & 1]
            bound, coeff = slot_bound(minutes, skills)
            possible = []
            for counts in product(range(6), repeat=len(skills)):
                durations = [12 + 4 * k for k in skills]
                if sum(d * z for d, z in zip(durations, counts, strict=True)) <= minutes:
                    possible.append(sum(coeff.get(d, 0) * z for d, z in zip(durations, counts, strict=True)))
            assert max(possible) == bound


def test_named_cover_cuts_all_subsets():
    for cap in range(12, 61):
        for times in ((12, 12, 12, 16, 16, 20), (16, 16, 16, 20, 20), (12, 12, 20, 20)):
            limits = [cap]
            actions = [Action((idx, 0), 1, ((0, duration),))
                       for idx, duration in enumerate(times) if duration <= cap]
            _lift(limits, actions, {4: 0})
            for mask in range(1 << len(actions)):
                used = [0] * len(limits)
                for idx, a in enumerate(actions):
                    if (mask >> idx) & 1:
                        for k, amount in a.use:
                            used[k] += amount
                if used[0] <= cap:
                    assert all(a <= b for a, b in zip(used, limits, strict=True))


def test_projection_cannot_be_forced_by_forged_threshold():
    # Two equal-density actions cannot both fit. The fractional upper price
    # is 5, exact best 4. A fake cap of 3 must be detected by integer replay.
    p = remote([(4, 4), (3, 3)], 5)
    options = Limits(dp_states=0, half_states=0, mip_nodes=0, nodes=1)
    r = prove(p, [], limits=options)
    assert verify(p, [], r)["upper"] >= 4
    bad = deepcopy(r)
    bad["proof"] = dict(method="tree", prices=r["proof"]["prices"], floor=0,
                        tree=dict(prices=[SCALE], exclude_above=3))
    bad["proposal"] = None
    with pytest.raises(ValueError, match="Unproved projected exclusion"):
        verify(p, [], bad)


def test_full_split_required():
    p = cases.linked("all")
    r = prove(p, [])
    verify(p, [], r)
    assert "yes" in r["proof"]["tree"]
    for key, v in [("key", True), ("no", dict(infeasible=True)), ("prices", []),
                   ("key", -1), ("yes", None)]:
        bad = deepcopy(r)
        if v is None:
            del bad["proof"]["tree"][key]
        else:
            bad["proof"]["tree"][key] = v
        with pytest.raises(ValueError):
            verify(p, [], bad)
