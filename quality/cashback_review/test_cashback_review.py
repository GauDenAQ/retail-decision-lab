"""Read-only reviewer tests. Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận."""

from copy import deepcopy
import gzip
from itertools import product
from math import prod
from pathlib import Path

import pytest

from .cash import (CASES, METHODS, OFF, account, draw, legacy, menu, np,
                   sample, tickets)
from .belief import DEN, E, LEAVES, NODES, P, PRIOR, STATES, follow, marginal, mass, optimal, proxies, replan
from .review import DEV, decode, digest, equal, inspect, limits, review, versions


def test_complete_archive_and_negative_results():
    out = review()
    equal(decode(Path(__file__).with_name("result.json").read_bytes()), out, "review", approx=True)
    assert out["main"]["base"]["ci95"][0] < 0 < out["main"]["base"]["ci95"][1]
    assert len(out["negative_seeds"]) == 11
    assert out["main"]["reversal"]["minimum"] == -17668437
    assert out["simple_shift"]["losses"] == 30
    assert out["reversal_exact_vs_reference"]["losses"] == 30
    assert out["reversal_exact_minus_noisy"]["losses"] == 23
    assert out["proxy_different_coordinates"] == 18


def test_binary64_boundary():
    # 146 = (1041) base 5, inverse = 1/5 + 4/25 + 1/625.
    assert proxies(True)[0][2][145] == 3616
    assert proxies()[0][2][145] == 3615


@pytest.fixture(scope="module")
def initial():
    versions()
    with gzip.open(DEV/"records.jsonl.gz", "rb") as f:
        record = decode(f.readline())
    inputs, cards, truth = sample(5101)
    anchors, _ = legacy(inputs, cards, truth)
    rules = menu(anchors)
    trees, _ = replan(cards, rules, anchors)
    u, rounds = draw(truth)
    packs = [[tickets(cards, noise, z) for z in range(3)] for noise in rounds]
    args = (5101, "base", digest(inputs), anchors, rules, trees, u, packs)
    inspect(record, *args)
    return record, args


@pytest.mark.parametrize("field", [
    "profit_vnd", "recovered_vnd", "written_off_vnd", "committed_vnd", "operations_vnd",
    "margin_vnd", "paid_vnd", "due_vnd", "late_refund_count", "moved_out_count",
    "actual_vnd", "transfer_vnd", "switched_early_count", "switched_late_count"])
def test_reject_edited_statement_even_if_aggregate_also_changed(initial, field):
    original, args = initial
    r = deepcopy(original)
    r["statements"]["candidate"][0][field] += 1
    r["methods"]["candidate"][field] += 1
    with pytest.raises(ValueError, match="cycles"):
        inspect(r, *args)


@pytest.mark.parametrize("change", ["tail", "future", "signal", "branch", "fraction", "score", "id"])
def test_reject_edited_evidence(initial, change):
    original, args = initial
    r = deepcopy(original)
    if change == "tail":
        r["recoveries"]["reference"].pop()
    elif change == "future":
        r["decisions"]["candidate"][0] = r["policies"]["candidate"]["0"]
        assert r["decisions"] != original["decisions"]
    elif change == "signal":
        r["signals"][-1] = 2
    elif change == "branch":
        tree = r["policies"]["candidate"]
        tree["222"] = 0 if tree["222"] else 1
        limits(tree, args[4])
        r["policy_hashes"]["candidate"] = digest([r["input_hash"], "candidate", r["menu"], tree])
    elif change == "fraction":
        r["methods"]["none"]["score"] = False
    elif change == "score":
        r["methods"]["candidate"]["score"] += 1
    elif change == "id":
        r["seed"] += 1
    with pytest.raises(ValueError):
        inspect(r, *args)


def test_off_path_breach_and_no_recycling(initial):
    rules = initial[1][4]
    fixed = dict.fromkeys(NODES, rules.index((0, 25, 35000)))
    limits(fixed, rules)
    fixed["222"] = rules.index((0, 25, 60000))
    with pytest.raises(ValueError, match="overspend 222"):
        limits(fixed, rules)


@pytest.mark.parametrize("scenario", CASES)
def test_information_boundary_at_runtime(monkeypatch, initial, scenario):
    # This probe alone executes owner code. It does not supply expectations to review().
    from research.cashback_cycles import api
    real_path, real_design = api.path, api.design
    log = []
    sentinel = object()
    inputs, _, truth = sample(5101)
    u, _ = draw(sample(5101)[2])
    def new_instance(seed):
        public, _ = api_instance(seed)
        return public, sentinel
    def before(public):
        assert not log
        equal({k: v.tolist() if isinstance(v, np.ndarray) else v for k, v in public.items()},
              inputs, "observed")
        result = real_design(public)
        equal(result[2], initial[1][5], "precommitted")
        log.append("planned")
        return result
    def after(locked, case):
        assert log == ["planned"] and locked is sentinel
        log.append("revealed")
        return real_path(truth, case)
    api_instance = api.instance
    monkeypatch.setattr(api, "instance", new_instance)
    monkeypatch.setattr(api, "design", before)
    monkeypatch.setattr(api, "path", after)
    record = api.run(5101, scenario)
    assert log == ["planned", "revealed"]
    assert record["signals"] == follow(u, scenario)[1]
    for k in METHODS:
        tree = record["policies"][k]
        for h in LEAVES:
            ids = [tree[h[:t]] for t in range(4)]
            for last in range(3):
                assert api.actions(tree, [int(s) for s in h]+[last]) == ids


def test_bayes_after_weak_report_and_probability_partition():
    # P(Z1 | weak report) = (1/8,33/40,1/20); P(Z2) = (95,267,38)/400.
    w = marginal("1", True)
    assert w.sum() == DEN*3//10
    assert (w.sum(axis=1)*40 == np.array([5,33,2], dtype=object)*w.sum()).all()
    assert (w.sum(axis=0)*400 == np.array([95,267,38], dtype=object)*w.sum()).all()
    for h in NODES[:-27]:
        assert marginal(h, True).sum() == sum(marginal(h+s, True).sum() for s in "012")
    for case in ("base", "accurate", "uninformative", "iid"):
        assert mass(case).sum() == DEN
    assert np.count_nonzero(mass("reversal_exact")) == 3
    for path, weight in zip(STATES, mass("reversal_exact").sum(axis=1)):
        assert bool(weight) == all(b == int(a == 0) for a, b in zip(path, path[1:]))


def test_exhaustive_one_offer_and_carry_static():
    # One offer available. After opening, the schedule is forced off. Enumerate
    # every feasible stopping tree, including never opening.
    rules = [OFF, (0, 25, 5000)]
    odd = np.array([[0, 3], [0, -2], [0, -7]], dtype=object)
    even = np.zeros((3, 2, 3, 2), dtype=object)
    for i, j in product(range(3), repeat=2):
        even[i, 0, j, 1] = (7, -6, -4)[j]
        even[i, 1, j, 1] = (4, -2, -5)[j] + i
    # Sum directly over paths BEFORE choosing any stopping tree.
    gain = dict.fromkeys(NODES, 0)
    for z in STATES:
        chance = PRIOR[z[0]] * prod(P[i][j] for i,j in zip(z,z[1:]))
        for h in LEAVES:
            prob = chance*prod(E[i][int(s)] for i,s in zip(z,h))
            for t in range(4):
                gain[h[:t]] += prob * (odd[z[t],1] if t%2 == 0 else even[z[t-1],0,z[t],1])
    def offers(h):
        if len(h)==3:
            return [0, gain[h]]
        return [gain[h]] + [sum(x) for x in product(*(offers(h+s) for s in "012"))]
    # If the first offer is declined, the three first-signal branches are
    # independent. Factor their Cartesian product instead of materialising it.
    branches = [offers(s) for s in "012"]
    assert all(len(xs) == 730 for xs in branches)
    best = max(gain[""], sum(map(max, branches)))
    tree, value = optimal(rules, (odd, even), "candidate", 5000)
    assert value == best == sum(gain[h]*tree[h] for h in NODES)
    # Repeated openings in a static schedule price the preceding action explicitly.
    _, static = optimal(rules, (odd, even), "static", 15000)
    all_static = []
    for a,b,c,d in product((0,1), repeat=4):
        if a+b+c+d <= 3:
            all_static.append(sum(int(w)*(odd[i,a]+even[i,a,j,b]+odd[k,c]+even[k,c,l,d])
                                  for (i,j,k,l),w in zip(STATES, mass("base").sum(axis=1))))
    assert static == max(all_static)


@pytest.mark.parametrize("coin", [149, 150, 249, 250])
def test_cutoffs_pull_and_stop(coin):
    cards = tuple(np.array([v]) for v in (1350000, 120000, 500))
    flags = np.full((10,1), 9999)
    flags[2] = coin
    pack = tickets(cards, (1000, 1000, 5000, flags), 0)
    row, moved = account(pack, (1500000, 25, 35000), allow=True, details=True)
    assert moved[0] and row["moved_out_vnd"] == 135000
    assert row["charged_count"] == 1 and row["charged_vnd"] == 15000
    assert row["paid_vnd"] == (3750 if coin >= 150 else 0)
    assert row["due_vnd"] == (3750 if coin >= 250 else 0)
    assert row["recovered_vnd"] == (3000 if 150 <= coin < 250 else 0)
    assert row["profit_vnd"] == (-720 if coin < 150 else -1670 if coin < 250 else -4200)
    stop, debt = account(pack, OFF, moved, details=True)
    assert not debt.any() and stop["actual_vnd"] == 1215000 and stop["profit_vnd"] == 0
    # 1 VND below the acceptable spend cancels both the switch and the pull.
    below = tickets((cards[0], cards[1]-8, cards[2]), (1000, 1000, 5000, flags), 0)
    rejected, carry = account(below, (1500000,25,35000), allow=True, details=True)
    assert not carry.any() and rejected["charged_count"] == 0


def test_round_down_per_card_not_on_aggregate():
    coins = np.full((10,3), 9999)
    coins[0] = 150
    pack = tickets((np.full(3,100), np.zeros(3,int), np.zeros(3,int)), (1000,1000,0,coins), 0)
    row, _ = account(pack, (0,100,35000), details=True)
    assert row["paid_vnd"] == row["written_off_vnd"] == 3
    assert row["due_vnd"] == row["recovered_vnd"] == 0
    assert row["profit_vnd"] == -2403


def test_reversal_and_misleading_statement():
    with gzip.open(DEV/"records.jsonl.gz", "rb") as f:
        rows = {(r["seed"],r["scenario"]): r for r in map(decode, f)}
    wrong = rows[5107,"reversal"]
    assert wrong["signals"] == [1,0,1,0]
    assert [r["profit_vnd"] for r in wrong["statements"]["candidate"]] == [-4936301,0,-4885276,0]
    assert wrong["methods"]["reference"]["score"] == 7846860
    tail = rows[5109,"shift"]
    assert tail["recoveries"]["candidate"][-1] == 1898571
    assert tail["methods"]["candidate"]["interim_profit_vnd"] == 12149
    assert tail["methods"]["candidate"]["score"] == -763965
