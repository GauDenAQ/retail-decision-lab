"""Independent P06 replay from common synthetic source, strict integer ledger checks."""
from copy import deepcopy
import gzip
from hashlib import sha256
import json
from math import sqrt
from pathlib import Path
from statistics import fmean,median,stdev
import subprocess
import sys

import numpy as np
import pytest
from scipy.special import stdtrit

from .cashflow import (SCENES,EXTRA,HIST,LEAVES,PATHS,SEEDS,OFF,FLAT,ONE,N,NOTICE,UNIT,FUND,
                       Book,dataset,draw,expected_menu,timeline)
from .branching import (BOUNDS,DEN,exact_digits,old_digits,unrestricted,pair_matrix,representatives,
                        all_guards,conditionals,schedules)

ROOT = Path(__file__).resolve().parents[2]
P = ROOT/"research/cashback_revision"
DEV = P/"development"
OLD = ROOT/"research/cashback_cycles/development/records.jsonl.gz"
NAMES = ("none","baseline","reference","simple","legacy",*BOUNDS)


def digest(value):
    return sha256(json.dumps(value,sort_keys=True,ensure_ascii=False,allow_nan=False,
                             separators=(",",":")).encode("utf8")).hexdigest()


def lf(path):
    b = path.read_bytes()
    return sha256(b if path.suffix==".gz" else b.replace(b"\r\n",b"\n")).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def same(v,x):
    if type(x) is dict:
        assert type(v) is dict and v.keys()==x.keys()
        for k in x:
            same(v[k],x[k])
    elif type(x) is list:
        assert type(v) is list and len(v)==len(x)
        for a,b in zip(v,x):
            same(a,b)
    elif type(x) is float:
        assert type(v) in (int,float) and abs(v-x)<=1e-5,(v,x)
    else:
        assert type(v) is type(x) and v==x,(v,x)


def stats(values):
    x = sorted(values)
    avg = fmean(values)
    sd = stdev(values)
    half = float(stdtrit(29,.975))*sd/sqrt(30)
    return dict(mean=avg,sd=float(sd),median=float(median(x)),ci95=[avg-half,avg+half] if sd else None,
                p10=float(np.quantile(x,.1)),tail3=fmean(x[:3]),minimum=x[0],maximum=x[-1],
                worst_seed=5101+values.index(x[0]),best_seed=5101+values.index(x[-1]),
                wins=sum(y>0 for y in x),losses=sum(y<0 for y in x),ties=x.count(0))


def minus(x,y):
    return [a-b for a,b in zip(x,y,strict=True)]


def test_locked_inputs_and_archives():
    assert lf(DEV/"manifest.json")=="ed4530247a41e2f7f8e6f9efb8fc3d4344e98e8cad0c1aeb17f27da35b35e987"
    manifest = read(DEV/"manifest.json")
    assert manifest["records"]==120 and manifest["ledgers"]==1080
    for name,pin in manifest["files"].items():
        assert lf(DEV/name)==pin,name
    source = read(DEV/"source.json")
    assert source["old_archive"]==lf(OLD)
    for name,pin in source["sources"].items():
        assert lf(ROOT/name)==pin,name
    assert lf(P/"extra.json")=="51ec0e4c3bbfbfa526a02d5817f41897dc85ef1df19f3f172d877e62dff405d4"
    assert lf(P/"extra.py")=="7959fa8a2aa36ae5e327afc1ef4d7ecaf71d33adf78e76a764173f582abe0d27"
    assert lf(P/"README.md")=="c82893743eac096ee852a0de3222fe0fd9d9f7529dc115b90c3505ca05d64c26"
    assert all(doc["disclaimer"]==NOTICE for doc in
               (manifest,source,read(DEV/"pairs.json"),read(DEV/"report.json"),read(P/"extra.json")))


@pytest.fixture(scope="module")
def archives():
    def streams(path):
        with gzip.open(path,"rb") as f:
            records = [json.loads(x) for x in f]
        assert [(r["seed"],r["scenario"]) for r in records]==[(s,c) for s in SEEDS for c in SCENES]
        return {(r["seed"],r["scenario"]):r for r in records}
    return streams(DEV/"records.jsonl.gz"),streams(OLD)


def check_trees(cards,menu,row,old):
    assert menu==expected_menu(cards)
    legacy = pair_matrix(representatives(cards,old_digits()),menu)
    new = pair_matrix(representatives(cards),menu)
    for key in ("candidate","static"):
        assert unrestricted(legacy,menu,key=="candidate")==old["policies"][key]
        # Sensitivity to fixing the historical floating digit error, without changing the objective.
        assert unrestricted(new,menu,key=="candidate")==old["policies"][key]
    ref = menu.index(FLAT)
    trees,proof = all_guards(new,menu,ref)
    trees.update(none=dict.fromkeys(HIST,0),reference=dict.fromkeys(HIST,ref),
                 baseline=dict.fromkeys(HIST,menu.index((0,100,35000))),
                 simple={h:ref if not h or h.endswith("0") else 0 for h in HIST},
                 legacy=old["policies"]["candidate"])
    same(row["policies"],trees)
    same(row["safeguards"],proof)
    for k,tree in trees.items():
        for plan in schedules(tree):
            caps = [menu[j][2] for j in plan]
            assert sum(caps)*N<=FUND
            if k in BOUNDS:
                assert sum(caps[:2])<=70000 and sum(caps[2:])<=70000
    return trees,proof


def test_full_independent_replay_and_repricing(archives):
    records,past = archives
    saved = read(DEV/"pairs.json")["rows"]
    assert len(saved)==30
    diff = {c:{"one_million":[],"static":[]} for c in SCENES}
    responsive = 0
    for seed in SEEDS:
        data,cards,uniforms,noise = dataset(seed)
        main = records[seed,"base"]
        menu = list(map(tuple,main["menu"]))
        idx = saved[seed-5101]
        trees,proof = check_trees(cards,menu,main,past[seed,"base"])
        candidate = trees["candidate"]
        assert {menu[v] for v in candidate.values()}<={FLAT,ONE}
        responsive += any(len({v for h,v in candidate.items() if len(h)==i})>1 for i in range(1,4))
        integrals,extremes,all_scores = conditionals(cards,noise,menu,trees)
        fingerprint = digest(data)
        pairs,commit = {},{}
        for sc in SCENES:
            record,old = records[seed,sc],past[seed,sc]
            states,signals = draw(uniforms,sc)
            assert record["input_hash"]==fingerprint==old["input_hash"]
            assert record["budget_vnd"]==FUND and record["unit"]==UNIT
            assert record["disclaimer"]==NOTICE and record["n"]==N
            same(record["signals"],signals)
            same(record["menu"],[list(a) for a in menu])
            same(record["policies"],trees)
            same(record["safeguards"],proof)
            books = [Book(cards,x,z) for x,z in zip(noise,states)]
            prefix = "".join(map(str,signals[:3]))
            i,j = PATHS.index(states),LEAVES.index(prefix)
            pairs[sc],commit[sc] = {},{}
            for k in NAMES:
                if k not in BOUNDS:
                    old_name = "candidate" if k=="legacy" else k
                    for key in ("methods","statements","decisions","recoveries","policies"):
                        same(record[key][k],old[key][old_name])
                acts = [trees[k][prefix[:t]] for t in range(4)]
                same(record["decisions"][k],acts)
                assert record["policy_hashes"][k]==digest([fingerprint,k,menu,trees[k],proof.get(k)])
                result = timeline(books,[menu[a] for a in acts])
                for field,expected in zip(("statements","flows_vnd","recoveries","methods"),result):
                    same(record[field][k],expected)
                pairs[sc][k] = result[-1]["score"]
                commit[sc][k] = result[-1]["committed_vnd"]
                assert pairs[sc][k]==all_scores[k][i,j]
            for label,terms in (("one_million",[ONE]*4),("static",[menu[a] for a in old["decisions"]["static"]])):
                result = timeline(books,terms)[3]
                if label=="static":
                    same(old["methods"]["static"],result)
                diff[sc][label].append(pairs[sc]["candidate"]-result["score"])
        same(idx,dict(input_hash=fingerprint,seed=seed,safeguards=proof,conditional=integrals,
                      cases=pairs,exposure=commit,extremes=extremes))
    same(read(P/"extra.json"),dict(disclaimer=NOTICE,unit=UNIT,profiles_using_signal=responsive,
         candidate_minus={sc:{k:stats(v) for k,v in by_rule.items()} for sc,by_rule in diff.items()}))


def test_summary_all_contrasts_and_scenario_weights():
    pairs = read(DEV/"pairs.json")["rows"]
    report = read(DEV/"report.json")
    assert report["denominator"]==DEN and report["seeds"]==30 and report["records"]==120
    for sc in SCENES:
        scores = {k:[p["cases"][sc][k] for p in pairs] for k in NAMES}
        rows = report["scenarios"][sc]
        for k,values in scores.items():
            gap = minus(values,scores["reference"])
            expected = dict(absolute=stats(values),versus_flat=stats(gap),
                            worse_than_flat_by_over_5m=sum(x< -5000000 for x in gap),
                            mean_committed_vnd=fmean(p["exposure"][sc][k] for p in pairs))
            if BOUNDS.get(k) is not None:
                expected["outside_proxy_limit"] = sum(x< -2*BOUNDS[k] for x in gap)
            same(rows["methods"][k],expected)
            if k!="candidate":
                same(rows["candidate_minus"][k],stats(minus(scores["candidate"],values)))
    for sc in (*SCENES,*EXTRA):
        for k in NAMES:
            nums = [r["conditional"][sc] for r in pairs]
            pnl = [v[k]["score_num"] for v in nums]
            losses = sum(v[k]["loss_num"] for v in nums)
            expected = dict(profit_vnd=sum(pnl)/(DEN*30),loss_probability=losses/(DEN*30),
                            versus_flat=stats([(x-v["reference"]["score_num"])/DEN for x,v in zip(pnl,nums)]))
            given = report["integrated"][sc][k]
            same(given,expected)
            assert abs(given["loss_probability"]-expected["loss_probability"])<1e-14
    for k in NAMES:
        low = [p["extremes"][k]["minimum_vnd"] for p in pairs]
        wanted = dict(worst_over_all_paths=min(low),seed=5101+low.index(min(low)),
                      worst_over_reversal=min(p["extremes"][k]["worst_reversal_vnd"] for p in pairs))
        if BOUNDS.get(k) is not None:
            wanted["profiles_outside_proxy_limit"] = sum(x< -2*BOUNDS[k] for x in low)
        same(report["stress"][k],wanted)
    def bottom(k):
        return sorted(p["cases"]["reversal"][k]-p["cases"]["reversal"]["reference"]
                      for p in pairs)[:3]
    assert (sum(bottom("candidate"))-sum(bottom("legacy")))/3==report["tail3_improvement_vnd"]==15981045


def test_digit_cut_and_temporal_alignment():
    from research.cashback_revision import policy
    z = exact_digits()
    assert np.array_equal(z,np.hstack([policy.points(0),policy.points(2000)]))
    changes = np.argwhere(old_digits()!=z)
    assert len(changes)==18 and set(changes[:,0])=={2}
    assert z[2,145]==3616 and old_digits()[2,145]==3615
    assert np.corrcoef(z[0,:2000],z[0,2000:])[0,1]==pytest.approx(.99309426255)


def test_rounding_refunds_per_card_not_global():
    from research.cashback_cycles import ledger, spec
    # Two identical miniature accounts, 2 tickets of 401, one late refund apiece.
    pairs = np.full(2,1000)
    cards = (pairs*0,pairs*0+8*401,pairs)
    roll = np.full((10,2),250)
    roll[2] = 150
    noise = (pairs,pairs,pairs*0,roll)
    manual,_,adjust = Book(cards,noise,0).post(FLAT,np.zeros(2,dtype=int),True,True)
    d = dict(zip(("base","wallet","interest"),cards))
    worker,_ = ledger.transact(ledger.prepare(d,0,spec.Noise(*noise)),spec.Rule(*FLAT),
                               np.zeros(2,dtype=bool),True,detailed=True)
    same(worker,manual)
    assert manual["charged_count"]==4 and manual["transfer_count"]==2
    assert manual["paid_vnd"]==4 and manual["due_vnd"]==2
    assert manual["recovered_vnd"]==0 and manual["reversal_vnd"]*4//5==1
    assert manual["interim_profit_vnd"]==-1656 and adjust==-414
    assert manual["profit_vnd"]==-2070


def test_information_cut_only_observes_previous_signals(monkeypatch,archives):
    from research.cashback_revision import api
    events = []
    original_plan,original_path = api.plan,api.path
    data,_,_,_ = dataset(5101)
    def guard_public(x):
        assert not events
        assert set(x)==set(data)
        for k,v in x.items():
            same(v.tolist() if isinstance(v,np.ndarray) else v,data[k])
        events.append("tree")
        return original_plan(x)
    def perturb(h,s):
        assert events==["tree"]
        events.append("path")
        p = original_path(h,s)
        p.signals[-1] = (p.signals[-1]+1)%3
        return p
    monkeypatch.setattr(api,"plan",guard_public)
    monkeypatch.setattr(api,"path",perturb)
    altered = api.run(5101,"base")
    assert events==["tree","path"]
    original = archives[0][5101,"base"]
    assert altered["signals"]!=original["signals"]
    for field in ("policies","methods","decisions","statements","flows_vnd","policy_hashes"):
        same(altered[field],original[field])


def test_reject_hidden_branch_after_rehash_and_moved_settlement(archives):
    from research.cashback_revision import api
    raw = archives[0][5109,"shift"]
    assert not api.audit(raw)
    k = "candidate"
    row = deepcopy(raw)
    leaf = "000" if row["signals"][:3]!=[0,0,0] else "222"
    tree = row["policies"][k]
    tree[leaf] = row["menu"].index(list(ONE if tuple(row["menu"][tree[leaf]])==FLAT else FLAT))
    row["policy_hashes"][k] = digest([row["input_hash"],k,row["menu"],tree,row["safeguards"][k]])
    assert api.audit(row)
    row = deepcopy(raw)
    row["flows_vnd"][k][-1] += 1
    row["flows_vnd"][k][-2] -= 1
    assert sum(row["flows_vnd"][k])==row["methods"][k]["score"] and api.audit(row)
    row = deepcopy(raw)
    row["flows_vnd"][k].pop()
    assert api.audit(row)
    assert raw["flows_vnd"][k]==[124916,-458410,-554869,-615818,-690272]
    assert raw["recoveries"][k][-1]==1971970


def test_counterexample_model_floor_is_not_a_cash_guarantee(archives):
    # Deliberately constructed stress, not an additional seed or empirical frequency.
    from retail_lab.world import make_world
    from research.cashback_cycles.spec import path,Rule
    from research.cashback_cycles.ledger import prepare,replay
    row = archives[0][5101,"base"]
    assert [row["menu"][row["policies"]["candidate"][h]] for h in ("","1","11","111")]==[list(ONE)]*4
    _,cards,_,original = dataset(5101)
    _,truth = make_world(N,5101)
    random = truth["rng"]
    random.random(8)
    books = []
    for _,elasticity,rounding,cancels in original:
        demand = random.integers(800,1201,N)*3//10
        random.integers(0,10000,(11,N))
        books.append(Book(cards,(demand,elasticity,rounding,cancels),0))
    _,fixed = make_world(N,5101)
    fixed["demand"][:]=.3
    d = dict(zip(("base","wallet","interest"),cards))
    d["budget"]=35000000
    tapes = [prepare(d,0,n) for n in path(fixed,"base").noise]
    for term,value in ((ONE,6851123),(FLAT,9164225)):
        assert timeline(books,[term]*4)[3]["score"]==value
        assert replay(d,tapes,[Rule(*term)]*4)[0]["score"]==value
    assert 6851123-9164225 < -2*row["safeguards"]["candidate"]["limit_vnd"]


def test_permuting_profile_assignment_changes_surrogate_not_population(archives):
    # Reassign whole public profiles to the reverse order of anonymous IDs.
    # Pair the hidden card draws with their profiles when scoring.
    records,_ = archives
    trees = nodes = starts = 0
    changes = {s:[] for s in SCENES}
    gap = []
    for seed in SEEDS:
        row = records[seed,"base"]
        _,cards,u,rolls = dataset(seed)
        rev = tuple(a[::-1] for a in cards)
        terms = list(map(tuple,row["menu"]))
        assert expected_menu(rev)==terms
        old = row["policies"]["candidate"]
        new = all_guards(pair_matrix(representatives(rev),terms),terms,terms.index(FLAT))[0]["candidate"]
        starts += old[""]!=new[""]
        trees += old!=new
        nodes += sum(old[h]!=new[h] for h in HIST)
        for sc in SCENES:
            rec = records[seed,sc]
            states,signals = draw(u,sc)
            seq = "".join(map(str,signals))
            selected = [terms[new[seq[:j]]] for j in range(4)]
            books = [Book(cards,v,z) for v,z in zip(rolls,states)]
            pnl = timeline(books,selected)[3]["score"]
            changes[sc].append(pnl-rec["methods"]["candidate"]["score"])
            if sc=="reversal":
                gap.append(pnl-rec["methods"]["reference"]["score"])
    assert (trees,nodes,starts)==(17,24,6)
    assert [sum(v!=0 for v in changes[s]) for s in SCENES]==[7,7,7,8]
    assert sum(sorted(gap)[:3])==-1367363


def test_live_sample_matches_record(archives):
    launcher = Path(__file__).with_name("local_check.py")
    process = subprocess.run([sys.executable,"-B",str(launcher),"sample"],capture_output=True,
                             cwd=ROOT,timeout=45)
    assert process.returncode==0,process.stderr.decode("utf8",errors="replace")
    same(json.loads(process.stdout),archives[0][5107,"reversal"])


def test_posthoc_one_signal_competitor(archives):
    # Exploratory after reading the fitted trees. No optimisation on these scores.
    # Start with the 1m threshold. Only a strong report switches to the flat rule.
    records,_ = archives
    results = {}
    for sc in SCENES:
        differences = []
        for seed in SEEDS:
            _,cards,u,noise = dataset(seed)
            states,signals = draw(u,sc)
            terms = [ONE]+[FLAT if s==0 else ONE for s in signals[:3]]
            assert sum(c for _,_,c in terms)==140000
            competitor = timeline([Book(cards,n,z) for n,z in zip(noise,states)],terms)[3]["score"]
            differences.append(records[seed,sc]["methods"]["candidate"]["score"]-competitor)
        results[sc] = (sum(differences),sum(v>0 for v in differences),differences.count(0),
                       sum(v<0 for v in differences))
    assert results=={"base":(-456579,3,22,5),"shift":(-700434,2,22,6),
                     "reversal":(-247642,4,22,4),"iid":(27542,3,22,5)}

