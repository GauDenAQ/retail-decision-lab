"""Claims and counterexamples at the release layer, no new simulation."""
from fractions import Fraction
import json
from statistics import mean
import subprocess
import sys

import pytest

from . import release, menu, funding, service
from .common import NOTICE, ROOT, parse
from .__main__ import main


@pytest.fixture(scope="module")
def charts():
    return {k:release.chart(k) for k in ("P02","P03","P13")}


@pytest.mark.parametrize("code,n,rows,pairs,avg,positive,ties", [
    ("P02",12,3456,12,971.49,12,0), ("P03",30,750,150,2416.15,27,1),
    ("P13",150,4050,450,1320.67,150,0)])
def test_claims(charts,code,n,rows,pairs,avg,positive,ties):
    c = charts[code]
    assert c["notice"]==NOTICE
    assert len(c["rows"])==rows and len(c["pairs"])==pairs
    assert len({r["seed"] for r in c["rows"]})==n
    assert (c["summary"]["phase"]=="locked_simulation_evaluation")==(code=="P13")
    d = c["summary"]["primary"]
    assert d["n"]==n and round(d["mean_k"],2)==avg
    assert d["positive"]==positive and d["zero"]==ties and d["negative"]==n-ties-positive
    assert 0<d["ci95_k"][0]<d["mean_k"]<d["ci95_k"][1]
    assert json.loads(json.dumps(c,allow_nan=False))==c


def test_regret_is_not_profit(charts):
    panel = charts["P02"]
    d = panel["summary"]
    assert d["pure"]["ci95_k"][0]<0<d["pure"]["ci95_k"][1]
    assert d["price"]["mean_k"]<0 and d["robust_profit_at_25_k"]<0
    assert d["mid"]["negative"]==2
    assert round(mean(x["reduction_k"] for x in panel["pairs"]),2)==971.49
    p = d["posthoc_4620"]
    assert [round(p[k],2) for k in ("regular70_k","thin70_k","strict70_k")]==[4793.99,-803.46,-322.09]
    assert sum(x["posthoc"]["delta75_low_k"]<0<x["posthoc"]["delta75_high_k"]
               for x in panel["pairs"])==6


def test_not_all_funding_effects_are_improvements(charts):
    c = charts["P03"]
    s = c["summary"]["fixed_20bp"]
    assert s["base"]["worst_seed"]==4512 and round(s["base"]["min_effect_k"],2)==-769.99
    assert s["late"]["effect"]["mean_k"]<0<s["late"]["effect"]["ci95_k"][1]
    x = s["reversal"]
    assert x["negative_dated"]==22 and x["scores_k"]["bucket"]<x["scores_k"]["dated"]<0
    assert x["effect"]["ci95_k"][0]<0
    f = c["summary"]["posthoc_base"]
    assert f["fixed"]["posthoc_fieller_bp"][1] is None
    assert round(f["full"]["break_even_bp"],2)==237.14
    assert [round(x,2) for x in f["full"]["posthoc_fieller_bp"]]==[157.67,355.01]
    assert f["full"]["effect_by_bp"]["250"]["ci95_k"][1]>0
    x = [v for v in c["posthoc_base"] if v["grid"]=="full"]
    assert len(x)==30
    assert round(mean(v["effect_k"]+250*v["slope_k_per_bp"] for v in x),2)==-147.43


def test_exact_service_boundaries_and_hidden_failure(charts):
    c = charts["P13"]["summary"]
    x = c["scenes"]["shift"]
    assert service.max_misses()==4 and x["eligible_count"]==7
    assert x["cheapest_at_98"]=="premium"
    assert [x["methods"][k]["met"] for k in ("premium","simple","candidate")]==[150,111,140]
    assert not x["methods"]["candidate"]["eligible"]
    assert x["methods"]["premium"]["any_below90"]==100
    assert x["methods"]["premium"]["any_short3"]==15
    assert c["worst_shift_premium"]["below90"]==5
    assert c["worst_shift_premium"]["seed"]==2758185422088
    frontier = x["posthoc_frontier"]
    assert service.choice(frontier,Fraction(1765,1782))=="premium"
    assert service.choice(frontier,"0.9904602")=="shield"
    assert service.choice(frontier,"0.999") is None
    for name,locked in (("base",39),("reversal",10)):
        d = c["scenes"][name]
        assert d["eligible_count"]==0 and d["cheapest_at_98"] is None
        assert d["impossible"]["min_lost_fixed4"]==locked
    assert round(c["mean_lost_days_7_to_9_reversal_premium"],2)==1301.69
    pair = c["scenes"]["reversal"]["methods"]
    assert pair["state"]["operating_k"]<pair["candidate"]["operating_k"]
    assert pair["state"]["full_k"]>pair["candidate"]["full_k"]


@pytest.mark.parametrize("module,file,old,new",[
    (menu,"scores.csv",b",0.0,0.0,0.0,",b",0.0,-0.0000000005,0.0,"),
    (funding,"development.csv",b",0.0,0.0,0.0,",b",100000000.0,0.0,0.0,"),
    (service,"evaluation.csv",b",529,2,13225,",b",529,2,188050,")])
def test_semantic_guards_without_file_hash(module,file,old,new):
    data = release.read()
    path = module.ROOT+file
    assert old in data[path]
    data[path] = data[path].replace(old,new,1)
    with pytest.raises(ValueError):
        module.build(data)


def test_duplicate_and_missing():
    data = release.read()
    path = menu.ROOT+"scores.csv"
    lines = data[path].splitlines(keepends=True)
    for fragment in (lines[:-1],lines+[lines[1]]):
        data[path] = b"".join(fragment)
        with pytest.raises(ValueError):
            menu.build(data)
    with pytest.raises(ValueError):
        parse('{"seed":1,"seed":1}')


def test_snapshot_and_summary_guards(monkeypatch):
    data = release.snapshot()
    monkeypatch.setattr(release,"snapshot",lambda:data)
    name = "research/service_level/evaluation.csv"
    data[name] = data[name].replace(b"\n",b"\n ",1)
    with pytest.raises(ValueError,match="Sai dấu LF"):
        main(["chart","P13"])
    with pytest.raises(ValueError):
        main(["chart","P02","P03"])


def test_cli_stdout():
    cmd = [sys.executable,"-B","-X","utf8","-m","quality.stress_release"]
    for args in (["check"],["summary"],["chart","P03"],["chart","missing"]):
        result = subprocess.run(cmd+args,cwd=ROOT,capture_output=True,timeout=30)
        if "missing" in args:
            assert result.returncode==1 and not result.stdout and parse(result.stderr)["notice"]==NOTICE
        else:
            assert result.returncode==0 and parse(result.stdout)["notice"]==NOTICE
            if args==["summary"]:
                assert result.stdout==release.SUMMARY.read_bytes().replace(b"\r\n",b"\n")
