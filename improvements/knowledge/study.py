"""Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"""

import gzip
from hashlib import sha256
from pathlib import Path

import orjson

from . import DEV, MIN_COVERAGE, MIN_N, MODES, NOTICE, PROFILES, TEST, THRESHOLDS
from .audit import make_checker, require, score
from .schedule import simulate
from .stats import bootstrap, compare, decision, summarize
from .world import generate

HERE = Path(__file__).parent
METHODS = ("bm25", "manual3", "rerank", "first")


def save(path, value):
    path.write_bytes(orjson.dumps(value, option=orjson.OPT_INDENT_2 | orjson.OPT_APPEND_NEWLINE))


def digest(value):
    return sha256(orjson.dumps(value, option=orjson.OPT_SORT_KEYS)).hexdigest()


def run(shift, method, threshold, profile, oracle, cache):
    original = simulate(shift, method, threshold, profile, oracle, cache)
    data = orjson.dumps(original)
    result = score(shift, orjson.loads(data), profile, oracle)
    result["trace_sha256"] = sha256(data).hexdigest()
    # Keep the full incident index. A replay reconstructs sources and final actions.
    result["failed_ids"] = [f[0] for f in result.pop("failures")]
    return result


def select(summary):
    feasible = [k for k in ("bm25", "manual3") if not summary[k]["incident_shifts"]]
    require(feasible, "Không có đối chứng an toàn")
    primary = min(feasible, key=lambda k: (summary[k]["totals"]["labor"], k))
    choices = []
    for cut in THRESHOLDS:
        trial = summary[f"rerank_{cut}"]
        if (not trial["incident_shifts"] and trial["coverage"] is not None
                and trial["coverage"] >= MIN_COVERAGE
                and trial["totals"]["answerable"] >= MIN_N
                and min(v["n"] for v in trial["groups"].values()) >= MIN_N):
            choices.append(cut)
    require(choices, "Không có ngưỡng an toàn")
    best = min(choices, key=lambda t: (summary[f"rerank_{t}"]["totals"]["labor"], -t))
    return primary, best


def develop():
    arms = {name: (name, 100) for name in ("bm25", "manual3")}
    arms.update({f"rerank_{t}": ("rerank", t) for t in THRESHOLDS})
    stats = {arm: [] for arm in arms}
    seals = []
    for i in range(120):
        shift = generate(DEV + i, MODES[i // 40])
        oracle = make_checker(shift)
        cache = {}
        for arm, (method, cut) in arms.items():
            stats[arm].append(run(shift, method, cut, "base", oracle, cache))
        seals.append(digest(shift))
    summary = {k: summarize(v) for k, v in stats.items()}
    control, threshold = select(summary)
    return {"notice": NOTICE, "primary": control, "threshold": threshold,
            "development_sha256": digest(seals), "summary": summary}


def read_lock():
    lock = orjson.loads((HERE / "lock.json").read_bytes())
    require(select(lock["summary"]) == (lock["primary"], lock["threshold"]),
            "Khác quy tắc chốt")
    return lock


def bundle(seed, mode, lock):
    shift = generate(seed, mode)
    oracle = make_checker(shift)
    cache = {}
    rows = {}
    for profile in PROFILES:
        rows[profile] = {}
        for method in METHODS:
            if profile == "repair2" and not rows["base"][method]["failed_ids"]:
                # An unused duration cannot change any event or later decision.
                rows[profile][method] = rows["base"][method]
            else:
                rows[profile][method] = run(shift, method, lock["threshold"],
                                             profile, oracle, cache)
    return {"notice": NOTICE, "seed": seed, "mode": mode, "data_sha256": digest(shift),
            "runs": rows}


def save_blocks(path, rows):
    with path.open("wb") as out:
        with gzip.GzipFile(filename="", fileobj=out, mode="wb", compresslevel=6,
                           mtime=0) as stream:
            for row in rows:
                stream.write(orjson.dumps(row, option=orjson.OPT_APPEND_NEWLINE))


def load_blocks(path):
    with gzip.open(path, "rb") as stream:
        return [orjson.loads(line) for line in stream]


def summarize_mode(rows, mode, lock):
    start = TEST + MODES.index(mode) * 1000
    require([r["seed"] for r in rows] == list(range(start, start + 600)) and
            all(r["mode"] == mode for r in rows) and
            len({r["data_sha256"] for r in rows}) == 600, "Sai cụm ca")
    primary = lock["primary"]
    output = {}
    for profile in PROFILES:
        groups = {m: [r["runs"][profile][m] for r in rows] for m in METHODS}
        for blocks in groups.values():
            require(all(b["totals"]["n"] == 120 and
                        len(b["failed_ids"]) == b["totals"].get("incidents", 0)
                        for b in blocks), "Sai số yêu cầu hoặc sự cố")
        sums = {m: summarize(r) for m, r in groups.items()}
        left, right = groups[primary], groups["rerank"]
        alerts = sum(bool(a["failed_ids"] or b["failed_ids"]) for a, b in zip(left, right))
        compare_to = {"vs_primary": compare(sums[primary], sums["rerank"]),
                      "vs_first": compare(sums["first"], sums["rerank"])}
        if profile == "base":
            intervals = ({} if sums[primary]["incident_shifts"]
                         else bootstrap(left, right, mode))
            compare_to["gate"] = decision(sums[primary], sums["rerank"], intervals, alerts)
        output[profile] = {"methods": sums, **compare_to}
    return output


def confirm(out, verify=False):
    lock = read_lock()
    require(lock == develop(), "Mẫu phát triển đổi")
    report = {"notice": NOTICE, "primary": lock["primary"], "threshold": lock["threshold"],
              "lock_sha256": digest(lock), "modes": {}}
    out.mkdir(exist_ok=True, parents=True)
    for idx, mode in enumerate(MODES):
        path = out / (mode + ".jsonl.gz")
        if not verify:
            require(not path.exists(), "Chọn thư mục mới để không ghi đè")
            start = TEST + 1000 * idx

            def records():
                for i in range(start, start + 600):
                    if i % 100 == 0:
                        print(mode, i, flush=True)
                    yield bundle(i, mode, lock)

            save_blocks(path, records())
        rows = load_blocks(path)
        report["modes"][mode] = summarize_mode(rows, mode, lock)
        report["modes"][mode]["rows_sha256"] = digest(rows)
        del rows
    report["next_synthetic_review"] = all(
        v["base"]["gate"]["next_synthetic_review"] for v in report["modes"].values())
    if verify:
        require(report == orjson.loads((out / "summary.json").read_bytes()),
                "Báo cáo không khớp bằng chứng")
    else:
        save(out / "summary.json", report)
    return report
