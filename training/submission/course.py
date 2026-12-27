"""The P01 teaching task: a fixed panel, declarative learner cases and a finite oracle."""

from __future__ import annotations

import hashlib
import itertools
import json
from pathlib import Path
from random import Random
import re

NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
TASK = "P01.two-channels.v1"
HERE = Path(__file__).resolve().parent
STARTER = HERE.parent / "starter"
ORIGINAL = {
    "README.md": "8d7fef7a8ed475257a458dead635b56722cd2b930621ec39a2880423c6a897f6",
    "student.py": "faf67a19f2c7f93a216e9c2891549feaeca7bde6c9176eb24b0e63b18ea06100",
    "grade.py": "e0f3177529cd355fff37efded95d74a796db820b84ed3124e5de698f37bc6b71",
}
INPUTS = ("exercise.md", "cases.json", "submission.json", "student.py", "tests.json")
FILES = INPUTS + ("receipt.json",)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def encode(obj):
    return (json.dumps(obj, ensure_ascii=False, allow_nan=False, sort_keys=True, indent=2)
            + "\n").encode("utf-8")


def _unique(pairs):
    data = dict(pairs)
    require(len(pairs) == len(data), "Khóa JSON bị lặp.")
    return data


def _reject(token):
    raise ValueError("Chỉ nhận số nguyên.")


def parse(raw):
    try:
        return json.loads(raw.decode("utf-8-sig"), object_pairs_hook=_unique,
                          parse_float=_reject, parse_constant=_reject,
                          parse_int=lambda s: int(s) if len(s) <= 12 else _reject(s))
    except (RecursionError, ValueError):
        raise ValueError("JSON sai định dạng, trùng khóa hoặc không dùng số nguyên.") from None


def content(path):
    return path.read_bytes().replace(b"\r\n", b"\n")


def standard_cases():
    """Match the released starter/grade.py panel without running its student loader."""
    cases = [
        ([[100, 95], [90, 10], [65, 40]], [1, 2]),
        ([], [0, 0]),
        ([[-3, -1], [-3, -3]], [1, 2]),
        ([[11, 11], [11, 11]], [1, 0]),
        ([[20, 18], [5, 25]], [0, 0]),
    ]
    rng = Random(901)
    for _ in range(25):
        n = rng.randint(1, 7)
        values = [[rng.randint(-20, 90), rng.randint(-20, 90)] for _ in range(n)]
        cases.append((values, [rng.randint(0, n), rng.randint(0, n)]))
    return [{"values": v, "capacities": c} for v, c in cases]


def identify(identifier):
    require(isinstance(identifier, str) and re.fullmatch("[a-f0-9]{32}", identifier),
            "Mã bài phải là 32 ký tự hex thường do lệnh new cấp.")


def kit(identifier):
    identify(identifier)
    originals = {file: content(STARTER / file) for file in ORIGINAL}
    require({k: sha(v) for k, v in originals.items()} == ORIGINAL, "Đề gốc đã thay đổi.")
    meta = {
        "id": identifier, "exercise": TASK, "notice": NOTICE, "starter_sha256": ORIGINAL,
        "grader_sha256": {name: sha(content(HERE / name)) for name in
                          ("course.py", "evidence.py", "runner.py", "__main__.py")},
    }
    brief = ("# Bản lưu đề hai kênh\n\n"
             "Bản gốc dưới đây nhắc lệnh grade.py của thư mục starter. "
             "Với bản nộp này, chỉ sửa student.py và tests.json. "
             "Dùng python -m training.submission từ gốc kho theo training/submission/README.md.\n\n"
             "---\n\n").encode("utf-8")
    # Keep the original signature and starter body, but route a learner opening only
    # student.py to the correct grader for this workspace.
    stub = originals["student.py"].replace(
        b"Implement this function and run grade.py.",
        b"Implement assign here. See training/submission/README.md for the grading command.",
    )
    return {
        "exercise.md": brief + originals["README.md"],
        "submission.json": encode(meta),
        "cases.json": encode(standard_cases()),
        "student.py": stub,
        "tests.json": b"[]\n",
    }


def _signature(case):
    # Reordering clients or exchanging the two channels is not a new test.
    (a, b), values = case["capacities"], case["values"]
    return min((a, b, tuple(sorted((x, y) for x, y in values))),
               (b, a, tuple(sorted((y, x) for x, y in values))))


def validated(files, identifier):
    original = kit(identifier)
    for name in ("submission.json", "cases.json", "exercise.md"):
        require(files[name] == original[name], f"Sai mã bài, nguồn hoặc phiên bản tại {name}.")
    require(files["student.py"].strip() and files["student.py"] != original["student.py"],
            "Hàm chưa được viết. Kiểm tra đúng thư mục bài nộp.")
    files["student.py"].decode("utf-8-sig")
    extra = parse(files["tests.json"])
    require(type(extra) is list and 1 <= len(extra) <= 20, "Cần 1–20 ca tự viết trong tests.json.")
    cases = standard_cases()
    seen = {_signature(c) for c in cases}
    for i, case in enumerate(extra, 1):
        message = f"Ca tự viết {i} sai lược đồ."
        require(type(case) is dict and set(case) == {"values", "capacities", "expected"}, message)
        v, c, e = case["values"], case["capacities"], case["expected"]
        require(type(v) is list and 1 <= len(v) <= 7 and type(c) is list and len(c) == 2, message)
        require(all(type(x) is int and 0 <= x <= 7 for x in c), message)
        require(all(type(row) is list and len(row) == 2 and
                    all(type(x) is int and abs(x) <= 1_000_000 for x in row) for row in v), message)
        require(type(e) is int and abs(e) <= 7_000_000, message)
        fingerprint = _signature(case)
        require(fingerprint not in seen, f"Ca tự viết {i} tương đương ca đã có.")
        seen.add(fingerprint)
    return cases + extra


def feasible(choice, case):
    return (type(choice) is list and len(choice) == len(case["values"])
            and all(type(x) is int and x in (-1, 0, 1) for x in choice)
            and all(choice.count(i) <= cap for i, cap in enumerate(case["capacities"])))


def value(choice, case):
    return sum(row[j] for row, j in zip(case["values"], choice, strict=True) if j >= 0)


def optimum(case):
    # At most 3**7 leaves. A legitimate tie does not prescribe the route chosen.
    return max(value(t, case) for t in itertools.product((-1, 0, 1), repeat=len(case["values"]))
               if t.count(0) <= case["capacities"][0] and t.count(1) <= case["capacities"][1])


def receipt(files, identifier, cases, outputs, python):
    require(type(python) is str and re.fullmatch(r"3\.\d{1,2}\.\d{1,3}", python),
            "Phiên bản Python không hợp lệ.")
    require(type(outputs) is list and len(outputs) == len(cases), "Sai số lượng kết quả.")
    rows = []
    for i, (case, out) in enumerate(zip(cases, outputs, strict=True)):
        require(type(out) is dict and set(out) == {"issue", "choice"}, "Sai lược đồ kết quả.")
        issue, choice = out["issue"], out["choice"]
        require((issue in ("mutation", "format", "exception") and choice is None) or (
            issue is None and type(choice) is list and len(choice) == len(case["values"])
            and all(type(j) is int and j in (-1, 0, 1) for j in choice)), "Sai định dạng quyết định.")
        best = optimum(case)
        score = value(choice, case) if feasible(choice, case) else None
        faults = []
        if issue is not None:
            faults.append(issue)
        elif score is None:
            faults.append("capacity")
        elif score != best:
            faults.append("suboptimal")
        if case.get("expected", best) != best:
            faults.append("expected")
        rows.append({"case": i+1, "result": out, "optimum": best, "achieved": score,
                     "faults": faults, "ok": not faults})
    fixed = sum(r["ok"] for r in rows[:30])
    custom = sum(r["ok"] for r in rows[30:])
    return {
        "exercise": TASK, "notice": NOTICE, "id": identifier, "python": python,
        "inputs_sha256": {name: sha(files[name]) for name in INPUTS},
        "panel_passed": fixed, "panel_total": 30,
        "custom_passed": custom, "custom_total": len(rows)-30,
        "complete": fixed+custom == len(rows), "portfolio_points": None, "rows": rows,
    }
