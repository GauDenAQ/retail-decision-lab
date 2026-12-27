"""Independent checks of the extra integer projection on private fixtures."""

from itertools import product

from .. import fixtures, oracle
from ..certificate import SCALE, matrix
from .join import project
from .reduction import reduce


def test_no_strict_improvement_removed():
    checked = 0
    for i in range(600):
        p = fixtures.random_case(3500 + i)
        _, best = oracle.exact(p)
        start = oracle.result(p, proof=fixtures.prices(p, i))
        if start["score"] == best:
            continue
        reduced = reduce(p, start)
        assert reduced is not None
        m = reduced.model
        optimum = max(
            reduced.constant + sum(m.reward[k] for k in choice)
            for choice in product(*m.options)
            if all(sum(m.requirements[k][j] for k in choice) <= b for j, b in enumerate(m.capacity))
        )
        assert optimum == best
        if reduced.active and reduced.active[0] == 0:
            q = [SCALE] + [0] * (len(m.capacity) - 1)
            target = best - reduced.constant
            assert project(m, m.options, q, target)["bound"] >= target
            checked += 1
    assert checked >= 20


def test_match_exact_single_budget():
    for i in range(6):
        p = fixtures.cash_case(i)
        opt = oracle.digital_exact(p)
        m = matrix(p)
        for units in (1, SCALE):
            q = [units, 0, 0, 0]
            assert project(m, m.options, q, opt)["bound"] >= opt
            assert project(m, m.options, q, opt + 1)["bound"] == opt


def test_no_false_rejection_with_two_tight_limits():
    p = fixtures.bridge()
    opt = oracle.exact(p)[1]
    m = matrix(p)
    for q in ([SCALE * 3, 0, 2 * SCALE, 2 * SCALE], [SCALE * 2, 0, 0, SCALE * 19]):
        assert project(m, m.options, q, opt)["bound"] >= opt
        assert project(m, m.options, q, opt + 1)["bound"] == opt
