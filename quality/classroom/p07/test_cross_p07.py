"""Independent P07 review: minute occupancy, window packing and persisted JSON."""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
from itertools import combinations, product
import json
from pathlib import Path
import random
import subprocess
import sys
from tempfile import TemporaryDirectory

import pytest

from training.labs.p07 import cli
from training.labs.p07.answers import sample

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
TARGET = ROOT / "training/labs/p07"
NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
PINS = {
    "__init__.py": "fb2e32fff05e0aba0240716a6882800dbe2c8b824699509115f38ff137e881e5",
    "cli.py": "560e82b2ccf6e4fad7340b85d922c543b35fcbd8d5b724e80a4722ae7b564c32",
    "README.md": "7d307cf6d5116cf6bfe76b554b831f8a3a11e1a2b2231907dd2ca43a31b0158b",
    "answers/__init__.py": "888af5d38aa4f979b1b09f487ea45a93ab0aa9b4b1f588adc48ededea25e79eb",
    "answers/sample.py": "2c4a63bf4e9ccda3ca2a01cf557e49172ca0d1300906d31264a77bdc527b3129",
    "answers/README.md": "e2daf414753378313eb6c032655368df9889bedc403d2db73290b9da4051c29a",
}
RANDOM_SEEDS = tuple(random.Random(70931).sample(range(100000, 10000000), 24))
SEEDS = (0, 42, 2**31-1, *RANDOM_SEEDS)
# Normative timetable from the student brief, not the implementation.
WINDOWS = ((0, 0, 30), (0, 40, 90), (1, 0, 50), (1, 60, 90))
SLOTS = {w: {m for s, a, b in WINDOWS if s == w for m in range(a, b)} for w in (0, 1)}


@pytest.fixture(scope="module", autouse=True)
def reviewed_version():
    assert len(set(SEEDS)) == 27
    for relative, expected in PINS.items():
        actual = sha256((TARGET / relative).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
        assert actual == expected, f"P07 review stale for {relative}: {actual}"


def validate_inputs(c):
    assert c["disclaimer"] == NOTICE
    assert c["version"] == "P07-lab-v1"
    assert c["staff"] == [
        {"id": 0, "skills": ["A", "B"], "windows": [[0, 30], [40, 90]]},
        {"id": 1, "skills": ["A"], "windows": [[0, 50], [60, 90]]}]
    assert len(c["jobs"]) == 8
    assert {j["id"] for j in c["jobs"]} == set(range(8))
    assert sorted(j["skill"] for j in c["jobs"]) == ["A"]*5 + ["B"]*3
    for q in c["jobs"]:
        assert q["minutes"] in (20, 30)
        assert 0 <= q["release"] < q["due"] <= 90
        assert 0 <= q["switch"] < q["value"] and q["previous"] in (None, 0, 1)
    body = {k: v for k, v in c.items() if k != "case_id"}
    data = json.dumps(body, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
    assert sha256(data).hexdigest() == c["case_id"]


def decision(c, assignments):
    items = [dict(id=i, staff=s, start=t) for i, s, t in assignments]
    waiting = sorted(set(range(8)) - {r["id"] for r in items})
    return dict(case_id=c["case_id"], rows=items, queue=waiting)


def independent_ledger(c, plan):
    """Visit each consumed minute, then total values by id rather than by submitted row."""
    by_id = {q["id"]: q for q in c["jobs"]}
    if set(plan) != {"case_id", "queue", "rows"} or plan["case_id"] != c["case_id"]:
        return None
    waiting = plan["queue"]
    if any(type(i) is not int for i in waiting):
        return None
    calendar, assigned = {}, {}
    for row in plan["rows"]:
        if set(row) != {"staff", "id", "start"} or any(type(z) is not int for z in row.values()):
            return None
        i, w, t = row["id"], row["staff"], row["start"]
        if i not in by_id or w not in SLOTS or i in assigned:
            return None
        job = by_id[i]
        if job["skill"] == "B" and w == 1:
            return None
        for minute in range(t, t+job["minutes"]):
            if (minute not in SLOTS[w] or minute not in range(job["release"], job["due"])
                    or (w, minute) in calendar):
                return None
            calendar[w, minute] = i
        assigned[i] = w
    if sorted([*waiting, *assigned]) != sorted(by_id):
        return None
    gross = sum(q["value"] for i, q in by_id.items() if i not in waiting)
    fees = sum(by_id[i]["switch"] for i, w in assigned.items() if by_id[i]["previous"] == 1-w)
    return dict(gross=gross, fees=fees, net=gross-fees, assigned=len(assigned), waiting=len(waiting))


def window_choices(jobs, window):
    """Enumerate local packs using every integer start, including off-grid starts."""
    w, a, b = window
    starts = {}
    duration = {}
    gain = {}
    for j in jobs:
        i = j["id"]
        if w == 1 and j["skill"] != "A":
            continue
        duration[i] = j["minutes"]
        free = set(range(a, b)).intersection(range(j["release"], j["due"]))
        valid = [t for t in range(a, b) if free.issuperset(range(t, t+duration[i]))]
        if valid:
            starts[i] = valid
            gain[i] = j["value"] - (0 if j["previous"] in (w, None) else j["switch"])
    yield (), 0
    for i, valid in starts.items():
        yield ((i, w, valid[-1]),), gain[i]
    # A 50-minute window holds at most two jobs of duration at least 20.
    for i, j in combinations(starts, 2):
        for first, last in ((i, j), (j, i)):
            left, right = starts[first][0], starts[last][-1]
            if left + duration[first] <= right:
                yield ((first, w, left), (last, w, right)), gain[i]+gain[j]
                break


def oracle(c):
    """Exact four-window Cartesian product, unrelated to the two production algorithms."""
    validate_inputs(c)
    blocks = [list(window_choices(c["jobs"], w)) for w in WINDOWS]
    representatives = {}
    for combo in product(*blocks):
        tasks = tuple(task for group, _ in combo for task in group)
        if len({i for i, _, _ in tasks}) != len(tasks):
            continue
        value = sum(v for _, v in combo)
        representatives.setdefault(value, tasks)
    assert 0 in representatives and max(representatives) > 0
    return representatives


def compare(c, s, optimum):
    expected = independent_ledger(c, s)
    report = cli.grade(c, s)
    assert report["disclaimer"] == NOTICE and report["feedback"]
    assert type(report["score"]) is int and 0 <= report["score"] <= 100
    if expected is None:
        assert report["score"] == 0 and report["passed"] is False and "net" not in report
    else:
        for key, value in expected.items():
            assert report[key] == value
        assert report["optimum"] == optimum
        expected_score, _ = divmod(100*expected["net"], optimum)
        assert report["score"] == expected_score
        assert report["passed"] is (5*expected["net"] >= 4*optimum)
    return report


@pytest.mark.parametrize("seed", SEEDS)
def test_cross_p07_window_oracle(seed):
    c = cli.make_case(seed)
    original = deepcopy(c)
    values = oracle(c)
    best = max(values)
    # Establish the target from the schedule specification before consulting either solver.
    assert cli.optimal_value(c) == best
    s = sample.solve(c)
    assert compare(c, s, best)["score"] == 100
    assert compare(c, decision(c, values[best]), best)["score"] == 100
    for value in (0, min(v for v in values if v > 0),
                  max(v for v in values if 5*v < 4*best),
                  min(v for v in values if 5*v >= 4*best)):
        candidate = decision(c, values[value])
        assert compare(c, candidate, best)["net"] == value
    # Every attainable net value, not just the optimal portfolios or the cut-off.
    for value, tasks in values.items():
        assert compare(c, decision(c, tasks), best)["net"] == value
    for index in range(len(s["rows"])):
        for dt in (-1, 1):
            edited = deepcopy(s)
            edited["rows"][index]["start"] += dt
            compare(c, edited, best)
    assert original == c


def test_cross_p07_every_single_start_and_both_fee_directions():
    c = cli.make_case(42)
    best = max(oracle(c))
    for i, worker, start in product(range(8), (0, 1), range(-1, 91)):
        compare(c, decision(c, [(i, worker, start)]), best)
    both = decision(c, [(0, 1, 1), (7, 0, 0), (6, 0, 40), (1, 0, 60)])
    stats = compare(c, both, best)
    assert (stats["gross"], stats["fees"], stats["net"]) == (365, 30, 335)
    both["rows"].reverse()
    both["queue"].reverse()
    assert compare(c, both, best) == stats


def test_cross_p07_only_one_minute_or_one_constraint_wrong():
    c = cli.make_case(42)
    best = max(oracle(c))
    for legal, broken in [
        ([(4, 0, 10)], [(4, 0, 11)]),     # first break
        ([(0, 1, 30)], [(0, 1, 31)]),     # second break
        ([(3, 1, 10)], [(3, 1, 9)]),      # release
        ([(6, 0, 50)], [(6, 0, 51)]),     # completion deadline
        ([(2, 0, 60)], [(2, 1, 60)]),     # skill only
        ([(0, 1, 0), (3, 1, 20)], [(0, 1, 0), (3, 1, 19)]),  # 1-minute overlap
    ]:
        assert "net" in compare(c, decision(c, legal), best)
        assert "net" not in compare(c, decision(c, broken), best)


def test_cross_p07_alter_a_perfect_sample_and_probe_score_boundary(monkeypatch):
    c = cli.make_case(42)
    best = max(oracle(c))
    s = sample.solve(c)
    monkeypatch.setattr(sample, "solve", lambda *_: pytest.fail("grade called sample solver"))
    assert best == 635 and compare(c, s, best)["score"] == 100
    # Deliberately preserve all assignments and fees but occupy one closed minute.
    next(row for row in s["rows"] if row["id"] == 4)["start"] = 11
    assert "giờ nghỉ" in " ".join(compare(c, s, best)["feedback"])
    scores = {100*v//best: tasks for v, tasks in oracle(c).items()}
    for score in (79, 80):
        report = compare(c, decision(c, scores[score]), best)
        assert report["score"] == score and report["passed"] is (score == 80)


def test_cross_p07_tampering_dropped_and_repeated_ids():
    c = cli.make_case(42)
    good = sample.solve(c)
    for mutate in (
        lambda s: s["queue"].pop(),
        lambda s: s["rows"].pop(),
        lambda s: s["queue"].__setitem__(0, s["queue"][1]),
        lambda s: s["rows"][0].update(id=s["rows"][1]["id"]),
        lambda s: s["queue"].__setitem__(0, s["rows"][0]["id"]),
        lambda s: s["rows"][0].update(start=False),
        lambda s: s["rows"][0].update(staff=0.0),
        lambda s: s["rows"][0].update(id="4"),
        lambda s: s["rows"][0].update(value=150),
        lambda s: s.update(queue=[False, 2]),
        lambda s: s.update(net=635),
        lambda s: s.update(score=100, passed=True),
        lambda s: s.update(case_id=cli.make_case(0)["case_id"]),
    ):
        edited = deepcopy(good)
        mutate(edited)
        assert independent_ledger(c, edited) is None
        compare(c, edited, 635)
    for mutate in (lambda d: d["jobs"][0].update(value=99999),
                   lambda d: d["jobs"][0].update(switch=0),
                   lambda d: d["staff"][1].update(skills=["A", "B"]),
                   lambda d: d["staff"][0].update(windows=[[0, 90]]),
                   lambda d: d["jobs"].pop()):
        fake = deepcopy(c)
        fake.pop("case_id")
        mutate(fake)
        raw = json.dumps(fake, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
        fake["case_id"] = sha256(raw).hexdigest()
        with pytest.raises(ValueError):
            cli.grade(fake, dict(good, case_id=fake["case_id"]))


def invoke(*args, code):
    proc = subprocess.run(
        [sys.executable, "-B", "-S", "-m", "training.labs.p07.cli", *map(str, args)],
        cwd=ROOT, timeout=10, capture_output=True, check=False)
    assert proc.returncode == code and not proc.stderr, (proc.returncode, proc.stderr)
    report = json.loads(proc.stdout.decode("utf-8"))
    assert report["disclaimer"] == NOTICE and report["feedback"]
    if args[0] == "grade" or code:
        assert report["passed"] is (code == 0)
        assert report["score"] == (0 if code else 100)
    return report


def test_cross_p07_cli_roundtrip_and_corrupt_100_point_files():
    with TemporaryDirectory(prefix="Chấm chéo ", dir=HERE) as temp:
        folder = Path(temp) / "đề mẫu"
        case, blank, answer = (folder / name for name in ("case.json", "submission.json", "answer.json"))
        invoke("new", "--seed", 42, "--out", folder, code=0)
        assert set(folder.iterdir()) == {case, blank}
        invoke("grade", "--case", case, "--submission", blank, code=1)
        invoke("solve", "--case", case, "--out", answer, code=0)
        ref = invoke("grade", "--case", case, "--submission", answer, code=0)
        assert ref["net"] == ref["gross"] == ref["optimum"] == 635
        assert ref["fees"] == 0 and (ref["assigned"], ref["waiting"]) == (6, 2)
        originals = {p: p.read_bytes() for p in (case, blank, answer)}
        for target in originals:
            invoke("solve", "--case", case, "--out", target, code=1)
        invoke("new", "--seed", 0, "--out", folder, code=1)
        restored = json.loads(answer.read_bytes())
        valid = json.dumps(restored, separators=(",", ":")).encode("utf8")
        altered = folder/"altered.json"
        padded = valid.ljust(65536, b" ")
        altered.write_bytes(padded)
        invoke("grade", "--case", case, "--submission", altered, code=0)
        # All of the duplicate-key payloads would get 100 with ordinary last-key-wins parsing.
        duplicate_outer = b'{"queue":[],' + valid[1:]
        duplicate_inner = valid.replace(b'"start":0', b'"start":11,"start":0', 1)
        assert duplicate_inner != valid
        for payload in [duplicate_outer, duplicate_inner]:
            assert json.loads(payload) == restored
        for payload in (duplicate_outer, duplicate_inner, valid[:-1], valid+b"{}", padded+b" ",
                        valid.replace(b'"start":0', b'"start":0.0', 1),
                        valid.replace(b'"start":0', b'"start":false', 1),
                        valid.replace(b'"start":0', b'"start":NaN', 1),
                        b"\xff", b"", b'{"passed":true,"score":100}'):
            assert payload != valid
            altered.write_bytes(payload)
            invoke("grade", "--case", case, "--submission", altered, code=1)
        altered.write_bytes(b"{}")
        invoke("grade", "--case", altered, "--submission", answer, code=1)
        invoke("solve", "--case", altered, "--out", folder/"wrong.json", code=1)
        assert not (folder/"wrong.json").exists()
        assert all(path.read_bytes() == raw for path, raw in originals.items())
        # Never overwrite an existing single file to reconstruct the missing half of a pair.
        for name in ("case.json", "submission.json"):
            partial = folder / name.split(".")[0]
            partial.mkdir()
            (partial/name).write_bytes(b"preserve")
            invoke("new", "--seed", 42, "--out", partial, code=1)
            assert list(partial.iterdir()) == [partial/name]
            assert (partial/name).read_bytes() == b"preserve"



# Regression for ambiguous command lines. An invalid flag must not select the
# first input, select the last input, or even inspect an input or output path.
def flag_tokens(name, value, joined):
    return [f"{name}={value}"] if joined else [name, str(value)]


def test_cross_p07_duplicate_flags_no_io(monkeypatch):
    from contextlib import redirect_stdout
    from io import StringIO

    def forbidden(*args, **kwargs):
        raise AssertionError("I/O, grading or solving before duplicate flag rejection")

    commands = (
        ("grade", "--submission", "blank.json", "perfect.json", "--case=c.json"),
        ("grade", "--case", "a.json", "b.json", "--submission=perfect.json"),
        ("new", "--seed", "42", "7", "--out=target"),
        ("new", "--out", "first", "second", "--seed=42"),
        ("solve", "--case", "a.json", "b.json", "--out=answer.json"),
        ("solve", "--out", "case.json", "answer.json", "--case=c.json"),
    )
    with monkeypatch.context() as guard:
        for name in ("make_case", "grade", "read_json", "write_new"):
            guard.setattr(cli, name, forbidden)
        guard.setattr(sample, "solve", forbidden)
        guard.setitem(sys.modules, "training.labs.p07.answers.sample", None)
        for name in ("open", "mkdir", "exists", "is_file", "is_symlink"):
            guard.setattr(Path, name, forbidden)
        checked = 0
        for action, key, first, other, companion in commands:
            for a, b, same, implicit in product((False, True), repeat=4):
                argv = [action, *flag_tokens(key, first, a), companion,
                        *flag_tokens(key, first if same else other, b)]
                guard.setattr(sys, "argv", ["p07", *argv])
                with redirect_stdout(StringIO()) as stream:
                    status = cli.main(None if implicit else argv)
                payload = json.loads(stream.getvalue())
                assert status == 1 and payload["passed"] is False, argv
                assert type(payload["score"]) is int and payload["score"] == 0
                assert payload["disclaimer"] == NOTICE and "lặp" in payload["feedback"][0]
                assert not {"net", "gross", "optimum", "files", "status"}.intersection(payload)
                checked += 1
        assert checked == 96


def test_cross_p07_duplicate_flags_across_files():
    with TemporaryDirectory(prefix="P07 = ", dir=HERE) as tmp:
        base = Path(tmp)
        first, second = base/"đề=42", base/"đề=7"
        for folder, seed in ((first, 42), (second, 7)):
            invoke("new", f"--seed={seed}", "--out", folder, code=0)
        case, other = first/"case.json", second/"case.json"
        blank, perfect = first/"submission.json", first/"đáp=án.json"
        invoke("solve", f"--case={case}", f"--out={perfect}", code=0)
        invoke("grade", "--case", case, "--submission", blank, code=1)
        invoke("grade", "--case", other, "--submission", perfect, code=1)
        invoke("grade", "--case", case, "--submission", perfect, code=0)

        def snapshot():
            return {p.relative_to(base): p.read_bytes() if p.is_file() else None
                    for p in base.rglob("*")}

        before = snapshot()
        for a, b in product((False, True), repeat=2):
            for action, flag, left, right, extra in (
                ("grade", "--submission", blank, perfect, f"--case={case}"),
                ("grade", "--case", other, case, f"--submission={perfect}"),
                ("new", "--out", first, base/"redirected", "--seed=42"),
                ("new", "--seed", "42", "7", f"--out={base/'new'}"),
                ("solve", "--case", other, case, f"--out={base/'leaked.json'}"),
                ("solve", "--out", blank, base/"redirected.json", f"--case={case}"),
            ):
                msg = invoke(action, *flag_tokens(flag, left, a), extra,
                             *flag_tokens(flag, right, b), code=1)
                assert "lặp" in msg["feedback"][0] and "net" not in msg
                assert snapshot() == before
        for flags in (("-h", "--help"), ("solve", "--help", "-h"), ("grade", "-hh"),
                      ("new", "--help", "--out=a", "--out", "b"),
                      ("--help", "grade", "--case", "c", "--case=c")):
            msg = invoke(*flags, code=1)
            assert "lặp" in msg["feedback"][0]
            assert snapshot() == before
        assert invoke("grade", f"--case={case}", f"--submission={perfect}", code=0)["net"] == 635
        assert snapshot() == before

