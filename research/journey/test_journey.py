"""Small oracles, information boundaries and bad artifacts."""
from copy import deepcopy
from dataclasses import replace
from itertools import product
import json
from unittest.mock import patch

import pytest

from . import api, check, policy, tiny, world


@pytest.fixture(scope="module")
def sample():
    return {s: json.loads(json.dumps(api.run(6101, s), allow_nan=False)) for s in world.CONDITIONS}


def test_reproducible_paired_and_neutral(sample):
    assert len({r["public_hash"] for r in sample.values()}) == 1
    assert len({r["world_hash"] for r in sample.values()}) == 1
    assert len({r["input_hash"] for r in sample.values()}) == len(sample)
    for s, record in sample.items():
        assert record == api.run(6101, s)
        assert api.audit(record) == []
        for k, m in record["methods"].items():
            assert m["rescued"]-m["harmed"] == m["score"] == m["completed"]-m["natural"]
            assert sum(m["by_step"]) == m["contacts"] == sum(m["by_channel"])
            assert m["completed_24h"] <= m["completed"] <= record["n"]
            assert m["minutes"][0] <= 75 and m["minutes"][1] <= 75
            assert m["cost_kvnd"] >= 0
            if s == "null":
                assert m["score"] == m["conditional_gain"] == 0
                assert record["decisions"][k]["final"] == record["decisions"]["none"]["final"]
    assert sample["late_harm"]["methods"]["candidate"]["score"] < 0


def test_nonanticipation_and_same_cohort(sample):
    for k in policy.NAMES:
        d = sample["base"]["decisions"][k]
        for r in sample.values():
            assert r["decisions"][k]["now"] == d["now"]
            assert r["decisions"][k]["reserved"] == d["reserved"]
        for key in ("observed", "later"):
            assert d[key] == sample["late_harm"]["decisions"][k][key]
    for r in sample.values():
        d = r["decisions"]
        assert d["booked"]["now"] == d["candidate"]["now"]
        assert d["booked"]["observed"] == d["candidate"]["observed"]
        assert [[i, c] for i, j, c in d["timing_now"]["now"]] == d["timing_wait"]["reserved"]
    cases, hidden = world.draw(6102)
    assert policy.first(cases, (75,75)) == policy.first(cases[::-1], (75,75))
    # Holding observations fixed while varying later potential outcomes cannot
    # change a decision. Fields of hidden outcomes do not exist on a Case.
    assert all(not hasattr(q, "u") and not hasattr(q, "retained") for q in cases)
    observations = world.morning(cases, hidden, "base", {})
    for q in cases:
        if q.stage < 3:
            assert observations[q.id][0] >= q.stage


def test_independent_small_dp_and_certificate():
    O = policy.Offer
    groups = [[O(0, 0, 0, 0, 5, 36), O(0, 0, 0, 1, 4, 25)],
              [O(1, 0, 0, 0, 4, 26), O(1, 0, 0, 1, 4, 26)],
              [O(2, 0, 0, 0, 4, 26), O(2, 0, 1, 1, 5, 33)]]
    options = {i: [(x.period, world.CHANNELS[x.c], x.minutes, x.value) for x in g]
               for i, g in enumerate(groups)}
    for caps in product(range(10), repeat=2):
        valid = [tuple(x for x in row if x) for row in product(*[[None]+g for g in groups])
                 if all(sum(x.minutes for x in row if x and x.period == t) <= cap
                        for t, cap in enumerate(caps))]
        chosen = policy.optimize(groups, caps)
        assert sum(x.value for x in chosen) == max(sum(x.value for x in row) for row in valid)
        assert tuple(chosen) in valid
        check.certify(options, {a.i:(a.period, world.CHANNELS[a.c]) for a in chosen}, caps)
    assert sum(a.value for a in policy.greedy(groups[:1], (), 8)) == 36
    assert sum(a.value for a in policy.optimize(groups, (8,0))) == 52
    with pytest.raises(ValueError):
        check.certify(options, {0:(0, "chat")}, (8,0))


def test_clairvoyant_small_and_realized_loss():
    toy, hidden = tiny.toy()
    all_rows = tiny.clairvoyant()
    assert len(all_rows["schedules"]) == 13 and all_rows["upper"] == 2
    for a,b,v in all_rows["schedules"]:
        first = {} if a is None else {a:0}
        last = {} if b is None else {b:0}
        obs = world.morning(toy, hidden, "base", first)
        actual = world.final(toy, hidden, "base", obs, first, last)
        assert actual.count(4)-1 == v
    now, reserved = policy.first(toy, (3,3))["candidate"]
    assert (now, reserved) == ({1:0}, {0:0})
    seen = world.morning(toy, hidden, "base", now)
    late = policy.second("candidate", toy, seen, now, reserved, 3)
    assert late == {0:0}
    assert world.final(toy, hidden, "base", seen, now, late).count(4)-1 == 1


def test_no_skipping_or_forcing_self_completers_and_consent():
    cases, hidden = tiny.toy()
    q = replace(cases[0], stage=1, p=(.6, .5, .7, .8))
    h = replace(hidden[0], u=(.01, .1, .9, .01))
    obs = world.morning((q,), (h,), "base", {})
    assert obs == ((2,True),)
    assert world.final((q,), (h,), "base", obs, {}, {}) == (2,)
    assert not policy.second("candidate", (q,), ((4,True),), {}, {}, 100)
    assert not policy.second("candidate", (q,), ((2,False),), {}, {}, 100)
    assert not policy.second("candidate", (q,), obs, {0:0}, {}, 100)
    assert not policy.second("candidate", (replace(q, age=49),), obs, {}, {}, 100)
    assert policy.second("candidate", (replace(q, age=48),), obs, {}, {}, 100)
    assert not policy.offers((replace(q, age=73),))
    assert policy.offers((replace(q, age=72),))
    assert not policy.offers((replace(q, recent=2),))
    assert not policy.offers((replace(q, consent=False),))
    assert all(o.c == 1 for g in policy.offers((replace(q, digital=.249),)) for o in g)
    assert any(o.c == 0 for g in policy.offers((replace(q, digital=.25),)) for o in g)


@pytest.mark.parametrize("caps", [(0,0), (0,12), (12,0), (4,11), (80,4)])
def test_individual_budgets(caps):
    r = api.run(6102, "base", n=80, caps=caps)
    assert not api.audit(r)
    for stats in r["methods"].values():
        assert all(t <= cap for t,cap in zip(stats["minutes"], caps))
        if sum(caps) == 0:
            assert stats["score"] == stats["contacts"] == stats["cost_kvnd"] == 0


def test_auditor_independent_and_corrupted_records(sample):
    r = sample["base"]
    with patch.object(api, "run", side_effect=AssertionError), \
         patch.object(policy, "optimize", side_effect=AssertionError), \
         patch.object(policy, "first", side_effect=AssertionError), \
         patch.object(policy, "second", side_effect=AssertionError), \
         patch.object(world, "final", side_effect=AssertionError):
        assert not api.audit(r)
    corrupt = deepcopy(r)
    d = corrupt["decisions"]
    d["fifo"]["now"][0][1] = (d["fifo"]["now"][0][1]+1)%4
    d["rate"]["now"].append(d["rate"]["now"][0])
    d["candidate"]["reserved"].clear()
    d["booked"]["now"][0][0] = True
    d["rolling"]["observed"][0][0] += 1
    d["timing_wait"]["later"][0][2] = "invalid"
    d["timing_now"]["final"][2] += 1
    corrupt["methods"]["none"]["score"] = False
    assert {e.split(":")[0] for e in api.audit(corrupt)} == set(policy.NAMES)
    for key in ("public_hash", "input_hash", "world_hash", "methods", "scenario", "n", "caps", "seed"):
        assert api.audit({**r,key:None})
    swapped = deepcopy(r)
    for k in ("methods", "decisions"):
        swapped[k]["rolling"] = swapped[k]["fifo"]
    assert api.audit(swapped)
    assert api.audit(None) and api.audit({})


@pytest.mark.parametrize("seed,scenario,n,caps", [
    (True,"base",20,(0,0)), (6101,"future",20,(75,75)), (6101,"fast",0,(2,3)),
    (6101,"base",20,(True,3)), (6101,"base",20,(-1,2)), (6101,"base",20,(2,))])
def test_invalid(seed, scenario, n, caps):
    with pytest.raises(ValueError):
        api.run(seed, scenario, n, caps)
