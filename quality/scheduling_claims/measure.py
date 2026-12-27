"""Reaggregate saved observations without importing either solver or report builder."""

from __future__ import annotations

from collections import Counter
from decimal import Decimal
from hashlib import sha256
from itertools import product
from pathlib import Path
from statistics import median
import csv
import json


ROOT = Path(__file__).resolve().parents[2]
NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
UNIT = "đồng dự báo trong 30 ngày"
PROFILES = {"smoke": 80, "small": 1000, "standard": 10000}
SEEDS = range(7501, 7506)
VERSIONS = ("v0", "v1", "v2", "v3")
MEASURED = ("v0", "v2", "v3")
MODES = ("ordinary", "screen0", "screen1", "screen30")
RELEASE = "quality/scheduling_release/"
RAW = "research/portfolio_components/development.json"
TIMINGS = "research/certificate_engine/followup/timings.json"


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def add(entries, key, value):
    require(key not in entries, f"Khóa trùng {key}")
    entries[key] = value


def unique(pairs):
    d = {}
    for k, value in pairs:
        add(d, k, value)
    return d


def read(name, root=ROOT):
    return json.loads((root / name).read_text(encoding="utf-8-sig"), parse_float=Decimal,
                      object_pairs_hook=unique)


def close(a, b, label):
    # Reference summaries publish six decimal places. Bounds and scores are integers.
    require(abs(a - b) <= Decimal("0.0000005"), label)


def identify(row):
    return row["profile"], row["seed"], row["case"]


def target(row, control, mixed, other, residual):
    key = identify(row)
    v3 = row["v3"]
    if row["known_optimum"] is not None:
        ref = control[key]
        require(ref["gap"] == 0 and ref["exact"] == row["known_optimum"] == v3["score"] and
                ref["proved"] == (v3["score"] == v3["upper"]), f"Tự dựng {key}")
        return ref["exact"], "control", ""
    if key[0] not in PROFILES:
        proof = other["proofs"][str(key[1])]
        ref = mixed[key[1]]
        require(proof["problem"] == row["problem_sha256"] and ref["exact"] is True and
                ref["v3"] == v3["score"] and
                proof["score"] == proof["upper"] == ref["score"] == ref["upper"], f"Cây {key}")
        return proof["score"], "mixed_tree", ""
    if v3["score"] == v3["upper"]:
        return v3["score"], "v3_bound", ""
    code = "-".join(map(str, key))
    check = residual["checks"][code]
    proof = residual["proofs"][code]
    require(check["score"] == check["upper"] == proof["score"] and
            check["baseline"] == v3["score"] == check["score"] - check["delta"] and
            bool(check["changed"]) == bool(check["delta"]), f"Hậu kiểm {key}")
    return check["score"], "residual", check["changed"]


def match_rows(root=ROOT):
    raw = read(RAW, root)["rows"]
    v1 = unique((r["problem_sha256"], r) for r in read(RELEASE + "recovered_v1.json", root)["rows"])
    other = read("quality/components_review/evidence.json", root)
    control = unique(((r["family"], r["seed"], r["case"]), r) for r in other["known"])
    mixed = unique((r["seed"], r) for r in other["mixed"])
    residual = read("quality/components_review/residual/certificates.json", root)
    paired = {}
    with (root / RELEASE / "comparison.csv").open(encoding="utf-8-sig", newline="") as f:
        table = list(csv.DictReader(f))
    require(len(raw) == len(table) == len(v1) == len({r["problem_sha256"] for r in raw}) == 63,
            "Trùng hoặc thiếu đề")
    for number, (r, line) in enumerate(zip(raw, table, strict=True), 1):
        key = identify(r)
        digest = r["problem_sha256"]
        ref = {**r, "v1": v1[digest]}
        require(ref["v1"]["record_sha256"] == r["v2"]["record_sha256"], f"V1 {key}")
        best, source, changed = target(r, control, mixed, other, residual)
        group = "campaign" if key[0] in PROFILES else "constructed"
        if group == "campaign":
            require(PROFILES[key[0]] == r["n"], f"Cỡ {key}")
        v3 = r["v3"]
        expected = dict(source_row=number, panel=group, profile=key[0], seed=key[1], case=key[2],
                        clients=r["n"], offers=r["offers"], staff=r["staff"], problem_sha256=digest,
                        exact_score=best, exact_source=source, loss_v3=best-v3["score"],
                        changed_clients=changed, proof_v3=v3["certificate"],
                        upper_gap_v3=v3["upper"]-v3["score"], unit=UNIT, notice=NOTICE)
        for v in VERSIONS:
            item = ref[v]
            for field in ("score", "status", "ceiling"):
                expected[field + "_" + v] = item[field]
            if v in ("v2", "v3"):
                expected["upper_" + v] = item["upper"]
            require(item["score"] <= best <= item.get("upper", item["ceiling"]) <= item["ceiling"],
                    f"Sai hướng cận {v}, {key}")
        require((v3["certificate"] == "open") == (v3["score"] < v3["upper"]) and
                v3["status"] == "FEASIBLE" and v3["score"] < v3["ceiling"], f"Cận giá {key}")
        for v in MEASURED:
            field = "seconds_" + v
            require(Decimal(line[field]) == r["seconds"][v] > 0, f"Giây {key} {v}")
        for field, value in expected.items():
            require(line[field] == ("" if value is None else str(value)), f"CSV {number} {field}")
        add(paired, key, dict(**ref, line=number, group=group, best=best, changed=changed))
    cases = set(product(PROFILES, SEEDS, ("initial", "combined")))
    require({k for k in paired if k[0] in PROFILES} == cases, "Thiếu tầng chiến dịch")
    return paired


def aggregate(paired, root=ROOT):
    summary = read(RELEASE + "summary.json", root)
    for name, key in ((RAW, "development_sha256"), (RELEASE+"recovered_v1.json", "v1_sha256")):
        digest = sha256((root/name).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
        require(digest == summary[key], f"Khác nguồn {name}")
    require(summary["unit"] == UNIT and summary["disclaimer"] == NOTICE, "Đơn vị nhóm")
    groups = {}
    for group in ("campaign", "constructed", "partition"):
        panel = [r for r in paired.values() if r["group"] == group or group == "partition"]
        certs = Counter(r["v3"]["certificate"] for r in panel)
        better = sum(r["best"] > r["v3"]["score"] for r in panel)
        computed = dict(n=len(panel), certificates=dict(certs), contract_v3=0,
                        auxiliary_only_v3=len(panel)-certs["open"], opened=certs["open"],
                        later_better=better, later_equal=certs["open"]-better, remaining_unknown=0)
        if group != "partition":
            diffs = [r["v3"]["score"]-r["v2"]["score"] for r in panel]
            computed["vs_v2"] = dict(wins=sum(x > 0 for x in diffs), ties=diffs.count(0),
                                     losses=sum(x < 0 for x in diffs))
            computed["hits"] = {v: sum(r[v]["score"] == r["best"] for r in panel) for v in VERSIONS}
        require(computed == {k: v for k, v in summary[group].items() if k != "seconds"},
                f"Sai tổng hợp {group}")
        if group != "partition":
            totals = {v: sum(r["seconds"][v] for r in panel) for v in MEASURED}
            for v in MEASURED:
                close(totals[v], summary[group]["seconds"][v], f"Giây {group} {v}")
            computed["seconds"] = totals
        groups[group] = computed
    main = [r for r in paired.values() if r["group"] == "campaign"]
    require(all(r["seconds"]["v3"] > r["seconds"]["v2"] for r in main), "V3 chậm hơn từng đề")
    gains = {r["line"]: (identify(r), r["v3"]["score"]-r["v0"]["score"])
             for r in main if r["v3"]["score"] != r["v0"]["score"]}
    require(gains == {23: (("standard", 7502, "initial"), 1), 29: (("standard", 7505, "initial"), 1)},
            "Chênh v3 với v0")
    misses = [r for r in main if r["best"] != r["v3"]["score"]]
    require([(r["line"], identify(r), r["best"]-r["v3"]["score"], r["changed"]) for r in misses]
            == [(24, ("standard", 7502, "combined"), 2, 6), (27, ("standard", 7504, "initial"), 2, 7)],
            "Hai đề có thể tăng điểm")
    groups["misses"] = misses
    groups["all_four"] = [r["line"] for r in paired.values() if r["group"] == "constructed" and
                          all(r[v]["score"] == r["best"] for v in VERSIONS)]
    return groups


def matched_time(rows, paired):
    expected = {(*k, v): r for k, r in paired.items() if k[0] in PROFILES for v in ("v0", "v3")}
    saved = {}
    for row in rows:
        key = row["profile"], row["seed"], row["phase"], row["planner"]
        require(key in expected, f"Ngoài kế hoạch {key}")
        r = expected[key]
        proposal = r[key[-1]]
        modes = row["modes"]
        require(row["schedule_sha256"] == proposal["plan_sha256"] and set(modes) == set(MODES),
                f"Sai ghép lịch {key}")
        for name, m in modes.items():
            require(0 <= m["gain"] == m["score"] - proposal["score"] and
                    m["score"] <= r["best"] <= m["upper"] and min(m["verify_s"], m["proof_s"]) >= 0,
                    f"Sai chứng thư {key} {name}")
            require((m["gain"] > 0) == (m["original"] == "beaten") and
                    (m["original"] != "optimal" or m["score"] == m["upper"]), f"Phân loại {key} {name}")
        add(saved, key, modes)
    require(saved.keys() == expected.keys(), "Cần đủ 60 lịch")
    return saved


def elapsed(m):
    return m["proof_s"] + m["verify_s"]


def timing(paired, root=ROOT):
    batch = read(TIMINGS, root)
    sensitivity = read("quality/certificate_review/review.json", root)["followup"]["sensitivity"]
    saved = matched_time(batch["rows"], paired)
    stats = {}
    for name in MODES:
        panel = [s[name] for s in saved.values()]
        metrics = dict(certified=sum(m["score"] == m["upper"] for m in panel),
                       beaten=sum(m["gain"] > 0 for m in panel))
        ref = batch["summary"]["all"][name]
        require(all(ref[k] == v for k, v in metrics.items()), f"Đếm lịch {name}")
        metrics["total_s"] = sum(elapsed(m) for m in panel)
        close(metrics["total_s"], ref["total_s"], f"Tổng {name}")
        stats[name] = metrics

    selected = {k for k, v in saved.items() if v["ordinary"]["score"] < v["ordinary"]["upper"]}
    require(selected == set(product(["standard"], (7501, 7503), ["initial"], ("v0", "v3"))),
            "Bốn lịch được chọn sau đo")
    require(all(saved[k]["screen30"]["method"] == "screen" for k in selected), "Bốn lần kiểm giá")
    for name in ("ordinary", "screen30"):
        require(len({k[:-1] for k, s in saved.items() if s[name]["gain"] > 0}) == 4, "Bốn đề cải thiện")
    counts = Counter((s["screen30"]["method"], s["screen30"]["original"]) for s in saved.values())
    require(counts == {("screen", "optimal"): 39, ("tree", "optimal"): 15, ("tree", "beaten"): 6},
            "Phân loại lấy chứng thư")
    strata = dict(all=set(saved), open=selected, previously_closed=set(saved)-selected,
                  standard={k for k in saved if k[0] == "standard"})
    strata.update({str(seed): {k for k in saved if k[1] == seed} for seed in SEEDS})
    for name, keys in strata.items():
        ref = sensitivity["by_seed"][name] if name.isdecimal() else sensitivity[name]
        x = [elapsed(saved[k]["ordinary"]) for k in sorted(keys)]
        y = [elapsed(saved[k]["screen30"]) for k in sorted(keys)]
        savings = [a - b for a, b in zip(x, y)]
        values = dict(n=len(keys), faster=sum(v > 0 for v in savings), slower=sum(v < 0 for v in savings),
                      ordinary_s=sum(x), screen30_s=sum(y), saved_s=sum(savings), median_saved_s=median(savings))
        for field, number in values.items():
            close(number, ref[field], f"{name} {field}")
        stats[name] = values
    return stats
