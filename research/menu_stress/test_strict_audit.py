"""Regression probes for RDL-125. All mutations stay in memory."""
from copy import deepcopy
import io
import json
import math
from pathlib import Path

import numpy as np
import pytest

from . import NOTICE, audit, strict_audit as gate


def redirect(monkeypatch, name, text):
    original = Path.open

    def read(path, *args, **kwargs):
        if path == gate.HERE/name:
            return io.StringIO(text)
        return original(path, *args, **kwargs)

    monkeypatch.setattr(Path, "open", read)


def edit_csv(monkeypatch, edits, index=1):
    lines = (gate.HERE/"scores.csv").read_text(encoding="utf8").splitlines()
    row = lines[index].split(",")
    fields = lines[0].split(",")
    for k,v in edits.items():
        row[fields.index(k)] = v
    lines[index] = ",".join(row)
    redirect(monkeypatch, "scores.csv", "\n".join(lines)+"\n")


def test_reviewers_pair_rejected_before_digest_or_replay(monkeypatch, capsys):
    def forbidden(*args):
        raise AssertionError("Domain gate was bypassed")

    monkeypatch.setattr(gate, "historical", forbidden)
    edit_csv(monkeypatch, {"opened":"-0.0000000005", "fee":"-0.0000005"})
    assert gate.main() == 1
    out = json.loads(capsys.readouterr().out)
    assert out["notice"] == NOTICE and out["verified"] is False
    assert "domain opened" in out["error"]


@pytest.mark.parametrize("index,field,token,error", [
    (1,"opened","-0.0000000005","domain opened"),
    (1,"fee","-0.0000005","domain fee"),
    (1,"gap","-1e-11","domain gap"),
    (1,"ceiling","-1e-11","domain ceiling"),
    (1,"loss","-5e-324","domain loss"),
    (1,"p","-1e-11","domain p"),
    (1,"p","1.00000000001","domain p"),
    (1,"q","1.00000000001","domain q"),
    (1,"q","0.25000000001","coverage"),
    (1,"loss","1e-11","no-launch"),
    (1,"score","-1e-11","no-launch"),
    (1,"fee","1e-11","trial fee"),
    (2,"loss","1.0000000000000002","domain loss"),
    (2,"opened","1.00000000001","domain opened"),
    (5,"fee","1120.0000000000002","domain fee"),
    (5,"fee","1119.9999999999998","trial fee"),
    (2,"score","NaN","Non-finite"),
    (1,"p","Infinity","Non-finite"),
    (1,"fee","-1e-400","lossy"),
    (2,"opened","1.000000000000000000001","lossy"),
    (5,"fee","1120.00000000000000001","lossy"),
    (1,"p","0.09389029689","Edition mismatch"),
])
def test_csv_separate_attacks(monkeypatch, index, field, token, error):
    edit_csv(monkeypatch, {field:token}, index)
    with pytest.raises(ValueError, match=error):
        gate.verify()


@pytest.mark.parametrize("field,value,error", [
    ("opened",-5e-10,"domain opened"), ("loss",1+5e-10,"domain loss"),
    ("fee",-5e-7,"domain fee"), ("fee",1120.0000005,"domain fee"),
    ("fee",1119.9999995,"trial fee"), ("fee",False,"domain fee"),
    ("ceiling",-5e-7,"domain ceiling"), ("gap",-5e-7,"domain gap"),
    ("score",-5e-7,"no-launch"), ("opened",1e-11,"no-launch"),
    ("loss",1e-11,"no-launch"),
])
def test_summary_mutations(monkeypatch, field, value, error):
    summary = audit.read(gate.HERE/"summary.json")
    name = "fixed" if field == "loss" and value > 1 else "none"
    if field == "fee" and value > 1:
        name = "option"
    summary["cases"]["0.25"][name][field] = value
    redirect(monkeypatch, "summary.json", json.dumps(summary))
    with pytest.raises(ValueError, match=error):
        gate.verify()


def test_paid_near_one_and_exact_endpoints():
    # Unrounded log-odds input, rounded CSV and general binomial law are distinct.
    p = math.nextafter(1.,0.)
    assert gate.payment(p) == p and round(p,11) == 1.
    gate.bounded(round(p,11), "p")
    gate.check_support(p,np.array([1.]))
    with pytest.raises(ValueError, match="rounded to boundary"):
        gate.check_support(p,np.array([4.]))
    for bad in (0.,1.,math.nextafter(1.,2.),-5e-324,math.inf,math.nan,True):
        with pytest.raises(ValueError):
            gate.payment(bad)
    for value in (0.,1.,p,.99999999999):
        masses = audit.law(144,value)
        assert min(masses) >= 0 and abs(math.fsum(masses)-1) < 5e-15
        assert abs(masses[-1]-value**144) < 1e-15
        assert abs(masses[-2]-144*(1-value)*value**143) < 1e-22


@pytest.mark.parametrize("value", [0.,1.,math.nextafter(1.,2.),-5e-324,True])
def test_learning_rejects_undefined_odds(monkeypatch,value):
    monkeypatch.setattr(audit,"books",lambda i: ((0.,.2),[(0.,value)]))
    with pytest.raises(ValueError):
        gate.historical()


def plan(n, weight=1.):
    return dict(m=n, probes=0, share=weight, rows=[[[0,n,0]]])


def test_trial_fee_and_lottery_endpoints():
    for n,cost in ((0,0),(16,480),(48,640),(144,1120)):
        assert gate.trial_fee("option",[plan(n)]) == cost
    for w in (0., .25, .5, math.nextafter(1.,0.), 1.):
        rules = [plan(0,w),plan(144,1-w)]
        assert gate.trial_fee("robust",rules) == round((1-w)*1120,11)
    for bad in (-5e-324,1.0000000000000002,math.inf,True,math.nan,math.nextafter(1.,0.)):
        with pytest.raises(ValueError):
            gate.trial_fee("option",[plan(0,bad)])
    for other in (.5-1e-14, .5+1e-14, math.nextafter(.5,1.)):
        with pytest.raises(ValueError, match="complement"):
            gate.trial_fee("robust",[plan(0,.5),plan(0,other)])


@pytest.mark.parametrize("mutation,reason", [
    ("weight1","domain bracket"), ("weight2","domain bracket"),
    ("reversed","bracket"), ("wide","bracket"), ("share","domain share"),
    ("missing","complement"), ("balanced","intersection"), ("single","Single-plan"),
    ("risk","domain risk"), ("bound","domain lower"), ("tiny","Certificate arithmetic"),
])
def test_certificate_and_share_attacks(monkeypatch,mutation,reason):
    doc = audit.read(gate.HERE/"decisions.json")
    rec = doc["records"][0]
    plans,proof = rec["plans"],rec["proof"]
    x,y = plans["robust"]
    if mutation == "weight1":
        proof["weights"][0] = -5e-324
    elif mutation == "weight2":
        proof["weights"][1] = math.nextafter(1.,2.)
    elif mutation == "reversed":
        proof["weights"].reverse()
    elif mutation == "wide":
        proof["weights"][1] += 2**-48
    elif mutation == "share":
        x["share"] = math.nextafter(1.,2.)
    elif mutation == "missing":
        y["share"] = math.nextafter(y["share"],0.)
    elif mutation == "balanced":
        x["share"] = math.nextafter(x["share"],1.)
        y["share"] = 1-x["share"]
    elif mutation == "single":
        plans["fixed"][0]["share"] = 1-1e-14
    elif mutation == "risk":
        proof["risks"][0][0] = -1e-12
    elif mutation == "bound":
        proof["lower"] = -1e-12
    elif mutation == "tiny":
        proof["upper"] += 1e-8
    redirect(monkeypatch,"decisions.json",json.dumps(doc))
    with pytest.raises(ValueError, match=reason):
        gate.verify()


def test_witness_and_aggregate_bounds():
    original = audit.read(gate.HERE/"witnesses.json")["records"][0]
    for value in (-5e-324,0.,1.,math.nextafter(1.,2.),True):
        bad = deepcopy(original)
        bad["limit"]["fractional"][0][1] = value
        with pytest.raises(ValueError):
            gate.check_witness(bad)
    for key in ("uniform_limit","selective_limit"):
        with pytest.raises(ValueError):
            gate.check_witness({**original,key:1.0000000000000002})
    _,rows,summary,_ = gate.snapshot()
    for bad in (-5e-324,1.0000000000000002,False):
        with pytest.raises(ValueError,match="break-even"):
            gate.aggregates({**summary,"option_break_even":bad},rows)
    summary["grid_risk_by_seed"]["robust"][0] = -1e-12
    with pytest.raises(ValueError,match="grid risk"):
        gate.aggregates(summary,rows)


def test_json_hidden_rounding_and_duplicates():
    for token in ("-1e-400","1.0000000000000000001","NaN","Infinity","-Infinity"):
        with pytest.raises(ValueError):
            gate.document('{"share":'+token+'}')
    with pytest.raises(ValueError,match="Duplicate"):
        gate.document('{"fee":0.0,"fee":0.0}')


def test_replay_sealed_snapshot_without_optimizer(monkeypatch):
    from . import policy, experiment, adversary

    def forbidden(*args, **kwargs):
        raise AssertionError("Solver or score invoked")

    monkeypatch.setattr(policy.Frontier,"solve",forbidden)
    monkeypatch.setattr(experiment,"score",forbidden)
    monkeypatch.setattr(adversary,"attack",forbidden)
    monkeypatch.setattr(audit,"verify",forbidden)
    result = gate.verify()
    assert result["verified"] and result["notice"] == NOTICE
    assert (result["rows"], result["programs"], result["legacy_scores"]) == (3456,24,144)
    assert result["max_gap"] < 1e-6 and result["max_fraction_gap"] < 1e-8
    assert result["max_money_gap"] < 1e-5
