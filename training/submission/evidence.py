"""Explicit workspace identity and portable P01 receipts. Verification is data-only."""

from __future__ import annotations

import ast
from io import BytesIO
import json
from pathlib import Path
import platform
import re
import stat
import subprocess
import sys
import uuid
import zipfile

from . import course as c

LIMIT = 128 * 1024
ZIP_LIMIT = 1024 * 1024


def local(path):
    text = str(path)
    c.require(text and not text.replace("\\", "/").startswith("//"),
              "Chỉ dùng đường dẫn cục bộ rõ ràng.")
    p = Path(text).absolute()
    c.require(not p.is_symlink(), "Không dùng liên kết đến bài khác.")
    return p.resolve()


def _read(path, limit=LIMIT):
    c.require(not path.is_symlink() and path.is_file() and path.stat().st_nlink == 1,
              f"Cần tệp riêng, không liên kết tại {path.name}.")
    with path.open("rb") as f:
        data = f.read(limit+1)
    c.require(len(data) <= limit, f"Tệp quá lớn tại {path.name}.")
    return data


def folder(path, entries):
    c.require(path.is_dir() and set(p.name for p in path.iterdir()) == set(entries),
              "Thư mục sai loại, thiếu tệp hoặc có tệp ngoài danh sách.")
    return {k: _read(path / k).replace(b"\r\n", b"\n") for k in entries}


def _create(path, files):
    # Leave the identity or receipt absent if the write stops partway through.
    path.mkdir(parents=True, exist_ok=False)
    last = "receipt.json" if "receipt.json" in files else "submission.json"
    for name in sorted(files, key=lambda x: x == last):
        with (path / name).open("xb") as stream:
            stream.write(files[name])
    c.require(folder(path, files) == files, "Tệp vừa tạo không khớp.")


def new(directory):
    path = local(directory)
    identifier = uuid.uuid4().hex
    _create(path, c.kit(identifier))
    return {"id": identifier, "folder": str(path), "edit": str(path / "student.py"),
            "tests": str(path / "tests.json"), "notice": c.NOTICE}


def _shape(code):
    tree = ast.parse(code, filename="student.py")
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.ClassDef, ast.AsyncFunctionDef)):
            if (node.body and isinstance(node.body[0], ast.Expr) and
                    isinstance(node.body[0].value, ast.Constant) and
                    isinstance(node.body[0].value.value, str)):
                node.body = node.body[1:]
    return ast.dump(tree, include_attributes=False)


def _own_results(source, cases, directory):
    shape = _shape(source)
    # This only catches exact structural copies of the supplied templates.
    for path in (c.STARTER / "student.py", c.HERE.parent / "answers" / "p01.py"):
        c.require(shape != _shape(c.content(path).decode("utf-8")),
                  "Đang chấm bản trắng hoặc đáp án mẫu. Hãy tự viết hàm assign.")
    request = {"source": source, "cases": [
        {"values": item["values"], "capacities": item["capacities"]} for item in cases
    ]}
    result = subprocess.run(
        [sys.executable, "-I", "-B", "-S", "-X", "utf8", str(c.HERE / "runner.py"), "--own-code"],
        cwd=directory, input=c.encode(request), capture_output=True, timeout=15, check=False,
    )
    c.require(result.returncode == 0 and result.stdout,
              "Không nạp được hàm assign từ bản đã chỉ định. Kiểm tra cú pháp và phụ thuộc.")
    return c.parse(result.stdout)


def grade(directory, identifier, out, *, own_code=False):
    c.require(own_code is True, "Chỉ chạy khi tự viết và tin cậy mã, thêm --own-code.")
    path, destination = local(directory), local(out)
    c.require(not destination.exists() and path not in destination.parents,
              "Chọn thư mục biên nhận mới, nằm ngoài bài đang sửa.")
    files = folder(path, c.INPUTS)
    tasks = c.validated(files, identifier)
    outputs = _own_results(files["student.py"].decode("utf-8-sig"), tasks, path)
    c.require(files == folder(path, c.INPUTS), "Bài làm đã thay đổi trong khi chấm.")
    receipt = c.receipt(files, identifier, tasks, outputs, platform.python_version())
    files["receipt.json"] = c.encode(receipt)
    _create(destination, files)
    proof = check(destination, identifier, c.sha(files["receipt.json"]), source=path)
    return {**proof, "graded": str(path / "student.py"), "executed": True}


def archive(files):
    result = BytesIO()
    with zipfile.ZipFile(result, "w") as target:
        for name in c.FILES:
            item = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            item.create_system = 3
            item.external_attr = (stat.S_IFREG | 0o644) << 16
            target.writestr(item, files[name], compress_type=zipfile.ZIP_STORED)
    return result.getvalue()


def _packet(path):
    if path.is_dir():
        return folder(path, c.FILES)
    raw = _read(path, ZIP_LIMIT)
    with zipfile.ZipFile(BytesIO(raw)) as source:
        entries = source.infolist()
        c.require(tuple(item.filename for item in entries) == c.FILES, "ZIP thiếu, lặp hoặc thừa tệp.")
        c.require(all(item.file_size == item.compress_size <= LIMIT and
                      item.compress_type == zipfile.ZIP_STORED and item.flag_bits == 0
                      for item in entries), "ZIP không đúng định dạng do lệnh pack tạo.")
        files = {item.filename: source.read(item) for item in entries}
    c.require(raw == archive(files), "ZIP đã thay đổi.")
    return files


def _validate(files, identifier, seal, source):
    c.require(type(seal) is str and re.fullmatch("[0-9a-f]{64}", seal)
              and c.sha(files["receipt.json"]) == seal, "Biên nhận sai dấu đã lưu.")
    inputs = {k: files[k] for k in c.INPUTS}
    tasks = c.validated(inputs, identifier)
    if source is not None:
        c.require(inputs == folder(local(source), c.INPUTS), "Bản đang sửa khác bản đã chấm.")
    doc = c.parse(files["receipt.json"])
    c.require(type(doc) is dict and type(doc.get("rows")) is list and
              all(type(r) is dict for r in doc["rows"]), "Sai cấu trúc biên nhận.")
    outputs = [r.get("result") for r in doc["rows"]]
    rebuilt = c.receipt(inputs, identifier, tasks, outputs, doc.get("python"))
    # Comparing encoded bytes distinguishes boolean from integer, both directions.
    c.require(c.encode(rebuilt) == files["receipt.json"], "Nội dung hoặc điểm chấm không khớp.")
    return rebuilt


def check(packet, identifier, seal, *, source=None):
    path = local(packet)
    files = _packet(path)
    doc = _validate(files, identifier, seal, source)
    summary = {k: doc[k] for k in ("id", "notice", "panel_passed", "panel_total", "custom_passed",
                                   "custom_total", "portfolio_points", "complete")}
    return {**summary, "packet": str(path), "seal": seal, "student_sha256": c.sha(files["student.py"]),
            "failed_cases": [r["case"] for r in doc["rows"] if not r["ok"]],
            "source_checked": source is not None, "executed": False}


def pack(directory, identifier, seal, out, *, source=None):
    path, dest = local(directory), local(out)
    c.require(dest.suffix.lower() == ".zip" and path not in dest.parents,
              "Chọn tệp .zip mới nằm ngoài thư mục biên nhận.")
    if source is not None:
        c.require(local(source) not in dest.parents, "Không ghi ZIP vào bài đang sửa.")
    files = folder(path, c.FILES)
    _validate(files, identifier, seal, source)
    raw = archive(files)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with dest.open("xb") as stream:
        stream.write(raw)
    result = check(dest, identifier, seal, source=source)
    return {**result, "zip_sha256": c.sha(raw)}


def duplicate(directory, out):
    """Produce one deliberately inconsistent P01 run, preserving all original evidence."""
    path, dest = local(directory), local(out)
    c.require(not dest.exists() and path not in dest.parents and path.is_dir(),
              "Cần thư mục P01 có sẵn và đích mới nằm ngoài bản gốc.")
    names = ("run_manifest.json", "config.json", "input.json", "metrics.json", "validator.json",
             "test_report.json", "baseline.json", "solve.json", "greedy.json",
             "command.log", "integrity.sha256")
    c.require(set(p.name for p in path.iterdir()) == set(names), "Hãy dùng đúng thư mục kết quả P01.")
    files = {name: _read(path / name, 8*1024*1024) for name in names}
    meta = json.loads(files["run_manifest.json"])
    c.require(type(meta) is dict and meta.get("project") == "P01" and meta.get("seed") == 42 and
              meta.get("profile") == "small" and meta.get("state") == "VERIFIED",
              "Bài tập này cần P01 small, hạt 42, đã kiểm.")
    solve = json.loads(files["solve.json"])
    c.require(type(solve) is dict and type(solve.get("rows")) is list and solve["rows"],
              "Không có khách được chọn để tạo lỗi.")
    solve["rows"].append(solve["rows"][0])
    dest.mkdir(parents=True, exist_ok=False)
    for name, raw in files.items():
        with (dest / name).open("xb") as stream:
            stream.write(c.encode(solve) if name == "solve.json" else raw)
    return {"notice": c.NOTICE, "original": str(path), "altered_copy": str(dest),
            "expected": ["duplicate customer", "decision fingerprint"]}
