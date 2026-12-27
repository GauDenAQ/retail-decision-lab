"""A policy must be blind to both unserved volume and future demand."""

from copy import deepcopy

import numpy as np
import pytest

from pilots.refill import engine
from pilots.refill.policy import Window
from research.early_service import study

from . import ledger, policy, report, runner, verify


@pytest.fixture(scope="module")
def data():
    seed = study.dataset()[0][0]
    return study.spec.public(seed)[0]


def test_only_development_data_and_registered_methods():
    assert len(runner.CONTROLS) == 14 and len(runner.RULES) == 9
    assert len(set(runner.NAMES)) == 23
    assert [r.name for r in runner.CORE] == [report.CONTROL, report.SHARED, report.CARRY, report.BOTH]
    with pytest.raises(ValueError):
        runner.capture({"seed":None})
    with pytest.raises(ValueError):
        policy.Rule(True, False, False)


@pytest.mark.parametrize("field", ["truth", "path", "seed", "future", "labels", "scenario"])
def test_no_hidden_fields_in_public_profile(field, data):
    with pytest.raises(ValueError):
        policy.Planner(dict(data, **{field:[]}), 180, 75)


def test_zero_supply_cannot_count_as_a_visit():
    data = {"initial":[1], "capacities":[2]}
    history = (Window(np.array([[1,0,0,0]]), np.array([[1,0,0,0]])),)
    for remaining in (604,603):
        assert policy.observations_at(data,4,remaining,history).tolist() == [0]
    with pytest.raises(ValueError, match="Quota"):
        policy.observations_at(data,4,602,history)


def test_minimum_number_of_actual_refills():
    data = {"initial":[0], "capacities":[3]}
    w = Window(np.array([[3,1,1,2]]), np.array([[2,0,1,1]]))
    with pytest.raises(ValueError, match="Quota"):
        policy.observations_at(data,4,603,[w])
    assert policy.observations_at(data,4,602,[w]).tolist() == [1]


@pytest.mark.parametrize("actual,paid", [([1,1,1,2],[1,0,2,0]), ([0,1,1,1],[0,1,1,0]),
                                           ([3,1,1,1],[2,0,0,1]), ([1,0,0,0],[0,0,0,0])])
def test_impossible_physical_windows(actual, paid):
    prior = Window(np.array([actual]), np.array([paid]))
    with pytest.raises(ValueError):
        policy.observations_at(dict(initial=[1],capacities=[2]), 4, 602, [prior])


def test_cannot_consume_a_whole_week_at_first_revision(data):
    window = Window(np.ones((180,7), int), np.ones((180,7), int))
    with pytest.raises(ValueError):
        policy.observations_at(data,4,604,[window])
    with pytest.raises(ValueError):
        policy.observations_at(data,7,604,[window])
    with pytest.raises(ValueError):
        policy.observations_at(data,1,604,[])


def test_observation_censoring_and_history_only(data):
    # Both requests exhaust every machine without restocking; latent excess differs.
    low = np.zeros((180,7), dtype=int)
    low[:,0] = data["initial"]
    high = low+8
    goals = np.zeros_like(low)
    def past(d):
        first = engine.observe(np.asarray(data["initial"]), goals[:,:4], d[:,:4])
        second = engine.observe(np.zeros(180,dtype=int), goals[:,4:], d[:,4:])
        return [first, second]
    a,b = past(low),past(high)
    assert runner.observed(a) == runner.observed(b)
    planner = policy.Planner(data,180,75)
    rule = runner.CORE[-1]
    chosen = planner.select(rule,7,604,a)
    assert planner.select(rule,7,604,b) == chosen
    assert all(7 <= r["day"] < 10 for r in chosen[0])


def test_last_stage_cannot_use_latent_labels():
    forecast = np.full((1,14),10.)
    w0 = Window(np.full((1,4),25), np.full((1,4),4))
    w4 = Window(np.full((1,3),25), np.full((1,3),4))
    w7 = Window(np.full((1,3),25), np.full((1,3),16))
    assert policy.branches(7,forecast,[w0,w4],True)[0] == "QH"
    assert policy.branches(7,forecast,[w0,w4],False)[0] == "H"
    assert policy.branches(10,forecast,[w0,w4,w7],True)[0] == "H"
    assert policy.branches(10,forecast,[w0,w4,w4],True)[0] == "Q"


def test_tampering_with_prices_and_time(data):
    saved = verify.read()[0]
    name = report.BOTH
    card = saved["panels"][name]["base"]
    triples = saved["schedules"][card["decision_hash"]]
    marks = saved["traces"][card["trace"]]
    _, rng = study.spec.public(saved["seed"])
    path = study.make_path(data,rng,"base")
    mean = verify.fit(data["history"]).mean
    bad = deepcopy(card)
    bad["operating_k"] += 1
    with pytest.raises(ValueError, match="Accounting"):
        verify.check_case(data, bad, name, path, marks, triples, mean)
    log = deepcopy(marks)
    log[2]["observed"] = marks[3]["observed"]
    changed = dict(card, trace=study.spec.digest(log))
    with pytest.raises(ValueError, match="information"):
        verify.check_case(data, changed, name, path, log, triples, mean)


def test_empty_visit_is_paid_and_wrong_quota_rejected(data):
    machine = next(i for i,s in enumerate(data["initial"]) if s > 0)
    request = np.ones((180,14),dtype=int)
    trip = [dict(id=machine,day=0,target=1)]
    before = ledger.score(data,[],request,False)
    after = ledger.score(data,trip,request,True)
    assert after["empty_trips"] == 1
    assert after["operating_k"] == before["operating_k"]+325
    assert after["daily"]["loaded"] == before["daily"]["loaded"]
    with pytest.raises(ValueError):
        ledger.score(data,trip*605,request)


def test_recreate_the_common_day7_dispatch():
    a = verify.dispatch(1,"reversal",report.BOTH,7)
    b = verify.dispatch(1,"shift",report.BOTH,7)
    assert a == b and a["day"] == 7 and a["through"] == 9
    assert a["trips"] == len(a["planned"]) <= a["remaining"]


def test_bad_cohort_binding(monkeypatch):
    monkeypatch.setattr(verify, "DIGEST", "0"*64)
    with pytest.raises(ValueError, match="archive"):
        verify.read()


@pytest.mark.parametrize("alteration", ("negative", "fraction", "probe", "repeat", "type", "extra"))
def test_rehashed_bad_forecast_structure(alteration):
    saved = verify.read()[0]
    mark = deepcopy(saved["traces"][saved["panels"][report.BOTH]["reversal"]["trace"]][0])
    if alteration == "negative":
        mark["projected_micro_k"] = -1
    elif alteration == "fraction":
        mark["before_micro_k"] += .5
    elif alteration == "probe":
        mark["probes"] = mark["probes"][1:]
    elif alteration == "repeat":
        mark["probes"].append([0.,180,1234.])
    elif alteration == "type":
        mark["probes"][0][1] = True
    else:
        mark["diagnostic"] = "extra"
    with pytest.raises(ValueError):
        verify._grid(mark, "NQH", 0, mark["quota"], 604, runner.CORE[-1])
