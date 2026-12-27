"""Small controls use every feasible route and every compatible hidden outcome."""
from copy import deepcopy
from fractions import Fraction as Q

import pytest

from quality.shift_review.oracle import tiny, Oracle
from quality.shift_review.source import hand

from . import DELAYS, LAWS, ORDER, RULES
from .choice import Law, Line, choose, curves, decide, envelope, forecast, locate
from .details import prepare, verify_curves
from .oracle import brute, validate


def same(line):
    return {key:deepcopy(line) for key in ORDER}


@pytest.mark.parametrize(("scenario","count"), [
    ("deadline",5), ("spill",5), ("locked",2), ("tiny",63)
])
def test_all_small_schedules(scenario, count):
    p = tiny() if scenario == "tiny" else hand(scenario)[0]
    plans = list(Oracle(p).schedules())
    assert len(plans) == count
    for rows in plans:
        cohort, locked, model = forecast(p, same(rows))
        validate(p, same(rows), cohort, locked, model)
        for law in LAWS:
            v = model["reference"][law]
            assert (v.score, v.cancelled, v.delayed) == brute(p, rows, law == "C")


def test_active_censoring_fee_exclusion_and_exact_boundaries():
    p = tiny()
    p["jobs"][0]["due"] = 25
    routes = same([[2,4],[1,3]])
    p["extra"] = 0
    size, locked, panel = forecast(p, routes)
    # Pending prior appointments 1 and 2 only. Active completion 25 or 30 under censoring.
    assert size == 2
    assert locked == Q(3*80000 + 48000, 4)
    for law in LAWS:
        assert panel["candidate"][law].bad(0) == 0
    p, _ = hand("deadline")
    p["jobs"][1]["minutes"] = 15
    _, _, estimates = forecast(p, same([[1,0]]))
    for law in LAWS:
        row = estimates["reference"][law]
        # Appointment 0 starts 10, 15 or 20 minutes late. Only 20 is strictly over 15.
        assert row.bad(0) == 1 and row.bad(15) == Q(1,5) and row.bad(30) == 0
    _, _, absent = forecast(p, same([[]]))
    assert all(absent["candidate"]["I"].bad(h) == 2 for h in DELAYS)


def test_locked_end_exactly_at_cut_and_no_eligible_remaining_holds():
    p, _ = hand("locked")
    p["cut"] = p["locked"][0][3] = 20
    p["absent"] = [0,1]
    plan = prepare(p,same([[],[]]))
    assert plan.cohort == 1 and plan.prefix == 80000
    assert set(plan.choices.values()) == {"reference"}
    assert all(plan.estimates["baseline"]["I"].bad(h)==1 for h in DELAYS)
    p["prior"][0] = [0]
    plan = prepare(p,same([[],[]]))
    assert plan.cohort == 0
    assert all(plan.estimates["candidate"]["C"].bad(h)==0 for h in DELAYS)


def test_shock_changes_best_order_and_robust_keeps_reference():
    p, _ = hand("spill")
    p["jobs"][0]["due"] = 25
    p["jobs"][1].update(due=50,value=105000)
    routes = same([[1,0]])
    routes["candidate"] = [[0,1]]
    plan = prepare(p, routes)
    verify_curves(plan)
    assert [plan.choices[30,0,k] for k in RULES] == ["candidate","reference","reference"]
    assert plan.estimates["candidate"]["I"].score == 154160
    assert plan.estimates["candidate"]["C"].score == 150800


@pytest.mark.parametrize("label", ["seed","scenario","methods","duration","realized"])
def test_hidden_signal_rejected(label):
    p, _ = hand("deadline")
    fixed = same([[0,1]])
    with pytest.raises(ValueError):
        decide(dict(p, **{label:0}),fixed)
    with pytest.raises(ValueError):
        decide(p,dict(fixed, **{label:0}))
    p["jobs"][0][label] = False
    with pytest.raises(ValueError):
        decide(p,fixed)


@pytest.mark.parametrize("bad", [[[0],[1]], [[],[2]], [[],[1,1]], [[],[True]], [[1],[]]])
def test_reject_whole_menu_if_any_route_infeasible(bad):
    p,_ = hand("locked")
    fixed = same([[],[1]])
    fixed["baseline"] = bad
    with pytest.raises(ValueError):
        decide(p,fixed)


def test_one_point_winner_and_equal_slopes():
    # At p=5/2 reference is tied with the two neighboring leaders and wins by priority.
    opts = {k:(("I",Line(x,y)),) for k,x,y in
            [("reference",15,2),("candidate",20,4),("p07",10,0),("baseline",9,0)]}
    path = envelope(opts)
    assert [at for at,_,_ in path] == [0,Q(5,2)]
    assert locate(path,2).selected == "candidate"
    assert locate(path,Q(5,2)).tied == ("reference","candidate","p07")
    assert locate(path,3).selected == "p07"
    assert locate(path,10**17).selected == "p07"


def test_robust_policy_may_switch_twice_and_uses_worst_gain_not_worst_level():
    # Model I gives gain -1+c, C gives 7-c. R buys the alternative only on (1,7).
    def item(score,lost):
        return Law(Q(score),Q(lost),(Q(0),)*5)
    menu = {k:{"I":item(100,1),"C":item(1000,1)} for k in ORDER}
    menu["candidate"] = {"I":item(99,0),"C":item(1007,2)}
    opts = curves(menu,30,"R")
    parts = envelope(opts)
    assert [x for x,_,_ in parts]==[0,1,4,7]
    for f in [Q(i,3) for i in range(35)]:
        selection = locate(parts,f)
        assert selection == choose(opts,f)
        assert selection.selected == ("candidate" if 1 < f < 7 else "reference")
        assert selection.line.at(f) == max(0,min(f-1,7-f))


@pytest.mark.parametrize("bad", [-1,True,0.,float("nan")])
def test_only_exact_nonnegative_fees(bad):
    p, _ = hand("deadline")
    with pytest.raises(ValueError):
        decide(p,same([[0,1]]),fee=bad)



def test_hand_example_more_money_but_keep_the_appointment():
    p, _ = hand("deadline")
    p["horizon"] = 70
    p["jobs"][0].update(minutes=15, due=70)
    p["jobs"][1].update(minutes=40, due=40, value=20000)
    alternatives = same([[0,1]])
    alternatives["candidate"] = [[1,0]]
    plan = prepare(p, alternatives)
    verify_curves(plan)
    for m in LAWS:
        a = plan.estimates["reference"][m]
        b = plan.estimates["candidate"][m]
        assert a.score == 112000 and b.score == 118400
        assert a.bad(30) == 0 and b.bad(30) == 1
        assert brute(p,alternatives["candidate"],m=="C") == (b.score,b.cancelled,b.delayed)
    for rule in RULES:
        assert plan.choices[30,6000,rule] == "candidate"
        assert plan.choices[30,14000,rule] == "reference"
        assert locate(plan.boundaries[30,rule],6400).tied == ORDER

