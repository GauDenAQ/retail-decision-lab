"""Adversarial records, boundary decisions and tests of exact versus portable checks."""
from copy import deepcopy
from itertools import product

import numpy as np
import pytest

from .checks import (J, MONEY, digest, indexed, journey, jr, merchant, mr,
                     original_header, seals, values)
from research.customer_revision.verify import certificate
from research.merchant import allocator, audit, trial, world


def test_rdl87_raw_and_portable_are_separate():
    seals()
    saved = indexed(J/"develop"/"days.csv","index","scenario")["0","base"]
    gold = values.reference()["journey"]["6101"]["base"]
    old = journey.old.run(6101, "base")
    data = jr.inputs(6101)
    original_header(saved, gold, old, data, strict=values.require_exact())
    bad = dict(saved, record_hash="0"*64)
    with pytest.raises(AssertionError):
        original_header(bad, gold, old, data, strict=False)
    local = deepcopy(old)
    key = local["methods"]["candidate"]
    key["forecast_gain"] = float(np.nextafter(key["forecast_gain"], np.inf))
    assert not original_header(saved, gold, local, data, strict=False)
    with pytest.raises(AssertionError):
        original_header(saved, gold, local, data, strict=True)
    local["decisions"]["candidate"]["later"].pop()
    with pytest.raises(AssertionError):
        original_header(saved, gold, local, data, strict=False)


def test_rdl87_empty_book_and_contact_identity():
    old = journey.old.run(6101, "base", n=9, caps=(0,3))
    new = journey.run(6101, "base", n=9, caps=(0,3))
    d = new["decisions"]["candidate"]
    assert not d["reserved"] and d["later"] == [[6,0,"chat"]]
    assert old["methods"]["candidate"]["reallocated"] == 0
    assert new["methods"]["candidate"]["reallocated"] == 1
    for wrong in [True, 1., 0, 2, None]:
        bad = deepcopy(new)
        bad["methods"]["candidate"]["reallocated"] = wrong
        assert journey.audit(bad)
    d["later"].append(d["later"][0])
    assert journey.audit(new)
    for seed, cap in product(range(6101,6113), ((0,0),(3,0),(0,3),(0,7),(3,7))):
        r = journey.run(seed,"base",n=9,caps=cap)
        d = r["decisions"]["candidate"]
        assert r["methods"]["candidate"]["reallocated"] == len(
            {k for k,_,_ in d["later"]} - set(dict(d["reserved"])))


def test_rdl87_origin_vs_receipt_and_unavoidable_alias():
    x, _ = world.prepare(940838855147)
    p, signature, _, (paid, back) = mr.inputs(940838855147)
    assert x.digest() == signature
    q = merchant.planning_view(x)
    for k, v in vars(x).items():
        if k != "debit":
            np.testing.assert_array_equal(v, getattr(q, k))
    assert p.on[4,33:35].tolist() == [False,True]
    assert paid[4,33] == 1607 and back[4,33] == 0
    gross0, original = mr.link(p)
    gross1, revised = mr.link(q)
    np.testing.assert_array_equal(gross0, gross1)
    assert original[4,33] == gross1[4,33] == 5000 and revised[4,33] == 0
    real = back//16*50*p.covered
    idle = (real > 0) & ~p.on[:,1:]
    assert idle.any() and np.all(revised[idle] == real[idle])
    assert ((revised > real) & p.on[:,:-1]).any()
    # Two competing matches with one or two repetitions of a tag.
    choices = [(0,0),(0,1607),(1607,1607),(1607,1608),(1608,1608)]
    rows = list(product(choices, repeat=2))
    c, d = (np.array(t)[:,None,:] for t in zip(*rows))
    _, found = allocator.receipts(c,d)
    for i, (a,b) in enumerate(rows):
        assert found[i,0] == 5000*sum(min(a.count(t), b.count(t)) for t in (1607,1608))


def test_rdl87_certificates_including_close_ties():
    eligible = np.array([True])
    for v, win in [(1e-9,0),(np.nextafter(1e-9,np.inf),1),(5e-7,1)]:
        matrix = np.zeros((1,7))
        matrix[0,1] = v
        certificate(matrix,eligible,1,[win])
        with pytest.raises(ValueError):
            certificate(matrix,eligible,1,[1-win])
    assert audit.optimality(matrix,eligible,1,[0]) == 5e-7
    # Enumerate every assignment, including the order for tied maxima.
    price = np.array([[0,1,2,3,1,5,6],[0,1,3,4,3,5,6],[0,2,2,3,3,6,8]],float)
    for cap, mask in product(range(13), product((False,True),repeat=3)):
        allowed = np.array(mask)
        options = [(sum(price[i,a] for i,a in enumerate(c)),c[::-1])
                   for c in product(range(7),repeat=3)
                   if sum(mr.COST[list(c)]) <= cap and all(m or not a for m,a in zip(mask,c))]
        best, reversed_choices = min(options,key=lambda r:(-r[0],r[1]))
        assert certificate(price,allowed,cap,list(reversed_choices[::-1])) == best
        for value, alt in options:
            if value == best and alt != reversed_choices:
                with pytest.raises(ValueError):
                    certificate(price,allowed,cap,list(alt[::-1]))


@pytest.fixture(scope="module")
def pair():
    return merchant.compare(5801)[:2]


def test_rdl87_hidden_tape_and_legacy_plan(pair, monkeypatch):
    old, new = pair
    assert not merchant.audit(new)
    sequence = []
    def observe(p):
        sequence.append("plan")
        assert set(vars(p)) == set(vars(mr.inputs(5801)[0]))
        assert all(not v.flags.writeable for v in vars(p).values())
        return plan(p)
    def crash(*args):
        sequence.append("reveal")
        raise LookupError("No access until two plans are ready")
    plan = allocator.plan
    monkeypatch.setattr(allocator,"plan",observe)
    monkeypatch.setattr(world,"reveal",crash)
    with pytest.raises(LookupError):
        merchant.compare(5801)
    assert sequence == ["plan","plan","reveal"]
    monkeypatch.undo()
    # Genuine archived plans, ledgers, hashes and values, relabelled as the new revision.
    wrong = dict(old,revision=new["revision"])
    assert old["actions_hash"] != new["actions_hash"] and merchant.audit(wrong)
    wrong = deepcopy(new)
    wrong["worlds"]["switch"]["perfect"] = wrong["choices"]["candidate"]
    assert merchant.audit(wrong)
    wrong = deepcopy(new)
    wrong["choices"]["candidate"][0] = True
    wrong["actions_hash"] = digest(wrong["choices"])
    assert merchant.audit(wrong)


def test_rdl87_exact_per_day(pair):
    old, new = pair
    ghost = deepcopy(old)
    ghost["worlds"]["stable"]["daily"]["none"]["sale_days"][0] = 5e-7
    assert trial.audit(ghost) == []
    for key in ("sales","internal","returns","withdrawals","credits","debits","sale_days","sale_days_post"):
        bad = deepcopy(new)
        bad["worlds"]["stable"]["daily"]["none"][key][0] = 5e-7
        assert merchant.audit(bad), key
    for key in ("spend","selected","misdirected","active","newly_active"):
        bad = deepcopy(new)
        bad["worlds"]["stable"]["methods"]["none"][key] = 5e-7
        assert merchant.audit(bad), key
    bad = deepcopy(new)
    ledger = bad["worlds"]["switch"]["daily"]["candidate"]
    ledger["sales"] = ledger["sales"][1:] + ledger["sales"][:1]
    assert merchant.audit(bad)


@pytest.mark.parametrize("field", MONEY)
def test_rdl87_exact_integer_flow_totals(pair, field):
    """Acceptance gate. Totals of exactly integral daily flows must agree with the ledger."""
    bad = deepcopy(pair[1])
    w = bad["worlds"]["stable"]
    line = {"gross":"credits","sales":"sales","internal":"internal","returned":"returns"}[field]
    assert sum(w["daily"]["none"][line]) == w["methods"]["none"][field] == 0
    w["methods"]["none"][field] = 5e-7
    assert merchant.audit(bad), f"Accepted a nonzero {field} with a zero daily ledger"


@pytest.mark.parametrize("field", MONEY)
def test_original_rdl77_would_accept_fractional_total(pair, field):
    from research.customer_revision import merchant as earlier
    bad = deepcopy(pair[1])
    bad["worlds"]["stable"]["methods"]["none"][field] = 5e-7
    assert earlier.audit(bad) == []
    assert merchant.audit(bad)



def test_rdl87_interpretation_on_archived_rows():
    from .checks import FOLDER, read
    seals()
    rows = read(FOLDER/"reused.json")["merchant"]["rows"]
    for key, expected in enumerate([.27973312, .27793060]):
        def avg(sc):
            return sum(row["branches"][sc]["candidate"]["score"][key] -
                       row["branches"][sc]["reference"]["score"][key] for row in rows)/len(rows)
        other = (avg("stable")+avg("cycling"))/2
        switch = avg("switch")
        threshold = other/(other-switch)
        assert round(threshold,8) == expected
        assert .27 < threshold < .28 < 1/3
        for arm in ("candidate","reference"):
            assert not any(scene[arm]["newly_active"][key]
                           for row in rows for scene in row["branches"].values())
    case, = [row for row in rows if row["seed"] == 727706586103]
    assert all(s["candidate"]["score"][0] > s["candidate"]["score"][1]
               for s in case["branches"].values())

