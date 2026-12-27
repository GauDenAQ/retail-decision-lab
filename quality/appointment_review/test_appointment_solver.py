"""Protocol /2. No solver calls. Exercise the public development panel and synthetic logs."""
import json
from math import inf, nan

import pytest

from quality.shift_review.ledger import Shift
from . import digest
from .archive import ROOT
from .replay import replay
from .solver_log import NODE_MESSAGE, columns, contribution, flags, validate
from .test_appointment_review import dev_choices, dev_log, exploratory, load

TIME = "Time limit reached. (HiGHS Status 13: Time limit reached)"


def prepared():
    # A public v1 case with 42 columns in region 2. This is a constructed limit
    # response, not the historical return status of 19710.
    r = load(19710)
    trace = dev_log(r)
    z = trace["regions"][2]
    assert len(z["x"]) == 42 and z["source"] == "p07"
    z.update(nodes=160, kind="limit", status=4, message=NODE_MESSAGE)
    z["x"][0] = -4.55e-15
    z["x"][2] = 0.9999999999999954
    sync(r, trace)
    return r, trace, z


def sync(r, trace):
    rows = trace["regions"]
    r["diagnostics"]["nominal"].update(
        nodes=sum(row["nodes"] or 0 for row in rows),
        mip="limit" if any(w["kind"] in ("limit", "skipped") for w in rows) else "finished")


def check(r, trace):
    validate(Shift(r["problem"]), r["decisions"], r["proof"], r["diagnostics"]["nominal"], trace)


def set_columns(r, z, picks):
    b = Shift(r["problem"])
    positions = [k for k, (i, j, _, _) in enumerate(columns(b)) if b.staff[j]["region"] == 2]
    assert sorted(picks) == picks and set(picks) <= set(positions)
    z.update(x=[float(k in picks) for k in positions], chosen=picks)


def test_public_diagnostic_metadata_without_regeneration():
    # Read the publicly supplied diagnostic receipt only. Do not generate that shift.
    report = json.loads((ROOT / "research/appointment_trial/diagnostic.json").read_bytes())
    frozen = report["frozen"]
    assert digest(frozen) == report["commitment"] and frozen["seed"] == 220950
    trace = frozen["solver"]
    z = trace["regions"][1]
    flags(z, True)
    assert trace["scipy"] == "1.15.3" and (z["region"], z["status"], z["nodes"]) == (1, 4, 160)
    assert len(z["x"]) == 42 and sum(round(v) for v in z["x"]) == len(z["chosen"]) == 14
    err = max(abs(v-round(v)) for v in z["x"])
    assert 4.5e-15 < err < 4.6e-15
    assert frozen["diagnostics"]["nominal"]["mip"] == "limit"


def test_status4_losing_incumbent_and_timeout_rows():
    r, trace, z = prepared()
    check(r, trace)
    b = Shift(r["problem"])
    assert columns(b)[19] == (27, 6, True, 64911)
    assert contribution(b, [2, 6, 10], r["decisions"]["p07"]["routes"]) == 1070904
    set_columns(r, z, [19])  # valid and weaker than the P07 fallback
    check(r, trace)
    rows = replay(r, 19710, 0, dev_choices(exploratory()[19710]), trace)
    assert all(q["timeout"] == 1 for q in rows)
    z.update(kind="finished", status=0, message=trace["lp"]["message"])
    sync(r, trace)
    with pytest.raises(ValueError, match="below a feasible nominal"):
        check(r, trace)


def test_accepted_cutoff_must_recover_the_exact_winning_routes():
    r = load(19701)
    receipt = dev_log(r)
    z = receipt["regions"][1]
    assert z["source"] == "mip"
    z.update(kind="limit", status=4, message=NODE_MESSAGE, nodes=160)
    sync(r, receipt)
    check(r, receipt)
    z["x"] = [0.0] * len(z["x"])
    z["chosen"] = []
    with pytest.raises(ValueError, match="regional source"):
        check(r, receipt)


@pytest.mark.parametrize("picks,why", [
    ([21, 22], "repeated"),           # same person, timely and late copies
    ([76, 78], "repeated"),           # same job, different workers
    ([21, 47, 55, 84, 86], "prefix"), # 165 minutes promised by 300, available 155
    ([19, 20, 25, 36, 37, 49, 51], "overbooking"),  # 235 > 210
])
def test_losing_mip_integer_rows(picks, why):
    r, trace, z = prepared()
    set_columns(r, z, picks)
    with pytest.raises(ValueError, match=why):
        check(r, trace)


@pytest.mark.parametrize("v", [1.0000011, -0.00000101, .5, 0, True, None, "0.0", inf, nan])
def test_vector_type_and_integrality(v):
    r, trace, z = prepared()
    z["x"][0] = v
    with pytest.raises(ValueError):
        check(r, trace)


@pytest.mark.parametrize("v", [1e-6, -1e-6, 0.0])
def test_binary_tolerance_inclusive(v):
    r, trace, z = prepared()
    z["x"][0] = v
    check(r, trace)


@pytest.mark.parametrize("change", [
    dict(status=4.0), dict(status=1), dict(status=2), dict(status=3), dict(status=False),
    dict(nodes=None), dict(nodes=159), dict(nodes=161), dict(nodes=160.0),
    dict(message=NODE_MESSAGE + " "), dict(message=TIME), dict(kind="finished"),
    dict(status=4, x=None, chosen=[]), dict(chosen=[]), dict(source="mip"), dict(x=[0.0]*41),
    dict(region=2.0), dict(extra=None)])
def test_narrow_exception(change):
    r, trace, z = prepared()
    z.update(change)
    sync(r, trace)
    with pytest.raises(ValueError):
        check(r, trace)


@pytest.mark.parametrize("defect", ["price", "inactive", "bool", "short", "negative",
                                    "lp_nodes", "lp_code4", "version", "nodes", "region_order",
                                    "global_index", "after_skip", "receipt", "chosen_order"])
def test_other_diagnostics(defect):
    r, trace, z = prepared()
    lp = trace["lp"]
    if defect == "price":
        i = next(k for k, v in enumerate(lp["prices"]) if v)
        lp["prices"][i] -= 1
    elif defect == "inactive":
        lp.update(kind="limit", status=1, message=TIME)
        r["diagnostics"]["nominal"]["lp"] = "limit"
    elif defect == "bool":
        lp["prices"][0] = True
    elif defect == "short":
        lp["prices"].pop()
    elif defect == "negative":
        lp["prices"][0] = -1
    elif defect == "lp_nodes":
        lp.update(nodes=1)
    elif defect == "lp_code4":
        lp.update(status=4, message=NODE_MESSAGE, nodes=160, kind="limit")
    elif defect == "version":
        trace["scipy"] = "1.15.2"
    elif defect == "nodes":
        r["diagnostics"]["nominal"]["nodes"] -= 1
    elif defect == "region_order":
        trace["regions"].reverse()
    elif defect == "global_index":
        z["chosen"] = [i for i, x in enumerate(z["x"]) if x > .5]
    elif defect == "after_skip":
        z.update(kind="skipped", status=None, nodes=None, message=None, x=None, chosen=[])
        sync(r, trace)
    elif defect == "receipt":
        del trace["regions"][2]
    elif defect == "chosen_order":
        z["chosen"].reverse()
    with pytest.raises(ValueError):
        check(r, trace)


def test_optional_ordinary_limit_and_skipped_tail():
    r, trace, z = prepared()
    z.update(status=1, message=TIME, nodes=None, x=None, chosen=[])
    tail = trace["regions"][3]
    tail.update(status=None, message=None, nodes=None, x=None, chosen=[], kind="skipped")
    sync(r, trace)
    check(r, trace)
    tail["nodes"] = 0
    with pytest.raises(ValueError):
        check(r, trace)


def test_price_clipping_when_no_offer():
    r, trace, z = prepared()
    i = r["problem"]["locked"][0][0]
    assert r["proof"]["prices"][i] == 0
    trace["lp"]["prices"][i] = 1
    check(r, trace)


def test_no_eligible_worker():
    b = Shift(dict(staff=[dict(region=0, skills=[1])], cut=125, horizon=360, extra=0,
                   jobs=[dict(skill=2, region=0, minutes=20, due=180, value=200, previous=None)],
                   prior=[[]], absent=[], locked=[], queue_fee=40, change_fee=0))
    assert not columns(b)
    empty = dict(status=None, message=None, nodes=None, kind="empty")
    receipt = dict(scipy="1.15.3", lp=dict(**empty, prices=[0]),
                   regions=[dict(**empty, region=0, x=None, chosen=[], source="baseline")])
    plans = {name: dict(routes=[[]]) for name in ("baseline", "p07", "reference")}
    summary = dict(edges=0, nodes=0, lp="empty", mip="empty", region_sources=["baseline"])
    validate(b, plans, dict(prices=[0]), summary, receipt)
    receipt["regions"][0]["message"] = TIME
    with pytest.raises(ValueError, match="phantom"):
        validate(b, plans, dict(prices=[0]), summary, receipt)


def test_later_route_can_refute_a_finished_label_without_changing_reference():
    r = load(19701)
    board = Shift(r["problem"])
    plans = r["decisions"]
    people = [j for j in board.people if board.staff[j]["region"] == 1]
    for j in people:
        plans["reference"]["routes"][j] = plans["p07"]["routes"][j][:]
    assert contribution(board, people, plans["reference"]["routes"]) == 1088122
    assert contribution(board, people, plans["candidate"]["routes"]) == 1089189
    r["diagnostics"]["nominal"]["region_sources"][1] = "p07"
    receipt = dev_log(r)
    with pytest.raises(ValueError, match="below a feasible nominal"):
        check(r, receipt)
    receipt["regions"][1].update(kind="limit", status=4, message=NODE_MESSAGE, nodes=160)
    sync(r, receipt)
    check(r, receipt)
