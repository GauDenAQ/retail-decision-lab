"""Rebuild all disclosures, choices, counters, paired intervals and evidence digests."""
import json
from copy import deepcopy
from dataclasses import replace

import numpy as np
import pytest

from .shared import J, J_CASES, J_NAMES, NOTICE, contrast, digest, indexed, journey_ids, read, same
from .journey_replay import inputs, first_day, replay
from quality.portability.values import reference, journey, require_exact
from research.journey import api


def summarize(rows):
    means, diffs = {}, {}
    for name in J_NAMES:
        observations = [r[name] for r in rows]
        means[name] = {k:np.mean([m[k] for m in observations],axis=0).tolist()
                       for k in observations[0]}
        total = sum(m["score"] for m in observations)
        means[name]["kvnd_per_net"] = sum(m["cost_kvnd"] for m in observations)/total if total>0 else None
    for opponent in ("rolling","fifo","rate","booked","none","timing_now"):
        a = "timing_wait" if opponent=="timing_now" else "candidate"
        diffs[a+"-"+opponent] = contrast([r[a]["score"]-r[opponent]["score"] for r in rows])
    return dict(means=means,differences=diffs)


@pytest.mark.parametrize("phase",["develop","confirm"])
def test_journey_full_study(phase):
    folder = J/phase
    header = indexed(folder/"days.csv","index","scenario")
    metrics = indexed(folder/"metrics.csv","index","scenario","method")
    rows = {s:[] for s in J_CASES}
    gold = reference()["journey"]
    divergent = 0
    for i,seed in enumerate(journey_ids(phase)):
        data = inputs(seed)
        plan = first_day(data[0])
        assert plan["timing_now"][0] == plan["timing_wait"][1]
        for sc in J_CASES:
            record = api.run(seed,sc)
            r = replay(record,data,plan,seed,sc)
            rows[sc].append(r)
            d = record["decisions"]
            if sc=="base":
                base = d
            if sc=="late_harm":
                for name in J_NAMES:
                    for k in ("observed","later"):
                        assert base[name][k]==d[name][k]
            if sc=="null":
                assert all(m["score"]==m["harmed"]==m["rescued"]==0 for m in r.values())
            expected = dict(seed=str(seed),record_hash=digest(record), public_hash=data[2],world_hash=data[3],
                            input_hash=digest([data[3],sc]), **{k:str(r[k]["score"]) for k in J_NAMES})
            saved = header.pop((str(i), sc))
            original = gold[str(seed)][sc]
            assert journey(data, record) == {k:original[k] for k in ("inputs","decisions")}
            # Retain every bit of the original commitment on all systems.
            frozen = dict(expected, record_hash=original["record"])
            for key in ("public_hash","world_hash","input_hash"):
                frozen[key] = original[key]
            assert saved == frozen
            divergent += saved != expected
            if require_exact():
                assert saved == expected
            for k in J_NAMES:
                row = metrics.pop((str(i),sc,k))
                same({col:json.loads(v) for col,v in row.items()},r[k],1.1e-8)
    assert not header and not metrics
    if divergent:
        import warnings
        warnings.warn(f"P05 {phase} {divergent} records numerically matched but not byte-identical", RuntimeWarning)
    result = {s:summarize(rs) for s,rs in rows.items()}
    same(read(folder/"summary.json"),dict(disclaimer=NOTICE,n=180,caps=[75,75],sample=phase,scenarios=result),
         5.01e-7)


def test_journey_information_sets_and_falsification(monkeypatch):
    seed = 6101
    data = inputs(seed)
    plans = first_day(data[0])
    original = api.run(seed,"base")
    # Substitute a new suffix only after the morning's first unresolved step.
    cases,hidden = api.draw(seed)
    seen = original["decisions"]["candidate"]["observed"]
    alternate = tuple(replace(h,u=tuple(z if j<=seen[i][0] else 0. for j,z in enumerate(h.u)))
                      for i,h in enumerate(hidden))
    with monkeypatch.context() as mod:
        mod.setattr(api,"draw",lambda *args:(cases,alternate))
        alt = api.run(seed,"base")
    d = original["decisions"]["candidate"]
    e = alt["decisions"]["candidate"]
    assert d["final"]!=e["final"]
    for k in ("now","reserved","observed","later"):
        assert d[k]==e[k]
    for key in ("observed","final","later","minutes","forecast_gain","conditional_gain","score"):
        bad = deepcopy(original)
        rows = bad["decisions"]["candidate"]
        if key=="observed":
            rows[key][0][1] = not rows[key][0][1]
        elif key=="final":
            rows[key][0] = (rows[key][0]+1)%5
        elif key=="later":
            rows[key].append(rows["now"][0])
        elif key=="minutes":
            bad["methods"]["candidate"][key][1] -= 1
        else:
            bad["methods"]["candidate"][key] += 1
        assert api.audit(bad)
        with pytest.raises(AssertionError):
            replay(bad,data,plans,seed,"base")
    # A valid record for a different resource envelope does not attest to the locked panel.
    other = api.run(seed,"base",caps=(74,76))
    assert not api.audit(other)
    with pytest.raises(AssertionError):
        replay(other,data,plans,seed,"base")


def test_timing_selection_bias_and_reversal():
    # More completions per reached person can coexist with fewer completions per assigned case.
    rows = indexed(J/"confirm"/"metrics.csv","index","scenario","method")
    def total(name,key):
        return sum(int(rows[str(i),"base",name][key]) for i in range(100))
    assigned = total("timing_now","contacts")
    assert assigned==total("timing_wait","reservations")==1872
    assert total("timing_wait","already_done")+total("timing_wait","withdrawn")==487
    reached = total("timing_wait","contacts")
    a,b = total("timing_now","score"),total("timing_wait","score")
    assert (reached,a,b)==(1385,323,245)
    assert b/reached > a/assigned > b/assigned
    differences = {}
    for sc in ("base","late_harm"):
        differences[sc] = [int(rows[str(i),sc,"candidate"]["score"])-int(rows[str(i),sc,"booked"]["score"])
                           for i in range(100)]
    assert sum(a>0>b for a,b in zip(differences["base"],differences["late_harm"]))==14
    assert (differences["base"][24],differences["late_harm"][24])==(1,-3)


def test_hour_24_threshold_crossed_in_the_wrong_direction():
    seed = journey_ids("confirm")[47]
    data = inputs(seed)
    q,h = data[0][5],data[1][5]
    j = q["stage"]
    p = q["p"][j]*h["demand"]
    u = h["u"][j]
    r = (.4+q["digital"]/4)*p
    benefit = (1-p)*q["gain"][1,"chat"]*h["sensitivity"]
    assert r < p+benefit-.38*(1-p) < u < p < p+benefit
    assert all(h["u"][k]<q["p"][k] for k in range(j+1,4))
    for sc in ("base","late_harm"):
        record = api.run(seed,sc)
        c = record["decisions"]["candidate"]
        assert c["observed"][5]==[j,True] and [5,j,"chat"] in c["later"]
        assert record["decisions"]["none"]["final"][5]==4
        assert c["final"][5]==(j if sc=="late_harm" else 4)


def test_zero_reservations_nonempty_second_shift_outside_standard_panel():
    # Terminology in RESULTS.md: new contacts outside the original reservation list.
    record = api.run(6101,"base",n=9,caps=(0,3))
    d = record["decisions"]["candidate"]
    m = record["methods"]["candidate"]
    assert d["reserved"]==[] and d["later"]==[[6,0,"chat"]]
    outside = {row[0] for row in d["later"]}-{row[0] for row in d["reserved"]}
    assert len(outside)==1 and m["reallocated"]==0 and api.audit(record)==[]
    # This boundary issue cannot affect the two locked cohorts.
    counts = [int(row["reservations"]) for phase in ("develop","confirm")
              for (_,_,name),row in indexed(J/phase/"metrics.csv","index","scenario","method").items()
              if name=="candidate"]
    assert len(counts)==448 and min(counts)==16

