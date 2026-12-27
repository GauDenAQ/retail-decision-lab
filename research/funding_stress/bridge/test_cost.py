"""Dimensional checks and counterexamples for the bridge surcharge."""
from copy import deepcopy
import pytest

from .. import SEEDS
from . import cost


@pytest.mark.parametrize("gain,area,root",[
    (1,36500,100.),(-1,-36500,100.),(1,-36500,None),(-1,36500,None),(1,0,None),(0,1,0.)
])
def test_crossing(gain,area,root):
    assert cost.crossing(gain,area)==root


def test_ratio_of_means_and_zero_effects():
    # Surcharge thresholds per row 100 and 200, ratio of averages 175 rather than 150.
    rows = []
    for j,_ in enumerate(SEEDS):
        x = 1 if j%2 else 3
        a = dict(score_k=1 if j%2 else 6, shortage_k_days=36500*x)
        b = dict(score_k=0,shortage_k_days=0)
        rows.append(dict(methods={"a":a,"b":b},keep_k_days=200000))
    results = cost.analyze(rows,"a","b")
    assert results["break_even_bp"] == pytest.approx(175)
    assert results["effect_k"]["100"]["ties"]==15
    assert results["effect_k"]["250"]["losses"]==30
    same = cost.analyze(rows,"a","a")
    assert same["break_even_bp"] is None and same["omitted_one_no_root"]==30


def test_shortage_cross_check():
    a,b,_ = cost.panel()
    changed = deepcopy(b[0])
    changed["base"]["dated"]["gap_k"] += 1
    with pytest.raises(ValueError,match="Base dated gap_k"):
        cost.one(a[0],changed)

