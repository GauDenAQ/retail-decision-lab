"""Cheap release gates. No optimizer or timing comparison is needed for these tests."""
import csv
from copy import deepcopy
from io import StringIO
import json

import pytest

from . import NOTICE, UNIT, V1, compare
from .report import CSV, SUMMARY, build, join, progress
from .sources import checked_inputs, historical


@pytest.fixture(scope="module")
def source():
    return checked_inputs(),json.loads(V1.read_bytes())


def test_exact_publication():
    built = build()
    assert set(built)=={SUMMARY,CSV}
    for path, raw in built.items():
        compare(path,raw)
    rows = list(csv.DictReader(StringIO(built[CSV].decode())))
    assert len(rows)==len({r["problem_sha256"] for r in rows})==63
    assert all(r["notice"]==NOTICE and r["unit"]==UNIT for r in rows)
    assert all("seconds_v1" not in r and r["status_v3"]=="FEASIBLE" for r in rows)
    data = json.loads(built[SUMMARY])
    assert "hits" not in data["partition"] and "vs_v2" not in data["partition"]
    assert data["campaign"]["hits"]==dict(v0=26,v1=28,v2=28,v3=28)
    assert data["constructed"]["hits"]==dict(v0=11,v1=10,v2=12,v3=33)


def test_public_gap_is_not_regret(source):
    rows = join(*source)
    stats = progress(rows)
    assert (stats["contract_v3"],stats["auxiliary_only_v3"],stats["opened"])==(0,47,16)
    assert (stats["later_equal"],stats["later_better"],stats["remaining_unknown"])==(14,2,0)
    assert sum(row["loss_v3"] for row in rows[:30])==4
    correctable = [(r["seed"],r["case"],r["upper_gap_v3"],r["loss_v3"],r["changed_clients"])
                   for r in rows if r["loss_v3"]]
    assert correctable==[(7502,"combined",6,2,6),(7504,"initial",5,2,7)]
    assert sum(r["proof_v3"]=="open" and r["loss_v3"]==0 for r in rows[30:])==10
    assert all(r["changed_clients"] is None for r in rows[30:])
    assert all(r["exact_score"]<=r["upper_v3"]<=r["ceiling_v3"] for r in rows)


def test_same_problem_v1_not_other_seed(source):
    series, recovered = source
    rows = join(series,recovered)
    overlap = {r["input_sha256"]:r for r in series["second"]["rows"]}
    common = [r for r in recovered["rows"] if r["problem_sha256"] in overlap]
    assert len(common)==2
    for row in common:
        old = overlap[row["problem_sha256"]]
        assert old["v1"]["digest"]==row["plan_sha256"]
        assert old["v1"]["score"]==row["score"]
    assert rows[30]["case"]=="sms" and rows[31]["case"]=="phone"
    assert rows[30]["score_v1"]==5200000 and rows[31]["score_v1"]==5200001
    assert rows[30]["score_v3"]==10074999 and rows[31]["score_v3"]==10075000


def test_no_duplicate_progress(source):
    series,_ = source
    count = historical(series)
    assert count["raw"]==144 and count["unique"]==142
    assert count["by_panel"]==dict(campaign=90,constructed=52)
    assert {x["case"] for x in count["repeated"]}=={"last_48","last_64"}


@pytest.mark.parametrize("fault",("swap","bool","wrong_record","missing","raised_score",
                                  "bad_residual","open_to_proved","wrong_prior","reuse",
                                  "mixed","wrong_optimum","score_over_ceiling"))
def test_evidence_corruption_fails(source,fault):
    series, recovered = deepcopy(source)
    origin = series["main"]["rows"]
    rows = recovered["rows"]
    if fault=="swap":
        rows[0],rows[1] = rows[1],rows[0]
    elif fault=="bool":
        rows[0]["score"] = False
    elif fault=="wrong_record":
        rows[5]["record_sha256"] = rows[0]["record_sha256"]
    elif fault=="missing":
        rows.pop()
    elif fault=="raised_score":
        rows[0]["score"] += 1
    elif fault=="bad_residual":
        series["final"]["checks"]["standard-7502-combined"]["score"] -= 2
    elif fault=="open_to_proved":
        origin[23]["v3"]["certificate"] = "separation"
    elif fault=="wrong_prior":
        series["starting"]["cases"]["standard-7504-initial"]["plan"]["score"] += 2
    elif fault=="reuse":
        series["review"]["known"].append(series["review"]["known"][0])
    elif fault=="mixed":
        series["review"]["proofs"]["7601"]["problem"] = origin[0]["problem_sha256"]
    elif fault=="wrong_optimum":
        series["review"]["known"][0]["exact"] -= 1
    elif fault=="score_over_ceiling":
        rows[1]["ceiling"] = rows[1]["score"]-1
    with pytest.raises(ValueError):
        join(series,recovered)


def test_noise_and_missing_critical_trees(source):
    data, recovered = deepcopy(source)
    data["final"]["checks"]["extra"] = {}
    with pytest.raises(ValueError,match="coverage"):
        join(data,recovered)


def test_same_observation_repeated_in_history(source):
    data,_ = deepcopy(source)
    data["first"]["rows"][1] = data["first"]["rows"][0]
    with pytest.raises(ValueError):
        historical(data)


def test_revision_comparison_reads_only(tmp_path):
    # No actual evidence is modified. Simulate a checkout using CRLF.
    path = tmp_path/"view.csv"
    path.write_bytes(b"first\r\nnext\r\n")
    compare(path,b"first\nnext\n")
    with pytest.raises(FileExistsError):
        compare(path,b"first\nnext\n",record=True)
    with pytest.raises(ValueError):
        compare(path,b"first\nchanged\n")
    assert path.read_bytes()==b"first\r\nnext\r\n"



def test_one_read_for_hash_and_contents():
    from hashlib import sha256
    from .sources import pinned

    class Changing:
        name = "example.json"
        reads = 0

        def read_bytes(self):
            self.reads += 1
            return b'{"score": 7}\r\n' if self.reads==1 else b'{"score": 9}\r\n'

    original = sha256(b'{"score": 7}\n').hexdigest()
    stream = Changing()
    assert pinned(stream,original)=={"score":7}
    assert stream.reads==1
    with pytest.raises(ValueError):
        pinned(stream,original)


def test_no_packages_required_for_default_check():
    import subprocess
    import sys
    from . import ROOT

    completed = subprocess.run([sys.executable,"-B","-S","-X","utf8","-m",
                                "quality.scheduling_release","--check"],
                               cwd=ROOT, capture_output=True,timeout=60)
    assert completed.returncode==0, completed.stderr.decode("utf8","replace")
    assert NOTICE in completed.stdout.decode("utf8")

