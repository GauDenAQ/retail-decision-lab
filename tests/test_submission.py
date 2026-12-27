"""End-to-end P01 receipts. All executable fixtures below are written for these tests."""

from __future__ import annotations

from copy import deepcopy
import json
from pathlib import Path
from shutil import copyfile
import subprocess
import sys
from tempfile import TemporaryDirectory
import zipfile

import pytest

from training.submission import course as c, evidence as e

ROOT = c.HERE.parents[1]
# An original sparse forward algorithm, separate from the reference's recursive suffix DP.
FORWARD = '''
def assign(values, capacities):
    frontier = {(0, 0): (0, ())}
    for values_i in values:
        next_layer = {}
        for (calls, texts), (score, prefix) in frontier.items():
            for channel in (0, 1, -1):
                key = calls + (channel == 0), texts + (channel == 1)
                if any(used > cap for used, cap in zip(key, capacities)):
                    continue
                total = score + (0 if channel == -1 else values_i[channel])
                if key not in next_layer or total > next_layer[key][0]:
                    next_layer[key] = total, prefix + (channel,)
        frontier = next_layer
    return list(max(frontier.values())[1])
'''

GREEDY = '''
def assign(values, capacities):
    choice = [-1] * len(values)
    for channel in (0, 1):
        free = [i for i, x in enumerate(choice) if x < 0 and values[i][channel] > 0]
        best = sorted(free, key=lambda i: -values[i][channel])
        for i in best[:capacities[channel]]:
            choice[i] = channel
    return choice
'''

CUSTOM = [
    {"values": [[21, 20], [5, 0], [2, 15]], "capacities": [1, 1], "expected": 36},
    {"values": [[8, 6], [7, -2], [-3, 0]], "capacities": [0, 2], "expected": 6},
    {"values": [[5, 5], [5, 5]], "capacities": [1, 1], "expected": 10},
    {"values": [[-9, -1]], "capacities": [1, 1], "expected": 0},
    {"values": [[12, 10], [11, -2], [2, 1]], "capacities": [1, 1], "expected": 21},
]


@pytest.fixture()
def directory():
    with TemporaryDirectory(prefix="Thử đúng bài có dấu ", dir=c.HERE) as temp:
        yield Path(temp)


def invoke(*args, expected=0):
    proc = subprocess.run([sys.executable, "-B", "-X", "utf8", "-m", "training.submission", *args],
                          cwd=ROOT, capture_output=True, text=True, encoding="utf-8", timeout=25)
    assert proc.returncode == expected, (proc.stdout, proc.stderr)
    return json.loads(proc.stdout) if proc.stdout else None


def prepare(folder, code=FORWARD):
    data = e.new(folder)
    (folder / "student.py").write_bytes(code.encode())
    (folder / "tests.json").write_bytes(c.encode(CUSTOM))
    return data["id"]


def test_matches_pinned_original_30_cases_and_scores(directory):
    c.kit("a" * 32)  # check the exact released grader and starter first
    copyfile(c.STARTER / "grade.py", directory / "grade.py")
    student = FORWARD.replace("    frontier = {(0, 0):", '''    import json
    with open("seen.jsonl", "a", encoding="utf-8") as out:
        out.write(json.dumps(dict(values=values, capacities=capacities)) + "\\n")
    frontier = {(0, 0):''')
    (directory / "student.py").write_text(student, encoding="utf-8")
    proc = subprocess.run([sys.executable, "-B", "-X", "utf8", "grade.py"], cwd=directory,
                          capture_output=True, text=True, timeout=10)
    assert proc.returncode == 0 and "30/30 passed" in proc.stdout, proc.stderr
    seen = (directory / "seen.jsonl").read_text(encoding="utf-8").splitlines()
    assert [json.loads(line) for line in seen] == c.standard_cases()


def test_end_to_end_path_identity_roundtrip_and_wrong_method(directory):
    right = directory / "Một · phương án tốt" / "P01"
    wrong = directory / "Hai · chọn gọi trước" / "P01"
    pack = directory / "Bài nộp đã chấm"
    archive = directory / "Chia sẻ một lần.zip"
    start = invoke("new", right)
    assert Path(start["edit"]) == right / "student.py"
    identifier = start["id"]
    (right / "student.py").write_bytes(FORWARD.encode())
    (right / "tests.json").write_bytes(c.encode(CUSTOM))
    other_id = prepare(wrong, GREEDY)
    assert identifier != other_id
    args = ("--id", identifier, "--out", pack, "--own-code")
    invoke("grade", wrong, *args, expected=2)
    assert not pack.exists()
    invoke("grade", right, *args[:-1], expected=2)
    assert not pack.exists()
    result = invoke("grade", right, *args)
    assert result["executed"] and Path(result["graded"]) == right / "student.py"
    assert result["source_checked"] and result["portfolio_points"] is None
    assert result["panel_passed"] == 30 and result["custom_passed"] == 5
    seal = result["seal"]
    checked = ("--id", identifier, "--seal", seal)
    assert not invoke("check", pack, *checked, "--source", right)["executed"]
    invoke("check", pack, *checked, "--source", wrong, expected=2)
    invoke("grade", right, *args, expected=2)  # never replace a receipt
    invoke("pack", pack, *checked, "--out", archive)
    invoke("pack", pack, *checked, "--out", archive, expected=2)
    assert invoke("check", archive, *checked)["complete"]
    assert directory.name.encode() not in archive.read_bytes()
    with zipfile.ZipFile(archive) as source:
        assert source.namelist() == list(c.FILES)
        assert all(source.read(name) == (pack / name).read_bytes() for name in c.FILES)
    other = directory / "Kết quả thứ hai"
    failed = invoke("grade", wrong, "--id", other_id, "--out", other, "--own-code", expected=1)
    assert not failed["complete"] and 1 in failed["failed_cases"]
    assert failed["panel_passed"] == 15 and failed["custom_passed"] == 4
    rows = c.parse((other / "receipt.json").read_bytes())["rows"]
    assert rows[0]["optimum"] == 225 and rows[0]["achieved"] == 150
    assert rows[34]["optimum"] == 21 and rows[34]["achieved"] == 13
    invoke("check", other, "--id", other_id, "--seal", failed["seal"], expected=1)
    invoke("check", other, *checked, expected=2)


def test_changes_after_grading_and_data_only_verification(directory, monkeypatch):
    folder, proof = directory / "Tự làm", directory / "Nộp"
    identifier = prepare(folder)
    seal = e.grade(folder, identifier, proof, own_code=True)["seal"]
    monkeypatch.setattr(e, "_own_results", lambda *a: pytest.fail("Không thực thi lại mã"))
    monkeypatch.setattr(e, "_shape", lambda *a: pytest.fail("Không phân tích mã do người khác gửi"))
    assert e.check(proof, identifier, seal)["complete"]
    (folder / "student.py").write_bytes(GREEDY.encode())
    with pytest.raises(ValueError, match="khác bản"):
        e.check(proof, identifier, seal, source=folder)
    assert e.check(proof, identifier, seal)["complete"]
    for item in c.FILES:
        path = proof / item
        before = path.read_bytes()
        path.write_bytes(before + b" ")
        with pytest.raises(ValueError):
            e.check(proof, identifier, seal)
        path.write_bytes(before)
    with pytest.raises(ValueError):
        e.check(proof, identifier, "f" * 64)
    (proof / "student.py").write_bytes(b'raise RuntimeError("never run")\n')
    with pytest.raises(ValueError):
        e.check(proof, identifier, seal)
    (proof / "student.py").write_bytes(FORWARD.encode())
    altered = proof / "receipt.json"
    original = json.loads(altered.read_bytes())
    for mutate in (
        lambda x: x.update(panel_passed=29),
        lambda x: x.update(complete=1),
        lambda x: x.update(portfolio_points=100),
        lambda x: x.update(unknown=True),
        lambda x: x["rows"].pop(),
        lambda x: x["rows"][0].update(achieved=226),
        lambda x: x["rows"][0]["result"].update(choice=[True, 0, 1]),
        lambda x: x["rows"][0]["result"].update(choice=[0, 0, 1]),
    ):
        forged = deepcopy(original)
        mutate(forged)
        raw = c.encode(forged)
        altered.write_bytes(raw)
        with pytest.raises(ValueError):
            e.check(proof, identifier, c.sha(raw))  # also detects internal inconsistency


def test_source_is_stable_and_templates_not_accepted(directory, monkeypatch):
    folder, proof = directory / "Bài", directory / "Nộp"
    identifier = prepare(folder)
    for original in (c.STARTER / "student.py", c.HERE.parent / "answers" / "p01.py"):
        (folder / "student.py").write_bytes(b"# A different comment\n" + original.read_bytes())
        with pytest.raises(ValueError, match="bản trắng"):
            e.grade(folder, identifier, proof, own_code=True)
    (folder / "student.py").write_bytes(FORWARD.encode())
    normal = e._own_results

    def change_during_grade(code, cases, directory):
        (directory / "tests.json").write_bytes(c.encode(CUSTOM[:2]))
        return normal(code, cases, directory)

    monkeypatch.setattr(e, "_own_results", change_during_grade)
    with pytest.raises(ValueError, match="trong khi chấm"):
        e.grade(folder, identifier, proof, own_code=True)
    assert not proof.exists()


@pytest.mark.parametrize("raw", [
    b"[]",
    b'{"values":[]}',
    b'[{"values":[[1,2]],"capacities":[1,0],"expected":1,"expected":2}]',
    b'[{"values":[[0,1]],"capacities":[1,0],"expected":true}]',
    b'[{"values":[[1.0,9]],"capacities":[1,1],"expected":9}]',
    b'[{"values":[[1,2]],"capacities":[-1,1],"expected":1}]',
    b'[{"values":[[1,2]],"capacities":[1,1],"expected":2,"source":"unsafe"}]',
    c.encode([CUSTOM[0], CUSTOM[0]]),
    c.encode([dict(c.standard_cases()[0], expected=225)]),
    c.encode([{"values": [[10, 90], [40, 65], [95, 100]], "capacities": [2, 1], "expected": 225}]),
    c.encode([dict(CUSTOM[0], values=[[0, 1]]*8)]),
])
def test_require_an_original_and_well_formed_test(directory, raw, monkeypatch):
    folder = directory / "Bài"
    identifier = prepare(folder)
    (folder / "tests.json").write_bytes(raw)
    monkeypatch.setattr(e, "_own_results", lambda *a: pytest.fail("Không chạy khi sai đề"))
    with pytest.raises(ValueError):
        e.grade(folder, identifier, directory / "Nộp", own_code=True)


@pytest.mark.parametrize("body,reason", [
    ("values.clear(); return []", "mutation"),
    ("return [True]*len(values)", "format"),
    ("return [0]*len(values)", "capacity"),
    ("raise ValueError('lỗi trong hàm')", "exception"),
    ("return [-1]*len(values)", "suboptimal"),
])
def test_bad_learner_code_reports_failure(directory, body, reason):
    folder, proof = directory / "Bài", directory / "Nộp"
    identifier = prepare(folder, "def assign(values, capacities):\n    " + body + "\n")
    result = e.grade(folder, identifier, proof, own_code=True)
    assert not result["complete"]
    record = c.parse((proof / "receipt.json").read_bytes())
    assert reason in record["rows"][0]["faults"]
    assert not e.check(proof, identifier, result["seal"])["complete"]


def test_right_solution_wrong_hand_calculation(directory):
    folder, proof = directory / "Bài", directory / "Nộp"
    identifier = prepare(folder)
    (folder / "tests.json").write_bytes(c.encode([dict(CUSTOM[0], expected=35)]))
    result = e.grade(folder, identifier, proof, own_code=True)
    assert result["panel_passed"] == 30 and result["custom_passed"] == 0
    assert not result["complete"] and result["failed_cases"] == [31]
    record = c.parse((proof / "receipt.json").read_bytes())
    assert record["rows"][-1]["faults"] == ["expected"]
    assert record["rows"][-1]["optimum"] == 36


def test_hardlink_and_unknown_files_are_not_submitted(directory):
    folder, proof = directory / "Bài", directory / "Nộp"
    identifier = prepare(folder)
    with pytest.raises(ValueError):
        e.grade(folder, identifier, proof, own_code=False)
    e.new(directory / "Bản trắng")
    additional = folder / "private.txt"
    additional.write_bytes(b"not part of the assignment")
    with pytest.raises(ValueError):
        e.grade(folder, identifier, proof, own_code=True)
    additional.rename(directory / "unrelated.txt")
    try:
        (directory / "alias.py").hardlink_to(folder / "student.py")
    except OSError:
        pytest.skip("Filesystem does not provide hard links")
    with pytest.raises(ValueError, match="liên kết"):
        e.grade(folder, identifier, proof, own_code=True)
    assert not proof.exists()


def test_zip_rejects_missing_extra_or_altered_files_without_extracting(directory):
    folder, proof = directory / "Bài", directory / "Nộp"
    identifier = prepare(folder)
    seal = e.grade(folder, identifier, proof, own_code=True)["seal"]
    for i, names in enumerate((c.FILES[1:], c.FILES + ("private.txt",), c.FILES[::-1])):
        archive = directory / f"v{i}.zip"
        with zipfile.ZipFile(archive, "w") as target:
            for name in names:
                target.writestr(name, b"not a submission")
        with pytest.raises(ValueError):
            e.check(archive, identifier, seal)
    assert not (directory / "private.txt").exists()
    packet = directory / "case.zip"
    e.pack(proof, identifier, seal, packet)
    packet.write_bytes(packet.read_bytes() + b"extra")
    with pytest.raises(ValueError, match="ZIP"):
        e.check(packet, identifier, seal)


def test_run_lab_then_audit_an_altered_copy(directory):
    from retail_lab import engine

    assert engine.ROOT == ROOT
    original = directory / "Gốc"
    engine.execute("P01", "small", 42, original)
    source = original / "P01"
    before = {item.name: c.sha(item.read_bytes()) for item in source.iterdir()}

    def audit(path):
        return subprocess.run([sys.executable, "-B", "-X", "utf8", "lab.py", "audit", path],
                              cwd=ROOT, capture_output=True, text=True, encoding="utf-8", timeout=30)

    pristine = audit(source)
    assert pristine.returncode == 0, pristine.stderr
    broken = directory / "Bản lỗi lặp khách" / "P01"
    invoke("duplicate", source, "--out", broken)
    invalid = audit(broken)
    assert invalid.returncode == 1, invalid.stderr
    assert "duplicate customer" in invalid.stdout and "decision fingerprint" in invalid.stdout
    assert before == {item.name: c.sha(item.read_bytes()) for item in source.iterdir()}
    invoke("duplicate", source, "--out", broken, expected=2)
    assert (broken / "solve.json").read_bytes() != (source / "solve.json").read_bytes()
