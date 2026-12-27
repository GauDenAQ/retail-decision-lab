"""Rebuild every branch, comparison and daily cash line using an independent price and ledger."""
from copy import deepcopy
from dataclasses import replace
from hashlib import sha256
from math import fsum

import numpy as np
import pytest

from .shared import (M, M_CASES, M_NAMES, NOTICE, read, digest, same, indexed, contrast,
                     merchant_ids)
from .merchant_replay import inputs, plan, future, histories, account, check_days, optimize, link
from research.merchant import trial, allocator, audit, world


def aggregate(rows):
    totals = {k:fsum(r[k] for r in rows) for k in rows[0]}
    pairs = dict(misdirected_fraction=("misdirected","selected"),active_fraction=("active","selected"),
                 retained_fraction=("retained","active"),cost_per_active=("spend","active"),
                 cost_per_retained=("spend","retained"),cost_per_new_activation=("spend","newly_active"))
    pooled = {k:totals[a]/totals[b] if totals[b] else None for k,(a,b) in pairs.items()}
    return dict(means={k:v/len(rows) for k,v in totals.items()},totals=totals,pooled=pooled)


def verify_report(report, obs, phase):
    ids = merchant_ids(phase)
    assert report["phase"]==phase and report["notice"]==NOTICE
    assert report["n_seeds"]==report["records_checked"]==len(ids)
    assert report["scenes_checked"]==3*len(ids)
    assert report["budget_k"]==2880 and report["households"]==320
    assert report["unit"]=="nghìn đồng / danh mục 320 hộ / 90 ngày"
    contrasts,means = {},{}
    for condition in (*M_CASES,"equal"):
        cases = M_CASES if condition=="equal" else [condition]
        means[condition],contrasts[condition] = {},{}
        for name in M_NAMES:
            means[condition][name] = aggregate([obs[s,k,name] for s in ids for k in cases])
            if name=="candidate":
                continue
            effects = [fsum(obs[s,k,"candidate"]["score"]-obs[s,k,name]["score"]
                            for k in cases)/len(cases) for s in ids]
            stats = contrast(effects,ids)
            contrasts[condition][name] = stats
            actual = report["descriptive_candidate_minus"][condition][name]
            if stats["p_two_sided"] is not None:
                assert actual["p_two_sided"]==pytest.approx(stats["p_two_sided"],rel=1e-7,abs=1e-300)
    same(report["results"],means)
    same(report["descriptive_candidate_minus"],contrasts,1e-7)
    primary = contrasts["equal"]["reference"]
    same(report["primary"],primary,1e-7)
    assert report["primary"]==report["descriptive_candidate_minus"]["equal"]["reference"]
    assert report["primary_positive"] is (primary["ci95"][0]>0)


@pytest.mark.parametrize("phase",["development","evaluation"])
def test_merchant_full_study(phase):
    ids = merchant_ids(phase)
    book = indexed(M/f"{phase}.csv","seed","scene","method")
    daily = indexed(M/f"{phase}_days.csv","scene","method","day")
    clusters = indexed(M/f"{phase}_clusters.csv","seed")
    obs,flows = {},{}
    for seed in ids:
        p,signature,hidden,_ = inputs(seed)
        chosen = plan(p)
        tape = future(p,hidden)
        record = trial.make_record(seed)
        cluster = clusters.pop((str(seed),))
        assert record["seed"]==seed and record["phase"]==phase and record["n"]==320
        assert record["notice"]==NOTICE and record["budget_k"]==2880
        assert record["unit"]=="nghìn đồng / danh mục 320 hộ / 90 ngày"
        assert record["tariff"]==[dict(id=i,package=k,days=d,cost_k=k*d)
                                  for i,(k,d) in enumerate([(0,0)]+[(a,b) for a in (1,2) for b in (15,30,45)])]
        assert cluster.pop("record_hash")==digest(record)
        assert cluster.pop("input_hash")==record["input_hash"]==signature
        assert cluster.pop("actions_hash")==record["actions_hash"]==digest(chosen)
        assert record["choices"]==chosen and set(record["worlds"])==set(M_CASES)
        for sc in M_CASES:
            state,ceiling,best = histories(p,tape,sc)
            published = record["worlds"][sc]
            assert published["perfect"]==ceiling
            assert set(published["daily"])==set(published["methods"])==set(M_NAMES)
            for name,choice in {**chosen,"perfect":ceiling}.items():
                result,days = account(p,state,choice,best)
                same(published["methods"][name],result)
                check_days(published["daily"][name],days)
                for k,v in days.items():
                    flows.setdefault((sc,name),{}).setdefault(k,np.zeros(90))[:] += v
                line = book.pop((str(seed),sc,name))
                assert line.pop("plan_hash")==sha256(bytes(choice)).hexdigest()
                obs[seed,sc,name] = {**result,**{f"offer_{i}":choice.count(i) for i in range(7)}}
                same({k:float(v) for k,v in line.items()},obs[seed,sc,name])
        effects = {k:obs[seed,k,"candidate"]["score"]-obs[seed,k,"reference"]["score"] for k in M_CASES}
        same({k:float(v) for k,v in cluster.items()},dict(**effects,contrast=fsum(effects.values())/3))
    for (sc,name),sums in flows.items():
        for t in range(90):
            row = daily.pop((sc,name,str(t+1)))
            same({k:float(v) for k,v in row.items()},{k:float(v[t]/len(ids)) for k,v in sums.items()})
    assert not book and not daily and not clusters
    verify_report(read(M/f"{phase}.json"),obs,phase)


def test_information_barrier_and_lagged_book_tamper(monkeypatch):
    seed = 5801
    original = trial.make_record(seed)
    old_reveal = world.reveal
    old_plan = allocator.plan
    calls = []
    def plans(panel):
        assert calls==[]
        assert set(vars(panel))=={"region","segment","activity","digital","consent","recent",
                                  "on","internal","credit","debit","covered","coverage"}
        assert all(not a.flags.writeable for a in vars(panel).values())
        calls.append("plan")
        return old_plan(panel)
    def reveal(panel,hidden):
        assert calls==["plan"]
        calls.append("reveal")
        tape = old_reveal(panel,hidden)
        return replace(tape, propensity=np.zeros_like(tape.propensity))
    with monkeypatch.context() as context:
        context.setattr(allocator,"plan",plans)
        context.setattr(world,"reveal",reveal)
        alternate = trial.make_record(seed)
    assert calls==["plan","reveal"]
    assert original["choices"]==alternate["choices"]
    assert alternate["worlds"]["stable"]["methods"]["candidate"]["score"]==-2880
    assert original["worlds"]["stable"]["methods"]["candidate"]["score"]>0
    # Preserve every affected daily sum over the 90-day horizon. Moving only returns still fails.
    bad = deepcopy(original)
    line = bad["worlds"]["stable"]["daily"]["candidate"]
    for key in ("returns","credits"):
        line[key] = line[key][1:]+line[key][:1]
    assert sum(line["returns"])==sum(line["withdrawals"]) and line["returns"][0]>0
    assert trial.audit(bad)
    with pytest.raises(AssertionError):
        check_days(line,{k:np.asarray(v) for k,v in
                        original["worlds"]["stable"]["daily"]["candidate"].items()})
    bad = deepcopy(original)
    bad["choices"]["candidate"] = bad["choices"]["reference"].copy()
    bad["actions_hash"] = digest(bad["choices"])
    for branch in bad["worlds"].values():
        for k in ("methods","daily"):
            branch[k]["candidate"] = deepcopy(branch[k]["reference"])
    assert trial.audit(bad) and bad["choices"]!=plan(inputs(seed)[0])


def test_tolerance_counterexamples_in_locked_verifier():
    # Document what the frozen checker lets through. Our independent gates must reject both.
    item = trial.make_record(5801)
    ghost = item["worlds"]["stable"]["daily"]["none"]
    true = {k:np.asarray(v) for k,v in ghost.items()}
    ghost["sale_days"][0] = 0.0000005
    assert trial.audit(item)==[]
    with pytest.raises(AssertionError):
        check_days(ghost,true)
    x = np.array([[0.,5e-7,0.,0.,0.,0.,0.]])
    ok = np.array([True])
    picked, value = optimize(ok,x,1)
    assert picked==[1] and allocator.exact(x,ok,1)[0]==(1,)
    assert audit.optimality(x,ok,1,[0])==value==5e-7
    assert picked!=[0]


def test_observable_impossible_returns_and_real_false_matches():
    total = np.zeros(6,dtype=np.int64)
    for i,seed in enumerate(merchant_ids("evaluation")):
        p,_,_,(sales,back) = inputs(seed)
        _,matched = link(p)
        identifiable = back//16*50*p.covered
        assert np.all(matched>=identifiable)
        impossible = (~p.on[:,:-1]) & (matched>0)
        assert not identifiable[impossible].any()
        total += [matched.sum(),identifiable.sum(),matched[impossible].sum(),
                  (matched>0).sum(),(matched>identifiable).sum(),impossible.sum()]
        if i==0:
            assert p.on[4,33:35].tolist()==[False,True]
            assert p.credit[4,33].tolist()==p.debit[4,33].tolist()==[0,1607]
            assert back[4,33]==0 and sales[4,33]==1607 and matched[4,33]==5000
    assert total.tolist()==[993875450,923138350,40837750,198518,31582,18162]

