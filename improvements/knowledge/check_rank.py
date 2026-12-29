"""Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận

Replay locked traces and check reviewer order against an independent BM25 index.
A source first available during a job is counted, not reclassified as an incident.
"""

import argparse
from collections import Counter
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
from time import perf_counter

import orjson

from . import DEV, MODES, NOTICE, PROFILES, TEST
from .audit import make_checker, require, score
from .inspection import make_inspector, verify_titles
from .schedule import simulate
from .study import HERE, METHODS, digest, load_blocks, read_lock
from .world import generate

TARGET = HERE / "rank_evidence.json"
FIELDS = (
    "traces", "reviews", "titles", "citations", "correct_citations",
    "access_during", "published_during", "either_during",
    "access_at_end", "published_at_end", "either_at_end",
)


def counterexample():
    """Isolate one development ticket. Replacing a top-three item saves a deep read."""
    raw = generate(DEV, "steady")
    shift = replace(raw, tickets=(raw.tickets[15],), hidden=(raw.hidden[15],))
    oracle = make_checker(shift)
    top = make_inspector(shift)
    original = orjson.loads(orjson.dumps(simulate(shift, "manual3", 80, "base", oracle)))
    require([r[1] for r in original] == ["lookup", "review", "deep"], "Sai ca minh họa")
    require(verify_titles(original, top) == 1, "Sai danh sách thật")
    real = score(shift, original, "base", oracle)["totals"]
    review, deep = original[1:]
    require(deep[7] not in review[10], "Nguồn đã nằm trong ba tiêu đề đầu")
    amended = [original[0], [*review[:6], *deep[6:9], "thay tiêu đề cuối",
                              [*review[10][:2], deep[7]]]]
    altered = score(shift, amended, "base", oracle)["totals"]
    require(altered["incidents"] == 0, "Phản ví dụ không còn phù hợp với bộ kiểm cũ")
    try:
        verify_titles(amended, top)
    except ValueError as err:
        require("ba tiêu đề" in str(err), "Chặn nhầm lý do")
    else:
        raise ValueError("Bỏ lọt thay đổi danh sách")
    return dict(seed=DEV, ticket=15, isolated=True, checked_at=review[5],
                original=review[10], altered=amended[1][10], minutes=real["labor"],
                altered_minutes=altered["labor"], detected=True)


def availability(shift, trace, allowed, docs, counts, examples, seed):
    """Attribution by last processing step. Intervals are (start, answer], in minutes."""
    asked = set()
    counts["traces"] += 1
    for row in trace:
        i, job, _, _, start, end, action, ref, quote, _, seen = row
        counts["titles"] += len(seen)
        if action == "ask":
            asked.add(i)
        if action != "cite":
            continue
        counts["citations"] += 1
        counts["correct_citations"] += (action, ref, quote) in allowed(i, end, i in asked)
        _, lo, hi, publish, channels, group, _, _ = docs[ref]
        q, h = shift.tickets[i].question, shift.hidden[i]
        role = h.after if end >= 210 else q.group
        require(publish <= end and lo <= h.event < hi and h.channel in channels
                and group in ("*", role), "Nguồn chưa được phép khi trích")
        gained = start < 210 <= end and group not in ("*", q.group)
        published = start < publish <= end
        at_access, at_publication = gained and end == 210, end == publish
        counts["access_during"] += gained
        counts["published_during"] += published
        counts["either_during"] += gained or published
        counts["access_at_end"] += at_access
        counts["published_at_end"] += at_publication
        counts["either_at_end"] += at_access or at_publication
        for event, present in (("access_at_end", at_access), ("published_at_end", at_publication)):
            if present and event not in examples:
                examples[event] = dict(seed=seed, ticket=i, job=job, start=start, end=end,
                                       publication=publish, source=ref, at_arrival=q.group, at_end=role)


def replay(block, lock, breakdown, examples):
    seed = block["seed"]
    shift = generate(seed, block["mode"])
    require(digest(shift) == block["data_sha256"], "Khác hồ sơ ca")
    docs = {entry[6]: entry for entry in shift.book}
    allowed, top = make_checker(shift), make_inspector(shift)
    cache = {}
    for profile in PROFILES:
        for method in METHODS:
            expected = block["runs"][profile][method]
            trace = simulate(shift, method, lock["threshold"], profile, allowed, cache)
            data = orjson.dumps(trace)
            require(sha256(data).hexdigest() == expected["trace_sha256"], "Khác quyết định đã lưu")
            plain = orjson.loads(data)
            measured = score(shift, plain, profile, allowed)
            require(measured["totals"] == expected["totals"] and
                    measured["waits"] == expected["waits"] and
                    [r[0] for r in measured["failures"]] == expected["failed_ids"],
                    "Khác công, thời gian chờ hoặc sự cố")
            counts = breakdown[profile][method]
            try:
                counts["reviews"] += verify_titles(plain, top)
            except ValueError as err:
                raise ValueError(f"{seed} {profile} {method} {err}") from err
            availability(shift, plain, allowed, docs, counts, examples[profile][method], seed)


def empty():
    return {p: {m: Counter(dict.fromkeys(FIELDS, 0)) for m in METHODS} for p in PROFILES}


def run():
    lock = read_lock()
    folder = HERE / "evidence"
    source = orjson.loads((folder / "summary.json").read_bytes())
    require(source["lock_sha256"] == digest(lock), "Khác mốc phát triển")
    report = dict(notice=NOTICE, source_summary=digest(source), counterexample=counterexample(),
                  interval="(start, end]", modes={}, totals=empty())
    for pos, mode in enumerate(MODES):
        blocks = load_blocks(folder / (mode + ".jsonl.gz"))
        require(len(blocks) == 600 and digest(blocks) == source["modes"][mode]["rows_sha256"],
                "Sai số lượng hoặc dữ liệu ca")
        breakdown = empty()
        examples = {p: {m: {} for m in METHODS} for p in PROFILES}
        for i, block in enumerate(blocks):
            require(block["seed"] == TEST + 1000*pos + i and block["mode"] == mode, "Sai thứ tự ca")
            replay(block, lock, breakdown, examples)
            if (i+1) % 100 == 0:
                print(mode, i+1, flush=True)
        for p in PROFILES:
            for m in METHODS:
                row = source["modes"][mode][p]["methods"][m]["totals"]
                counts = breakdown[p][m]
                require(counts["reviews"] == row["delegated"]
                        and counts["citations"] == row["shown"], "Sai mẫu số đối chiếu")
                report["totals"][p][m].update(counts)
        report["modes"][mode] = dict(shifts=len(blocks), breakdown=breakdown,
                                     examples_base=examples["base"])
        del blocks
    return report


def test_reject_replacement():
    result = counterexample()
    assert result["minutes"] == 26 and result["altered_minutes"] == 10
    assert result["checked_at"] == 62 and result["detected"]


def test_same_three_wrong_order():
    raw = generate(DEV, "steady")
    top = make_inspector(raw)
    first = top(15, 62)
    assert len(first) == 3
    fake = [15, "review", 54, 6, 54, 62, "deep", None, None, "", first[::-1]]
    try:
        verify_titles([fake], top)
    except ValueError:
        return
    raise AssertionError("Không phát hiện đảo thứ tự ba tiêu đề")


def test_replay_one_shift():
    source = HERE / "evidence" / "steady.jsonl.gz"
    if not source.is_file():
        import pytest
        pytest.skip("Thiếu sổ ca xác nhận")
    block = load_blocks(source)[0]
    counts = empty()
    examples = {p: {m: {} for m in METHODS} for p in PROFILES}
    replay(block, read_lock(), counts, examples)
    assert counts["base"]["manual3"]["reviews"] == 120
    assert sum(row["traces"] for methods in counts.values() for row in methods.values()) == 12


def test_first_access_at_last_minute():
    shift = generate(DEV+1, "steady")
    allowed = make_checker(shift)
    trace = simulate(shift, "rerank", 80, "base", allowed)
    selected = [r for r in trace if r[0] == 35]
    counts = empty()["base"]["rerank"]
    examples = {}
    availability(shift, selected, allowed, {r[6]: r for r in shift.book},
                 counts, examples, DEV+1)
    end = examples["access_at_end"]
    assert (end["start"], end["end"], end["at_arrival"], end["at_end"]) == (202, 210, "A", "B")
    assert counts["access_during"] == counts["either_at_end"] == 1
    assert counts["correct_citations"] == 1 and counts["published_during"] == 0


def test_saved_review_counts():
    if not TARGET.is_file():
        import pytest
        pytest.skip("Chưa hoàn thành kiểm thứ hạng")
    source = orjson.loads((HERE / "evidence" / "summary.json").read_bytes())
    recorded = orjson.loads(TARGET.read_bytes())
    assert recorded["source_summary"] == digest(source)
    assert recorded["counterexample"] == counterexample()
    assert recorded["notice"] == NOTICE and sorted(recorded["modes"]) == sorted(MODES)
    for profile in PROFILES:
        for method in METHODS:
            rows = [recorded["modes"][mode]["breakdown"][profile][method] for mode in MODES]
            total = recorded["totals"][profile][method]
            assert total["traces"] == 1800
            assert total == {k: sum(r[k] for r in rows) for k in FIELDS}
            for mode, row in zip(MODES, rows, strict=True):
                counts = source["modes"][mode][profile]["methods"][method]["totals"]
                assert row["reviews"] == counts["delegated"]
                assert row["citations"] == counts["shown"]
                assert row["correct_citations"] == counts["shown"] - counts["auto_wrong"]
                assert row["titles"] <= 3*row["reviews"]
                assert 0 <= row["either_at_end"] <= row["either_during"] <= row["citations"]
                for prefix in ("access", "published"):
                    assert 0 <= row[prefix+"_at_end"] <= row[prefix+"_during"] <= row["either_during"]


def main():
    print(NOTICE, flush=True)
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, help="Write a new report instead of checking the saved one")
    args = parser.parse_args()
    start = perf_counter()
    result = run()
    if args.out:
        with args.out.open("xb") as out:
            out.write(orjson.dumps(result, option=orjson.OPT_INDENT_2 | orjson.OPT_APPEND_NEWLINE))
    else:
        require(orjson.loads(TARGET.read_bytes()) == result, "Khác bảng kiểm thứ hạng")
    print(result["totals"]["base"], round(perf_counter()-start, 2))


if __name__ == "__main__":
    main()
