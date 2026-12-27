"""Commercial walkthrough. All simulated runs and mutations use a temporary project."""

from __future__ import annotations

from contextlib import contextmanager
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

import pytest

from commercial.demo_run import commands, receipt
from commercial.demo_run.__main__ import main

BASE = Path(__file__).resolve().parents[1]


def run(root, *args, success=True):
    env = {**os.environ, "PYTHONPATH": "", "PYTHONDONTWRITEBYTECODE": "1",
           "PYTHONUTF8": "1", **dict.fromkeys(commands.WORKERS, "1")}
    result = subprocess.run([sys.executable, "-B", "-X", "utf8", "-m", "commercial.demo_run", *args],
                            cwd=root, env=env, capture_output=True, encoding="utf8", check=False,
                            stdin=subprocess.DEVNULL)
    if success:
        assert result.returncode == 0, result.stderr
        assert "ĐÃ KIỂM 5/5" in result.stdout and commands.NOTICE in result.stdout
    else:
        assert result.returncode != 0 and "ĐÃ KIỂM" not in result.stdout
        assert "KHÔNG ĐẠT" in result.stderr
    return result


def read(path):
    return json.loads(path.read_bytes())


def dump(value):
    return json.dumps(value, ensure_ascii=False, indent=2).encode("utf8")


def project(root):
    # No credentials, previous runs, caches or installed third-party packages are copied.
    files = ["lab.py", "requirements.lock", "commercial/__init__.py", "quality/__init__.py",
             "reports/reviews/integrated/review.json", "reports/reviews/integrated/staff_bottleneck.json"]
    for pattern in ("src/retail_lab/*.py", "configs/*.json", "quality/settlement_review/*.py",
                    "commercial/demo_run/*.py", "projects/__init__.py",
                    *(f"projects/{k}/*.py" for k in ("P01", "P02", "P03", "P04", "P07"))):
        files.extend(p.relative_to(BASE) for p in BASE.glob(pattern))
    for name in files:
        target = root / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(BASE / name, target)
    return root


def path_from_report(root, result):
    line, = [s for s in result.stdout.splitlines() if s.startswith("Biên nhận ")]
    path = root / line.removeprefix("Biên nhận ")
    assert path.is_file() and path.parent.parent == root / "runs"
    return path


@pytest.fixture(scope="module")
def dossier(tmp_path_factory):
    root = project(tmp_path_factory.mktemp("Thử điều phối"))
    first = run(root)
    saved = path_from_report(root, first)
    # A newer complete, identically structured session must never become the implicit target.
    second = run(root, "--seed", "17", "--budget", "0")
    other = path_from_report(root, second)
    assert other != saved
    return root, saved, other


@contextmanager
def temporary(changes):
    # Only temporary files of this test session. Always restore for the next counterexample.
    before = {path: path.read_bytes() for path in changes}
    try:
        for path, blob in changes.items():
            path.write_bytes(blob)
        yield
    finally:
        for path, blob in before.items():
            path.write_bytes(blob)


def edits(path, payload):
    raw = dump(payload)
    stamp = (sha256(raw).hexdigest() + "  receipt.json\n").encode("ascii")
    return {path: raw, path.with_name("receipt.sha256"): stamp}


def test_full_run_and_recheck_exact_five(dossier):
    root, path, other = dossier
    doc = read(path)
    stories = doc["stories"]
    assert doc["seed"] == 42 and doc["state"] == "VERIFIED"
    assert doc["budget_override_k_per_client"] is None
    assert [x["tag"] for x in stories] == ["P07", "P01", "P03", "campaign", "no_staff"]
    assert [x["profile"] for x in stories] == ["small"] * 4 + ["smoke"]
    assert [x["outcome"]["n"] for x in stories] == [350, 1000, 1000, 1000, 80]
    assert [x["params"] for x in stories] == [{}, {}, {}, {}, {"staff_pct": 0}]
    assert len({x["run_id"] for x in stories}) == 5
    assert not {"total", "overall_delta", "total_kpi"} & doc.keys()
    assert not any(str(root) in line for line in path.read_text(encoding="utf8").splitlines())
    for story in stories:
        folder = root / story["folder"]
        assert story["run_id"] == folder.parent.name
        assert story["outcome"]["violations"] == 0
        assert story["outcome"]["unit"] == commands.UNITS[story["project"]]
        for filename, expected in story["sha256"].items():
            assert expected == sha256((folder / filename).read_bytes()).hexdigest()
        if story["project"] != "integrated":
            assert story["checked_by"] == ["lab.py", "audit", story["folder"]]
        else:
            assert story["checked_by"] == ["-m", "quality.settlement_review", story["folder"],
                                            "--expect-seed", "42"]
    p07, p01, p03, large, none = [x["outcome"] for x in stories]
    assert len({j["skill"] for j in p07["two_skills"]["jobs"]}) == 2
    assert p01["budget_k"] == 2500 and p01["example"]["selected"] and p01["example"]["rejected"]
    assert "marginal" in p03["solve_minus"] and "large_balance" in p03["solve_minus"]
    for row in (large, none):
        values = row["figures"]
        assert values["independent"]["feasible_comparator"] is False
        assert values["delta"] == values["joint"]["net"] - values["repaired"]["net"]
        assert row["simulated_delta"] == values["joint"]["simulated_net"] - values["repaired"]["simulated_net"]
    assert none["staff"] == 0
    assert all(none["figures"][name]["channel_load"][0] == 0 for name in ("joint", "repaired"))
    assert doc["archived_example"]["joint"] < doc["archived_example"]["repaired"]
    old = set((root / "runs").iterdir())
    result = run(root, "--verify", path.relative_to(root), "--seed", "42", "--budget", "2.5",
                 "--sha256", sha256(path.read_bytes()).hexdigest())
    assert all(x["run_id"] in result.stdout for x in stories)
    assert all(x["run_id"] not in result.stdout for x in read(other)["stories"])
    assert set((root / "runs").iterdir()) == old and "Chạy lab.py" not in result.stdout


def test_zero_offer_and_other_seed(dossier):
    root, _, path = dossier
    doc = read(path)
    assert doc["seed"] == 17 and doc["budget_override_k_per_client"] == 0
    assert [x["params"] for x in doc["stories"]] == [
        {}, {"cash_per_client": 0.0}, {}, {}, {"staff_pct": 0}]
    offer = doc["stories"][1]["outcome"]
    assert offer["budget_k"] == 0
    assert all(x["contacts"] == 0 and x["kpi"] == 0 for x in offer["methods"].values())
    assert "Không có đề xuất được chọn" in run(root, "--verify", path.parent).stdout


def test_receipt_tamper_with_and_without_resealing(dossier):
    root, path, _ = dossier
    original = sha256(path.read_bytes()).hexdigest()
    doc = read(path)
    doc["stories"][0]["outcome"]["methods"]["solve"]["kpi"] += 1000
    with temporary({path: dump(doc)}):
        assert "SHA-256" in run(root, "--verify", path, success=False).stderr
    with temporary(edits(path, doc)):
        assert "SHA-256" in run(root, "--verify", path, "--sha256", original, success=False).stderr
        assert "P07" in run(root, "--verify", path, success=False).stderr


@pytest.mark.parametrize("attack", ["unit", "method", "path", "seed", "omit", "command"])
def test_receipt_metadata_not_trusted(dossier, attack):
    root, path, other = dossier
    doc = read(path)
    story = doc["stories"][0]
    if attack == "unit":
        story["outcome"]["unit"] = "đồng / năm"
    elif attack == "method":
        story["outcome"]["solve_minus"].pop("greedy")
    elif attack == "path":
        story["folder"] = read(other)["stories"][0]["folder"]
    elif attack == "seed":
        doc["seed"] += 1
    elif attack == "command":
        story["generated_by"] = ["a_command_that_does_not_exist"]
    else:
        doc["stories"].pop()
    with temporary(edits(path, doc)):
        result = run(root, "--verify", path, success=False)
        assert "FileNotFoundError" not in result.stderr


def test_detect_saved_kpi_even_if_all_sidecars_are_changed(dossier):
    root, path, _ = dossier
    doc = read(path)
    first = doc["stories"][0]
    folder = root / first["folder"]
    meta = read(folder / "run_manifest.json")
    values = read(folder / "metrics.json")
    values["methods"]["solve"]["kpi"] += 300
    values["delta"] += 300
    values["delta_pct"] = 100*values["delta"]/values["methods"]["baseline"]["kpi"]
    metric = dump(values)
    with temporary({folder / "metrics.json": metric}):
        result = run(root, "--verify", path, success=False)
        assert "dấu metrics.json" in result.stderr
    meta["metrics_hash"] = sha256(metric).hexdigest()
    manifest = dump(meta)
    stamp = sha256(manifest + b"\n" + (folder / "command.log").read_bytes()).hexdigest().encode()
    changes = {folder / "integrity.sha256": stamp, folder / "run_manifest.json": manifest,
               folder / "metrics.json": metric}
    for target, data in changes.items():
        first["sha256"][target.name] = sha256(data).hexdigest()
    first["outcome"]["methods"]["solve"]["kpi"] += 300
    first["outcome"]["solve_minus"] = {k: v+300 for k, v in first["outcome"]["solve_minus"].items()}
    with temporary({**changes, **edits(path, doc)}):
        result = run(root, "--verify", path, success=False)
        assert "điểm tính lại" in result.stderr


def test_settlement_tamper_rejected_by_child(dossier):
    root, path, _ = dossier
    doc = read(path)
    scene = doc["stories"][3]
    folder = root / scene["folder"]
    changes = {}
    for file in ("metrics.json", "decisions.json"):
        payload = read(folder / file)
        payload["joint"]["simulated_net"] += 1
        changes[folder / file] = dump(payload)
        scene["sha256"][file] = sha256(changes[folder / file]).hexdigest()
    scene["outcome"]["figures"]["joint"]["simulated_net"] += 1
    scene["outcome"]["simulated_delta"] += 1
    with temporary({**changes, **edits(path, doc)}):
        result = run(root, "--verify", path, success=False)
        assert "quality.settlement_review" in result.stderr and "simulated_net" in result.stderr


def test_duplicate_missing_and_misdirected_stdout():
    first, _, _, linked, _ = commands.recipe(42, None)
    stem = "20270130T100100Z_run_88ac10fd"
    answer = commands.NOTICE + "\nruns\\" + stem + "\n"
    assert first.identifier(answer) == stem
    campaign = stem.replace("_run_", "_integrated_")
    assert linked.identifier(f"{commands.NOTICE}\nruns/{campaign}/integrated {{'net': 1}}") == campaign
    for bad in (answer + answer, commands.NOTICE, answer.replace(stem, campaign), answer.replace(
            "runs\\", "runs\\..\\"), answer.replace("runs", "runs-old")):
        with pytest.raises(ValueError):
            first.identifier(bad)


@pytest.mark.parametrize("args", [
    ["--seed", "0", "--seed", "1"], ["--budget", "0", "--budget", "1.75"],
    ["--verify", "first", "--verify", "second"],
    ["--seed", "-1"], ["--seed", "18446744073709551616"], ["--budget", "20.01"],
    ["--budget", "-0.01"], ["--budget", "nan"], ["--budget", "1e-999"],
    ["--budget", "inf"], ["--budget-pct", "2"], ["--sha256", "1"*64],
])
def test_invalid_options_exit_before_any_run(args):
    # argparse raises before a run can be created.
    with pytest.raises(SystemExit) as exc:
        main(args)
    assert exc.value.code == 2


def test_only_p01_changes():
    base = commands.recipe(42, None)
    other = commands.recipe(42, 1.75)
    assert [q.tag for p, q in zip(base, other) if p != q] == ["P01"]
    assert other[1].command[-2:] == ["--set", "cash_per_client=1.75"]
    assert "--set" not in base[1].command
    assert commands.recipe(2**64-1, 20.0)[4].command[-2:] == ["--set", "staff_pct=0"]


@pytest.mark.parametrize("cause", [ValueError("Dừng thử"), KeyboardInterrupt()])
def test_failed_child_cannot_create_valid_receipt(tmp_path, monkeypatch, cause):
    for module in (commands, receipt):
        monkeypatch.setattr(module, "ROOT", tmp_path)
        monkeypatch.setattr(module, "RUNS", tmp_path / "runs")
    monkeypatch.setattr(receipt, "prepare", lambda: None)
    monkeypatch.setattr(receipt, "reader_hash", lambda: "1"*64)

    def stop(args):
        raise cause

    monkeypatch.setattr(commands, "invoke", stop)
    with pytest.raises(type(cause)):
        receipt.create(42, None, lambda _: None)
    folder, = (tmp_path / "runs").iterdir()
    assert read(folder / "failure.json")["state"] == "FAILED"
    assert not (folder / "receipt.json").exists()
    assert not (folder / "receipt.sha256").exists()
    with pytest.raises(ValueError, match="dừng giữa chừng"):
        receipt.locate(folder)


def test_different_repository_detected(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    with pytest.raises(ValueError, match="gốc"):
        receipt.prepare()


def test_duplicate_keys_and_overflow_are_not_evidence():
    for bad in ('{"score":0,"score":1}', '{"score":1e800}', '{"score":NaN}'):
        with pytest.raises(ValueError):
            commands.parse(bad, "receipt")


def test_extra_decision_cannot_masquerade_as_another_method(dossier):
    root, path, _ = dossier
    first = read(path)["stories"][0]
    extra = root / first["folder"] / "proposed.json"
    with extra.open("xb") as f:
        f.write(b"{}")
    try:
        assert "proposed.json" in run(root, "--verify", path, success=False).stderr
    finally:
        extra.unlink()


@pytest.mark.parametrize("args", [("--seed", "17"), ("--budget", "1.75")])
def test_mismatch_with_external_expectation(dossier, args):
    root, path, _ = dossier
    result = run(root, "--verify", path, *args, success=False)
    assert "yêu cầu" in result.stderr and "Đọc lại" not in result.stdout
