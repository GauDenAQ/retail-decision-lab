"""Create one local receipt only after five successful validations. Reopen it by ID."""

from __future__ import annotations

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import sys
import uuid

from . import commands as cli
from .commands import (NOTICE, ROOT, RUNS, STEM, SUFFIX, WORKERS, digest, directory,
                       need, parse, recipe, regular, relative, same)
from .readback import counterexample, integrated, standalone

SCHEMA = "commercial-demo/1"
RECEIPT = "receipt.json"
SEAL = "receipt.sha256"


def prepare():
    need(Path.cwd().resolve() == ROOT, "Hãy chạy từ thư mục gốc chứa lab.py của bản này.")
    os.environ.update(dict.fromkeys(WORKERS, "1"))
    if str(ROOT / "src") not in sys.path:
        sys.path.insert(0, str(ROOT / "src"))
    from quality.settlement_review.inputs import ROOT as reader_root, verify_core
    from retail_lab import engine

    need(ROOT == reader_root == engine.ROOT and engine.DISCLAIMER == NOTICE,
         "Các mô-đun được nạp từ hai bản khác nhau.")
    verify_core()


def reader_hash():
    """Seal the active readers, not user paths, generated files, test logs or timestamps."""
    files = {
        "commercial/demo_run": ("__init__", "__main__", "commands", "readback", "receipt", "show"),
        "quality/settlement_review": ("__init__", "__main__", "inputs", "ledger", "review"),
    }
    parts = []
    for folder, names in files.items():
        for name in names:
            key = f"{folder}/{name}.py"
            parts.append(key.encode() + b"\0" + regular(ROOT / key).replace(b"\r\n", b"\n"))
    return digest(b"\0".join(parts))


def audit_step(step, run_id, prior=None):
    folder = step.location(run_id)
    before = step.capture(run_id)
    if prior is not None:
        for key, fingerprint in before.items():
            same(prior["sha256"].get(key), fingerprint, step.tag + " dấu " + key)
    command = step.verification(run_id)
    result = cli.invoke(command)
    details = (integrated if step.linked else standalone)(step, run_id, result)
    same(before, step.capture(run_id), step.tag + " tệp thay đổi trong lúc đối chiếu")
    return dict(tag=step.tag, project=step.project, profile=step.profile, seed=step.seed,
                params=step.params, run_id=run_id, folder=relative(folder), sha256=before,
                generated_by=step.command, checked_by=command, outcome=details)


def finalize(name, stamp, steps, entries, budget):
    need(len(entries) == 5 and len({z["run_id"] for z in entries}) == 5,
         "Phải có 5 mã lượt khác nhau.")
    demo = counterexample()
    prepare()
    for step, entry in zip(steps, entries, strict=True):
        same(step.capture(entry["run_id"]), entry["sha256"], step.tag + " tệp thay đổi khi chốt")
    same(reader_hash(), stamp, "mã bộ đọc đã thay đổi giữa phiên")
    return dict(schema=SCHEMA, disclaimer=NOTICE, receipt_id=name, readers_sha256=stamp,
                seed=steps[0].seed, budget_override_k_per_client=budget, state="VERIFIED",
                stories=entries, archived_example=demo)


def write_new(path, data):
    """Install a complete file inside our newly allocated directory."""
    temporary = path.with_suffix(".partial-" + path.suffix[1:])
    with temporary.open("xb") as stream:
        stream.write(data)
    need(not path.exists(), "Tệp đích đã tồn tại " + path.name)
    temporary.rename(path)


def create(seed, budget, progress):
    steps = recipe(seed, budget)
    prepare()
    stamp = reader_hash()
    RUNS.mkdir(exist_ok=True)
    directory(RUNS)
    prefix = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    folder = RUNS / (prefix + "_demo_" + uuid.uuid4().hex[:8])
    folder.mkdir()
    entries = []
    stage = ""
    run_id = None
    try:
        progress("Phiên " + relative(folder))
        for step in steps:
            stage, run_id = step.tag, None
            progress("Chạy " + " ".join(step.command))
            run_id = step.identifier(cli.invoke(step.command))
            progress("Kiểm " + relative(step.location(run_id)))
            entries.append(audit_step(step, run_id))
        stage, run_id = "receipt", None
        receipt = finalize(folder.name, stamp, steps, entries, budget)
        blob = (json.dumps(receipt, indent=2, ensure_ascii=False, allow_nan=False) + "\n").encode()
        checksum = digest(blob)
        write_new(folder / SEAL, (checksum + "  " + RECEIPT + "\n").encode("ascii"))
        write_new(folder / RECEIPT, blob)
        return folder / RECEIPT, checksum, receipt
    except (Exception, KeyboardInterrupt) as exc:
        # Record only known identifiers. Do not put local paths or child logs in the receipt.
        failed = dict(disclaimer=NOTICE, receipt_id=folder.name, state="FAILED", stage=stage,
                      run_id=run_id, checked=[i["run_id"] for i in entries], reason=type(exc).__name__)
        try:
            write_new(folder / "failure.json", cli.encoded(failed))
        except OSError:
            pass
        raise


def locate(value):
    path = ROOT / Path(value)
    if path.name != RECEIPT:
        path /= RECEIPT
    directory(RUNS)
    need(path.parent.parent == RUNS and re.fullmatch(STEM + "demo" + SUFFIX, path.parent.name),
         "Cần đường dẫn runs/<mã phiên demo>/receipt.json của đúng gốc.")
    directory(path.parent)
    need(not (path.parent / "failure.json").exists(), "Đây là phiên đã dừng giữa chừng.")
    return path


def sealed(path, expected=None):
    blob = regular(path)
    sha = digest(blob)
    if expected is not None:
        same(sha, expected, "SHA-256 đã ghi nhận bên ngoài")
    need(regular(path.with_name(SEAL)) == (sha + "  " + RECEIPT + "\n").encode("ascii"),
         "Sai SHA-256 của biên nhận.")
    return sha, parse(blob.decode("utf-8"), RECEIPT)


def verify(value, progress, *, seed=None, budget=None, sha256=None):
    prepare()
    path = locate(value)
    checksum, saved = sealed(path, sha256)
    stamp = reader_hash()
    for k, v in dict(schema=SCHEMA, disclaimer=NOTICE, receipt_id=path.parent.name,
                     readers_sha256=stamp, state="VERIFIED").items():
        same(saved[k], v, "biên nhận." + k)
    steps = recipe(saved["seed"], saved["budget_override_k_per_client"])
    if seed is not None:
        same(seed, saved["seed"], "hạt yêu cầu")
    if budget is not None:
        same(budget, steps[1].params.get("cash_per_client", 2.5), "quỹ P01 yêu cầu")
    prior = saved["stories"]
    need(type(prior) is list and len(prior) == 5, "Biên nhận cần đúng năm lượt.")
    entries = []
    for step, row in zip(steps, prior, strict=True):
        run_id = row["run_id"]
        folder = step.location(run_id)
        same([row["tag"], row["folder"]], [step.tag, relative(folder)], step.tag + " đường dẫn")
        # Commands come from the recipe alone. Receipt text is never a command source.
        progress("Đọc lại " + relative(folder))
        item = audit_step(step, run_id, row)
        same(item, row, step.tag + " tóm tắt, tham số, đơn vị hoặc đối chứng")
        entries.append(item)
    result = finalize(path.parent.name, stamp, steps, entries, saved["budget_override_k_per_client"])
    same(saved, result, "biên nhận")
    sealed(locate(path), checksum)
    return path, checksum, result
