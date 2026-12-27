"""Fast mutation and recurrence tests. Full ledger and optimizer use a separate CLI.

Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận
"""
from copy import deepcopy
from itertools import product
from math import comb, fsum

import numpy as np
import pytest

from pilots.refill.policy import Window
from quality.early_review import review as prior
from research.contingent_refill import policy

from . import FOCUS, NEW, TIMES, audit, cash, digest, replica, signal


@pytest.fixture(scope="module")
def first():
    seeds, labels = prior.existing()
    s = seeds[0]
    return prior.requests(s, labels[s, "base"])


def test_unobservable_extra_booking(first):
    d, paths = first
    _, (supply, paid) = cash.execute(d, [], paths["base"])
    w = Window(supply[:, :4], paid[:, :4])
    possible = np.count_nonzero(w.available)
    assert possible == 538
    assert np.array_equal(policy.observations_at(d, 4, 604-possible, [w]),
                          supply[:, 3]-paid[:, 3])
    with pytest.raises(ValueError, match="Quota"):
        policy.observations_at(d, 4, 604-possible-1, [w])


def test_wrong_day_and_future(first):
    data, paths = first
    for key in ("seed", "demand", "scenario"):
        with pytest.raises(ValueError):
            policy.Planner(dict(data, **{key: []}), 180, 75)
    _, (u, x) = cash.execute(data, [], paths["base"])
    for day in (0, 4, 7, 10):
        with pytest.raises(ValueError, match="completed"):
            signal.identify(signal.public_mean(data["history"]), day,
                            (u[:, :day+1], x[:, :day+1]), True)
    with pytest.raises(ValueError):
        policy.observations_at(data, 4, 604, [Window(u[:, :5], x[:, :5])])


def test_fees_and_censoring(first):
    data, paths = first
    m = next(i for i, x in enumerate(data["initial"]) if x > 0)
    old, history = cash.execute(data, [], paths["base"], fixed=True)
    new, _ = cash.execute(data, [[m, 0, 1]], paths["base"])
    assert new["empty_trips"] == 1
    assert new["operating_k"] == old["operating_k"] + 325
    assert new["daily"]["closing"] == old["daily"]["closing"]
    # Raise unobserved unmet demand only. All three observed histories must coincide.
    u, x = history
    altered = paths["base"].copy()
    altered[u == x] += 1
    changed, trace = cash.execute(data, [], altered)
    assert changed["shortage_bundles"] > old["shortage_bundles"]
    assert np.array_equal(trace, history)
    mu = signal.public_mean(data["history"])
    for day in (4, 7, 10):
        a = signal.identify(mu, day, tuple(a[:, :day] for a in trace), True)
        b = signal.identify(mu, day, tuple(b[:, :day] for b in history), True)
        assert a == b


def test_replay_rejects_illegal_rows(first):
    data, _ = first
    for bad in ([[True, 0, 1]], [[0, 1, 0]], [[1, 14, 1]], [[0, 0, 1000]],
                [[0, 0, 1]]*2, [[0, 1, 1], [0, 0, 1]], [[1, 0, 1]]*605):
        with pytest.raises(ValueError):
            cash.visits(data, bad)


def test_receipt_even_when_no_stock_added():
    rows = [[0, 3, 1]]
    logs = [dict(day=d, remaining=604-int(d>0), committed=digest(cash.wave(rows, d)))
            for d in TIMES[:-1]]
    cash.receipt(rows, logs)
    for key, val in (("remaining", 604), ("day", False), ("committed", "a"*64)):
        bad = deepcopy(logs)
        bad[1][key] = val
        with pytest.raises(ValueError):
            cash.receipt(rows, bad)


def test_temporal_boundary():
    traces = {s:[0, 4, 7, 10] for s in ("base", "shift", "reversal")}
    agenda = {s:list(range(14)) for s in traces}
    agenda["reversal"][10] = -1
    cash.prefix(traces, agenda)
    agenda["reversal"][9] = -1
    with pytest.raises(ValueError, match="prefix"):
        cash.prefix(traces, agenda)
    agenda["reversal"][9] = 9
    traces["shift"][2] = 100
    with pytest.raises(ValueError, match="before"):
        cash.prefix(traces, agenda)


def test_illegal_forecast_trace():
    valid = dict(group="QH", day=7, remaining=100, quota=10, shadow=0., probes=[[0.,10,90.]],
                 expected=[62., 83.], projected_micro_k=125, before_micro_k=150)
    audit.grid(valid, NEW[FOCUS], 9, 100)
    for key, v in (("quota", 11), ("projected_micro_k", -1), ("shadow", 1.),
                   ("quota", True), ("probes", [[0.,10,90.], [1.,1,5.]])):
        with pytest.raises(ValueError):
            audit.grid({**valid,key:v}, NEW[FOCUS], 9, 100)


def test_nb_integer_moments():
    means = [0., 1.25, 7.]
    law = replica.transition(means, 8)
    for i, mean in enumerate(means):
        pmf = [comb(11+k, k)*(12/(12+mean))**12*(mean/(12+mean))**k for k in range(160)]
        for y in range(8):
            held = fsum(max(0, y-k)*p for k, p in enumerate(pmf))
            lost = fsum(max(0, k-y)*p for k, p in enumerate(pmf))
            assert law.end[i,y] == pytest.approx(held, abs=1e-12)
            assert law.lost[i,y] == pytest.approx(lost, abs=1e-12)
            assert law.move[i,y].sum() == pytest.approx(1., abs=1e-12)
            assert law.move[i,y,0] == pytest.approx(sum(pmf[y:]), abs=1e-12)


def test_menu_allocation_by_exhaustion():
    calendars = np.array([[[0,0], [0,1], [1,0], [1,1]]]*3)
    matrix = np.array([[5.,4.,4.,1.], [3.,1.,0.,2.], [4.,1.,3.,1.]])
    slots = calendars.sum(axis=2)
    for left in range(7):
        choices = []
        for plan in product(range(4), repeat=3):
            trips = tuple(int(slots[i,j]) for i,j in enumerate(plan))
            fee = sum(matrix[i,j] for i,j in enumerate(plan))
            if sum(trips) <= left:
                choices.append((fee, sum(trips), trips[::-1], plan))
        ideal = min(choices)
        amount, chosen = replica.allocate(calendars, matrix[:, None, :], np.zeros(3, int), left)
        assert amount == int(1e6*ideal[0])
        assert tuple(chosen) == ideal[-1]


def test_network_surpasses_target_but_local_machine_does_not():
    from .case import explain
    r = explain()
    assert r["network"]["fill_rate"] == 11453/11683
    assert r["network"]["operating_k"] == 55926
    assert r["network"]["full_k"] == 57702
    assert r["machine"] == 65 and r["fill"] == 57/77
    assert r["history"][9]["opening"] == 4
    assert sum(v["loaded"] for v in r["history"]) == 29
    assert [v["lost"] for v in r["history"][12:]] == [13, 7]


def test_stock_distribution_under_a_fixed_calendar():
    # Closed-form one-day transition with a nonzero opening balance.
    law = replica.transition([1.5], 4)
    plans = np.array([[[0, 0], [1, 0], [3, 2]]])
    dist = replica.distributions(plans, np.array([2]), [law, law])
    for idx, opening in enumerate((2,2,3)):
        assert np.allclose(dist[1][0,:,idx], law.move[0,opening], rtol=0, atol=1e-14)


def test_backward_prices_against_forward_expectations():
    cap = np.array([3])
    initial = np.array([1])
    y = np.arange(4)
    tail = (np.array([[24.,12.,0.,0.]]), np.zeros((1,4)))
    branches = []
    for mode, p, fee, means in [("H", .75, 180, [1., 3.]), ("Q", .25, 12, [1., .8])]:
        laws = [replica.transition([mu], 4) for mu in means]
        branches.append(replica.Branch(mode,p,25.,fee,laws,tail))
    original, _, _, _ = replica.optimize(cap, branches)
    plans, prices, _, _ = replica.optimize(cap, branches, original, initial)
    assert np.array_equal(original>0, plans>0)
    for k, booking in enumerate(plans[0]):
        total = 0.
        for br in branches:
            prob = np.eye(4)[1]
            cost = 0.
            for t, target in enumerate(booking):
                available = np.maximum(y, target)
                moment = br.laws[t].end + br.shortage*br.laws[t].lost
                cost += np.dot(prob, moment[0,available]) + (25 if target else 0)
                prob = prob @ br.laws[t].move[0,available]
            cost += np.dot(prob, tail[0][0])
            total += br.weight*cost
        assert prices[0,1,k] == pytest.approx(total, abs=1e-9, rel=0)


def test_modified_decision_marks_even_with_valid_digest(first):
    data, paths = first
    source = audit.load()[0]
    item = source["panels"][FOCUS]["reversal"]
    rows = source["schedules"][item["decision_hash"]]
    log = source["traces"][item["trace"]]
    _, obs = cash.execute(data, rows, paths["reversal"])
    mean = signal.public_mean(data["history"])
    for field, value in [("projected_micro_k",-1), ("before_micro_k",False),
                         ("observed",log[1]["observed"]), ("signals",[0.1]),
                         ("probes",log[0]["probes"]+[[0.,180,1234.]])]:
        altered = deepcopy(log)
        altered[0][field] = value
        assert digest(altered) != item["trace"]
        with pytest.raises(ValueError):
            audit.inspect_stage(data, mean, FOCUS, rows, obs, altered, None)


def test_zero_visits_and_weak_machine_exclusion():
    # Deterministic arithmetic fixture. One machine has no requests.
    d = dict(initial=[0,49], capacities=[1,50], terminal=[1,0], ids=[0,1])
    demand = np.zeros((2,14), int)
    demand[1,0] = 50
    r, _ = cash.execute(d, [], demand)
    assert r["met"] and r["worst_machine"] == r["worst_decile"] == .98
    assert r["below90"] == 0 and r["terminal_cost_k"] == 12
    assert r["operating_k"] == 312 and r["full_k"] == 324
    demand[1,0] += 1
    assert not cash.execute(d, [], demand)[0]["met"]
