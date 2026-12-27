"""Cross-check the published rows without the author's experiment or summary routines."""
import json
import math
import sys
import warnings
from collections import Counter
from copy import copy
from hashlib import sha256

from quality.customer_review import journey_replay as jr, merchant_replay as mr
from quality.customer_review.shared import (
    J, J_CASES, J_NAMES, M, M_CASES, M_NAMES, NOTICE, ROOT, digest, indexed, journey_ids,
    lf, merchant_ids, read, same,
)
from quality.portability import values
import numpy as np
from scipy.special import stdtr

from research.customer_revision import journey
from research.customer_revision.rdl94 import merchant

REVISED = "research/customer_revision/rdl94/SOURCE_LOCK.json"

PINS = {
    REVISED: "89588b7532f00923ee071421614cc757788fbf128724de4ebd9b3776f595cbb0",
    "research/customer_revision/SOURCE_LOCK.json": "4c923eb900b9fd76179cb9f5506610416d8553e788bef0c85a0d494283101e18",
    "research/customer_revision/development.json": "fc6fca33659021db3bf38b4fb4c169950d657335696e29f3ad401089d1dad000",
    "research/customer_revision/reused.json": "f90ad80c8810f073704bf2ccd2a78b3caae7df4c96c066671d25a06b170530ed",
    "quality/portability/values.json": "f0bf91f4017343ade8e4e485837458b32ec7be05f312dca3da2bed050bd56931",
    "quality/portability/values.py": "ad784d9f837e1130778fbcb59d5ac07f6be7137b678bd165f76376b47a48fb96",
    "quality/customer_review/shared.py": "59c48de50bdfecba2331f2a5b91f7b2ef556b7704fea69c254a150c0092a7da7",
    "quality/customer_review/journey_replay.py": "4691076f72ff51288a6f0de57edfe76a8eff3538196d3ab277b70e994e6ad47e",
    "quality/customer_review/merchant_replay.py": "dfc11dfbd4867ebdc6a592265f82918976a6c42e2eb3d5373922cfc0e09d2fdb",
}
REV = "RDL77-retrospective-v1"
SOURCE = "research/customer_revision/SOURCE_LOCK.json"
FOLDER = (ROOT / SOURCE).parent
PHASES = {"development": ("develop", "development"), "reused": ("confirm", "evaluation")}


def seals():
    for group in (PINS, read(ROOT / SOURCE)["sha256_lf"], read(ROOT / REVISED)["sha256_lf"],
                  read(J / "lock.json")["body"]["source_sha256_lf"], read(M / "LOCK.json")["sha256_lf"]):
        for path, sha in group.items():
            assert lf(ROOT / path) == sha, path


def interval(x):
    x = np.asarray(x, dtype=float)
    n = len(x)
    mean, sd = float(x.mean()), float(x.std(ddof=1))
    lo, hi = 0., 10.
    for _ in range(53):
        z = (lo + hi) / 2
        if stdtr(n-1, z) < .975:
            lo = z
        else:
            hi = z
    half = hi * sd / math.sqrt(n)
    return dict(n=n, mean=mean, sd=sd, lo=float(x.min()), hi=float(x.max()),
                ci95=[mean-half, mean+half] if np.ptp(x) else None,
                wins=int((x > 1e-8).sum()), losses=int((x < -1e-8).sum()),
                ties=int((np.abs(x) <= 1e-8).sum()))


def original_header(saved, original, record, data, *, strict):
    # Byte identity of archived files is unconditional. Local recomputation is separate.
    anchor = dict(seed=str(record["seed"]), record_hash=original["record"],
                  **{k:original[k] for k in ("public_hash", "input_hash", "world_hash")},
                  **{k:str(record["methods"][k]["score"]) for k in J_NAMES})
    assert saved == anchor
    assert values.journey(data, record) == {k:original[k] for k in ("inputs", "decisions")}
    assert record["public_hash"] == data[2] and record["world_hash"] == data[3]
    assert record["input_hash"] == digest([data[3], record["scenario"]])
    raw = anchor["record_hash"] == digest(record) and all(
        record[k] == anchor[k] for k in ("public_hash", "input_hash", "world_hash"))
    assert raw or not strict, "Windows raw record differs"
    return raw


def p05(phase):
    ids = journey_ids(phase)
    headers = indexed(J/phase/"days.csv", "index", "scenario")
    lines = indexed(J/phase/"metrics.csv", "index", "scenario", "method")
    gold = values.reference()["journey"]
    rows, counts = [], Counter()
    for i, seed in enumerate(ids):
        data = jr.inputs(seed)
        plan = jr.first_day(data[0])
        branches = {}
        for sc in J_CASES:
            old = journey.old.run(seed, sc)
            new = journey.revised(old)
            assert not journey.audit(new)
            assert digest(new) == digest(dict(old, revision=REV))
            raw = original_header(headers.pop((str(i), sc)), gold[str(seed)][sc], old, data,
                                  strict=sys.platform == "win32")
            counts["raw_different"] += int(not raw)
            metrics = jr.replay(new, data, plan, seed, sc)
            for name in J_NAMES:
                archived = lines.pop((str(i), sc, name))
                same({k:json.loads(v) for k,v in archived.items()}, metrics[name], 1.1e-8)
            d = new["decisions"]["candidate"]
            tickets = dict(d["reserved"])
            late = {a:c for a, _, c in d["later"]}
            outside = len(late.keys()-tickets.keys())
            assert len(tickets) >= 16 and len(late) == len(d["later"])
            assert outside == metrics["candidate"]["reallocated"]
            counts["contacts_outside"] += outside
            counts["switched"] += sum(tickets[a] != late[a] for a in tickets.keys() & late.keys())
            counts["records"] += 1
            branches[sc] = dict(scores={k:metrics[k]["score"] for k in J_NAMES},
                                outside=[outside, outside], plan_sha256=digest(new["decisions"]))
        rows.append(dict(seed=str(seed), branches=branches))
    assert not headers and not lines
    if counts["raw_different"]:
        warnings.warn(f"P05 {phase}: {counts['raw_different']} raw records differ, numeric check passed",
                      RuntimeWarning)
    base = [row["branches"]["base"]["scores"] for row in rows]
    effect = interval([r["candidate"]-r["rolling"] for r in base])
    return dict(unit="lượt hoàn tất tăng thêm / 180 hồ sơ / 7 ngày", rows=rows,
                before=effect, after=effect, unchanged=True), dict(counts)


COUNTS = ("misdirected", "selected", "spend", "active", "newly_active")
MONEY = ("gross", "sales", "internal", "returned")


def classify(p, back):
    # Public filter on the origin day only. Hidden labels measure error after planning.
    old = mr.link(p)[1]
    revised = old * p.on[:, :-1]
    truth = (back // 16 * 50) * p.covered
    assert np.all(old >= revised) and np.all(revised >= truth)
    stats = Counter()
    for label, matrix in (("removed", old-revised), ("residual", revised-truth),
                          ("matched", old), ("truth", truth),
                          ("return_on_idle_day", truth * ~p.on[:, 1:])):
        stats[label+"_cells"] = int(np.count_nonzero(matrix))
        stats[label+"_k"] = int(matrix.sum())
    return stats


def row_merchant(phase, seed, clusters, book, stats):
    p, signature, hidden, (_, back) = mr.inputs(seed)
    filtered = copy(p)
    filtered.debit = p.debit.copy()
    filtered.debit[~p.on[:, :-1]] = 0
    plans = [mr.plan(p), mr.plan(filtered)]
    details = classify(p, back)
    stats.update(details)
    tape = mr.future(p, hidden)
    old, new, reported = merchant.compare(seed)
    assert not merchant.audit(new)
    assert reported == dict(filtered_cells=details["removed_cells"], filtered_k=details["removed_k"])
    header = clusters.pop((str(seed),))
    assert header.pop("input_hash") == signature
    assert header.pop("record_hash") == digest(old)
    assert header.pop("actions_hash") == digest(plans[0])
    assert new["revision"] == REV
    for item, plan in zip((old, new), plans, strict=True):
        assert (item["seed"], item["phase"], item["n"], item["budget_k"]) == (seed, phase, 320, 2880)
        assert item["input_hash"] == signature and item["notice"] == NOTICE
        assert item["actions_hash"] == digest(item["choices"]) == digest(plan)
        assert set(item["worlds"]) == set(M_CASES)
    branches, gaps = {}, {}
    for sc in M_CASES:
        history, perfect, best = mr.histories(p, tape, sc)
        pairs = {name:[] for name in M_NAMES}
        for version, (item, plan) in enumerate(zip((old, new), plans, strict=True)):
            world = item["worlds"][sc]
            assert set(world["daily"]) == set(world["methods"]) == set(M_NAMES)
            assert digest(world["perfect"]) == digest(perfect)
            for name, choice in dict(plan, perfect=perfect).items():
                metrics, daily = mr.account(p, history, choice, best)
                observed = world["methods"][name]
                same(observed, metrics, 1e-6)
                assert all(observed[k] == metrics[k] for k in MONEY)
                mr.check_days(world["daily"][name], daily)
                if not version:
                    archived = book.pop((str(seed), sc, name))
                    assert archived.pop("plan_hash") == sha256(bytes(choice)).hexdigest()
                    for j in range(7):
                        assert int(archived.pop(f"offer_{j}")) == choice.count(j)
                    same({k:float(v) for k,v in archived.items()}, metrics)
                pairs[name].append(metrics)
        branch = {}
        for name, pair in pairs.items():
            changed = sum(a != b for a,b in zip(plans[0].get(name, perfect), plans[1].get(name, perfect),
                                                 strict=True))
            if name in ("perfect", "none", "uniform", "gross", "bank"):
                assert changed == 0 and pair[0] == pair[1]
            branch[name] = dict(changed=changed, **{k:[r[k] for r in pair] for k in ("score", *COUNTS)})
        branches[sc] = branch
        gaps[sc] = branch["candidate"]["score"][0] - branch["reference"]["score"][0]
    same({k:float(v) for k,v in header.items()}, dict(**gaps, contrast=sum(gaps.values())/3))
    return dict(seed=seed, branches=branches, old_sha256=digest(plans[0]), new_sha256=digest(plans[1]),
                **reported)


def group(rows, scenes):
    # Axes: seed, scenario, arm, version. Average paired differences inside each seed.
    def tensor(field):
        return np.array([[[r["branches"][s][a][field] for a in M_NAMES] for s in scenes] for r in rows])
    scores = tensor("score")
    gap = (scores[:,:,M_NAMES.index("candidate")] - scores[:,:,M_NAMES.index("reference")]).mean(1)
    changes = tensor("changed")
    assert np.all(changes == changes[:, :1])
    totals = {key:tensor(key).sum((0,1)) for key in COUNTS}
    methods = {}
    for i, name in enumerate(M_NAMES):
        by_seed = scores[:,:,i].mean(1)
        pairs = []
        for version in (0, 1):
            counts = {k:int(v[i,version]) for k,v in totals.items()}
            n = counts["selected"]
            pairs.append(dict(**counts, misdirected_rate=counts["misdirected"]/n if n else None))
        methods[name] = dict(before=float(by_seed[:,0].mean()), after=float(by_seed[:,1].mean()),
                             delta=interval(np.diff(by_seed).ravel()), totals=pairs,
                             changed=float(changes[:,0,i].mean()))
    return dict(methods=methods, old_gap=interval(gap[:,0]), new_gap=interval(gap[:,1]),
                change_in_gap=interval(np.diff(gap).ravel()))


def p11(phase):
    ids = merchant_ids(phase)
    book = indexed(M/f"{phase}.csv", "seed", "scene", "method")
    clusters = indexed(M/f"{phase}_clusters.csv", "seed")
    stats = Counter()
    rows = [row_merchant(phase, seed, clusters, book, stats) for seed in ids]
    assert not book and not clusters
    summary = {sc:group(rows, [sc]) for sc in M_CASES}
    summary["equal"] = group(rows, M_CASES)
    return dict(unit="nghìn đồng / 320 hộ / 90 ngày", rows=rows, summary=summary,
                filtered_cells=stats["removed_cells"], filtered_k=stats["removed_k"]), dict(stats)


def verify(phase):
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    seals()
    jphase, mphase = PHASES[phase]
    j, counts = p05(jphase)
    m, extra = p11(mphase)
    expected = dict(phase=phase, disclaimer=NOTICE, revision=REV, lock_sha256_lf=PINS[SOURCE],
                    status="Hồi cứu sau khi biết kết quả cũ, không phải xác nhận độc lập.",
                    journey=j, merchant=m)
    same(read(FOLDER/f"{phase}.json"), expected, 1e-7)
    seals()
    return expected, dict(journey=counts, merchant=extra)

