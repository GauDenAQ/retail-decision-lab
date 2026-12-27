"""Byte-level controls for public diagnostics. No generated files or additional seeds."""
from copy import deepcopy
import math
import pytest

from . import diagnose as diagnostic
from .boundary import differences, native_proof, pinned, proof_hash, reference_proof
from .diagnose import (BASE_EXP, BASE_PROOF, FIGURES_SHA, FIXED, HERE, ORIGINAL, WINDOWS_313,
                       WINDOWS_EXP, WINDOWS_PROOF, admit, fingerprint, signature, table, tag)
from .inputs import Invalid, decode
from .precision import certify, exp_error, repriced, restore
from .profiles import archived_truth, compare_truth, matrix, LINUX_DATA, LINUX_HIDDEN, numerical_reference, with_offsets
from .review import public_file


@pytest.fixture(scope="module")
def assets():
    probe,products,values,w,t = fingerprint()
    t = archived_truth()
    typed = table()
    expected = decode(public_file(HERE/"evidence.json",FIGURES_SHA),"expected")["public"]
    archive = pinned()
    prior = reference_proof(products,w,t,archive,typed["expm1"],expected)
    return typed,products,w,t,archive,prior


def windows_profile(fixture):
    local = restore(fixture["expm1"],fixture["windows313_steps"])
    probe = dict(host=dict(system="Windows",machine="AMD64",implementation="cpython",
                           python="3.13.17",numpy="2.2.6",scipy="1.15.3",orjson="3.11.5"),
                 steps=fixture["windows313_steps"],digests=dict(FIXED,P03=WINDOWS_313,expm1=WINDOWS_EXP))
    return local,probe


def test_two_preserved_bit_patterns_and_positive_exact_separation(assets):
    fixture,products,w,t,archive,prior = assets
    baseline = fixture["expm1"]
    alternate,probe = windows_profile(fixture)
    assert tag(baseline)==BASE_EXP and tag(alternate)==WINDOWS_EXP
    assert signature(alternate,baseline)==probe["steps"]
    assert len(baseline)==len(alternate)==117
    assert sum(x!=alternate[k] for k,x in baseline.items())==47
    assert exp_error(baseline)==1 and exp_error(alternate)==2
    assert admit(probe,alternate,fixture,"P03.input_sha256")==WINDOWS_PROOF
    original = deepcopy(archive)
    for vals,signature_p03,signature_proof in ((baseline,ORIGINAL,BASE_PROOF),
                                               (alternate,WINDOWS_313,WINDOWS_PROOF)):
        local,_ = repriced(products["P03"],vals)
        assert tag(local)==signature_p03
        _,stamp,parts = native_proof(dict(products,P03=local),w,t,archive,vals,prior)
        assert stamp==signature_proof
        assert parts["local_objective"]["separation"] > 2
        assert parts["local_figures"]["preferred"]=="joint"
        assert parts["action_sha256"]=="0fc13f0a212d803006a5c1377ee6487b91dc7d82268551fb15bdcfb1cca7e0c7"
        if vals==alternate:
            assert parts["affected_offers"]==[158,159,160,161,162]
            assert parts["affected_selected"]=={"joint":[160],"repaired":[160]}
            for k,n in (("choices",12),("offers",14),("ledger",5)):
                assert parts["changes"][k]["count"]==n
    assert archive==original


@pytest.mark.parametrize("field",["P02","P03","P04","expm1","world","truth","p03_primitives"])
def test_unknown_hash_not_accepted(field,assets):
    fixture = assets[0]
    vals,probe = windows_profile(fixture)
    probe["digests"][field] = "0"*64
    with pytest.raises(Invalid):
        admit(probe,vals,fixture,"P03.input_sha256")


@pytest.mark.parametrize("field",["system","machine","python","implementation","numpy","orjson","scipy"])
def test_unknown_platform_cannot_inherit_a_known_result(field,assets):
    fixture = assets[0]
    vals,probe = windows_profile(fixture)
    probe["host"][field] = "unknown"
    with pytest.raises(Invalid,match="unregistered host"):
        admit(probe,vals,fixture,"P03.input_sha256")


def test_one_bit_neighbour_not_admitted_even_if_diagnostics_updated(assets):
    fixture = assets[0]
    vals,probe = windows_profile(fixture)
    name = next(iter(vals))
    vals[name] = math.nextafter(float.fromhex(vals[name]),0.).hex()
    with pytest.raises(Invalid):
        admit(probe,vals,fixture,"P03.input_sha256")
    probe["steps"] = signature(vals,fixture["expm1"])
    probe["digests"]["expm1"] = tag(vals)
    with pytest.raises(Invalid):
        admit(probe,vals,fixture,"P03.input_sha256")


@pytest.mark.parametrize("error",[None,"P02.input_sha256","P04.input_sha256","joint.net"])
def test_precise_first_failure_required(error,assets):
    fixture = assets[0]
    vals,probe = windows_profile(fixture)
    with pytest.raises(Invalid):
        admit(probe,vals,fixture,error)


def test_trial_cannot_hide_money_or_changed_action(assets):
    fixture,products,w,t,archive,prior = assets
    local = deepcopy(products)
    local["P03"] = deepcopy(prior[0])
    local["P03"]["choices"][0]["value"] = math.nextafter(
        local["P03"]["choices"][0]["value"],0.)
    with pytest.raises(Invalid,match="recomputed P03"):
        native_proof(local,w,t,archive,fixture["expm1"],prior)
    bad = deepcopy(archive[0]["upstream"]["P03"]["policy"])
    bad["rows"][0]["bp"] = 10
    with pytest.raises(Invalid,match="P03 action"):
        certify(prior[0],bad)
    with pytest.raises(Invalid,match="VND"):
        differences({"value":1.2},{"value":1.201})
    with pytest.raises(Invalid,match="nonmonetary"):
        differences({"x":1.2},{"x":math.nextafter(1.2,0.)})
    assert proof_hash({"x":1.2})!=proof_hash({"x":math.nextafter(1.2,0.)})


def test_certifier_vs_complete_tiny_choice_enumeration():
    import itertools
    choices = [dict(group=g,months=3,bp=b,value=v,principal=p,reserve=c)
               for g,b,v,p,c in ((1,10,9.,40.,7.),(1,20,11.,40.,9.),
                                 (2,10,6.,45.,3.),(3,10,14.,90.,8.))]
    data = dict(choices=choices,budget=10.,terms=[dict(months=3,cap=100.)])
    results = []
    for picked in itertools.product((0,1),repeat=len(choices)):
        selected = [q for q,b in zip(choices,picked) if b]
        if (len({q["group"] for q in selected}) == len(selected)
                and sum(q["principal"] for q in selected)<=100
                and sum(q["reserve"] for q in selected)<=10):
            results.append(sum(q["value"] for q in selected))
    best,runner = sorted(results,reverse=True)[:2]
    outcome = certify(data,dict(rows=[dict(group=i,months=3,bp=10) for i in (1,2)]))
    assert outcome["objective"]==best==15 and outcome["runner_up"]==runner==14


def test_changed_hidden_after_first_check_not_accepted(monkeypatch):
    real = diagnostic.validate_channels
    def bad(data):
        z = real(data)
        z["u"][0]=math.nextafter(z["u"][0],1.)
        return z
    monkeypatch.setattr(diagnostic,"validate_channels",bad)
    out=diagnostic.diagnose()
    assert not out["ok"] and out["error"]=="settlement inputs"


def test_changed_signatures_rejected_after_proof(monkeypatch):
    real = diagnostic.native_proof
    def bad(*args):
        data,_,details = real(*args)
        return data,"0"*64,details
    monkeypatch.setattr(diagnostic,"native_proof",bad)
    out=diagnostic.diagnose()
    assert not out["ok"] and out["error"]=="unregistered rebuilt result"


def test_two_avx2_profiles_are_complete_replays(assets):
    from .profiles import LINUX_AVX2, avx2
    from .market_profile import measured, checked_score
    typed,products,w,t,archive,prior = assets
    linux = numerical_reference()
    fixture = avx2()
    assert compare_truth(t,linux,LINUX_AVX2) == dict(demand=[],sensitivity=[],default=[[75,-1]],u=[])
    rates = fixture["market"]
    assert tag(rates["calls"]) == fixture["price"]
    spec = archive[0]["upstream"]["P02"]
    assert measured(products["P02"],spec,rates["calls"])[1] == rates
    assert checked_score(products["P02"],spec,rates["calls"]) == spec["policy"]["objective"]
    assert [x["job"] for x in fixture["measurements"]] == [161159372795,161159372497]
    for row in fixture["measurements"]:
        probe = row["probe"]
        vals = restore(typed["expm1"],probe["steps"])
        proof = admit(probe,vals,typed,"P03.input_sha256")
        data,_ = repriced(products["P03"],vals)
        assert tag(data) == probe["digests"]["P03"]
        local,signature,details = native_proof(dict(products,P03=data),w,linux,archive,vals,prior)
        assert proof == signature == diagnostic.AVX2_PROOF
        assert {k:v["count"] for k,v in details["changes"].items()} == dict(
            choices=15, offers=37, certificate=2, ledger=0)
        assert details["affected_selected"] == {"joint":[14,137],"repaired":[138,14]}
        stamp,changes = diagnostic.contact_changes(archive[0],local,t,linux,archive[1])
        assert changes["count"] == 20 and diagnostic.CONTACTS[proof] == stamp
        for field in ("truth","default","P02","P03"):
            altered = deepcopy(probe)
            altered["digests"][field] = "0"*64
            with pytest.raises(Invalid):
                admit(altered,vals,typed,"P03.input_sha256")
        with pytest.raises(Invalid):
            admit(probe,vals,typed,"P02.input_sha256")
    linux["default"][75] = math.nextafter(linux["default"][75],0.)
    with pytest.raises(Invalid):
        compare_truth(t,linux,LINUX_AVX2)


def test_two_measured_linux_profiles_exactly_reconstructed(assets):
    typed,products,w,t,archive,prior = assets
    linux = with_offsets(numerical_reference(),LINUX_DATA,LINUX_HIDDEN)
    changes = compare_truth(t,linux,LINUX_HIDDEN)
    assert {k:len(v) for k,v in changes.items()}==dict(demand=6,sensitivity=2,default=4,u=0)
    jobs = []
    for item in matrix():
        probe=item["probe"]
        if probe["host"]["system"]!="Linux":
            continue
        jobs.append(item["job"])
        vals = restore(typed["expm1"],probe["steps"])
        assert sum(x!=vals[k] for k,x in typed["expm1"].items())==31
        proof = admit(probe,vals,typed,item["strict_error"])
        data,_=repriced(products["P03"],vals)
        assert tag(data)==probe["digests"]["P03"]
        _,stamp,details=native_proof(dict(products,P03=data),w,linux,archive,vals,prior)
        assert stamp==proof==diagnostic.LINUX_PROOF
        assert details["affected_offers"]==[8,9,13,14,15,24,25,46,47,48,73,74,75,136,137,138,
                                             147,148,149,161,162]
        assert details["affected_selected"]=={"joint":[14,74,137],"repaired":[138,74,14]}
        assert details["changes"]["ledger"]["count"]==0
        assert details["changes"]["offers"]["count"]==69
        assert details["changes"]["choices"]["count"]==15
        for key in ("host","digests","steps"):
            forged = deepcopy(probe)
            if key=="host":
                forged[key]["python"]="3.13.0"
            elif key=="digests":
                forged[key]["demand"]="0"*64
            else:
                forged[key]="2"*117
            with pytest.raises(Invalid):
                admit(forged,vals,typed,item["strict_error"])
    assert sorted(jobs)==[161127170537,161127170951]
    linux["demand"][0]=math.nextafter(linux["demand"][0],0.)
    with pytest.raises(Invalid):
        compare_truth(t,linux,LINUX_HIDDEN)


def test_contact_price_exposure_even_when_ledger_is_unchanged(assets):
    typed,products,w,t,archive,prior=assets
    for sample in matrix():
        probe = sample["probe"]
        current = (with_offsets(numerical_reference(),LINUX_DATA,LINUX_HIDDEN)
                   if probe["host"]["system"]=="Linux" else t)
        vals = restore(typed["expm1"],probe["steps"])
        accepted = admit(probe,vals,typed,sample["strict_error"])
        p03,_ = repriced(products["P03"],vals)
        local,proof,details = native_proof(dict(products,P03=p03),w,current,archive,vals,prior)
        assert proof == accepted
        stamp,changes=diagnostic.contact_changes(archive[0],local,t,current,archive[1])
        assert stamp==diagnostic.CONTACTS[proof]
        if proof == diagnostic.LINUX_PROOF:
            assert changes["count"]==34 and details["changes"]["ledger"]["count"]==0
            assert {int(q[0].split(".")[2]) for q in changes["fields"]}=={2,14,74,137,138}
        elif proof == WINDOWS_PROOF:
            assert changes["count"]==12
            assert all(".160." in change[0] for change in changes["fields"])
        else:
            assert changes["count"]==0


def test_mutation_on_paid_contact_after_aggregate_is_checked(monkeypatch):
    real = diagnostic.contact_changes
    def bad(*args):
        stamp,changes = real(*args)
        return "0"*64,changes
    monkeypatch.setattr(diagnostic,"contact_changes",bad)
    out=diagnostic.diagnose()
    assert not out["ok"] and out["error"]=="unregistered contact cash"



@pytest.mark.parametrize("name",["Linux","Windows"])
def test_p02_all_480_results_fixed_menu_and_changed_order(name,assets):
    from .market_profile import measured,profile,checked_score
    _,products,_,_,archive,_ = assets
    data = products["P02"]
    spec = archive[0]["upstream"]["P02"]
    snapshot = profile(name)
    calls = snapshot["calls"]
    rows,measured_table = measured(data,spec,calls)
    assert measured_table==snapshot and len(rows)==77
    assert checked_score(data,spec,calls)==1783.3917370936038
    assert len(calls)==6 and all(len(x)==len(y)==80 for _,x,y in calls)
    base = profile("Windows")["calls"]
    if name=="Linux":
        assert [sum(a!=b for a,b in zip(cur[2],old[2]))
                for cur,old in zip(calls,base)]==[3,2,10,6,7,4]
        assert [sum(a!=b for a,b in zip(cur[1],old[1]))
                for cur,old in zip(calls,base)]==[0,0,0,2,2,1]
    wrong = deepcopy(calls)
    wrong[0][1][0]=math.nextafter(float.fromhex(wrong[0][1][0]),0.).hex()
    with pytest.raises(Invalid,match="P02 arguments"):
        measured(data,spec,wrong)
    with pytest.raises(Invalid,match="P02 arguments"):
        measured(data,spec,calls[::-1])
    forged = deepcopy(spec)
    forged["policy"]["objective"]=math.nextafter(forged["policy"]["objective"],0.)
    with pytest.raises(Invalid,match="P02 fixed menu"):
        checked_score(data,forged,calls)


@pytest.mark.parametrize("what",["output","proposal_hash","omitted_operation"])
def test_fresh_p02_measurements_must_match_even_if_aggregate_unchanged(what,monkeypatch):
    from . import market_profile
    measure = market_profile.measured

    def changed(data,spec,expected=None):
        rows,details = measure(data,spec,expected)
        if expected is None:
            if what=="output":
                value = details["calls"][0][2][0]
                details["calls"][0][2][0]=math.nextafter(float.fromhex(value),0.).hex()
            elif what=="proposal_hash":
                details["proposed"]="0"*64
            else:
                details["calls"].pop()
        return rows,details

    monkeypatch.setattr(market_profile,"measured",changed)
    out = diagnostic.diagnose()
    assert not out["ok"] and out["error"].startswith("unregistered P02 pricing")


def test_profile_has_no_side_effect_on_source(assets):
    from .market_profile import measured,profile
    from projects.P02 import market
    import numpy
    _,products,_,_,archive,_ = assets
    spec=archive[0]["upstream"]["P02"]
    before=market.Market
    measured(products["P02"],spec,profile("Linux")["calls"])
    assert market.np is numpy and market.Market is before
