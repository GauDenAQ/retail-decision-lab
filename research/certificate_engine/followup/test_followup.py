"""Post-hoc staffing relaxation is only an upper bound, including on artificial open cases."""

from random import Random

import pytest

from dispatch.test_audit_oracle import tiny
from research.portfolio_solver.cases import phone, remote
from ..api import Limits, prove
from ..test_certificate import all_plans
from ..verify import canonical
from . import finish


def test_followup_against_full_assignments():
    rng = Random(51_300)
    for seed in range(42_001, 42_401):
        p = tiny(seed)
        plans = list(all_plans(p))
        optimum = max(v for v, _ in plans)
        _, rows = rng.choice(plans)
        r = prove(p, rows, limits=Limits(seconds=0))
        before = canonical(r)
        s = finish(p, rows, r)
        assert s["score"] <= optimum <= s["second_upper"] <= s["primary_upper"]
        assert before == canonical(r)


def test_follows_only_verified_claims():
    p = remote([(4, 5), (3, 4)], 5)
    original = [[0, None]]
    r = prove(p, original, limits=Limits(seconds=0))
    s = finish(p, original, r)
    assert s["primary_upper"] == 9 and s["second_upper"] == 5
    r["summary"]["upper"] = 5
    with pytest.raises(ValueError):
        finish(p, original, r)


def test_staff_relaxation_may_remain_open():
    p = phone()
    rows = [[0, 0]]
    r = prove(p, rows, limits=Limits(seconds=0))
    s = finish(p, rows, r)
    assert s["original_status"] == "open" and s["open_gap"] == 40
