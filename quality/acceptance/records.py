"""Strict, versioned data readers. Do not import the application's model or execute a run."""

from __future__ import annotations

import ast
import csv
from hashlib import sha256
import io
import json
import math
from pathlib import Path
import re

NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
ROOT = Path(__file__).resolve().parents[2]
PROJECTS = tuple(f"P{i:02d}" for i in range(1, 17))
CORE, EXT = PROJECTS[:12], PROJECTS[12:]
VALID = ("FEASIBLE", "OPTIMAL", "TIME_LIMIT_FEASIBLE")


class Mismatch(ValueError):
    """Missing, stale or inconsistent evidence."""


def need(ok, message):
    if not ok:
        raise Mismatch(message)


def canonical(d):
    return json.dumps(d, ensure_ascii=False, allow_nan=False, sort_keys=True, separators=(",", ":"))


def match(got, expected, label):
    # Distinguish false from 0, integers from floats and -0.0 from 0.0.
    need(canonical(got) == canonical(expected), label)


def fields(d, label, **wanted):
    for k, value in wanted.items():
        need(k in d, f"{label} thiếu {k}")
        match(d[k], value, f"{label} · {k}")


def finite(x):
    return type(x) in (float, int) and math.isfinite(x)


def _unique(entries):
    obj = dict(entries)
    need(len(obj) == len(entries), "Khóa JSON lặp")
    return obj


def _float(value):
    x = float(value)
    need(math.isfinite(x), "Giá trị không hữu hạn")
    return x


def parse(b):
    return json.loads(b.decode("utf-8-sig"), parse_constant=_float, parse_float=_float,
                      object_pairs_hook=_unique)


def digest(raw):
    return sha256(raw).hexdigest()


def sha_string(value):
    return type(value) is str and re.fullmatch("[a-f0-9]{64}", value) is not None


def file_bytes(path):
    need(path.is_file() and not path.is_symlink(), f"Tệp thiếu hoặc không hợp lệ · {path.name}")
    return path.read_bytes()


def lf(path):
    return file_bytes(path).replace(b"\r\n", b"\n")


def read(path):
    try:
        return parse(file_bytes(path))
    except ValueError as exc:
        raise Mismatch(f"{path.name} · {exc}") from exc


def table(path, columns, ids):
    rows = list(csv.reader(io.StringIO(file_bytes(path).decode("utf-8-sig")), strict=True))
    need(len(rows) == 1 + len(ids), f"{path.name} · số dòng")
    match(rows[0], columns.split(), f"{path.name} · tên cột")
    need(all(len(q) == len(rows[0]) for q in rows), f"{path.name} · số cột")
    match([q[0] for q in rows[1:]], list(ids), f"{path.name} · thứ tự bài")
    return {q[0]: dict(zip(rows[0], q)) for q in rows[1:]}


def fields_model(root, pid):
    """Read only literal declarations, including the few dict(standard=...) definitions."""
    source = root / "projects" / pid / "model.py"
    data = {"SIZES": read(root / "configs/profiles.json")}
    seen = set()
    for stmt in ast.parse(lf(source), filename=source.name).body:
        if not isinstance(stmt, ast.Assign) or len(stmt.targets) != 1:
            continue
        name = getattr(stmt.targets[0], "id", "")
        if name not in ("TITLE", "KPI", "UNIT", "SIZES", "EXTRA"):
            continue
        need(name not in seen, f"{pid} · khai báo lặp {name}")
        seen.add(name)
        v = stmt.value
        if name == "EXTRA":
            data[name] = [ast.literal_eval(k) for k in v.keys]
        elif name == "SIZES" and isinstance(v, ast.Call):
            need(getattr(v.func, "id", "") == "dict" and not v.args, f"{pid} · SIZES")
            data[name] = {kw.arg: ast.literal_eval(kw.value) for kw in v.keywords}
        else:
            data[name] = ast.literal_eval(v)
    methods = ["baseline", *data["EXTRA"], "solve"]
    need(len(methods) == len(set(methods)) >= 3, f"{pid} · đối chứng")
    return dict(project=pid, title=data["TITLE"], kpi=data["KPI"], unit=data["UNIT"],
                n=data["SIZES"]["standard"], small=data["SIZES"]["small"], methods=methods)


def _joined(root, paths):
    h = sha256()
    for path in paths:
        h.update(path.relative_to(root).as_posix().encode("utf-8") + b"\0" + lf(path))
    return h.hexdigest()


def _sources(root, files):
    return {p.relative_to(root).as_posix(): digest(lf(p)) for p in files}


def verify_review(root, pid):
    """Reproduce both version conventions and both sets of reviewer signatures."""
    extended = pid in EXT
    base = "reports/extended" if extended else "reports"
    rel = f"{base}/reviews/{pid}/review.json"
    folder = (root / rel).parent
    d = read(root / rel)
    suite = "extended" if extended else "independent"
    fields(d, rel, project=pid, notice=NOTICE, review_exit=0, pytest_exit=0,
           stable_sources=True, skipped_or_xfail=False, command=f"python tests/{suite}/review.py {pid}")
    paths = [root / "lab.py"]
    if extended:
        paths.append(root / "extended.py")
    paths += [root / "requirements.lock", *sorted(root.glob("configs/*.json")),
              *sorted(root.glob("src/retail_lab/*.py"))]
    if extended:
        paths += sorted(root.glob("extensions/*.py"))
    paths += sorted(root.glob(f"projects/{pid}/*.py"))
    version = _joined(root, paths)
    match(d["code_hash"], version, f"{pid} · dấu phiên bản mã")
    tests = root / "tests" / suite
    if extended:
        reviewed = [*paths, *sorted(tests.glob("*.py"))]
        fields(d, rel, review_hash=_joined(root, reviewed), pytest_config=digest(lf(root / "pytest.ini")))
        checks = _sources(root, reviewed)
    else:
        source = root / "projects" / pid
        reviewers = [p for p in tests.rglob("*.py") if not p.name.startswith("test_")]
        reviewers += [tests / "test_contract.py", tests / f"test_{pid.lower()}.py", root / "pytest.ini"]
        checks = dict(core=_sources(root, [root / "src/retail_lab/world.py"]),
                      solver=_sources(root, [p for p in source.rglob("*.py") if not p.name.startswith("test_")]),
                      reviewer=_sources(root, reviewers))
    match(d["sources_sha256_lf"], checks, f"{pid} · dấu nguồn kiểm tra độc lập")
    members = {p.name: digest(file_bytes(p)) for p in folder.iterdir() if p.name != "review.json"}
    match(d["artifacts_sha256"], members, f"{pid} · tệp đính kèm biên bản")
    match(d["log_sha256"], members["pytest.txt"], f"{pid} · dấu nhật ký")
    text = file_bytes(folder / "pytest.txt").decode("utf-8")
    passed = len(re.findall(r" PASSED\s+\[", text))
    need(passed >= (3 if extended else 2)
         and re.findall(r"(\d+) passed\b", text) == [str(passed)]
         and not re.search(r"\d+ (skipped|deselected|xfailed|xpassed|failed|errors?)\b", text),
         f"{pid} · số phép thử trong nhật ký")
    match(d["passed"], passed, f"{pid} · số phép thử trong biên bản")
    return dict(review=rel, version=version, passed=passed, attached=len(members))
