"""Post-lock checks from public tables. Do not use any scheduler or aggregate code here."""

from collections import defaultdict
import csv
from fractions import Fraction
import hashlib
import json
from math import comb, ceil, isfinite
from pathlib import Path
from statistics import mean,stdev

import pytest
from scipy.stats import ttest_1samp

ROOT=Path(__file__).resolve().parent
NOTICE="Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
SCENES=("base","shift","reversal")
METHODS=("periodic","baseline","reference","simple","candidate","state","premium","shield","reserve")


def read(name):
    return (ROOT/name).read_text(encoding="utf-8")


def table(name):
    with (ROOT/name).open(encoding="utf-8",newline="") as f:
        for row in csv.DictReader(f):
            assert row.pop("notice")==NOTICE
            yield row


def test_locked_selection_and_code():
    assert hashlib.sha256(read("LOCK.json").encode()).hexdigest()==(
        "08a65686899d1e9133fc44ff0df9c4c0a4267859d02c248bdc6d453f1138b5fc")
    obj=json.loads(read("LOCK.json"))
    for name,digest in obj["source_sha256_lf"].items():
        raw=(ROOT.parents[1]/name).read_text(encoding="utf-8")
        assert hashlib.sha256(raw.encode()).hexdigest()==digest
    choices={m:[] for m in ("premium","shield","reserve")}
    for row in table("development.csv"):
        if row["scene"]=="shift" and row["method"] in choices:
            choices[row["method"]].append(row)
    cost={m:mean(int(x["operating_k"]) for x in rows) for m,rows in choices.items()
          if sum(x["met"]=="True" for x in rows)>=31}
    assert obj["selected"]==min(cost,key=cost.get)=="premium"


def number(v):
    if v=="True":
        return 1
    if v=="False":
        return 0
    if "." in v or "e" in v:
        f=float(v)
        assert isfinite(f)
        return f
    return int(v)


def ratio(r):
    return Fraction(r["served_bundles"],r["demand_bundles"])


@pytest.mark.parametrize("phase",["development","evaluation"])
def test_independent_csv(phase):
    data=json.loads(read(phase+".json"))
    seeds=json.loads(read("cohort.json"))[phase]
    n=len(seeds)
    assert data["notice"]==NOTICE and data["seeds"]==n and data["selected"]=="premium"
    prefixes,records,days={},{},{}
    for row in table(phase+"_prefix.csv"):
        k=int(row["seed"]),row["scene"]
        assert k not in prefixes and len(row["record_hash"])==64
        assert 0<=int(row["min_lost_free"])<=int(row["min_lost_fixed4"])<=int(row["demand"])
        assert int(row["locked4_lost"])<=int(row["min_lost_fixed4"])
        prefixes[k]=row
    assert len(prefixes)==3*n
    signatures=defaultdict(set)
    for row in table(phase+".csv"):
        seed,scene,method=int(row.pop("seed")),row.pop("scene"),row.pop("method")
        k=seed,scene,method
        assert k not in records
        signatures[seed,method].add(row.pop("decision_hash"))
        item={name:number(v) for name,v in row.items()}
        records[k]=item
        h=prefixes[seed,scene]
        demand,filled=item["demand_bundles"],item["served_bundles"]
        assert demand==int(h["demand"])==filled+item["shortage_bundles"]
        fixed=method in ("baseline","periodic","reference")
        if not fixed or method=="reference":
            assert item["shortage_bundles"]>=int(h["min_lost_fixed4"])
        assert item["shortage_bundles"]>=int(h["min_lost_free"])
        assert item["revision_k"]==(0 if fixed else 300)
        assert 604>=item["trips"]>=item["empty_trips"]>=0
        assert item["trips"]*25==item["transport_k"]
        assert item["idle_bundle_days"]==item["holding_k"]
        assert (demand-filled)*12==item["shortage_cost_k"]
        assert item["terminal_shortfall_bundles"]*12==item["terminal_cost_k"]
        assert item["operating_k"]==item["direct_k"]+item["shortage_cost_k"]
        assert item["direct_k"]==item["transport_k"]+item["revision_k"]+item["holding_k"]
        assert item["full_k"]==item["operating_k"]+item["terminal_cost_k"]==item["revision_k"]-item["score"]
        assert ratio(item)>=0 and float(ratio(item))==item["fill_rate"]
        assert item["gap_bundles"]==max(0,ceil(Fraction(49*demand,50))-filled)
        assert item["met"]==(item["gap_bundles"]==0)
        assert item["miss_pp"]==pytest.approx(max(0,98-100*filled/demand),abs=1e-10)
        assert 0<=item["worst_machine"]<=item["worst_decile"]+1e-14<=1+1e-14
        assert 0<=item["below90"]<=item["machines_with_demand"]<=180
        assert item["low_and_met"]==(item["met"] and item["below90"]*10>item["machines_with_demand"])
        assert item["machines_short3"]*3<=item["machine_days_short"]<=item["depleted_days"]
    assert len(records)==n*27
    for seed in seeds:
        assert len({prefixes[seed,s]["input_hash"] for s in SCENES})==1
        for method in METHODS:
            if method in ("reference","baseline","periodic"):
                assert len(signatures[seed,method])==1
            for day in (4,7):
                key="factor"+str(day)
                assert records[seed,"shift",method][key]==records[seed,"reversal",method][key]
    for r in table(phase+"_days.csv"):
        key=r["scene"],r["method"],int(r["day"])
        assert key not in days
        days[key]=r
    assert len(days)==27*14

    for scene in SCENES:
        details=data["scenes"][scene]
        for metric in ("min_lost_free","min_lost_fixed4","locked4_lost"):
            caps=[prefixes[seed,scene] for seed in seeds]
            violations=sum(50*int(v[metric])>int(v["demand"]) for v in caps)
            assert details["limits"][metric]["impossible"]==violations
        for m,d in details["methods"].items():
            group=[records[i,scene,m] for i in seeds]
            for total,field in (("total_short_machines","machine_days_short"),("total_visits","trips"),
                                ("total_lost_bundles","shortage_bundles")):
                assert sum(int(days[scene,m,t][total]) for t in range(14))==sum(r[field] for r in group)
            rates=sorted(ratio(x) for x in group)
            assert d["average_fill"]==pytest.approx(float(mean(rates)))
            assert d["pooled_fill"]==pytest.approx(sum(x["served_bundles"] for x in group)/
                                                   sum(x["demand_bundles"] for x in group))
            assert d["minimum_fill"]==float(rates[0])
            missed=sum(f<Fraction(49,50) for f in rates)
            assert d["failures"]==missed and d["pass_frequency"]==(n-missed)/n
            assert d["hidden_local_count"]==sum(x["low_and_met"] for x in group)
            for k,v in d["means"].items():
                assert v==pytest.approx(mean(q[k] for q in group))
            if missed:
                assert d["conditional_miss_pp"]==pytest.approx(sum(x["miss_pp"] for x in group)/missed)
            else:
                assert d["conditional_miss_pp"] is None
            if phase=="evaluation":
                assert Fraction(d["threshold_fraction"])==rates[4]
                assert d["acceptance"]==(missed<=4)==(rates[4]>=Fraction(49,50))
                q=d["confidence_lower"]
                if missed==n:
                    assert q==0
                else:
                    tail=sum(comb(n,j)*(1-q)**j*q**(n-j) for j in range(missed+1))
                    assert tail==pytest.approx(.05/27,rel=1e-8)
            if m=="premium":
                continue
            for price,r in details["paired_other_cost_minus_selected"][m].items():
                diffs=[records[i,scene,m][price]-records[i,scene,"premium"][price] for i in seeds]
                assert r["mean"]==mean(diffs) and r["sd"]==stdev(diffs)
                assert r["wins"]==sum(x>0 for x in diffs)
                assert r["losses"]==sum(x<0 for x in diffs)
                assert r["ties"]==diffs.count(0)
                if stdev(diffs)>0:
                    test=ttest_1samp(diffs,0)
                    assert r["ci95"]==pytest.approx(list(test.confidence_interval()))
                else:
                    assert r["ci95"]==[diffs[0],diffs[0]]


def test_all_threshold_changes_and_reader():
    from .compare import compare
    data=json.loads(read("evaluation.json"))
    for scene,d in data["scenes"].items():
        for price,bands in d["frontiers"].items():
            ratios={m:Fraction(v["threshold_fraction"]) for m,v in d["methods"].items()}
            last=Fraction(-1)
            for band in bands:
                end=Fraction(band["exact"])
                assert last<end
                candidates=[m for m,v in ratios.items() if v>last]
                rank=lambda m:(d["methods"][m]["means"][price],METHODS.index(m))
                assert min(candidates,key=rank)==band["method"]
                assert end==ratios[band["method"]]
                last=end
            assert last==max(ratios.values())
        for terminal,price in ((0,"operating_k"),(12,"full_k")):
            rows=compare(scene,terminal=terminal)
            for m,item in rows.items():
                r=d["methods"][m]
                assert r["means"][price]==float(item["mean_cost_k"])
                assert item["certified"]==r["acceptance"]
                assert item["num_pass"]==150-r["failures"]
                assert float(item["miss_pp"])==pytest.approx(r["means"]["miss_pp"])
    with pytest.raises(ValueError):
        compare("unknown")
    for x in ("-0.01","101","Không","1e100","NaN"):
        with pytest.raises(ValueError):
            compare(pct=x)



def test_cli_write_replay_and_changes():
    import subprocess
    import sys
    from tempfile import TemporaryDirectory
    script=[sys.executable,"-B","-m","research.service_level"]
    common=dict(cwd=ROOT.parents[1],capture_output=True)
    seed=json.loads(read("cohort.json"))["evaluation"][0]
    with TemporaryDirectory(dir=ROOT) as temp:
        saved=Path(temp)/"saved.json"
        first=subprocess.run([*script,"run","--scenario","shift","--seed",str(seed),"--out",saved],**common)
        assert first.returncode==0 and saved.exists()
        assert subprocess.run([*script,"audit",saved],**common).returncode==0
        record=json.loads(saved.read_text(encoding="utf-8"))
        commitment=next(v for v in table("evaluation_prefix.csv") if int(v["seed"])==seed and v["scene"]=="shift")
        assert commitment["record_hash"]==hashlib.sha256(json.dumps(record,ensure_ascii=False,sort_keys=True,
                                                                      separators=(",",":")).encode()).hexdigest()
        altered=Path(temp)/"fake.json"
        record["methods"]["simple"]["operating_k"]-=300
        altered.write_text(json.dumps(record),encoding="utf-8")
        rejected=subprocess.run([*script,"audit",altered],**common)
        assert rejected.returncode==1 and b"operating_k" in rejected.stdout



def test_documented_tables():
    source = read("README.md")
    result = json.loads(read("evaluation.json"))
    data = result["scenes"]["shift"]
    groups = []
    entered = False
    for line in source.splitlines():
        if line.startswith("|"):
            if not entered:
                groups.append([])
            groups[-1].append([v.replace("*","").strip() for v in line.split("|")[1:-1]])
            entered=True
        else:
            entered=False
    methods,bands,machines,actions = (q[2:] for q in groups)
    assert list(map(len,(methods,bands,machines,actions)))==[9,6,3,3]

    def vi(value,decimals=2):
        return f"{value:,.{decimals}f}".translate(str.maketrans(",.-",".,−"))

    def pct(r,d=3):
        return vi(r*100,d)+"%"

    found=set()
    for title,op,total,ratio_str,failed in methods:
        key=title.split("`")[1]
        found.add(key)
        r=data["methods"][key]
        assert [op,total,ratio_str,failed]==[vi(r["means"]["operating_k"]),vi(r["means"]["full_k"]),
                                             pct(r["average_fill"]),str(r["failures"])],key
    assert found==set(METHODS)
    for row,band in zip(bands,data["frontiers"]["operating_k"]):
        assert row==[f'`{band["method"]}`',pct(band["through"],5),band["exact"]]
    for method,weak,days3,events,worst in machines:
        item=data["methods"][method.strip("`")]["means"]
        assert [weak,days3,events,worst]==[vi(item[k]) for k in ("below90","machines_short3","machine_days_short")]+[pct(item["worst_decile"],2)]
    for row,scene in zip(actions,("shift","base","reversal")):
        r=result["scenes"][scene]["methods"]["premium"]
        assert row[1:]==[pct(r["average_fill"]),str(r["failures"]),vi(r["means"]["miss_pp"],3),
                        vi(r["means"]["gap_bundles"]),vi(r["means"]["below90"])]
    for m in ("simple","candidate"):
        x=data["methods"][m]
        for value in (x["means"]["miss_pp"],x["conditional_miss_pp"]):
            assert vi(value,3) in source
    missed = [r for r in table("evaluation.csv") if r["method"]=="premium" and r["scene"]=="shift"]
    assert sum(int(r["below90"])>0 for r in missed)==100
    assert sum(int(r["machines_short3"])>0 for r in missed)==15
    case = min(missed,key=lambda r:float(r["fill_rate"]))
    assert [case[k] for k in ("seed","demand_bundles","served_bundles","machine_days_short","below90")]==[
        "2758185422088","4670","4615","27","5"]


def test_links_and_coverage():
    import re
    for p in ROOT.glob("*.md"):
        s=p.read_text(encoding="utf-8")
        assert NOTICE in s
        for url in re.findall(r"\]\(([^)]+)\)",s):
            if not url.startswith(("https://","#")):
                assert (ROOT/url.split("#")[0]).is_file(),url
    with (ROOT/"sources.csv").open(encoding="utf-8") as f:
        links=list(csv.DictReader(f))
    assert len(links)==6
    for x in links:
        assert None not in x and all(x.values()) and x["url"] in read("METHODS.md")



def test_published_case_reconciles_with_short_day_bits():
    from .compare import machine_details
    summary,by_id=machine_details(2758185422088,"shift","premium")
    assert by_id[0]==dict(index=114,ratio=Fraction(40,51),served=40,demand=51,failed_days=[12])
    assert sum(len(item["failed_days"]) for item in by_id)==summary["machine_days_short"]==27
    assert sum(item["ratio"]<Fraction(9,10) for item in by_id)==5
    assert sum(item["served"] for item in by_id)==summary["served_bundles"]==4615
    assert sum(item["demand"] for item in by_id)==4670


def test_sensitivity_and_terminal_inversion():
    from .compare import compare
    expected=((97,"simple"),(97.5,"candidate"),(98,"premium"),(99,"premium"),
              ("99.04601","premium"),("99.04602","shield"),
              (99.1,"shield"),(99.7,"reserve"),(99.8,"state"),(99.9,None))
    for pct,schedule in expected:
        q=compare(pct=pct)
        assert next((m for m,v in q.items() if v["certified"]),None)==schedule
    for fee in (0,100,2000):
        for terminal in (0,12):
            q=compare(fee=fee,terminal=terminal)
            assert next(m for m,v in q.items() if v["certified"])=="premium"
    r=compare("reversal",terminal=0)
    t=compare("reversal",terminal=12)
    assert r["candidate"]["mean_cost_k"]>r["state"]["mean_cost_k"]
    assert t["candidate"]["mean_cost_k"]<t["state"]["mean_cost_k"]
    assert all(not q["certified"] for q in r.values())
    assert all(not q["certified"] for q in compare("base").values())


@pytest.mark.parametrize("file",["cohort.json","evaluation.csv"])
def test_reader_refuses_corrupted_memory_image(monkeypatch,file):
    from . import compare
    original=Path.read_bytes
    def modified(path):
        value=original(path)
        if path==ROOT/file:
            if file=="evaluation.csv":
                line=next(t for t in value.splitlines() if t.startswith(b"2229289905959,shift,premium,"))
                assert b",8050," in line
                return value.replace(line,line.replace(b",8050,",b",188050,",1))
            return value.replace(b"2286987179293",b"2286987179294",1)
        return value
    monkeypatch.setattr(Path,"read_bytes",modified)
    with pytest.raises(ValueError,match="Checksum mismatch in "+file):
        compare.compare()


def test_reader_checks_once_and_accepts_crlf(monkeypatch):
    from . import compare
    original=Path.read_bytes
    seen=[]
    def crlf(path):
        assert path.name not in seen
        seen.append(path.name)
        return original(path).replace(b"\r\n",b"\n").replace(b"\n",b"\r\n")
    monkeypatch.setattr(Path,"read_bytes",crlf)
    assert compare.compare()["premium"]["certified"]
    assert sorted(seen)==["cohort.json","evaluation.csv"]

