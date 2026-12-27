"""VND boundaries, delayed liability, independent oracle and corrupt-record tests."""

from copy import deepcopy
from fractions import Fraction
from itertools import product
import json
import sys

import lab
import numpy as np
import pytest

from projects.P06 import model
from . import api, audit as verifier, ledger, policy, study
from .spec import (CASES, DISCLAIMER, FIXED, H, HISTORIES, METHODS, N, OFF, Noise,
                   Rule, digest, instance)


@pytest.mark.parametrize("refund,expected", [
    (9999, 10000), (10000, 10000), (10001, 0), (1010000, 0), (2000000, 0)])
def test_one_dong(refund, expected):
    rule = Rule(1_000_000, 100, 15_000)
    assert verifier.grant(1010000, refund, rule) == expected
    assert model.cashback_vnd(1010000, refund, *rule) == expected
    assert ledger.reward(np.array([max(0,1010000-refund)]), rule).item() == expected


def test_cap_floor_types():
    rule = Rule(0, 25, 15000)
    amounts = [0, 1, 399, 400, 5_999_999, 6_000_000, 6_000_001, 10**14]
    expected = [0, 0, 0, 1, 14999, 15000, 15000, 15000]
    assert [verifier.grant(x, 0, rule) for x in amounts] == expected
    assert ledger.reward(np.asarray(amounts), rule).tolist() == expected
    for x in [True, -1, 1., None]:
        with pytest.raises(ValueError):
            verifier.grant(x, 0, rule)


def micro(n=1, coin=9999, base=800000):
    d = {"base":[base]*n, "interest":[250]*n, "wallet":[1120000]*n,
         "budget":35000*n, "id":list(range(n))}
    noise = Noise(np.full(n,1000), np.full(n,1000), np.zeros(n,dtype=int),
                  np.full((10,n),9999))
    noise.cancellations[2] = coin
    return d, noise


@pytest.mark.parametrize("coin,early,late", [(149,1,0), (150,0,1), (249,0,1), (250,0,0)])
def test_moved_bill_consumed_even_after_stop(coin, early, late):
    d, noise = micro(coin=coin)
    tape = ledger.prepare(d, 0, noise)
    a = Rule(1000000,100,15000)
    total, periods, receipts = ledger.replay(d, [tape]*4, [a,OFF,OFF,OFF])
    p,q = periods[:2]
    assert p["charged_count"] == 1 and p["charged_vnd"] == 140000
    assert p["moved_out_vnd"] == 80000 == q["moved_in_vnd"]
    assert q["paid_vnd"] == 0 and q["actual_vnd"] == 720000
    assert p["switched_early_count"] == early and p["switched_late_count"] == late
    assert p["paid_vnd"] == 10200*(1-early)
    assert p["due_vnd"] == 10200*(1-early-late)
    assert total["transfer_vnd"] == (1-early-late)*140000
    assert total["actual_count"]-total["ordinary_count"] == 1-early-late
    if late:
        assert receipts == [0,8160,0,0,0]
        assert total["written_off_vnd"] == 2040 and total["operations_vnd"] == 920
        assert total["profit_vnd"] == -2960
    row, moved = verifier.ticket(800000,1120000,250,(1000,1000,0,noise.cancellations[:,0].tolist()),
                                  0,a,False,True)
    assert row == p and moved


def test_no_horizon_escape_and_all_caps():
    d, noise = micro(5, base=100000000)
    tape = ledger.prepare(d,0,noise)
    a = Rule(0,100,35000)
    total, periods, _ = ledger.replay(d,[tape]*H,[a]*H)
    assert total["paid_vnd"] == total["committed_vnd"] == 4*5*35000
    assert total["at_cap"] == 4*5 and total["budget_slack_vnd"] == 0
    assert total["transfer_vnd"] == 0 and total["score"] < 0
    with pytest.raises(ArithmeticError):
        ledger.replay(dict(d,budget=d["budget"]-1),[tape]*H,[a]*H)
    with pytest.raises(ValueError):
        ledger.replay(d,[tape]*3,[a]*H)
    d, noise = micro(coin=200)
    tape = ledger.prepare(d,0,noise)
    total, periods, credits = ledger.replay(d,[tape]*H,[OFF]*3+[Rule(0,100,15000)])
    assert credits[-1] > 0 and sum(credits[:-1]) == 0
    assert total["moved_out_count"] == total["moved_in_count"] == 0


@pytest.mark.parametrize("budget", [0,1,2,3,4])
@pytest.mark.parametrize("observe", [True,False])
def test_exact_two_period_tree(budget, observe):
    # 3 choices now and one after each of two signals. Exact rational path pricing.
    first = np.array([[0,7,12],[0,-5,-3]])
    second = np.empty((2,3,2,3),dtype=int)
    for z,a,w,b in product(range(2),range(3),range(2),range(3)):
        second[z,a,w,b] = first[w,b] - (3 if z == 0 and a == 2 and b else 0)
    costs = [0,1,2]
    p = np.array([.5,.5])
    trans = np.array([[.75,.25],[.25,.75]])
    obs = np.array([[.875,.125],[.125,.875]])
    value, tree = policy.optimize(policy.Table(first, second), costs, budget, horizon=2,
                                  prior=p, transition=trans, emission=obs, observe=observe)
    outcomes = {}
    for a,b,c in product(range(3), repeat=3):
        if costs[a]+max(costs[b],costs[c]) > budget or (not observe and b != c):
            continue
        gross = 0
        for z,w,s in product(range(2),repeat=3):
            weight = (7 if z==s else 1)*(3 if z==w else 1)
            gross += int(first[z,a]+second[z,a,w,(b,c)[s]])*weight
        outcomes[a,b,c] = Fraction(gross,64)
    key = (tree[""], tree["0"], tree["1"])
    assert outcomes[key] == max(outcomes.values())
    assert value == float(outcomes[key])


def test_budget_reallocation_four_periods_and_termination():
    table = policy.Table(np.array([[0.,2.,12.], [0.,-2.,-15.]]),
                         np.zeros((2,3,2,3)))
    table.even[:,:,:,1] = 1.
    args = dict(prior=np.array([.5,.5]), transition=np.array([[.9,.1],[.1,.9]]),
                emission=np.array([[.9,.1],[.1,.9]]))
    value, tree = policy.optimize(table, [0,1,3], 3, **args)
    assert value > 2 and tree[""] == 0
    assert tree["00"] == 2 and tree["11"] == 0
    for s in product("01",repeat=3):
        h = "".join(s)
        assert sum([0,1,3][tree[h[:i]]] for i in range(4)) <= 3
    for costs in ([1,1,1], [0,-1,2], [0,1]):
        with pytest.raises(ValueError):
            policy.optimize(table, costs, 3, **args)


@pytest.fixture(scope="module")
def records():
    return {case:json.loads(json.dumps(api.run(5101,case), allow_nan=False)) for case in CASES}


def test_contract_shared_inputs_and_temporal_information(records):
    first = records["base"]
    assert first["n"] == N and first["disclaimer"] == DISCLAIMER
    for r in records.values():
        assert not api.audit(r)
        assert set(r["methods"]) == set(METHODS)
        assert r["policies"] == first["policies"] and r["input_hash"] == first["input_hash"]
        assert r["signals"][0] == first["signals"][0]
        assert r["methods"]["none"]["score"] == 0
        for k in METHODS:
            assert r["decisions"][k][:2] == first["decisions"][k][:2]
            assert r["statements"][k][0] == first["statements"][k][0]
            m = r["methods"][k]
            assert m["violations"] == 0 and m["paid_vnd"] <= m["committed_vnd"] <= r["budget_vnd"]
            assert m["score"] == m["margin_vnd"]-m["paid_after_recovery_vnd"]-m["operations_vnd"]
            assert len(r["policies"][k]) == 40
            for t in range(H):
                modified = r["signals"][:t] + [(s+1)%3 for s in r["signals"][t:]]
                assert api.actions(r["policies"][k], modified)[:t+1] == r["decisions"][k][:t+1]


def test_no_optimizer_during_audit(records,monkeypatch):
    from .legacy import certificate
    certificate.cache_clear()
    def forbidden(*a,**kw):
        pytest.fail("solver invoked by the auditor")
    for m, fields in [(policy, ("design","forecast","optimize","anchors")),
                      (model, ("solve","baseline","best_flat","_settle","evaluate")),
                      (api, ("run","design","score","replay","actions","path")),
                      (ledger, ("replay","transact","prepare","reward"))]:
        for field in fields:
            monkeypatch.setattr(m,field,forbidden)
    assert not api.audit(records["shift"])


@pytest.mark.parametrize("item", [
    "added", "removed", "score", "one_dong", "delay", "decision", "anchor", "all_cap",
    "hidden_branch", "tamper_input", "negative_index", "noninteger", "signal", "menu", "bool",
    "impersonation", "late_refund", "time", "missing_branch", "wrong_rule", "budget",
])
def test_corruption(records,item):
    r = deepcopy(records["base"])
    k = "candidate"
    if item == "added":
        r["unknown"] = 1
    elif item == "removed":
        del r["statements"]["none"]
    elif item == "score":
        r["methods"][k]["score"] += 1
    elif item == "one_dong":
        r["statements"][k][0]["paid_vnd"] -= 1
    elif item == "delay":
        r["recoveries"][k][-1] += 1
    elif item == "decision":
        r["decisions"][k][2] = -1
    elif item == "anchor":
        r["anchors"]["reference"][1] += 1
    elif item == "all_cap":
        r["methods"][k]["committed_vnd"] = r["budget_vnd"] + 1
    elif item == "hidden_branch":
        # The realized path is unaffected. The unseen branch violates the promise budget.
        s = str((r["signals"][0]+1)%3)
        for length in (1,2,3):
            r["policies"][k][s*length] = next(i for i,a in enumerate(r["menu"]) if a[2] == 60000)
    elif item == "tamper_input":
        r["input_hash"] = ""
    elif item == "negative_index":
        r["policies"][k]["222"] = -1
    elif item == "noninteger":
        r["methods"]["none"]["score"] = 0.0
    elif item == "signal":
        r["signals"][3] = 10
    elif item == "menu":
        r["menu"][0][1] = True
    elif item == "bool":
        r["methods"]["reference"]["violations"] = False
    elif item == "impersonation":
        for table in ("policies","decisions","methods","recoveries","statements","policy_hashes"):
            r[table][k],r[table]["static"] = r[table]["static"],r[table][k]
    elif item == "late_refund":
        r["methods"][k]["written_off_vnd"] += 1
    elif item == "time":
        r["statements"][k].pop()
    elif item == "missing_branch":
        del r["policies"][k]["222"]
    elif item == "wrong_rule":
        r["policies"]["simple"]["00"] = 0
    elif item == "budget":
        r["budget_vnd"] += 1
    if item in ("hidden_branch","missing_branch","negative_index","wrong_rule"):
        key = "simple" if item == "wrong_rule" else k
        r["policy_hashes"][key] = digest([r["input_hash"],key,r["menu"],r["policies"][key]])
    assert api.audit(r)


def test_no_input():
    assert api.audit({}) and api.audit(None)
    for args in ((True,"base"),(-1,"base"),(5101,"unknown")):
        with pytest.raises(ValueError):
            api.run(*args)
    with pytest.raises(ValueError):
        api.actions({}, [])


def test_two_stage_cli(records, monkeypatch,capsys):
    monkeypatch.setattr(sys,"argv",["study","run","--seed","5101","--scenario","base"])
    assert study.main() == 0 and json.loads(capsys.readouterr().out) == records["base"]
    monkeypatch.setattr(sys,"argv",["study","batch","--folder","../bad"])
    assert study.main() == 1


def test_design_locked_before_opening(monkeypatch):
    seen = []
    decide, sample = api.design, api.path
    def tracked_design(data):
        assert not {"seed","scenario","truth","rng","signals","states"}.intersection(data)
        result = decide(data)
        seen.append("sealed")
        return result
    def tracked_sample(*args):
        assert seen == ["sealed"]
        seen.append("future")
        return sample(*args)
    monkeypatch.setattr(api,"design",tracked_design)
    monkeypatch.setattr(api,"path",tracked_sample)
    assert not api.audit(api.run(5102,"iid"))
    assert seen == ["sealed","future"]


def test_signal_likelihood_exact_weights():
    from .conditional import weight, DEN, Z, G, SETTINGS
    for case in SETTINGS:
        assert sum(weight(case,z,s) for z in Z for s in G) == DEN
    assert Fraction(weight("base",(0,0,0,0),(0,0,0)),DEN) == (
        Fraction(1,2)*Fraction(85,100)**3*Fraction(7,8)**3)
    assert weight("reversal",(0,0,0,0),(0,0,0)) == 0
    assert weight("shift",(0,2,2,2),(0,2,2)) > 0
    assert weight("accurate",(0,1,2,2),(0,2,2)) == 0
    # An independent signal has the same probability for a particular first
    # observation regardless of the state, conditional on a fixed state path.
    for z in ((0,0,0,0),(1,0,2,1),(2,2,2,2)):
        denom = sum(weight("uninformative",z,s) for s in G)
        assert 2*sum(weight("uninformative",z,s) for s in G if s[0] == 0) == denom


def test_new_signal_path_direct_replay(records):
    from .conditional import scores
    from .spec import path
    primary = records["base"]
    rules = [Rule(*r) for r in primary["menu"]]
    seq, payoff = scores(5101,rules,primary["policies"])
    data, truth = instance(5101)
    noise = path(truth,"base").noise
    for states, signals in [((1,0,2,1),(0,2,2)), ((2,0,1,0),(1,1,0))]:
        for key in ("candidate","reference","threshold"):
            selected = [rules[j] for j in seq[signals,key]]
            total = 0
            for i in range(N):
                carry = False
                for t, z in enumerate(states):
                    u = noise[t]
                    args = (int(u.demand[i]), int(u.interest[i]), int(u.round_bp[i]),
                            u.cancellations[:,i].tolist())
                    book,carry = verifier.ticket(int(data["base"][i]), int(data["wallet"][i]),
                                                int(data["interest"][i]), args, z,
                                                selected[t], carry, t%2 == 0)
                    total += book["profit_vnd"]
            assert total == payoff[states,seq[signals,key]]


def test_population_table_exact_against_direct_pair():
    # Verify the incoming-bill matrix trick, including opposite regimes.
    d,_ = instance(5101)
    rules = [OFF, FIXED, Rule(1_000_000,25,35000)]
    table = policy.forecast(d,rules)
    m = N*policy.REPS
    pub = {k:np.tile(d[k],policy.REPS) for k in ("base","wallet","interest")}
    p, q = policy.ranks(m), policy.ranks(m,m)
    q = Noise(q.demand,p.interest,q.round_bp,q.cancellations)
    for z,a,y,b in product(range(3),range(3),range(3),range(3)):
        v, out = ledger.transact(ledger.prepare(pub,z,p),rules[a],np.zeros(m,bool),True)
        w,_ = ledger.transact(ledger.prepare(pub,y,q),rules[b],out,False)
        assert table.odd[z,a] == int(v.sum())/policy.REPS
        assert table.even[z,a,y,b] == int(w.sum())/policy.REPS


def test_closed_form_tree_value_and_tie_break():
    d,_ = instance(5102)
    rules = [OFF, FIXED, Rule(0,25,35000)]
    tables = policy.forecast(d,rules)
    for observe in (False,True):
        best,tree = policy.optimize(tables,[0,25,35],60,observe=observe)
        assert best == pytest.approx(study.price_trees(tables,{"candidate":tree})["candidate"],
                                     abs=1e-5, rel=0)
    zero = policy.Table(np.zeros_like(tables.odd),np.zeros_like(tables.even))
    val, tree = policy.optimize(zero,[0,25,35],60)
    assert val == 0 and set(tree.values()) == {0}

