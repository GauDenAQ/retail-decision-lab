"""Post-lock, read-only checks of exported tables without importing the study evaluator."""

from collections import defaultdict
import csv
import hashlib
import json
import math
from pathlib import Path
from statistics import mean, median, stdev

import pytest
from scipy.stats import ttest_1samp

ROOT = Path(__file__).resolve().parent
NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
SCENES = ("stable", "cycling", "switch")
METHODS = ("none", "uniform", "gross", "bank", "reference", "covered", "candidate", "greedy", "perfect")
CAP = 2880


def read(name):
    return (ROOT/name).read_text(encoding="utf-8")


def table(name):
    with (ROOT/name).open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            assert row.pop("notice") == NOTICE
            yield row


def equals(a, b):
    assert a == pytest.approx(b, rel=1e-11, abs=2e-6)


def test_source_integrity():
    lock = json.loads(read("LOCK.json"))
    assert hashlib.sha256(read("LOCK.json").encode()).hexdigest() == (
        "89cd90d446c5824a8c67c8a7da03e9aa00e6c13b3c53d8b969dae25466c87886")
    for source, digest in lock["sha256_lf"].items():
        assert hashlib.sha256((ROOT.parents[1]/source).read_text(encoding="utf-8").encode()).hexdigest() == digest


@pytest.mark.parametrize("phase", ["development", "evaluation"])
def test_exported_books_and_inference(phase):
    ids = json.loads(read("cohort.json"))[phase]
    n = len(ids)
    summary = json.loads(read(phase+".json"))
    assert summary["notice"] == NOTICE and summary["phase"] == phase
    assert summary["n_seeds"] == summary["records_checked"] == n
    assert summary["scenes_checked"] == 3*n
    rows = {}
    scores = defaultdict(dict)
    plans = defaultdict(set)
    for row in table(phase+".csv"):
        seed, scene, method = int(row.pop("seed")), row.pop("scene"), row.pop("method")
        key = (seed,scene,method)
        assert key not in rows and seed in ids and scene in SCENES and method in METHODS
        plans[(seed,method)].add(row.pop("plan_hash"))
        item = {k:float(v) for k,v in row.items()}
        assert all(map(math.isfinite,item.values()))
        costs = (0,15,30,45,30,60,90)
        offers = [item[f"offer_{a}"] for a in range(7)]
        assert sum(offers) == 320 and all(x >= 0 and x.is_integer() for x in offers)
        assert sum(c*q for c,q in zip(costs,offers)) == item["spend"] <= CAP
        assert sum(offers[1:]) == item["selected"]
        assert 0 <= item["retained"] <= item["active"] <= item["observed"] <= item["selected"]
        assert item["observed"] == item["newly_active"] + item["natural"]
        assert 0 <= item["misdirected"] + item["no_extra"] <= item["selected"]
        assert item["gross"] == item["sales"] + item["internal"] + item["returned"]
        equals(item["score"], item["sales"]*.0015 + item["mean_balance"]*90*.04/365 - item["spend"])
        equals(item["score"], item["service_gain"] + item["funding_gain"] - item["spend"])
        assert item["regret"] >= -1e-6
        scores[(seed, scene)][method] = item["score"]
        rows[key] = item
    assert len(rows) == n*27
    for (_,m), hashes in plans.items():
        if m != "perfect":
            assert len(hashes) == 1
    for (seed,scene,method), r in rows.items():
        equals(r["score"]+r["regret"], scores[(seed,scene)]["perfect"])
        if method == "none":
            assert r["score"] == r["spend"] == 0

    days = defaultdict(dict)
    for row in table(phase+"_days.csv"):
        scene, method, d = row.pop("scene"), row.pop("method"), int(row.pop("day"))
        assert 1 <= d <= 90 and d not in days[(scene,method)]
        days[(scene,method)][d] = {k:float(v) for k,v in row.items()}
    assert len(days) == 27
    for scene in (*SCENES,"equal"):
        for method in METHODS:
            pool = [rows[seed,s,method] for seed in ids for s in SCENES if scene in (s, "equal")]
            report = summary["results"][scene][method]
            totals = {k: math.fsum(x[k] for x in pool) for k in pool[0]}
            for k, total in totals.items():
                equals(report["totals"][k], total)
                equals(report["means"][k], total/len(pool))
            for name,top,bottom in (("cost_per_active","spend","active"),
                                   ("cost_per_retained","spend","retained"),
                                   ("cost_per_new_activation","spend","newly_active"),
                                   ("active_fraction","active","selected"),
                                   ("retained_fraction","retained","active"),
                                   ("misdirected_fraction","misdirected","selected")):
                value = report["pooled"][name]
                if totals[bottom] == 0:
                    assert value is None
                else:
                    equals(value, totals[top]/totals[bottom])
            if scene == "equal":
                continue
            previous = outstanding = 0
            branch = days[(scene,method)]
            for d in range(1,91):
                day = branch[d]
                equals(day["returns"], outstanding)
                equals(day["credits"], day["sales"]+day["internal"]+day["returns"])
                equals(day["debits"], day["internal"]+day["withdrawals"])
                equals(day["balance"], previous+day["credits"]-day["debits"]-day["released"])
                equals(day["gain"], day["sales"]*.0015+day["balance"]*.04/365)
                assert day["sale_days"] >= day["sale_days_post"] >= 0
                if d <= 15:
                    assert day["post_gain"] == day["sale_days_post"] == 0
                if d > 45:
                    equals(day["gain"], day["post_gain"])
                    assert day["sale_days"] == day["sale_days_post"]
                previous, outstanding = day["balance"], day["withdrawals"]
            assert outstanding == 0
            equals(previous, report["means"]["final_balance"])
            for out,col in (("gross","credits"), ("sales","sales"), ("returned","returns"),
                            ("internal","internal"), ("after_gain","post_gain")):
                equals(sum(r[col] for r in branch.values()), report["means"][out])
            equals(mean(r["balance"] for r in branch.values()), report["means"]["mean_balance"])

    deltas = {}
    for r in table(phase+"_clusters.csv"):
        seed = int(r["seed"])
        assert seed not in deltas and seed in ids
        for s in SCENES:
            equals(float(r[s]), scores[seed,s]["candidate"] - scores[seed,s]["reference"])
        deltas[seed] = mean(scores[seed,s]["candidate"] - scores[seed,s]["reference"] for s in SCENES)
        equals(float(r["contrast"]), deltas[seed])
    assert list(deltas) == ids
    values = list(deltas.values())
    m = summary["primary"]
    assert m["n"] == n and m["wins"] == sum(v > 1e-8 for v in values)
    assert m["losses"] == sum(v < -1e-8 for v in values)
    assert m["ties"] == sum(abs(v) <= 1e-8 for v in values)
    assert m["weakest_seed"] == min(deltas,key=deltas.get)
    assert m["strongest_seed"] == max(deltas,key=deltas.get)
    for field,func in (("mean",mean),("median",median),("sd",stdev),("min",min),("max",max)):
        equals(m[field], func(values))
    location = (n-1)*.1
    index = int(location)
    lo,hi = sorted(values)[index:index+2]
    equals(m["p10"],lo+(location-index)*(hi-lo))
    t = ttest_1samp(values, popmean=0)
    assert m["p_two_sided"] == pytest.approx(t.pvalue, rel=1e-8, abs=1e-25)
    for computed, submitted in zip(t.confidence_interval(.95),m["ci95"]):
        equals(computed, submitted)
    assert summary["primary_positive"] == (m["ci95"][0] > 0)
    for scene, alternatives in summary["descriptive_candidate_minus"].items():
        for comp, item in alternatives.items():
            grouped = SCENES if scene=="equal" else [scene]
            diff = [mean(scores[i,s]["candidate"]-scores[i,s][comp] for s in grouped) for i in ids]
            equals(mean(diff),item["mean"])
            assert item["wins"] == sum(v > 1e-8 for v in diff)
            assert item["losses"] == sum(v < -1e-8 for v in diff)


def test_descriptive_case_and_weighting():
    from . import inspect_case
    r = inspect_case.case(5801)
    g = list(r["changes"].values())
    assert sum(q["households"] for q in g) == 320
    cluster = next(row for row in table("development_clusters.csv") if row["seed"]=="5801")
    for scenario in SCENES:
        equals(sum(q["score_difference"][scenario] for q in g), float(cluster[scenario]))
    detail = inspect_case.threshold()
    equals(detail["intercept_k"] + detail["slope_k"]/3, json.loads(read("evaluation.json"))["primary"]["mean"])
    equals(detail["intercept_k"]+detail["switch_weight_zero"]*detail["slope_k"], 0.)


def test_cli_saved_record_and_rejection():
    import subprocess
    import sys
    from tempfile import TemporaryDirectory

    # Use a unique scratch path under this study. Remove only the two test-created files.
    program = [sys.executable, "-B", "-m", "research.merchant"]
    with TemporaryDirectory(dir=ROOT) as folder:
        out = Path(folder)/"record.json"
        args = dict(cwd=ROOT.parents[1],capture_output=True)
        saved = subprocess.run([*program,"run","--seed","5801","--out",out],**args)
        assert saved.returncode == 0 and out.is_file()
        assert subprocess.run([*program,"audit",out],**args).returncode == 0
        bad = json.loads(out.read_text(encoding="utf-8"))
        bad["worlds"]["cycling"]["daily"]["candidate"]["balance"][70] -= 100.
        other = Path(folder)/"tampered.json"
        other.write_text(json.dumps(bad),encoding="utf-8")
        failed = subprocess.run([*program,"audit",other],**args)
        assert failed.returncode == 1 and b"Daily balance" in failed.stdout



def test_reader_tables():
    # As published to readers, compare each rounded cell with the audit output.
    summary = json.loads(read("evaluation.json"))
    tables = []
    previous = False
    for row in read("README.md").splitlines():
        if row.startswith("|"):
            if not previous:
                tables.append([])
            tables[-1].append([v.strip().replace("*","") for v in row.split("|")[1:-1]])
            previous = True
        else:
            previous = False
    first, second, third = [table[2:] for table in tables]

    def num(x, decimals=2):
        return f"{x:,.{decimals}f}".translate(str.maketrans(",.-",".,−"))

    assert len(first) == len(METHODS) and len(second) == 4 and len(third) == 5
    for m,row in zip(METHODS,first):
        assert f"`{m}`" in row[0]
        for scenario,value in zip((*SCENES,"equal"),row[1:]):
            assert value == num(summary["results"][scenario][m]["means"]["score"], 0)
    for scenario,row in zip((*SCENES,"equal"),second):
        p = summary["descriptive_candidate_minus"][scenario]["reference"]
        assert row[1] == ("+" if p["mean"] > 0 else "") + num(p["mean"])
        assert row[2] == "[{} đến {}]".format(*map(num,p["ci95"]))
        assert row[3] == f'{p["wins"]} / {p["ties"]} / {p["losses"]}'
    for m,row in zip(("uniform","gross","reference","covered","candidate"),third):
        r = summary["results"]["stable"][m]
        a,b = r["means"],r["pooled"]
        expected = [num(a["selected"]),num(b["misdirected_fraction"]*100)+"%",num(a["active"]),
                    num(b["cost_per_active"]),num(b["retained_fraction"]*100)+"%",num(a["mean_balance"],0)]
        assert row[1:] == expected


def test_relative_links_and_provenance():
    import re
    for path in ROOT.glob("*.md"):
        body = path.read_text(encoding="utf-8")
        assert NOTICE in body
        for url in re.findall(r"\]\(([^)]+)\)",body):
            if not url.startswith(("https://","#")):
                assert (ROOT/url).is_file()
    with (ROOT/"sources.csv").open(encoding="utf-8") as f:
        index = list(csv.DictReader(f))
    assert len(index) == 6
    pages = read("README.md")+read("METHODS.md")
    for row in index:
        assert None not in row and all(row.values())
        assert row["url"] in pages

