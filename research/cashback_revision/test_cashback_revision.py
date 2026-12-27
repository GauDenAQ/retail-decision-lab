"""RDL-79. Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận."""

from copy import deepcopy
import gzip
from itertools import product
import json
import subprocess
import sys

import pytest

from . import api, cli, extra, policy
from .audit import BOUNDS, parameters, verify
from .policy import BLOCKS, choose, inverse, np
from quality.cashback_review.belief import LEAVES, STATES, mass
from quality.cashback_review.review import decode, digest

DEV = cli.HERE/"development"


@pytest.fixture(scope="module")
def example():
    return json.loads(json.dumps(api.run(5101,"base"),allow_nan=False))


@pytest.fixture(scope="module")
def params():
    return parameters(5101)


def test_archive_and_addendum():
    report = cli.batch(DEV)
    assert report["tail3_improvement_vnd"] == 15981045
    assert extra.main() == 0


def test_cli_run_existing_and_no_escape():
    result = subprocess.run([sys.executable,"-B","-m","research.cashback_revision.cli",
                             "run","5107","reversal"],capture_output=True,cwd=cli.ROOT,
                            timeout=30,check=True)
    record = decode(result.stdout)
    assert record["disclaimer"] == cli.DISCLAIMER
    assert record["methods"]["candidate"]["score"] == 7642461
    assert api.audit(record) == []
    assert cli.main(["create","development"]) == 1
    assert cli.main(["create","../unsafe"]) == 1


def test_decision_order_and_old_branches(monkeypatch):
    success = []
    original, instance, path = api.plan, api.instance, api.path
    locked = object()
    def unrevealed(seed):
        return instance(seed)[0], locked
    def plan(d):
        assert set(d) == set(instance(5107)[0])
        solution = original(d)
        success.append(deepcopy(solution))
        return solution
    def reveal(value, scenario):
        assert value is locked and len(success)==cli.CASES.index(scenario)+1
        return path(instance(5107)[1],scenario)
    monkeypatch.setattr(api,"instance",unrevealed)
    monkeypatch.setattr(api,"plan",plan)
    monkeypatch.setattr(api,"path",reveal)
    for case in cli.CASES:
        record = api.run(5107,case)
        assert success[-1] == success[0]
        assert record["policies"] == success[0][1]
        for k, tree in record["policies"].items():
            h = "".join(map(str,record["signals"]))
            assert record["decisions"][k] == [tree[h[:t]] for t in range(4)]


def test_audit_independent_and_reject_edited_unseen_branch(example,monkeypatch):
    def unavailable(*args,**kwargs):
        raise AssertionError("unexpected call to solver")
    for module,names in ((api,("run","plan","score","replay")),(policy,("design","plan","choose","table"))):
        for name in names:
            monkeypatch.setattr(module,name,unavailable)
    assert api.audit(example)==[]
    bad = deepcopy(example)
    assert bad["signals"][:3]==[0,0,0]
    tree = bad["policies"]["candidate"]
    # Change to another solvent response away from all observed decisions.
    a = bad["menu"].index([0,25,35000])
    b = bad["menu"].index([1000000,25,35000])
    tree["222"] = b if tree["222"]==a else a
    bad["policy_hashes"]["candidate"] = digest([bad["input_hash"],"candidate",
                                                bad["menu"],tree,bad["safeguards"]["candidate"]])
    assert "wrong response 222" in api.audit(bad)[0]


@pytest.mark.parametrize("key",["score","flow","interim","commit","signal","future","tail",
                                 "negative","budget","bool","missing","legacy","extra","receipt",
                                 "menu","cert","hash","num","nan","moves","charge","duplicate"])
def test_refuse_corruption(key,example,params):
    r = deepcopy(example)
    m = r["methods"]["candidate"]
    if key=="flow":
        r["flows_vnd"]["candidate"][-1] += 1
        r["flows_vnd"]["candidate"][0] -= 1
    elif key=="score":
        m["score"] += 1
        m["profit_vnd"] += 1
    elif key=="interim":
        m["score"] = m["interim_profit_vnd"]
    elif key=="commit":
        m["committed_vnd"] = m["paid_vnd"]
    elif key=="signal":
        r["signals"][-1] = 2
    elif key=="future":
        r["decisions"]["legacy"][0] = r["policies"]["legacy"]["0"]
    elif key=="tail":
        r["recoveries"]["candidate"].pop()
    elif key=="negative":
        r["policies"]["candidate"]["222"] = -1
    elif key=="budget":
        r["policies"]["candidate"]["222"] = r["menu"].index([0,25,60000])
    elif key=="bool":
        r["policies"]["none"]["222"] = False
    elif key=="missing":
        del r["policies"]["candidate"]["21"]
    elif key=="legacy":
        r["policies"]["legacy"]["222"] = 0
    elif key=="extra":
        r["methods"]["other"] = m
    elif key=="receipt":
        r["statements"]["candidate"][2]["recovered_vnd"] += 1
    elif key=="menu":
        r["menu"][1][2] += 1
    elif key=="cert":
        r["safeguards"]["candidate"]["min_delta_x2_vnd"] += 1
    elif key=="hash":
        r["input_hash"]="0"*64
    elif key=="num":
        r["methods"]["none"]["score"] = 0.
    elif key=="nan":
        m["score"] = float("nan")
    elif key=="moves":
        r["statements"]["candidate"][1]["moved_in_vnd"] += 1
    elif key=="charge":
        r["statements"]["candidate"][0]["charged_count"] -= 1
    elif key=="duplicate":
        r["statements"]["candidate"].append(r["statements"]["candidate"][-1])
    with pytest.raises(ValueError):
        verify(r,5101,"base",params)


@pytest.mark.parametrize("seed,case",[(None,"base"),(False,"base"),(-1,"base"),(2**31,"base"),
                                      (5101,"future"),(5101,None)])
def test_domain(seed,case):
    with pytest.raises(ValueError):
        api.run(seed,case)
    assert api.audit({"seed":seed,"scenario":case})


def test_digit_precision_and_weight():
    assert inverse(146,5)==3616
    for h in BLOCKS:
        matrix = policy.weight(h)
        den = 10 * 4000**(len(h)+1)
        for s in range(3):
            cols = [j for j,q in enumerate(LEAVES) if q.startswith(h+str(s))]
            flat = mass("base")[:,cols].sum(axis=1)
            for i,j in product(range(3),repeat=2):
                agg = sum(int(x) for path,x in zip(STATES,flat) if path[len(h):len(h)+2]==(i,j))
                assert matrix[s,3*i+j]*640000000000 == den*agg


@pytest.mark.parametrize("limit",[0,1,3,None])
def test_exhaustive_block_small(limit):
    # All 81 contingent plans for each prefix, including ties, budget, odd carry.
    rules = [(0,0,0),(0,25,35000),(0,25,60000)]
    rewards = np.zeros((3,3,3,3),dtype=np.int64)
    for i,j,a,b in product(range(3),repeat=4):
        rewards[i,j,a,b] = (4-i*3)*a+(5-4*j)*b+(a==b==1)*2-(i==2 and a==1 and b>0)
    tree, floor = choose(rules,1,rewards,limit)
    for h in BLOCKS:
        num = policy.weight(h)
        choices = []
        for seq in product(range(3),repeat=4):
            a = seq[0]
            if any(rules[a][2]+rules[b][2] > 70000 for b in seq[1:]):
                continue
            if limit is not None and any(rewards[i,j,a,b]+2*limit < rewards[i,j,1,1]
                                         for i,j,b in product(range(3),range(3),seq[1:])):
                continue
            value = sum(int(rewards[i,j,a,seq[s+1]])*num[s,3*i+j]
                        for i,j,s in product(range(3),repeat=3))
            choices.append((-value,seq))
        assert (tree[h],*(tree[h+s] for s in "012")) == min(choices)[1]
    assert limit is None or floor >= -2*limit


def test_half_vnd_guard_and_large_weights():
    rules = [(0,0,0),(0,25,35000)]
    table = np.zeros((3,3,2,2),dtype=np.int64)
    table[:,:,0,0] = 100_000_000
    table[2,2,0,0] = -3  # 1.5 VND below flat, never round to 1.
    tight, tight_floor = choose(rules,1,table,1)
    assert tight_floor == 0 and all(tight[h] or tight[h+s] for h in BLOCKS for s in "012")
    tree, floor = choose(rules,1,table,2)
    assert set(tree.values()) == {0} and floor==-3
    assert max(policy.weight("00").flat)*100_000_000 > 2**63


def test_counterexamples_and_business_reconciliation():
    with gzip.open(DEV/"records.jsonl.gz","rb") as stream:
        all_records = {(r["seed"],r["scenario"]):r for r in map(decode,stream)}
    for r in all_records.values():
        for k,limit in BOUNDS.items():
            if limit is not None:
                assert r["safeguards"][k]["min_delta_x2_vnd"] >= -2*limit
            m = r["methods"][k]
            assert sum(r["flows_vnd"][k]) == m["margin_vnd"]-m["due_vnd"]-m["written_off_vnd"]-m["operations_vnd"]
            assert m["committed_vnd"]<=140000000 and m["violations"]==0
    downside = all_records[5125,"base"]["methods"]
    assert downside["candidate"]["score"]-downside["legacy"]["score"] == -15767148
    reversal = all_records[5118,"reversal"]["methods"]
    assert reversal["candidate"]["score"]-reversal["legacy"]["score"] == -3880403
    last = all_records[5109,"shift"]
    assert last["flows_vnd"]["candidate"][-1] == -690272
    assert last["recoveries"]["candidate"][-1] > 0
