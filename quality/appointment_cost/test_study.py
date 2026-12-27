"""No experiment runs by default. Read the frozen public panel or small controls."""
from copy import deepcopy
from fractions import Fraction as F
import json
from unittest.mock import patch

import pytest

from quality.shift_review import DEV
from . import HERE, ORDER, RULES
from .details import prepare
from .readback import check_curve, inputs as coefficients
from .study import inputs, select_fields, show


@pytest.fixture(scope="module")
def data():
    raw = json.loads((HERE/"cases.json").read_bytes())
    return {(r["seed"],r["scenario"]):r for r in raw["cases"]}


def test_score_injection_blind_and_no_visible_change():
    with inputs() as bundle:
        example = json.loads(bundle.read("small-19710-absence.json"))
    public = select_fields(example)
    original = deepcopy(public)
    with patch("quality.appointment_cost.study.inspect", side_effect=AssertionError), \
         patch("quality.appointment_cost.study.create", side_effect=AssertionError):
        one = prepare(*public)
        example.update(seed=-100, scenario="cluster", methods=None, diagnostics=None, proof=None)
        for k in ORDER:
            example["decisions"][k].update(expected=10**25, nominal=-9, queue=["secret"])
        two = prepare(*select_fields(example))
    assert one == two
    assert public == original


def test_public_signal_exactly_matched_with_different_realizations(data):
    assert len(data) == 120 and len({q["visible_hash"] for q in data.values()}) == 90
    changed = 0
    for seed in DEV:
        slow = data[seed,"slowdown"]
        group = data[seed,"cluster"]
        for k in ("visible_hash","plans","rules","expected_locked","cohort"):
            assert slow[k] == group[k]
        changed += slow["realized"] != group["realized"]
    assert changed > 0


def test_readback_rejects_tampered_curve_and_missing_turn(data):
    r = data[19710,"absence"]
    money, count, _ = coefficients(r,2)
    points = deepcopy(r["rules"]["R"]["segments"][2])
    assert check_curve(money,count,"R",points)[0] == ["candidate","reference","reference"]
    with pytest.raises(ValueError):
        check_curve(money,count,"R",points[:-1])
    points[-1]["point"] = "candidate"
    with pytest.raises(ValueError):
        check_curve(money,count,"R",points)


def test_noninteger_switch_and_custom_fee():
    low = show(19710,"absence",30,4548)["policies"]
    high = show(19710,"absence",30,4549)["policies"]
    assert low["R"]["name"] == "candidate" and high["R"]["name"] == "reference"
    assert low["R"]["score_change"] == 31378 and low["R"]["bad_change"] == 4


def test_repeated_realized_metrics_and_bounds(data):
    cases = [data[s,"absence"] for s in DEV]
    total = sum(c["cohort"] for c in cases)
    assert total == 1959
    for rule in RULES:
        adjusted, failed = [], []
        for c in cases:
            i, fee = 2, 14000
            choice = c["rules"][rule]["selected"][i][2]
            a,b = c["realized"][choice], c["realized"]["reference"]
            signed = a["score"] - b["score"] - fee * (a["bad"][i] - b["bad"][i])
            adjusted.append(signed)
            failed.append(a["bad"][i])
            if rule == "R":
                for m in ("I","C"):
                    new, old = c["plans"][choice][m], c["plans"]["reference"][m]
                    assert F(new["score"]) - F(old["score"]) >= fee * (F(new["bad"][i]) - F(old["bad"][i]))
        if rule == "R":
            assert sum(adjusted) == 240011 and adjusted.count(0) == 19
            assert sum(failed) == 774
            assert min(adjusted) == -42000 and max(adjusted) == 205182


def test_refuse_other_seeds_and_negative_fees():
    for args in ((19700,"absence",30,6000),(19701,"unknown",30,0),(19701,"base",30,-1)):
        with pytest.raises(ValueError):
            show(*args)

