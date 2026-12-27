"""Tiny golden examples, tampered development rows and a second exact hindsight solver."""

from copy import deepcopy
from itertools import product
import json

import numpy as np
import pytest

from . import bounds, review


@pytest.fixture(scope="module")
def registered():
    return review.load()[0], review.index()


def test_first_period_matches_including_alternative_bounds(registered):
    first, export = registered
    scores, balances, bounds_row = review.period(first, 1, export)
    assert scores["base",review.FOCUS]["served_bundles"] == 11645
    assert balances["base",review.FOCUS]["loaded_k"] == 53035000
    reference = json.loads((review.ART/"limits.json").read_text(encoding="utf-8"))
    review.equal(bounds_row, reference["rows"][0])


@pytest.mark.parametrize("scene", review.SCENES)
def test_reordered_schedule_is_not_original_even_if_equivalent(registered, scene):
    source, export = registered
    fake = deepcopy(source)
    tag = fake["panels"]["periodic"][scene]["decision_hash"]
    plan = fake["schedules"][tag]
    plan[0], plan[1] = plan[1], plan[0]
    with pytest.raises(ValueError, match="lịch và nhật ký"):
        review.period(fake, 1, export)


def test_forged_identity_fails_before_instance(registered, monkeypatch):
    first, export = registered
    monkeypatch.setattr(review, "instance", lambda seed: pytest.fail("unexpected generator use"))
    with pytest.raises(ValueError, match="phạm vi"):
        review.period(dict(first, seed=None), 1, export)


def test_paired_csv_rows_cannot_be_swapped(registered):
    first, original = registered
    export = original.copy()
    base = first["seed"], "base", "periodic"
    other = first["seed"], "reversal", "periodic"
    export[base], export[other] = export[other], export[base]
    with pytest.raises(ValueError, match="CSV"):
        review.period(first, 1, export)


def test_forged_terminal_cost_in_two_views(registered):
    first, original = registered
    row = deepcopy(first)
    row["panels"]["periodic"]["base"]["full_k"] += 1
    k = first["seed"], "base", "periodic"
    export = original.copy()
    export[k] = dict(export[k], full_k=str(int(export[k]["full_k"])+1))
    with pytest.raises(ValueError, match="full_k"):
        review.period(row, 1, export)


def test_anticipating_the_regime():
    clocks = {k:np.zeros((1, 14), dtype=int) for k in review.SCENES}
    traces = {k:[] for k in clocks}
    clocks["shift"][0, 9] = 1
    with pytest.raises(ValueError, match="trước khi quan sát"):
        review.same_prefix(clocks, traces)
    clocks["shift"][0, 9] = 0
    clocks["shift"][0, 10] = 1
    review.same_prefix(clocks, traces)


@pytest.mark.parametrize("initial", [48, 49, 50])
def test_integer_cutoff_not_rounded(initial):
    data = dict(ids=[0], capacities=[50], initial=[initial], visits=1, terminal=[1])
    ledger, balance, plan, _ = review.flow(data, [[50]+[0]*13], [[0, 0, 1]], "reference")
    assert ledger["met"] == (initial >= 49)
    assert ledger["holding_k"] == 0
    assert ledger["operating_k"] == 25+12*(50-initial)
    assert ledger["full_k"] == 25+12*(51-initial)
    assert balance["no_load"] == 1 and balance["withdrawn_k"] == initial*5000
    assert plan[0, 0] == 1


@pytest.mark.parametrize("bad", [[[0,0,4]], [[0, 0, True]], [[0,14,1]], [[0,0,1],[0,0,3]],
                                 [[0,0,1],[0,1,2],[0,2,3]]])
def test_illegal_visit(bad):
    data = dict(ids=[0], capacities=[3], initial=[1], visits=2, terminal=[0])
    with pytest.raises(ValueError):
        review.flow(data, [[1]*14], bad, review.FOCUS)


@pytest.mark.parametrize("demand", [((3, 1, 0), (0, 0, 4)), ((3, 0, 3), (0, 1, 0)), ((1, 2, 3), (3, 2, 1))])
def test_backward_solver_against_all_partial_loads(demand):
    initial = [1, 0]
    capacities = [2, 3]
    best = [0]*7
    choices = (range(3),)*3 + (range(4),)*3
    for quantities in product(*choices):
        total = 0
        for i in (0,1):
            stock = initial[i]
            for t in (0,1,2):
                stock = max(stock, quantities[3*i+t])
                issued = min(stock, demand[i][t])
                stock -= issued
                total += issued
        n = sum(q > 0 for q in quantities)
        best[n] = max(best[n], total)
    assert bounds.opportunity(initial, capacities, demand).tolist() == np.maximum.accumulate(best).tolist()


def test_two_different_reasons_for_infeasibility():
    data = dict(initial=[0], capacities=[2], visits=1)
    fixed = np.empty((1,0), dtype=int)
    cap = bounds.certify(data, np.array([[3, 1]]), fixed)
    quota = bounds.certify(data, np.array([[2, 1]]), fixed)
    assert cap["least_total_visits"] is None and cap["physical_lost"] == 1
    assert quota["least_total_visits"] == 2 and quota["physical_lost"] == 0
    assert not cap["attainable"] and not quota["attainable"]
