from datetime import datetime
from itertools import product

import numpy as np

from .shared import (J, M, ROOT, J_SEAL, M_SEAL, NOTICE, J_CASES, journey_ids, merchant_ids,
                     read, digest, lf, choose, indexed)


def test_seals_cohorts_and_order():
    a, b = read(J/"lock.json"), read(M/"LOCK.json")
    assert digest(a["body"]) == a["sha256"] == J_SEAL
    assert lf(M/"LOCK.json") == M_SEAL
    assert lf(M/"evaluation.json") == "b268df4429dfc3cff908ad9f63825bc216e3688ab76945f4e93550c75130a102"
    assert a["body"]["disclaimer"] == b["notice"] == read(M/"cohort.json")["notice"] == NOTICE
    for refs in (a["body"]["source_sha256_lf"], b["sha256_lf"]):
        for name, sig in refs.items():
            assert lf(ROOT/name) == sig, name
    assert tuple(a["body"]["scenarios"]) == J_CASES and a["body"]["caps"] == [75,75]
    assert a["body"]["n"] == 180
    assert a["body"]["development"] == journey_ids("develop")
    assert list(map(int,a["body"]["confirmation"])) == journey_ids("confirm")
    assert merchant_ids("development") == list(range(5801, 5813))
    assert len(merchant_ids("evaluation")) == 100
    assert all(type(s) is int and 2**39 <= s < 2**40 for s in merchant_ids("evaluation"))
    all_ids = journey_ids("develop")+journey_ids("confirm")+merchant_ids("development")+merchant_ids("evaluation")
    assert len(set(all_ids)) == 224
    # Disjoint initial state fingerprints also after NumPy stream spawning.
    assert len({child.generate_state(8).tobytes() for s in all_ids
                for child in np.random.SeedSequence(s).spawn(4)}) == 896
    stamps = []
    for phase in ("develop", "confirm"):
        m = read(J/phase/"manifest.json")
        assert m["source"] == digest(a["body"]["source_sha256_lf"])
        assert m["seal"] == (None if phase=="develop" else J_SEAL)
        assert m["records"] == 4*len(journey_ids(phase)) and m["policies"] == 8*m["records"]
        assert m["exit"] == m["errors"] == 0 and set(m["pool_threads"]) == {1}
        for name in ("days.csv","metrics.csv","summary.json"):
            assert lf(J/phase/name) == m["sha256_lf"][name]
        stamps += [datetime.fromisoformat(m[k]) for k in ("started_utc", "ended_utc")]
    stamps.insert(2, datetime.fromisoformat(a["created_utc"]))
    assert all(x<y for x,y in zip(stamps, stamps[1:]))
    for phase in ("development","evaluation"):
        r = read(M/f"{phase}_resources.json")
        assert r["threads_numeric"] == 1 and r["n_seeds"] == len(merchant_ids(phase))
    for k in ("input_hash", "actions_hash", "record_hash"):
        assert len({v[k] for phase in ("development","evaluation") for v in
                    indexed(M/f"{phase}_clusters.csv","seed").values()}) == 112


def test_small_multiresource_oracle():
    options = [[("a",(1,0),4),("b",(0,2),7)], [("a",(2,0),5),("b",(0,1),3)],
               [("a",(1,0),4),("b",(0,2),7)]]
    for cap in product(range(5),repeat=2):
        feasible = []
        for perm in product(range(3), repeat=3):
            chosen = [([("-", (0,0),0)]+g)[k] for k,g in zip(perm,options)]
            if all(sum(c[d] for _,c,_ in chosen)<=cap[d] for d in (0,1)):
                feasible.append((-sum(v for _,_,v in chosen),perm[::-1]))
        score, rev = min(feasible)
        plan = {i: ("a","b")[k-1] for i,k in enumerate(rev[::-1]) if k}
        assert choose(enumerate(options),cap)==(plan,-score)

